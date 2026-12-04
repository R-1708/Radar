from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import urllib.error
import urllib.request
import csv


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
}

BASE_DIR = Path(__file__).parent
HIST_PATH = BASE_DIR / "vistos_radar.json"

CSV_PATH = BASE_DIR / "oportunidades_cripto.csv"


def guardar_csv(registos: list[dict], caminho_csv: Path = CSV_PATH) -> None:
    campos = ["data", "estado", "fonte", "titulo", "valor", "link"]
    with caminho_csv.open("w", newline="", encoding="utf-8-sig") as ficheiro:
        escritor = csv.DictWriter(ficheiro, fieldnames=campos, delimiter=";")
        escritor.writeheader()
        for item in registos:
            escritor.writerow({
                "data": item.get("data", ""),
                "estado": item.get("estado", ""),
                "fonte": item.get("fonte", ""),
                "titulo": item.get("titulo", ""),
                "valor": item.get("valor", ""),
                "link": item.get("link", ""),
            })


class LinkExtractor(HTMLParser):
    """Extrai links e textos visíveis de páginas HTML."""

    def __init__(self) -> None:
        super().__init__()
        self._in_a = False
        self._current_href = ""
        self._current_text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            attr_dict = dict(attrs)
            href = attr_dict.get("href") or ""
            if href:
                self._in_a = True
                self._current_href = href
                self._current_text = []

    def handle_data(self, data: str) -> None:
        if self._in_a:
            cleaned = " ".join(data.split())
            if cleaned:
                self._current_text.append(cleaned)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_a:
            text = " ".join(self._current_text).strip()
            if text:
                self.links.append((text, self._current_href))
            self._in_a = False
            self._current_href = ""
            self._current_text = []


def carregar_vistos() -> set[str]:
    if HIST_PATH.exists():
        try:
            return set(json.loads(HIST_PATH.read_text(encoding="utf-8")))
        except Exception:
            return set()
    return set()


