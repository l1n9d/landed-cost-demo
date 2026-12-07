"""Calculation helpers for the Streamlit app.

Kept separate from the UI so the logic can be tested on its own.
The base numbers come from the dbt marts; these functions only recalculate
what-if scenarios on top of them.
"""
import pandas as pd

FREIGHT_BASES = {
    "volume": "freight_by_volume",
    "weight": "freight_by_weight",
    "value": "freight_by_value",
}


def booked_freight_basis(lines: pd.DataFrame) -> str:
    """Work out which freight basis the dbt run booked, by matching columns."""
    for basis, col in FREIGHT_BASES.items():
        if (lines[col] - lines["freight_allocated"]).abs().max() < 1e-6:
            return basis
    return "custom"


def freight_basis_comparison(lines: pd.DataFrame) -> pd.DataFrame:
    """Freight per unit for each SKU under each allocation basis."""
    agg = lines.groupby(["sku", "product_name"], as_index=False).agg(
        qty_shipped=("qty_shipped", "sum"),
        freight_by_volume=("freight_by_volume", "sum"),
        freight_by_weight=("freight_by_weight", "sum"),
        freight_by_value=("freight_by_value", "sum"),
    )
    out = agg[["sku", "product_name"]].copy()
    for basis, col in FREIGHT_BASES.items():
        out[f"per_unit_{basis}"] = agg[col] / agg["qty_shipped"]
    out["spread"] = out[[f"per_unit_{b}" for b in FREIGHT_BASES]].max(axis=1) - out[
        [f"per_unit_{b}" for b in FREIGHT_BASES]
    ].min(axis=1)
    return out.sort_values("spread", ascending=False)


def tariff_scenario(lines: pd.DataFrame, new_additional_rate: float) -> pd.DataFrame:
    """Landed unit cost per SKU if the additional tariff rate changed.

    Duty is recalculated on allocated entered value; customs fees stay the same
    because they depend on value, not on the tariff rate.
    """
    df = lines.copy()
    df["scenario_duty"] = df["entered_value_allocated"] * (df["base_duty_rate"] + new_additional_rate)
    df["scenario_landed_total"] = df["landed_cost_total"] - df["duty_allocated"] + df["scenario_duty"]
    agg = df.groupby(["sku", "product_name"], as_index=False).agg(
        qty_shipped=("qty_shipped", "sum"),
        current_total=("landed_cost_total", "sum"),
        scenario_total=("scenario_landed_total", "sum"),
    )
    agg["current_unit_cost"] = agg["current_total"] / agg["qty_shipped"]
    agg["scenario_unit_cost"] = agg["scenario_total"] / agg["qty_shipped"]
    agg["change_per_unit"] = agg["scenario_unit_cost"] - agg["current_unit_cost"]
    agg["change_pct"] = agg["change_per_unit"] / agg["current_unit_cost"]
    return agg[["sku", "product_name", "current_unit_cost", "scenario_unit_cost", "change_per_unit", "change_pct"]]


def channel_margin_with_costs(margin: pd.DataFrame, unit_costs: pd.DataFrame) -> pd.DataFrame:
    """Recalculate channel margins with a different landed unit cost per SKU."""
    df = margin.merge(unit_costs[["sku", "scenario_unit_cost"]], on="sku", how="left")
    df["scenario_cogs"] = df["units_sold"] * df["scenario_unit_cost"]
    df["scenario_gross_margin"] = df["net_sales"] - df["scenario_cogs"]
    df["scenario_contribution_margin"] = df["scenario_gross_margin"] - df["fulfillment_cost"]
    return df


def channel_summary(df: pd.DataFrame, scenario: bool = False) -> pd.DataFrame:
    """Totals by channel, optionally including scenario columns."""
    cols = {
        "net_sales": ("net_sales", "sum"),
        "cogs": ("cogs", "sum"),
        "gross_margin": ("gross_margin", "sum"),
        "contribution_margin": ("contribution_margin", "sum"),
    }
    if scenario:
        cols["scenario_contribution_margin"] = ("scenario_contribution_margin", "sum")
    out = df.groupby("channel", as_index=False).agg(**cols)
    out["gross_margin_pct"] = out["gross_margin"] / out["net_sales"]
    out["contribution_margin_pct"] = out["contribution_margin"] / out["net_sales"]
    if scenario:
        out["scenario_contribution_margin_pct"] = out["scenario_contribution_margin"] / out["net_sales"]
        out["margin_change_pts"] = (out["scenario_contribution_margin_pct"] - out["contribution_margin_pct"]) * 100
    return out.sort_values("net_sales", ascending=False)
