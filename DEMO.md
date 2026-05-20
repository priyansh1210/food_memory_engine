# 5-Minute Demo Script

A walkthrough that hits every JD pillar.

## 0. Pre-demo (one-time)
```bash
cp .env.example .env
# add GOOGLE_API_KEY from https://aistudio.google.com/apikey

make up      # boots Postgres + app container
make build   # seed data → dbt run → train ML → NLP enrich → index policies
```
Open http://localhost:8050.

---

## 1. Overview page (45s)
> "This is an end-to-end GenAI HR analytics platform. The dashboard you see is built on synthetic but realistically-correlated HR data for 500 employees — attendance, performance reviews, engagement surveys, exit interviews, hiring pipeline, and policy documents."

Point at the KPI strip: active headcount, attrition %, average engagement, high-risk count. Show the headcount + attrition charts.

> "Everything you see runs locally: Postgres warehouse, dbt-built marts, scikit-learn models, Gemini-powered LLM features, ChromaDB vector store, all behind a Plotly Dash UI."

## 2. Attrition Risk page (90s)
> "This is the ML side. A RandomForest is trained on features like tenure, salary, engagement, overtime, and review history, with `has_exited` as the label. The model scores every active employee."

Show:
- Risk band donut chart
- Team-health scatter (engagement vs attrition, size = team size)
- Top-25 risk table

Click a high-risk row, then **"Generate review packet"**.

> "This is an AI agent. When I click, it runs four steps — fetches the employee profile, performance history, ML risk scores, and recent NLP-tagged feedback — and then synthesizes a manager-ready talent review with a specific recommendation and action items."

Read the generated review aloud.

## 3. Engagement & Voice of Employee (60s)
> "The platform doesn't just count exits — it understands them. Every survey comment and exit interview is tagged for sentiment using VADER and for topic using Gemini."

Show:
- Sentiment mix donut
- Top negative themes bar (burnout, manager_issues, toxic_culture…)
- Engagement trend lines per department
- Recent negative feedback table — point at actual employee quotes with topic tags

## 4. Ask AI page (90s) — the showstopper

**Text-to-SQL:**
> "I can ask any question in English and Gemini translates it to PostgreSQL, against the actual dbt-built warehouse schema."

Click sample: *"Which 5 departments have the highest attrition rate?"* → click **Ask data**.

Expand the **Generated SQL** section — show the model produced clean, valid Postgres SQL. Then show the results table.

Try a free-form: *"Show me the 10 active employees with the highest burnout scores."* — works against `ml.employee_risk`.

**RAG assistant:**
> "On the right, the RAG assistant indexes 8 HR policy documents into ChromaDB using local sentence-transformer embeddings, retrieves relevant chunks, and answers with Gemini — with citations."

Click sample: *"How many days of maternity leave does Acme offer?"* → answer cites the leave policy with section header.

Try: *"What is the process for reporting harassment?"* → cites the harassment policy, mentions POSH committee, 48 hour SLA, etc.

## 5. Weekly Report (30s)
Drop to terminal:
```bash
make report
```
> "And the platform auto-generates an executive HR report — pulls headlines, attrition, voice-of-employee themes, hiring funnel, and synthesizes recommendations using Gemini."

Open `reports/hr_report_<today>.md`.

## Closing
> "Every bullet in the Swiggy GenAI Intern JD is wired up: dbt + SQL warehouse, Text-to-SQL, Plotly Dash, ML attrition + burnout, NLP on feedback, RAG for policies, auto-reports, agents for talent review, and pattern detection for at-risk teams and hiring bottlenecks."
