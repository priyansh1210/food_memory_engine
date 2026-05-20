"""Attrition Risk page: distribution, top-risk employee table, at-risk teams, talent review agent."""
from __future__ import annotations

import dash_bootstrap_components as dbc
import plotly.express as px
from dash import Input, Output, State, dash_table, dcc, html, no_update

from agents.talent_review import run as run_talent_review
from app import data


def layout():
    dist = data.risk_distribution()
    top = data.top_risk_employees(25)
    teams = data.at_risk_teams()

    fig_dist = px.pie(
        dist, names="risk_band", values="n",
        title="Active employees by attrition risk band",
        color="risk_band",
        color_discrete_map={"Low": "#5cb85c", "Medium": "#f0ad4e", "High": "#d9534f"},
        hole=0.5,
    )

    fig_teams = px.scatter(
        teams, x="avg_engagement", y="attrition_pct",
        size="team_size", color="is_at_risk_team",
        hover_data=["manager_name", "department"],
        title="Team health: engagement vs attrition (size = team size)",
        color_discrete_map={True: "#d9534f", False: "#2C7FB8"},
    )

    return html.Div([
        html.H2("Attrition Risk"),
        html.P("ML model predicts each active employee's attrition probability. The talent review agent below drafts a manager-ready packet for any selected employee.", className="text-muted"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=fig_dist), md=5),
            dbc.Col(dcc.Graph(figure=fig_teams), md=7),
        ]),

        html.H4("Top 25 highest-risk employees"),
        dash_table.DataTable(
            id="attrition-table",
            columns=[
                {"name": "ID", "id": "employee_id"},
                {"name": "Name", "id": "full_name"},
                {"name": "Dept", "id": "department"},
                {"name": "Level", "id": "level"},
                {"name": "Engagement", "id": "avg_engagement"},
                {"name": "Rating", "id": "avg_rating"},
                {"name": "Attrition risk", "id": "attrition_risk",
                 "type": "numeric", "format": {"specifier": ".2%"}},
                {"name": "Burnout", "id": "burnout_score",
                 "type": "numeric", "format": {"specifier": ".2f"}},
                {"name": "Band", "id": "risk_band"},
            ],
            data=top.to_dict("records"),
            row_selectable="single",
            page_size=10,
            style_cell={"fontSize": 13, "padding": "6px"},
            style_data_conditional=[
                {"if": {"filter_query": '{risk_band} = "High"'},
                 "backgroundColor": "#fdecec"},
            ],
        ),

        html.Hr(),

        html.H4("Talent Review Agent"),
        html.P("Select an employee row above, then click Generate. The agent gathers profile, performance, risk, and feedback signals, then drafts a manager-ready review summary.", className="text-muted"),
        dbc.Button("Generate review packet", id="run-agent-btn", color="primary"),
        dcc.Loading(html.Div(id="agent-output", className="mt-3 p-3 border rounded bg-light",
                              style={"whiteSpace": "pre-wrap", "minHeight": "120px"})),
    ])


def register(app):
    @app.callback(
        Output("agent-output", "children"),
        Input("run-agent-btn", "n_clicks"),
        State("attrition-table", "selected_rows"),
        State("attrition-table", "data"),
        prevent_initial_call=True,
    )
    def _run_agent(n, sel_rows, rows):
        if not sel_rows:
            return "Select a row in the table first."
        emp_id = int(rows[sel_rows[0]]["employee_id"])
        try:
            ctx = run_talent_review(emp_id)
        except Exception as e:  # noqa: BLE001
            return f"Agent error: {e}"
        return dcc.Markdown(ctx.summary)
