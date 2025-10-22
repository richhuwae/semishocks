# step10_gap.py — EU vs Country gap line
from pathlib import Path
import pandas as pd
import plotly.express as px

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

# pick 1–2 countries to compare against EU
selected_geos = ["DE", "LT"]   # <- edit freely

# light checks
need = {"eu_ppi_yoy", "ppi_yoy", "gap_ppi_yoy"}
assert need.issubset(panel.columns), f"Missing columns {need - set(panel.columns)} — re-run step 4."

sub = (panel
       .query("geo in @selected_geos")
       .sort_values(["geo","date"])
       .copy())

fig = px.line(
    sub, x="date", y="gap_ppi_yoy", color="geo",
    title="Gap vs EU (PPI YoY): country – EU mean",
    labels={"date": "Month", "gap_ppi_yoy": "Gap (pp)"},
    hover_data={"geo": True, "date": "|%Y-%m", "gap_ppi_yoy":":.1f", "ppi_yoy":":.1f", "eu_ppi_yoy":":.1f"},
)

# zero reference line
fig.add_hline(y=0, line_dash="dash", opacity=0.6)

fig.update_layout(template="plotly_white", hovermode="x unified", legend_title="Country")
fig.show()
print("✅ Gap chart created for:", selected_geos)
