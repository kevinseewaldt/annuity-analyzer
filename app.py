"""
Structured Note & Annuity Payoff Analyzer: web app.

Run with:  streamlit run app.py
"""

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from analyzer.database import load_scenarios, save_scenario
from analyzer.products import PRODUCTS
from analyzer.simulation import compare_products, simulate_annual_returns

st.set_page_config(page_title="Structured Note & Annuity Analyzer", layout="wide")
st.title("Structured Note & Annuity Payoff Analyzer")
st.caption(
    "Compare how structured notes and annuities perform against the market across "
    "thousands of simulated futures. Simplified educational model, not investment advice."
)

# ---------------------------------------------------------------- inputs
with st.sidebar:
    st.header("Market assumptions")
    investment = st.number_input("Investment ($)", 1_000, 10_000_000, 100_000, step=10_000)
    years = st.slider("Term (years)", 1, 10, 6)
    expected_return = st.slider("Expected annual market return", -0.05, 0.15, 0.07, 0.01, format="%.2f")
    volatility = st.slider("Annual volatility", 0.05, 0.40, 0.16, 0.01, format="%.2f")
    paths = st.select_slider("Simulated futures", [1_000, 5_000, 10_000, 25_000], 10_000)

    st.header("Product terms")
    with st.expander("Principal-Protected Note", expanded=False):
        ppn_part = st.slider("Participation rate", 0.10, 1.50, 0.80, 0.05, key="ppn_p")
        ppn_fee = st.slider("Annual fee (%)", 0.0, 3.0, 0.0, 0.25, key="ppn_f") / 100
        ppn_cap = st.slider("Cap on total return", 0.05, 1.00, 0.40, 0.05, key="ppn_c")
    with st.expander("Buffered Note", expanded=False):
        bn_buffer = st.slider("Downside buffer", 0.0, 0.40, 0.10, 0.05, key="bn_b")
        bn_cap = st.slider("Cap on total return", 0.05, 1.00, 0.30, 0.05, key="bn_c")
        bn_lev = st.slider("Upside leverage", 1.0, 3.0, 1.0, 0.25, key="bn_l")
        bn_fee = st.slider("Annual fee (%)", 0.0, 3.0, 0.0, 0.25, key="bn_f") / 100
    with st.expander("Fixed Indexed Annuity", expanded=False):
        fia_cap = st.slider("Annual cap", 0.02, 0.20, 0.08, 0.01, key="fia_c")
        fia_part = st.slider("Participation rate", 0.25, 1.50, 1.00, 0.05, key="fia_p")
        fia_fee = st.slider("Annual fee (%)", 0.0, 3.0, 0.0, 0.25, key="fia_f") / 100
    with st.expander("Fixed Annuity", expanded=False):
        fa_rate = st.slider("Guaranteed annual rate", 0.0, 0.08, 0.045, 0.005, format="%.3f", key="fa_r")

params = {
    "Principal-Protected Note": {"participation": ppn_part, "cap": ppn_cap, "fee": ppn_fee},
    "Buffered Note": {"buffer": bn_buffer, "cap": bn_cap, "upside_leverage": bn_lev, "fee": bn_fee},
    "Fixed Indexed Annuity": {"cap": fia_cap, "participation": fia_part, "fee": fia_fee},
    "Fixed Annuity": {"rate": fa_rate},
}

# ---------------------------------------------------------------- simulation
returns = simulate_annual_returns(years, paths, expected_return, volatility)
table = compare_products(PRODUCTS, returns, investment, params)

tab_compare, tab_payoff, tab_dist, tab_saved = st.tabs(
    ["Comparison", "Payoff diagram", "Outcome distribution", "Saved scenarios"]
)

# ---------------------------------------------------------------- comparison
with tab_compare:
    st.subheader(f"{years}-year outcomes across {paths:,} simulated futures")
    pct_cols = ["Average Return", "Median Return", "Worst 5% (5th pct)",
                "Best 5% (95th pct)", "Chance of Loss"]
    st.dataframe(
        table.style.format({**{c: "{:.1%}" for c in pct_cols}, "Median Ending Value": "${:,.0f}"}),
        width="stretch",
    )
    best = table["Median Return"].idxmax()
    safest = table["Worst 5% (5th pct)"].idxmax()
    st.markdown(
        f"**Highest median return:** {best} &nbsp;·&nbsp; "
        f"**Best protection in bad markets:** {safest}"
    )

    st.divider()
    name = st.text_input("Scenario name", f"{years}yr, {expected_return:.0%} return, {volatility:.0%} vol")
    if st.button("Save this scenario"):
        save_scenario(name, years, expected_return, volatility, investment, params, best)
        st.success("Saved. See the Saved scenarios tab.")

# ---------------------------------------------------------------- payoff diagram
with tab_payoff:
    st.subheader("What each product pays for a given market result")
    st.caption(
        "x-axis: the market's total return over the term. The Fixed Indexed Annuity is left "
        "out because it is credited year by year, so its result depends on the path, not just the endpoint."
    )
    market_moves = np.linspace(-0.6, 0.8, 141)
    # Put the whole move in year 1 and 0% in later years, so total market return = move.
    path = np.zeros((len(market_moves), years))
    path[:, 0] = market_moves
    curves = []
    for pname, payoff in PRODUCTS.items():
        if pname == "Fixed Indexed Annuity":
            continue
        y = payoff(path, **params.get(pname, {}))
        curves.append(pd.DataFrame({"Market return": market_moves, "Product return": y, "Product": pname}))
    chart = (
        alt.Chart(pd.concat(curves))
        .mark_line(strokeWidth=2.5)
        .encode(
            x=alt.X("Market return", axis=alt.Axis(format="%")),
            y=alt.Y("Product return", axis=alt.Axis(format="%")),
            color="Product",
            tooltip=[alt.Tooltip("Market return", format=".0%"),
                     alt.Tooltip("Product return", format=".1%"), "Product"],
        )
        .properties(height=420)
    )
    st.altair_chart(chart, width="stretch")

# ---------------------------------------------------------------- distribution
with tab_dist:
    st.subheader("Spread of possible outcomes")
    choice = st.multiselect("Products", list(PRODUCTS), ["Index Fund (benchmark)", "Buffered Note"])
    frames = [
        pd.DataFrame({"Total return": PRODUCTS[p](returns, **params.get(p, {})), "Product": p})
        for p in choice
    ]
    if frames:
        hist = (
            alt.Chart(pd.concat(frames))
            .mark_bar(opacity=0.55)
            .encode(
                x=alt.X("Total return", bin=alt.Bin(maxbins=60), axis=alt.Axis(format="%")),
                y=alt.Y("count()", stack=None, title="Number of futures"),
                color="Product",
            )
            .properties(height=420)
        )
        st.altair_chart(hist, width="stretch")

# ---------------------------------------------------------------- saved
with tab_saved:
    st.subheader("Saved scenarios (stored in SQLite)")
    saved = load_scenarios()
    if saved.empty:
        st.info("No scenarios saved yet. Use the button on the Comparison tab.")
    else:
        st.dataframe(saved, width="stretch", hide_index=True)
