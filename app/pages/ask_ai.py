"""Ask AI page: Text-to-SQL + RAG policy assistant in one place."""
from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, dash_table, dcc, html, no_update

from rag.retriever import answer as rag_answer
from text2sql.engine import ask as t2s_ask

SAMPLE_QUESTIONS = [
    "Which 5 departments have the highest attrition rate?",
    "Show me the top 10 active employees ranked by burnout score.",
    "How many employees exited in the last 6 months by reason?",
    "Average engagement score per department this quarter.",
    "List teams (managers) with attrition above 25 percent and engagement below 5.",
]

SAMPLE_POLICY_Q = [
    "How many days of maternity leave does Acme offer?",
    "What is the process for reporting harassment?",
    "What is the hybrid work expectation for new hires?",
    "When does the performance review cycle happen and how do promotions work?",
]


def layout():
    return html.Div([
        html.H2("Ask AI"),
        html.P("Two assistants in one place. Left: ask English questions and the AI writes SQL against the warehouse. Right: ask policy questions and the RAG assistant answers with citations.", className="text-muted"),

        dbc.Row([
            # ----- Text-to-SQL -----
            dbc.Col([
                html.H4("Ask the data (Text-to-SQL)"),
                dcc.Textarea(
                    id="t2s-input",
                    placeholder="e.g. Which 5 departments have the highest attrition rate?",
                    style={"width": "100%", "height": 80},
                ),
                html.Div([
                    dbc.Button("Ask data", id="t2s-btn", color="primary", className="me-2"),
                    html.Span("Examples: ", className="text-muted small"),
                    *[dbc.Button(q, id={"type": "t2s-sample", "index": i}, size="sm",
                                 color="light", className="me-1 mb-1")
                      for i, q in enumerate(SAMPLE_QUESTIONS)],
                ], className="mt-2"),
                dcc.Loading(html.Div(id="t2s-output", className="mt-3")),
            ], md=7),

            # ----- RAG -----
            dbc.Col([
                html.H4("Ask the policies (RAG)"),
                dcc.Textarea(
                    id="rag-input",
                    placeholder="e.g. How many days of maternity leave does Acme offer?",
                    style={"width": "100%", "height": 80},
                ),
                html.Div([
                    dbc.Button("Ask policies", id="rag-btn", color="success", className="me-2"),
                    html.Span("Examples: ", className="text-muted small"),
                    *[dbc.Button(q, id={"type": "rag-sample", "index": i}, size="sm",
                                 color="light", className="me-1 mb-1")
                      for i, q in enumerate(SAMPLE_POLICY_Q)],
                ], className="mt-2"),
                dcc.Loading(html.Div(id="rag-output", className="mt-3")),
            ], md=5),
        ]),
    ])


def register(app):
    # ---- Text-to-SQL ----
    @app.callback(
        Output("t2s-input", "value"),
        Input({"type": "t2s-sample", "index": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def _set_t2s_sample(n_clicks_list):
        if not any(n_clicks_list or []):
            return no_update
        # The first non-None click wins; pick the corresponding sample
        for i, n in enumerate(n_clicks_list):
            if n:
                return SAMPLE_QUESTIONS[i]
        return no_update

    @app.callback(
        Output("t2s-output", "children"),
        Input("t2s-btn", "n_clicks"),
        State("t2s-input", "value"),
        prevent_initial_call=True,
    )
    def _run_t2s(_, question):
        question = (question or "").strip()
        if not question:
            return dbc.Alert("Type a question first.", color="warning")
        res = t2s_ask(question)
        children = []
        children.append(html.Details([
            html.Summary("Generated SQL", className="fw-bold"),
            html.Pre(res.sql, style={"backgroundColor": "#f8f9fa", "padding": "8px", "borderRadius": "4px"}),
        ], open=True))
        if res.error:
            children.append(dbc.Alert(res.error, color="danger"))
            return children
        if not res.rows:
            children.append(dbc.Alert("Query ran successfully but returned no rows.", color="info"))
            return children
        children.append(dash_table.DataTable(
            columns=[{"name": c, "id": c} for c in res.columns],
            data=res.rows,
            page_size=15,
            style_cell={"fontSize": 13, "padding": "6px", "textAlign": "left",
                        "whiteSpace": "normal", "height": "auto"},
            style_header={"fontWeight": "bold", "backgroundColor": "#f1f3f5"},
        ))
        return children

    # ---- RAG ----
    @app.callback(
        Output("rag-input", "value"),
        Input({"type": "rag-sample", "index": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def _set_rag_sample(n_clicks_list):
        if not any(n_clicks_list or []):
            return no_update
        for i, n in enumerate(n_clicks_list):
            if n:
                return SAMPLE_POLICY_Q[i]
        return no_update

    @app.callback(
        Output("rag-output", "children"),
        Input("rag-btn", "n_clicks"),
        State("rag-input", "value"),
        prevent_initial_call=True,
    )
    def _run_rag(_, question):
        question = (question or "").strip()
        if not question:
            return dbc.Alert("Type a question first.", color="warning")
        try:
            res = rag_answer(question)
        except Exception as e:  # noqa: BLE001
            return dbc.Alert(f"RAG error: {e}", color="danger")
        cites = html.Ul([
            html.Li([
                html.Strong(f"[#{i+1}] {c.title} · "),
                html.Em(c.section),
                html.Br(),
                html.Small(c.snippet[:240] + ("…" if len(c.snippet) > 240 else ""),
                           className="text-muted"),
            ])
            for i, c in enumerate(res.citations)
        ])
        return html.Div([
            dcc.Markdown(res.answer),
            html.Hr(),
            html.Strong("Citations:"),
            cites,
        ])


