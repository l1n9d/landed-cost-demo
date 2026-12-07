"""Landed-cost allocation demo.

Run from the project root after `dbt build`:
    streamlit run app/streamlit_app.py
"""
import os
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

from calcs import (
    booked_freight_basis,
    channel_margin_with_costs,
    channel_summary,
    freight_basis_comparison,
    tariff_scenario,
)

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("LC_DB_PATH", ROOT / "landed_cost.duckdb"))

TABLES = [
    "fct_landed_cost_lines",
    "mart_landed_cost_by_sku",
    "mart_allocation_controls",
    "mart_receipt_exceptions",
    "mart_channel_margin",
    "mart_journal_entries",
    "stg_freight_charges",
]

USD = st.column_config.NumberColumn(format="dollar")
USD4 = st.column_config.NumberColumn(format="$%.4f")
PCT = st.column_config.NumberColumn(format="%.1f%%")
INT = st.column_config.NumberColumn(format="%d")

st.set_page_config(page_title="Landed cost demo", layout="wide")


@st.cache_data
def load(db_path: str, mtime: float) -> dict:
    con = duckdb.connect(db_path, read_only=True)
    try:
        return {t: con.execute(f"select * from {t}").df() for t in TABLES}
    finally:
        con.close()


def pct(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    """Copy with ratio columns converted to percentages for display."""
    out = df.copy()
    for c in cols:
        out[c] = out[c] * 100
    return out


st.title("Landed cost allocation")
st.caption(
    "Demo on illustrative data: product names, costs, duty and tariff rates are synthetic "
    "and are not any company's actual figures or customs advice."
)

if not DB_PATH.exists():
    st.error(f"Database not found at {DB_PATH}.")
    st.code("python data_gen/generate_data.py\ncd landed_cost_dbt && dbt build --profiles-dir .", language="bash")
    st.stop()

data = load(str(DB_PATH), DB_PATH.stat().st_mtime)
lines = data["fct_landed_cost_lines"]
by_sku = data["mart_landed_cost_by_sku"]
controls = data["mart_allocation_controls"]
receipts = data["mart_receipt_exceptions"]
margin = data["mart_channel_margin"]
je = data["mart_journal_entries"]
charges = data["stg_freight_charges"]

tab_how, tab_overview, tab_cost, tab_controls, tab_tariff, tab_margin, tab_je = st.tabs(
    ["How it works", "Overview", "Landed cost", "Controls", "Tariff scenario", "Channel margin", "Journal entries"]
)

FLOW = """
digraph {
  rankdir=LR; bgcolor="transparent"; nodesep=0.25; ranksep=0.5;
  node [shape=box, style="rounded,filled", fillcolor="#EEF2F7", color="#9AA6B5", fontname="Helvetica", fontsize=11, fontcolor="#1B2330"];
  edge [color="#8A94A6", arrowsize=0.7];
  subgraph cluster_sources {
    label="1. Source documents"; fontname="Helvetica"; fontsize=12; fontcolor="#8A94A6"; color="#8A94A6"; style="rounded,dashed";
    po [label="Purchase orders\nand products"];
    fr [label="Freight invoices"];
    bi [label="Broker and\ninsurance bills"];
    ce [label="Customs entries\n(duty and tariffs)"];
    rc [label="3PL receipts"];
    sa [label="Channel sales"];
  }
  pools [label="2. Cost pools per shipment\ncapitalize freight, duty, fees\nexpense abnormal charges", fillcolor="#E1E8F6"];
  alloc [label="3. Allocate to products\nfreight: by volume\nduty and fees: by value\nbroker, insurance: by value", fillcolor="#E1E8F6"];
  lc [label="4. Landed unit cost per SKU\ncompared with standard", fillcolor="#DCEFE4"];
  ctl [label="Controls\nties out to every source\nflags receiving shortages", fillcolor="#FBF0D6"];
  je [label="Journal entries\nbalanced per shipment", fillcolor="#FBF0D6"];
  mg [label="Margin by channel\nDTC, Walmart, Target, UK", fillcolor="#FBF0D6"];
  ts [label="Tariff what-if\nunit cost and margin impact", fillcolor="#FBF0D6"];
  fr -> pools; bi -> pools; ce -> pools;
  po -> alloc; pools -> alloc;
  alloc -> lc; alloc -> ctl; rc -> ctl;
  lc -> je; rc -> je;
  lc -> mg; sa -> mg;
  lc -> ts; ts -> mg [style=dashed];
}
"""

# ---------------------------------------------------------------- How it works
with tab_how:
    st.subheader("What this demo does")
    st.write(
        "Each month an importing brand receives shipments whose costs arrive on separate documents: "
        "the supplier invoice, freight bills, broker and insurance bills, and customs entries. "
        "This model turns those documents into an accurate cost for every product, proves the numbers "
        "tie out, and produces the outputs finance needs for the close."
    )
    st.graphviz_chart(FLOW)
    st.markdown(
        """
1. **Source documents** come in as data: purchase orders, freight invoices, broker and insurance bills, customs entries, 3PL receipts and channel sales.
2. **Cost pools** are built per shipment. Normal freight, duty and fees are capitalized into inventory; abnormal charges such as detention are expensed.
3. **Allocation** spreads each pool across the products on the shipment, using the basis that matches what drives the cost: volume for freight, value for duty, fees, brokerage and insurance.
4. **Landed unit cost** per SKU is compared with the standard cost to show variances.
5. **Outputs** for the close: control checks that tie every dollar back to its source, receiving exceptions, a balanced journal entry per shipment, margin by channel, and a tariff what-if.

Every step is a tested dbt model, so the same logic can run automatically on real data each month.
"""
    )

# ---------------------------------------------------------------- Overview
with tab_overview:
    total_landed = lines["landed_cost_total"].sum()
    total_product = lines["product_cost"].sum()
    passed = (controls["status"] == "OK").sum()
    exceptions = (receipts["qty_short"] != 0).sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Landed cost capitalized", f"${total_landed:,.0f}")
    c2.metric("Uplift over supplier cost", f"{total_landed / total_product - 1:.1%}")
    c3.metric("Allocation controls passed", f"{passed} of {len(controls)}")
    c4.metric("Receiving exceptions", int(exceptions))

    st.subheader("Actual landed cost vs. standard")
    st.caption("Standard costs were set earlier in the year using a lower tariff assumption.")
    view = pct(by_sku, ["landed_uplift_pct"])[
        ["sku", "product_name", "landed_unit_cost", "std_landed_unit_cost", "unit_variance_vs_std", "landed_uplift_pct"]
    ]
    st.dataframe(
        view.sort_values("unit_variance_vs_std", ascending=False),
        hide_index=True,
        column_config={
            "landed_unit_cost": USD4,
            "std_landed_unit_cost": USD4,
            "unit_variance_vs_std": USD4,
            "landed_uplift_pct": PCT,
        },
    )

# ---------------------------------------------------------------- Landed cost
with tab_cost:
    st.subheader("Landed unit cost by component")
    components = ["product_cost_per_unit", "freight_per_unit", "duty_and_fees_per_unit", "broker_and_insurance_per_unit"]
    st.bar_chart(by_sku.set_index("sku")[components], horizontal=True)
    st.dataframe(
        by_sku[["sku", "product_name", "qty_shipped", *components, "landed_unit_cost"]],
        hide_index=True,
        column_config={c: USD4 for c in components + ["landed_unit_cost"]} | {"qty_shipped": INT},
    )

    st.subheader("Does the freight basis matter?")
    basis = booked_freight_basis(lines)
    st.write(
        f"Freight is booked on **{basis}**. The table compares freight per unit under each basis. "
        "Bulky or heavy items move the most when the basis changes."
    )
    st.dataframe(
        freight_basis_comparison(lines),
        hide_index=True,
        column_config={
            "per_unit_volume": USD4,
            "per_unit_weight": USD4,
            "per_unit_value": USD4,
            "spread": USD4,
        },
    )

# ---------------------------------------------------------------- Controls
with tab_controls:
    st.subheader("Allocations tie out to source documents")
    st.dataframe(
        controls,
        hide_index=True,
        column_config={"source_amount": USD, "allocated_amount": USD, "difference": USD},
    )

    st.subheader("Receiving exceptions")
    exc = receipts[receipts["qty_short"] != 0]
    if exc.empty:
        st.success("All shipped units were received.")
    else:
        st.dataframe(
            exc,
            hide_index=True,
            column_config={"shortage_value": USD, "qty_shipped": INT, "qty_received": INT, "qty_short": INT},
        )

    st.subheader("Charges expensed, not capitalized")
    expensed = charges[charges["is_capitalizable"] == 0]
    st.dataframe(
        expensed[["shipment_id", "charge_type", "amount_usd", "note"]],
        hide_index=True,
        column_config={"amount_usd": USD},
    )

# ---------------------------------------------------------------- Tariff scenario
with tab_tariff:
    current_rate = float(lines["additional_tariff_rate"].mode().iloc[0])
    st.subheader("What if the additional tariff rate changes?")
    new_rate = st.slider(
        "Additional tariff rate", min_value=0.0, max_value=0.60, value=current_rate, step=0.05, format="%.2f"
    )
    st.caption(f"Current rate in the customs entries: {current_rate:.0%}. Base duty rates stay as entered.")

    unit_costs = tariff_scenario(lines, new_rate)
    scen = channel_margin_with_costs(margin, unit_costs)
    summary = channel_summary(scen, scenario=True)

    cogs_change = (scen["scenario_cogs"] - scen["cogs"]).sum()
    cm_now = scen["contribution_margin"].sum() / scen["net_sales"].sum()
    cm_new = scen["scenario_contribution_margin"].sum() / scen["net_sales"].sum()
    m1, m2 = st.columns(2)
    m1.metric("Change in monthly COGS at current volumes", f"${cogs_change:,.0f}")
    m2.metric("Contribution margin", f"{cm_new:.1%}", f"{(cm_new - cm_now) * 100:+.1f} pts")

    st.dataframe(
        pct(unit_costs, ["change_pct"]),
        hide_index=True,
        column_config={
            "current_unit_cost": USD4,
            "scenario_unit_cost": USD4,
            "change_per_unit": USD4,
            "change_pct": PCT,
        },
    )
    st.dataframe(
        pct(summary, ["gross_margin_pct", "contribution_margin_pct", "scenario_contribution_margin_pct"]),
        hide_index=True,
        column_config={
            "net_sales": USD,
            "cogs": USD,
            "gross_margin": USD,
            "contribution_margin": USD,
            "scenario_contribution_margin": USD,
            "gross_margin_pct": PCT,
            "contribution_margin_pct": PCT,
            "scenario_contribution_margin_pct": PCT,
            "margin_change_pts": st.column_config.NumberColumn(format="%+.1f"),
        },
    )

# ---------------------------------------------------------------- Channel margin
with tab_margin:
    st.subheader("Contribution margin by channel")
    summary = channel_summary(margin)
    st.bar_chart(summary.set_index("channel")[["contribution_margin"]])
    st.dataframe(
        pct(summary, ["gross_margin_pct", "contribution_margin_pct"]),
        hide_index=True,
        column_config={
            "net_sales": USD,
            "cogs": USD,
            "gross_margin": USD,
            "contribution_margin": USD,
            "gross_margin_pct": PCT,
            "contribution_margin_pct": PCT,
        },
    )

    st.subheader("Contribution margin % by SKU and channel")
    grid = margin.assign(cm_pct=margin["contribution_margin"] / margin["net_sales"] * 100).pivot_table(
        index=["sku", "product_name"], columns="channel", values="cm_pct"
    )
    st.dataframe(grid.style.format("{:.1f}%", na_rep="–"))

# ---------------------------------------------------------------- Journal entries
with tab_je:
    st.subheader("Proposed journal entry")
    shipment = st.selectbox("Shipment", sorted(je["shipment_id"].unique()))
    entry = je[je["shipment_id"] == shipment].sort_values("line_no")
    st.dataframe(
        entry[["line_no", "account", "debit", "credit", "memo"]],
        hide_index=True,
        column_config={"debit": USD, "credit": USD},
    )
    dr, cr = entry["debit"].sum(), entry["credit"].sum()
    if abs(dr - cr) < 0.01:
        st.success(f"Balanced: debits ${dr:,.2f} = credits ${cr:,.2f}")
    else:
        st.error(f"Out of balance by ${dr - cr:,.2f}")
