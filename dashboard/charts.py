"""Plotly views. Use the same campaign colors and units on every screen."""

import plotly.graph_objects as go
import streamlit as st

CONTROL, MEN, WOMEN = "No E-Mail", "Mens E-Mail", "Womens E-Mail"
NAMES = {MEN: "Men’s email", WOMEN: "Women’s email", CONTROL: "No email"}
BLUE, TEAL, SLATE = "#3267c7", "#138579", "#8191a7"
COLORS = {MEN: BLUE, WOMEN: TEAL, CONTROL: SLATE}


def draw(fig, height=245):
    fig.update_layout(
        height=height, margin=dict(l=8, r=16, b=12, t=12),
        template="plotly_white", font=dict(size=13, color="#344e69"),
        legend=dict(orientation="h", y=-0.19, x=0), hoverlabel=dict(font_size=13),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(fixedrange=True, gridcolor="#e8eef5", automargin=True)
    fig.update_yaxes(fixedrange=True, gridcolor="#e8eef5", automargin=True)
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})


def campaign_bars(data, column, fmt):
    values = data[column]
    fig = go.Figure(go.Bar(
        x=values, y=data.index.map(NAMES), orientation="h", width=0.5,
        marker_color=data.index.map(COLORS).tolist(),
        text=[fmt.format(x) for x in values], textposition="outside",
        textfont=dict(size=15, color="#1b385b"), hovertemplate="%{y} · %{text}<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="outside", tickcolor="white")
    fig.update_xaxes(range=[0, values.max() * 1.35], visible=False)
    draw(fig, height=194)


def intervals(rows, multiplier, unit):
    fig = go.Figure()
    for row in rows.itertuples():
        low, point, high = [value * multiplier for value in (row.ci_low, row.effect, row.ci_high)]
        fig.add_scatter(
            x=[point], y=[NAMES[row.segment]], mode="markers", showlegend=False,
            marker=dict(size=13, color=COLORS[row.segment]),
            error_x=dict(type="data", array=[high-point], arrayminus=[point-low],
                         symmetric=False, color=COLORS[row.segment], thickness=3, width=6),
            hovertemplate=f"{point:.3f} {unit} (95% CI {low:.3f} to {high:.3f})<extra></extra>",
        )
    fig.add_vline(x=0, line_color=SLATE, line_dash="dot")
    fig.update_xaxes(rangemode="tozero", ticksuffix=" pp" if unit == "pp" else "",
                     tickprefix="$" if unit == "USD" else "", nticks=6)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    draw(fig, 200)


def comparison_lines(x, ranked, random, unit, *, focus=None):
    fig = go.Figure()
    for series, label, color, dash in [
        (random, "Random selection", SLATE, "dash"),
        (ranked, "Uplift ranking", BLUE, "solid"),
    ]:
        fig.add_scatter(
            x=x, y=series, name=label, mode="lines",
            line=dict(color=color, width=3, dash=dash),
            hovertemplate="%{x:.0%} reached · %{y:,.2f} " + unit + "<extra>%{fullData.name}</extra>",
        )
    if focus is not None:
        fig.add_vline(x=focus, line_dash="dot", line_color=TEAL)
    fig.update_xaxes(tickformat=".0%", range=[0, 1], nticks=6, showgrid=False)
    fig.update_yaxes(zerolinecolor="#aebdcc", tickprefix="$" if unit == "USD" else "")
    draw(fig, 300)
