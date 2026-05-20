"""Overview page: KPIs + headcount + attrition snapshot."""
from __future__ import annotations

import dash_bootstrap_components as dbc
import plotly.express as px
from dash import dcc, html

from app import data


def _kpi(label: str, value: str, color: str = "primary") -> dbc.Card:
    return dbc.Card(
        dbc.CardBody([
            html.Div(label, className="text-muted small"),
            html.H3(value, className=f"mb-0 text-{color}"),
        ]),
        className="shadow-sm",
    )


def layout():
    kpis = data.kpi_cards()
    headcount = data.headcount_by_department()
    attr = data.attrition_by_department()

    fig_head = px.bar(
        headcount, x="department", y=["active", "exited"],
        title="Headcount by department (active vs exited)",
        barmode="stack",
        color_discrete_map={"active": "#2C7FB8", "exited": "#D9534F"},
    )
    fig_attr = px.bar(
        attr, x="department", y="attrition_pct",
        title="Attrition rate by department (%)",
        color="attrition_pct", color_continuous_scale="Reds",
    )
    fig_attr.update_layout(coloraxis_showscale=False)

    return html.Div([
        html.H2("Workforce Overview"),
        html.P("Snapshot of the organization. Built from synthetic but realistically-correlated HR data.",
               className="text-muted"),

        dbc.Row([
            dbc.Col(_kpi("Active employees", f"{kpis['active']:,}"), md=2),
            dbc.Col(_kpi("Exited", f"{kpis['exited']:,}", "danger"), md=2),
            dbc.Col(_kpi("Attrition %", f"{kpis.get('attrition_pct', 0)}%", "warning"), md=2),
            dbc.Col(_kpi("Avg engagement", f"{kpis.get('avg_eng', '-') }", "success"), md=2),
            dbc.Col(_kpi("Avg perf rating", f"{kpis.get('avg_rating', '-')}", "info"), md=2),
            dbc.Col(_kpi("High-risk now", f"{kpis['high_risk']}", "danger"), md=2),
        ], className="mb-4 g-2"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=fig_head), md=6),
            dbc.Col(dcc.Graph(figure=fig_attr), md=6),
        ]),

        html.Hr(),
        html.H4("Architecture"),
        html.P([
            "This dashboard sits on top of: Postgres + dbt-built marts, a scikit-learn ",
            "attrition model, VADER + Gemini NLP enrichment, a ChromaDB+MiniLM RAG index, ",
            "and a Gemini-powered Text-to-SQL engine. Use the navigation above to explore.",
        ], className="text-muted"),
    ])
