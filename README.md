# 📡 Radar de Monitoramento Automatizado (Python + GitHub Actions)

Sistema automatizado de coleta, filtragem e acompanhamento diário de oportunidades e dados na web, executado 100% em nuvem sem necessidade de servidor dedicado.

> **Caso de uso atual:** Monitoramento diário de *Bounties*, *Grants* e *Bug Bounties* Web3 (Superteam Earn e Immunefi), com detecção automática de novidades e geração de relatórios estruturados.

---

## 🎯 O que este projeto resolve

Empresas e profissionais perdem horas verificando manualmente portais, editais, tabelas de preços ou plataformas de oportunidades todos os dias. Este motor automatiza todo o ciclo:

1. **Coleta Multi-Fonte:** Extrai dados estruturados via APIs/Next.js e *parsing* de HTML utilizando apenas bibliotecas nativas do Python (zero dependências pesadas).
2. **Controle de Estado Inteligente (`vistos_radar.json`):** Compara cada execução com o histórico anterior e destaca exclusivamente os itens inéditos com a tag `[NOVO]`, eliminando ruído e duplicidades.
3. **Execução Autônoma em Nuvem (CI/CD):** Agendado via **GitHub Actions** para rodar diariamente às 09:00 (BRT), atualizando os relatórios automaticamente no repositório.
4. **Relatório Consolidado (`oportunidades_cripto.txt`):** Entrega os resultados organizados por categoria, com valores e links diretos prontos para consulta.

---

## 🛠️ Arquitetura e Tecnologias

* **Linguagem:** Python 3.11+ (`urllib`, `html.parser`, `json`, `re`, `pathlib`)
* **Automação & Agendamento:** GitHub Actions (`cron` diário + disparo manual via `workflow_dispatch`)
* **Persistência de Dados:** JSON leve versionado no próprio repositório
* **Saída de Dados:** Relatório textual estruturado (extensível para CSV/Excel, WhatsApp, Telegram ou E-mail)

---

## 📂 Estrutura do Projeto

```text
Radar/
├── .github/workflows/
│   └── radar_diario.yml        # Pipeline de automação diária na nuvem
├── garimpo_cripto_radar.py     # Motor principal de extração, filtro e relatório
├── oportunidades_cripto.txt    # Último relatório gerado automaticamente
├── vistos_radar.json           # Base histórica para detecção de novidades
└── README.md                   # Documentação do projeto