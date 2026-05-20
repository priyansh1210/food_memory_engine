# AI Workforce Intelligence Platform

> An end-to-end GenAI analytics platform that turns raw HR data into predictions, insights, and conversational answers — built with dbt, scikit-learn, RAG, Text-to-SQL, LLM agents, and Plotly Dash.

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![dbt](https://img.shields.io/badge/dbt-1.8-FF694B?logo=dbt&logoColor=white)](https://www.getdbt.com/)
[![Plotly Dash](https://img.shields.io/badge/Plotly_Dash-2.18-3F4F75?logo=plotly&logoColor=white)](https://dash.plotly.com/)
[![Gemini](https://img.shields.io/badge/Gemini-2.0_Flash-4285F4?logo=google&logoColor=white)](https://ai.google.dev/)
[![Docker](https://img.shields.io/badge/Docker_Compose-ready-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

---

## Overview

A production-style portfolio project that exercises the full GenAI + data stack on a realistic HR analytics problem. Synthetic but correlation-rich data for **500 employees** flows from a Faker-driven generator into a **dbt-built PostgreSQL warehouse**, is enriched by **ML, NLP, and LLM pipelines**, and surfaces in a **multi-page Plotly Dash app** that lets a user ask questions in natural language, generate AI talent reviews, and query HR policies via RAG.

Everything runs locally with one command (`make build`) on top of Docker Compose.

---

## What this project demonstrates

- **Data engineering** — Faker → Postgres → dbt (6 staging models, 6 marts) with tests.
- **Analytics dashboards** — 4-page Plotly Dash app with KPIs, drilldowns, and scatter/donut/trend visualizations.
- **Classical ML** — scikit-learn RandomForest attrition model + hybrid rule-based burnout score, batch-scored into the warehouse.
- **NLP** — VADER sentiment + Gemini topic classification on engagement surveys and exit interviews.
- **Retrieval-Augmented Generation** — 8 HR policy documents indexed in ChromaDB with `sentence-transformers` embeddings, answered by Gemini with citations.
- **Text-to-SQL** — Schema-aware Gemini prompt that translates English questions into validated PostgreSQL against the live warehouse.
- **LLM agents** — Multi-step talent-review agent that joins profile, performance, ML risk, and NLP-tagged feedback into a manager-ready review packet.
- **Automated reporting** — Weekly executive HR report generator that synthesizes KPIs, themes, and recommendations into a markdown brief.

---

## Architecture

```
                      +-----------------------------+
                      |   Plotly Dash UI (port 8050)|
                      |  Overview | Attrition |     |
                      |  Engagement | Ask AI        |
                      +--------------+--------------+
                                     |
              +----------------------+----------------------+
              |                      |                      |
        +-----v-----+         +------v------+        +------v------+
        | Text-to-  |         |  RAG over   |        | ML predict  |
        |  SQL      |         |  HR policies|        |  (attrition |
        | (Gemini)  |         | (Chroma +   |        |  + burnout) |
        +-----+-----+         |  Gemini)    |        +------+------+
              |               +------+------+               |
              |                      |                      |
              |              +-------v--------+             |
              +------------->|   PostgreSQL   |<------------+
                             |  (dbt-built    |
                             |   warehouse)   |
                             +-------+--------+
                                     ^
                          +----------+----------+
                          |  dbt staging+marts  |
                          +----------+----------+
                                     ^
                          +----------+----------+
                          | Faker data generator|
                          |  + policy MD docs   |
                          +---------------------+
```

---

## Tech stack

| Layer            | Tooling                                                            |
|------------------|--------------------------------------------------------------------|
| LLM              | Google Gemini 2.0 Flash                                            |
| Embeddings       | `sentence-transformers/all-MiniLM-L6-v2` (local)                   |
| Vector store     | ChromaDB                                                           |
| Warehouse        | PostgreSQL 16                                                      |
| Transformations  | dbt-postgres (staging + marts, schema tests)                       |
| ML               | scikit-learn (RandomForest), joblib                                |
| NLP              | VADER sentiment, Gemini topic classification                       |
| Dashboard        | Plotly Dash + dash-bootstrap-components                            |
| Orchestration    | Docker Compose + Makefile                                          |

---

## Quickstart

**Prerequisites:** Docker Desktop, a free Google AI Studio API key ([get one here](https://aistudio.google.com/apikey)).

```bash
# 1. Configure
cp .env.example .env
# Edit .env and set GOOGLE_API_KEY

# 2. Start Postgres + app containers
make up

# 3. Run the full pipeline: seed data, dbt build, train ML, NLP enrich, index policies
make build

# 4. Open the dashboard
# http://localhost:8050
```

Other useful targets:

```bash
make seed        # regenerate synthetic HR data
make dbt-run     # rebuild dbt models
make ml          # retrain attrition + burnout models
make nlp         # re-run sentiment + topic tagging
make rag-index   # rebuild ChromaDB policy index
make report      # generate weekly HR markdown report
make logs        # tail app logs
make down        # stop containers
```

---

## App walkthrough

| Page              | What it shows                                                                                                |
|-------------------|--------------------------------------------------------------------------------------------------------------|
| **Overview**      | KPI strip (headcount, attrition %, engagement, high-risk count) plus headcount and attrition trend charts.   |
| **Attrition Risk**| ML-driven risk bands, team-health scatter, top-25 at-risk table, and one-click AI-generated talent reviews.  |
| **Engagement**    | Sentiment mix, top negative themes, engagement trends per department, and recent flagged feedback.           |
| **Ask AI**        | Text-to-SQL against the warehouse on the left, RAG over HR policies (with citations) on the right.           |

See [`DEMO.md`](DEMO.md) for a 5-minute scripted walkthrough.

---

## Project structure

```
.
├── docker-compose.yml      # postgres + app services
├── Dockerfile
├── Makefile                # one-command pipeline orchestration
├── .env.example
├── requirements.txt
├── data_gen/               # Faker-based synthetic HR data generator
├── dbt_project/            # dbt models (6 staging + 6 marts) and tests
├── ml/                     # attrition RandomForest + burnout scoring
├── nlp/                    # VADER + Gemini topic classification
├── rag/                    # policy ingestion + Chroma retrieval
├── text2sql/               # NL -> SQL translator with schema grounding
├── agents/                 # talent-review agent + weekly report generator
├── policies/               # 8 synthetic HR policy markdown documents
├── app/                    # Plotly Dash multi-page UI
└── tests/                  # smoke tests
```

---

## Key design choices

- **Synthetic but realistic data.** The generator deliberately introduces correlation between low engagement, high overtime, missed reviews, and exits, so the ML and NLP outputs are meaningful instead of random.
- **dbt as the contract layer.** All downstream consumers (ML features, dashboard queries, Text-to-SQL) read from versioned marts, not raw tables.
- **Local-first GenAI.** Embeddings run locally via `sentence-transformers`; only the LLM call hits the network. The vector store is a local Chroma instance — no cloud dependency beyond the Gemini API.
- **Cited RAG.** Policy answers always surface the source document and section so they can be audited.
- **Schema-grounded Text-to-SQL.** The prompt is constructed from the live information schema of the dbt-built warehouse, reducing hallucinated columns.

---

## Roadmap

- Swap RandomForest for gradient-boosted models with SHAP explainability surfaced in the UI.
- Add an evaluation harness for Text-to-SQL and RAG (exact-match SQL + answer faithfulness).
- Stream new feedback into the NLP pipeline instead of batch enrichment.
- Replace Gemini with a pluggable LLM provider interface.

---

## License

MIT
