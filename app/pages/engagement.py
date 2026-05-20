"""Engagement & Sentiment page."""
from __future__ import annotations

import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import dash_table, dcc, html

from app import data


def layout():
    trend = data.engagement_trend()
    mix = data.feedback_sentiment_mix()
    topics = data.feedback_topic_counts()
    neg = data.recent_negative_feedback(15)

    # Trend chart
    if not trend.empty:
        trend["month"] = pd.to_datetime(trend["month"])
    fig_trend = px.line(
        trend, x="month", y="avg_engagement", color="department",
        title="Engagement trend by department",
    )
    fig_trend.update_yaxes(range=[1, 10])

    fig_mix = px.pie(
        mix, names="sentiment_label", values="n",
        title="Sentiment mix across all feedback",
        color="sentiment_label",
        color_discrete_map={"positive": "#5cb85c", "neutral": "#999999", "negative": "#d9534f"},
        hole=0.5,
    )

    topics_neg = topics[topics.sentiment_label == "negative"].sort_values("n", ascending=False).head(10)
    fig_topics = px.bar(
        topics_neg, x="n", y="topic", orientation="h",
        title="Top negative feedback themes",
        color="n", color_continuous_scale="Reds",
    )
    fig_topics.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})

    return html.Div([
        html.H2("Engagement & Voice of Employee"),
        html.P("Sentiment + topic tagging combine VADER (local) and Gemini classification on survey + exit-interview free-text.", className="text-muted"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=fig_mix), md=4),
            dbc.Col(dcc.Graph(figure=fig_topics), md=8),
        ]),

        dcc.Graph(figure=fig_trend),

        html.H4("Recent negative feedback"),
        html.P("Direct quotes from employees, automatically tagged with topics. Useful for HRBPs to surface emerging issues.", className="text-muted"),
        dash_table.DataTable(
            columns=[
                {"name": "Source", "id": "source"},
                {"name": "Date", "id": "source_date"},
                {"name": "Emp", "id": "employee_id"},
                {"name": "Score", "id": "sentiment_score", "type": "numeric", "format": {"specifier": ".2f"}},
                {"name": "Topics", "id": "topics"},
                {"name": "Comment", "id": "text"},
            ],
            data=neg.assign(topics=neg["topics"].apply(lambda t: ", ".join(t) if isinstance(t, list) else str(t))).to_dict("records"),
            page_size=10,
            style_cell={"textAlign": "left", "padding": "6px", "fontSize": 13,
                        "whiteSpace": "normal", "height": "auto", "maxWidth": "400px"},
            style_data_conditional=[
                {"if": {"column_id": "sentiment_score", "filter_query": "{sentiment_score} < -0.3"},
                 "backgroundColor": "#fdecec"},
            ],
        ),
    ])


def register(app):
    # No interactive callbacks here.
    return