def salvar_vistos(vistos: set[str]) -> None:
    HIST_PATH.write_text(
        json.dumps(sorted(vistos), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def fetch_text(url: str, timeout: int = 15, extra_headers: dict[str, str] | None = None) -> str:
    req_headers = {**HEADERS, **(extra_headers or {})}
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def _extrair_itens_superteam_json(
    data: object,
    resultados: list[tuple[str, str]],
    vistos_sessao: set[str],
) -> None:
    if isinstance(data, dict):
        slug = data.get("slug")
        title = data.get("title")
        if isinstance(slug, str) and isinstance(title, str) and slug and title:
            full_url = f"https://earn.superteam.fun/listing/{slug}/"
            if full_url not in vistos_sessao:
                vistos_sessao.add(full_url)
                reward = data.get("rewardAmount")
                token = (data.get("token") or "").strip()
                premio = f" ({reward} {token})".rstrip() if reward else ""
                if premio and not premio.endswith(")"):
                    premio += ")"
                resultados.append((f"{title.strip()}{premio}", full_url))
        for value in data.values():
            _extrair_itens_superteam_json(value, resultados, vistos_sessao)
    elif isinstance(data, list):
        for item in data:
            _extrair_itens_superteam_json(item, resultados, vistos_sessao)


def scan_superteam_earn() -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    seen: set[str] = set()

    api_urls = [
        "https://earn.superteam.fun/api/listings/?take=15&status=open",
        "https://earn.superteam.fun/api/listings/",
    ]
    for api_url in api_urls:
        try:
            raw = fetch_text(api_url, extra_headers={"Accept": "application/json"})
            payload = json.loads(raw)
            _extrair_itens_superteam_json(payload, results, seen)
            if results:
                return results[:15]
        except Exception:
            pass

    page_url = "https://earn.superteam.fun/"
    try:
        html = fetch_text(page_url)
        next_data_match = re.search(
            r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',
            html,
            flags=re.DOTALL,
        )
        if next_data_match:
            try:
                next_json = json.loads(next_data_match.group(1))
                _extrair_itens_superteam_json(next_json, results, seen)
            except json.JSONDecodeError:
                pass

        if not results:
            parser = LinkExtractor()
            parser.feed(html)
            for text, href in parser.links:
                if "/listing/" in href:
                    full_url = (
                        href
                        if href.startswith("http")
                        else f"https://earn.superteam.fun{href}"
                    )
                    if full_url not in seen:
                        seen.add(full_url)
                        results.append((text, full_url))
    except (urllib.error.URLError, TimeoutError, OSError):
        pass

    return results[:15]


def scan_immunefi() -> list[tuple[str, str]]:
    url = "https://immunefi.com/bug-bounty/"
    results: list[tuple[str, str]] = []
    try:
        html = fetch_text(url)
        parser = LinkExtractor()
        parser.feed(html)

        seen: set[str] = set()
        for text, href in parser.links:
            if "/bug-bounty/" in href and href.rstrip("/") != "/bug-bounty":
                full_url = (
                    href
                    if href.startswith("http")
                    else f"https://immunefi.com{href}"
                )
                if full_url not in seen and len(text) > 2:
                    seen.add(full_url)
                    results.append((text, full_url))
    except (urllib.error.URLError, TimeoutError, OSError):
        pass

    return results[:10]


def formatar_itens(itens: list[tuple[str, str]], vistos_anteriores: set[str], fallback_url: str) -> list[str]:
    if not itens:
        return [f"- Nenhuma listagem extraída automaticamente. Acesse: {fallback_url}"]
    linhas: list[str] = []
    for titulo, link in itens:
        tag = "[NOVO] " if link not in vistos_anteriores else ""
        linhas.append(f"- {tag}{titulo}\n  Link: {link}")
    return linhas


def main() -> None:
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    vistos_anteriores = carregar_vistos()
    todos_links_atuais = set(vistos_anteriores)

    superteam_itens = scan_superteam_earn()
    immunefi_itens = scan_immunefi()

    for _, link in superteam_itens + immunefi_itens:
        todos_links_atuais.add(link)

    novos_total = len(todos_links_atuais) - len(vistos_anteriores)

    sections = [
        f"=== RADAR DE GARIMPO CRIPTO ({now}) | Novidades: {novos_total} ===",
        "",
        "[1] Superteam Earn — Bounties em USDC/SOL (Conteúdo, Design, Dev)",
        *formatar_itens(superteam_itens, vistos_anteriores, "https://earn.superteam.fun/"),
        "",
        "[2] Immunefi — Bug Bounties Web3 (Segurança / Código)",
        *formatar_itens(immunefi_itens, vistos_anteriores, "https://immunefi.com/bug-bounty/"),
        "",
        "[3] Portais para checagem manual rápida (Quests e Learn & Earn)",
        "- Layer3 Quests: https://layer3.xyz",
        "- Binance Learn & Earn: https://www.binance.com/en/academy/learn-and-earn",
        "- BitDegree Missions: https://www.bitdegree.org/crypto/best-crypto-quest-platforms",
    ]

    report = "\n".join(sections)
    print(report)

    out_path = BASE_DIR / "oportunidades_cripto.txt"
    out_path.write_text(report + "\n", encoding="utf-8")
    salvar_vistos(todos_links_atuais)

    data_hoje = datetime.now().strftime("%Y-%m-%d %H:%M")
    registos_csv: list[dict] = []

    fontes_coletadas = [
        ("Superteam Earn", superteam_itens),
        ("Immunefi", immunefi_itens),
    ]

    for fonte_nome, itens_fonte in fontes_coletadas:
        for titulo_bruto, link in itens_fonte:
            titulo_limpo = titulo_bruto.strip()
            valor_extraido = ""

            match_valor = re.search(r"\(([^()]+)\)\s*$", titulo_limpo)
            if match_valor:
                valor_extraido = match_valor.group(1).strip()
                titulo_limpo = titulo_limpo[: match_valor.start()].strip()

            registos_csv.append({
                "data": data_hoje,
                "estado": "NOVO" if link not in vistos_anteriores else "VISTO",
                "fonte": fonte_nome,
                "titulo": titulo_limpo,
                "valor": valor_extraido,
                "link": link,
            })

    guardar_csv(registos_csv, CSV_PATH)
    print(f"CSV salvo em: {CSV_PATH.resolve()}")
    print(f"\nRelatório salvo em: {out_path.resolve()}")