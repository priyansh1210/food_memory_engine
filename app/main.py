"""Plotly Dash multi-page app entrypoint."""
from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, dcc, html

from app.pages import ask_ai, attrition, engagement, overview

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY, dbc.icons.BOOTSTRAP],
    suppress_callback_exceptions=True,
    title="AI Workforce Intelligence",
)
server = app.server

NAV = dbc.NavbarSimple(
    brand="AI Workforce Intelligence Platform",
    brand_href="/",
    color="primary",
    dark=True,
    fluid=True,
    children=[
        dbc.NavItem(dbc.NavLink("Overview", href="/")),
        dbc.NavItem(dbc.NavLink("Attrition Risk", href="/attrition")),
        dbc.NavItem(dbc.NavLink("Engagement", href="/engagement")),
        dbc.NavItem(dbc.NavLink("Ask AI", href="/ask")),
    ],
)

app.layout = html.Div([
    dcc.Location(id="url"),
    NAV,
    dbc.Container(id="page-content", fluid=True, className="p-4"),
])


@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def route(pathname: str):
    if pathname in (None, "", "/"):
        return overview.layout()
    if pathname == "/attrition":
        return attrition.layout()
    if pathname == "/engagement":
        return engagement.layout()
    if pathname == "/ask":
        return ask_ai.layout()
    return html.H3("Not found")


# Register page-local callbacks
attrition.register(app)
engagement.register(app)
ask_ai.register(app)


def main() -> None:
    import os
    port = int(os.getenv("DASH_PORT", "8050"))
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    main()
