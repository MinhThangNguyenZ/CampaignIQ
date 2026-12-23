"""Streamlit entry point. Only the small published summaries are needed at runtime."""
import json
import logging
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.charts import (
    BLUE, COLORS, CONTROL, MEN, NAMES, WOMEN, campaign_bars, comparison_lines,
    draw, intervals,
)
from dashboard.simulator import simulate

HERE = Path(__file__).resolve().parent
st.set_page_config(page_title="CampaignIQ | Email experiment", layout="wide")
st.html(HERE / "style.css")


def title(name, subtitle, status, simulated=False):
    badge = "ciq-status sim" if simulated else "ciq-status"
    st.html(f'<div class="ciq-title"><div><h1>{name}</h1><p>{subtitle}</p></div>'
            f'<span class="{badge}">{status}</span></div>')


def panel(name, subtitle=""):
    st.html(f'<div class="ciq-panel"><h2>{name}</h2><p>{subtitle}</p></div>')


def tiles(*metrics):
    cards = [
        f'<div class="ciq-tile"><span>{label}</span><b>{value}</b><small>{note}</small></div>'
        for label, value, note in metrics
    ]
    st.html('<div class="ciq-tiles">' + "".join(cards) + '</div>')


def note(text):
    st.html(f'<div class="ciq-note">{text}</div>')


