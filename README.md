# AI Workforce Intelligence Platform

> GenAI-powered HR analytics platform that turns raw HR data into insights, predictions, and conversational answers.

A portfolio project demonstrating an end-to-end enterprise AI system: data engineering (dbt + Postgres), machine learning (attrition + burnout prediction), NLP (sentiment + topic mining on feedback), RAG (policy Q&A), Text-to-SQL natural-language querying, AI agents (talent review automation), and a Plotly Dash analytics dashboard.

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

## Features (mapped to JD)

| JD bullet | Implementation |
|-----------|----------------|
| HR data warehouse via dbt + SQL | Postgres + dbt project with staging → marts |
| Text-to-SQL natural language queries | Gemini 2.0 Flash, schema-aware prompt, validated SQL |
| Plotly Dash dashboards | Multi-page Dash app (Overview, Attrition, Engagement, Ask AI) |
| Attrition + burnout prediction | sklearn RandomForest + hybrid rule-based burnout score |
| NLP on feedback / exit interviews | VADER sentiment + Gemini topic classification |
| RAG assistant for HR policies | ChromaDB + sentence-transformers + Gemini |
| Auto weekly/monthly HR reports | Scheduled markdown report generator |
| AI agents for talent review prep | Multi-step LLM agent that drafts review packets |
| Pattern detection (toxic teams, hiring bottlenecks) | dbt marts + dashboard widgets |

## Quickstart

```bash
# 1. Set your Gemini API key (free: https://aistudio.google.com/apikey)
cp .env.example .env
# Edit .env and add GOOGLE_API_KEY

# 2. Bring up everything
make up

# 3. Seed data + run dbt + train models + index policies
make build

# 4. Open the dashboard
# http://localhost:8050
```

## Project structure

```
.
├── docker-compose.yml
├── Makefile
├── .env.example
├── requirements.txt
├── data_gen/               # Faker-based synthetic HR data generator
├── dbt_project/            # dbt models (staging + marts)
├── ml/                     # attrition + burnout models
├── nlp/                    # sentiment + topic classification
├── rag/                    # policy ingestion + retrieval
├── text2sql/               # NL → SQL translator
├── agents/                 # talent review agent + report generator
├── policies/               # synthetic HR policy markdown docs
├── app/                    # Plotly Dash multi-page app
└── tests/                  # smoke tests
```

## Tech stack

- **LLM**: Google Gemini 2.0 Flash (free tier)
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (local)
- **Vector DB**: ChromaDB
- **Warehouse**: PostgreSQL 16
- **Transform**: dbt-postgres
- **ML**: scikit-learn
- **NLP**: VADER + Gemini
- **Dashboard**: Plotly Dash
- **Runtime**: Docker Compose

## Demo script

See [`DEMO.md`](DEMO.md) for a 5-minute walkthrough.
