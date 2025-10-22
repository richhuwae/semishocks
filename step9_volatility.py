# step9_volatility.py — 12m rolling volatility for selected geos
from pathlib import Path
import pandas as pd
import plotly.express as px

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

# --- pick countries (edit as you like)
selected_geos = ["DE", "FR", "IT", "LT", "TR"]

# Light checks
assert {"ppi_yoy_vol_12m", "ipi_yoy_vol_12m"}.issubset(panel.columns), "Missing rolling vol cols—run step3 first."

sub = (panel
       .query("geo in @selected_geos")
       .sort_values(["geo", "date"])
       .copy())

# Prices volatility
fig1 = px.line(
    sub,
    x="date", y="ppi_yoy_vol_12m", color="geo",
    title="PPI YoY — 12-month Rolling Volatility (std of YoY, %)",
    labels={"date": "Month", "ppi_yoy_vol_12m": "Volatility (pp)"},
    hover_data={"geo": True, "date": "|%Y-%m", "ppi_yoy_vol_12m":":.2f"},
)
fig1.update_layout(template="plotly_white", hovermode="x unified")
fig1.show()

# Production volatility
fig2 = px.line(
    sub,
    x="date", y="ipi_yoy_vol_12m", color="geo",
    title="IPI YoY — 12-month Rolling Volatility (std of YoY, %)",
    labels={"date": "Month", "ipi_yoy_vol_12m": "Volatility (pp)"},
    hover_data={"geo": True, "date": "|%Y-%m", "ipi_yoy_vol_12m":":.2f"},
)
fig2.update_layout(template="plotly_white", hovermode="x unified")
fig2.show()

print("✅ Volatility charts created for:", selected_geos)