def table(headers, rows):
    """Compact table with row labels that match the chart legend."""
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    body = []
    for segment, *values in rows:
        cells = "".join(f"<td>{escape(str(v))}</td>" for v in values)
        swatch = f'<i style="background:{COLORS[segment]}"></i>'
        body.append(f"<tr><td>{swatch}{NAMES[segment]}</td>{cells}</tr>")
    st.html(f'<div class="ciq-table"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def overview(report):
    data = report["campaigns"].set_index("segment").loc[list(NAMES)]
    total = data.sum()
    title("Executive overview", "How customers responded in the two weeks after assignment.",
          "Observed outcomes")
    tiles(
        ("Assigned customers", f"{total.customers:,.0f}", "Across three randomized groups"),
        ("Website visitors", f"{total.visitors:,.0f}", f"{total.visitors/total.customers:.2%} visit rate"),
        ("Buyers", f"{total.buyers:,.0f}", f"{total.buyers/total.customers:.2%} conversion rate"),
        ("Customer spending", f"${total.total_spend:,.2f}", "Includes the control group"),
    )
    left, right = st.columns([1.2, 1])
    with left.container(key="comparison"):
        panel("Campaign comparison", "Every assigned customer counts, including those who spent zero.")
        options = {
            "Revenue per customer": ("revenue_per_customer", "${:.2f}"),
            "Conversion rate": ("conversion_rate", "{:.2%}"),
            "Visit rate": ("visit_rate", "{:.2%}"),
        }
        selected = st.radio("Metric", list(options), horizontal=True, label_visibility="collapsed")
        campaign_bars(data, *options[selected])
    with right.container(key="summary"):
        panel("What explains the difference?", "Buyer behavior in the two email groups")
        buyers = data.loc[[MEN, WOMEN]]
        table(["Group", "Buyers", "Spend per buyer"], [
            (name, f"{row.buyers:,.0f}", f"${row.total_spend / row.buyers:,.2f}")
            for name, row in buyers.iterrows()
        ])
        note("The men’s email group had <b>more buyers</b>. The women’s email group had "
             "<b>higher spending per buyer</b>. The difference in purchase rates outweighed "
             "the difference in buyer spending.")
    with st.container(key="effects"):
        panel("Observed results", "The no-email group shows how often customers purchased without a promotion.")
        table(["Group", "Assigned", "Visitors", "Buyers", "Conversion", "Total spend", "Per customer"], [
            (name, f"{r.customers:,}", f"{r.visitors:,.0f}", f"{r.buyers:,.0f}",
             f"{r.conversion_rate:.2%}", f"${r.total_spend:,.2f}", f"${r.revenue_per_customer:.2f}")
            for name, r in zip(data.index, data.itertuples())
        ])


def experiment(report):
    title("Campaign experiment", "Each email is compared with the same no-email group.",
          "Estimated effects")
    effects = report["effects"]
    conversion = effects.query("metric == 'conversion'").set_index("segment")
    revenue = effects.query("metric == 'revenue_per_customer'").set_index("segment")
    tiles(*[
        (NAMES[s] + " lift", f"{conversion.loc[s, 'effect'] * 100:+.3f} pp",
         f"{conversion.loc[s, 'relative_lift']:+.1%} relative conversion lift")
        for s in [MEN, WOMEN]
    ], *[
        (NAMES[s] + " revenue", f"+${revenue.loc[s, 'effect']:.2f}",
         "Per assigned customer vs. control") for s in [MEN, WOMEN]
    ])
    with st.container(key="effects"):
        panel("Difference from control", "Dots mark the estimate. The horizontal lines show individual 95% confidence intervals.")
        choice = st.radio("Outcome", ["Conversion", "Revenue per customer"],
                          horizontal=True, label_visibility="collapsed")
        dollars = choice == "Revenue per customer"
        rows = (revenue if dollars else conversion).reset_index()
        mult, unit = (1, "USD") if dollars else (100, "pp")
        intervals(rows, mult, unit)
        table(["Group", "Difference", "95% interval", "Holm-adjusted p", "Result at 5%"], [
            (r.segment, f"{r.effect * mult:+.3f} {unit}", f"{r.ci_low * mult:.3f} to {r.ci_high * mult:.3f}",
             f"{r.p_holm:.3g}", "Significant" if r.significant else "Inconclusive")
            for r in rows.itertuples()
        ])
    note(f"Estimated additional revenue across the two emailed groups was "
         f"<b>${revenue.incremental_revenue.sum():,.2f}</b>. This subtracts expected control spending "
         "for the same audience sizes. Profit also depends on margins and delivery costs.")
    with st.expander("How to read the tests"):
        st.write("One percentage point (pp) means one more buyer per 100 assignments. "
                 "Relative lift divides that change by the control rate. Fisher’s exact test compares "
                 "purchase counts and Welch’s test compares average spending. Holm adjusts all four "
                 "p-values together. The intervals are pointwise. No direct test between the two emails was run.")


def customers(report):
    import plotly.graph_objects as go

    title("Customer intelligence", "Explore purchase history, then check whether ranking improves targeting.",
          "Exploratory analysis")
    with st.container(key="history"):
        panel("Who came back?", "Two-week purchase rates across all assignments by previous purchase channel.")
        cohorts = report["cohorts"]
        channel = st.selectbox("Previous purchase channel", ["All channels", "Web", "Phone", "Multichannel"])
        if channel != "All channels":
            cohorts = cohorts.loc[cohorts.channel == channel]
        # Pool counts before dividing. A small cohort should not have the same weight as a large one.
        grouped = cohorts.groupby("months_since_purchase")[["customers", "buyers", "revenue"]].sum()
        rate = grouped.buyers / grouped.customers
        fig = go.Figure(go.Bar(
            x=["1–3", "4–6", "7–9", "10–12"], y=rate, marker_color=BLUE, width=0.55,
            customdata=grouped[["buyers", "customers"]].to_numpy(),
            text=rate.map("{:.2%}".format), textposition="outside",
            hovertemplate="%{customdata[0]:,.0f} buyers / %{customdata[1]:,.0f} customers<extra></extra>",
        ))
        fig.update_yaxes(tickformat=".1%", range=[0, rate.max() * 1.25], nticks=5)
        fig.update_xaxes(title="Months since last purchase", showgrid=False, type="category")
        draw(fig)
        st.caption(f"{grouped.customers.sum():,} customers in this view. A high purchase rate alone "
                   "doesn’t tell us whether an email changed a customer’s decision.")
        if channel != "All channels":
            matched = report["channels"].loc[lambda x: x.channel == channel]
            panel("Differences from no email", "These comparisons use the control in the selected channel.")
            table(["Group", "Assigned", "Conversion gap", "Revenue gap per customer"], [
                (r.segment, f"{r.customers:,}", f"{r.conversion_gap_pp:+.2f} pp",
                 money(r.revenue_gap_per_customer)) for r in matched.itertuples()
            ])
        with st.expander("Inspect prior spending bands"):
            st.dataframe(cohorts.rename(columns={
                "channel": "Channel", "months_since_purchase": "Months ago", "prior_spend_band": "Prior spending",
                "customers": "Customers", "buyers": "Buyers", "revenue": "Revenue", "channel_rank": "Channel rank",
            }), hide_index=True, column_config={"Revenue": st.column_config.NumberColumn(format="dollar")})
    with st.container(key="uplift"):
        panel("Targeting performance", "Held-out customers only · 30% test split")
        a, b = st.columns(2)
        email = a.selectbox("Campaign", [MEN, WOMEN], format_func=NAMES.get, key="model")
        metric = b.selectbox("Curve", ["Cumulative uplift", "Qini"])
        curve = report["curves"].loc[lambda x: x.segment == email]
        column = "gain" if metric == "Cumulative uplift" else "qini"
        comparison_lines(curve.fraction, curve[column], curve["random_" + column],
                         "buyers" if column == "gain" else "Qini units")
        st.caption("Coverage increases from the highest scores to the full audience. Cumulative uplift estimates "
                   "additional buyers. Qini scales that gain by the share assigned to the email.")
        area = curve.qini_area.iloc[0]
        note(f"Signed Qini area <b>{area:+.2f}</b>. On this split the ranking performed "
             f"<b>{'above' if area > 0 else 'below'} random</b> on average. Only 189 held-out customers "
             "purchased. Confirm a targeting rule in a new test before scaling it.")


def budget(report):
    from dashboard.simulator import simulate

    title("Budget simulator", "Estimate two-week outcomes for a hypothetical audience.",
          "Simulation only", simulated=True)
    controls, results = st.columns([1, 2.1])
    with controls.container(key="inputs"):
        panel("Campaign assumptions")
        email = st.selectbox("Campaign", [MEN, WOMEN], format_func=NAMES.get, key="scenario-email")
        audience = st.number_input("Eligible customers", 0, 64_000, 20_000, 1000)
        funds = st.number_input("Budget ($)", 0.0, 100_000.0, 500.0, 50.0)
        price = st.number_input("Cost per email ($)", 0.0, 10.0, 0.03, 0.01, format="%.3f")
        margin = st.slider("Gross margin (%)", 0, 100, 40)
        target = st.slider("Target audience (%)", 0, 100, 50)
    curve = report["curves"].loc[lambda x: x.segment == email]
    scenario = simulate(curve, audience=audience, budget=funds, cost=price,
                        margin=margin/100, target=target/100)
    with results.container(key="scenario"):
        panel("Simulated incremental profit", "Both approaches contact the same number of customers.")
        left, right = st.columns(2)
        left.metric("Uplift ranking", money(scenario["profit"]))
        right.metric("Random selection", money(scenario["random_profit"]))
        note(f"<b>{scenario['contacts']:,} contacts</b> ({scenario['coverage']:.1%} of the audience). "
             f"Sending costs {money(scenario['spend'])}, leaving {money(scenario['unused_budget'])} unused.")
        if scenario["contacts"] < audience * target // 100:
            st.caption("The budget limits the campaign to fewer contacts than requested.")
        if 0 < scenario["coverage"] < 0.05:
            st.caption("Below 5% coverage, estimates use the average for the first 5% of the ranking.")
        rank, random = scenario["incremental_revenue"], scenario["random_revenue"]
        st.html(f"<div>Estimated extra revenue is <b>{money(rank)}</b> with ranking and "
                f"<b>{money(random)}</b> with random selection.</div>")
        # The curve shows the full opportunity set. Only the marked coverage is in this budget.
        costs = curve.fraction * audience * price
        scale = curve.fraction * audience * margin / 100
        comparison_lines(curve.fraction, scale * curve.spend_lift - costs,
                         scale * curve.random_spend_lift - costs, "USD", focus=scenario["coverage"])
        st.caption("The dotted line marks actual reach. Other points show profit at alternative reach "
                   "levels that may exceed the budget.")
    with st.expander("Assumptions and sources of uncertainty"):
        st.write("Incremental profit equals extra revenue times gross margin, less delivery cost. "
                 "Fixed costs are excluded. Spending is estimated from held-out groups, interpolating "
                 "cumulative gains between five-point cutoffs. This assumes a future audience behaves "
                 "like this sample. Small groups and large purchases can move the result considerably.")


def money(value):
    return f"{'-' if value < 0 else ''}${abs(value):,.2f}"


def main():
    st.html('<div class="ciq-brand"><div><span class="ciq-mark"><i></i><i></i><i></i></span>'
            '<strong>Campaign<span>IQ</span></strong></div>'
            '<div class="ciq-source">Hillstrom email experiment &nbsp; / &nbsp; 14-day follow-up</div></div>')
    views = {"Overview": overview, "Experiment": experiment, "Customers": customers, "Budget simulator": budget}
    selected = st.radio("View", list(views), horizontal=True, key="view", label_visibility="collapsed", width="stretch")
    try:
        payload = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
        report = {k: pd.DataFrame(payload[k]) for k in ("campaigns", "effects", "cohorts", "channels", "curves")}
        views[selected](report)
    except (OSError, ValueError, KeyError):
        logging.exception("Failed to render %s", selected)
        st.error(f"Could not load {selected}. Rebuild the aggregate report with make snapshot.")
        st.stop()
    st.caption("Source · [Kevin Hillstrom, MineThatData](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0) "
               " ·  [Analysis and methods](https://github.com/MinhThangNguyenZ/CampaignIQ)")


main()
