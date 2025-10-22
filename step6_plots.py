# step6_plots.py — Part 1/2: EU time series with event markers
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

# Recompute EU baseline from panel (safe even if columns already exist)
eu = (
    panel.groupby("date", as_index=False)[["ppi_yoy", "ipi_yoy"]]
         .mean()
         .rename(columns={"ppi_yoy":"eu_ppi_yoy","ipi_yoy":"eu_ipi_yoy"})
)

# Key events (use month-end for alignment)
events = {
    "US Sec.301 tariffs": "2018-07-31",
    "WHO COVID":          "2020-03-31",
    "Russia–Ukraine":     "2022-02-28",
    "US Export Controls": "2022-10-31",
    "EU Chips Act":       "2023-09-30",
}

fig = go.Figure()

# EU lines
fig.add_trace(go.Scatter(
    x=eu["date"], y=eu["eu_ppi_yoy"],
    mode="lines", name="EU PPI YoY (%)",
    hovertemplate="%{x|%Y-%m} • PPI YoY: %{y:.1f}%<extra></extra>"
))
fig.add_trace(go.Scatter(
    x=eu["date"], y=eu["eu_ipi_yoy"],
    mode="lines", name="EU IPI YoY (%)",
    hovertemplate="%{x|%Y-%m} • IPI YoY: %{y:.1f}%<extra></extra>"
))

# Event vertical lines + labels
for label, d in events.items():
    fig.add_vline(x=pd.Timestamp(d), line_width=1, line_dash="dot")
    fig.add_annotation(x=pd.Timestamp(d), y=1, xref="x", yref="paper",
                       text=label, showarrow=False, yanchor="bottom", textangle=90)

fig.update_layout(
    title="EU (mean) Semiconductor PPI vs IPI — YoY (%) with Event Markers",
    xaxis_title="Month",
    yaxis_title="YoY change (%)",
    hovermode="x unified",
    legend_title="Series",
    template="plotly_white",
)

fig.show()
print("✅ EU time series figure created")
# --- Part 2: Country YoY lines (comparative)
import plotly.express as px

selected_geos = ["DE", "FR", "IT", "LT", "TR"]  # edit as you like
subset = panel.query("geo in @selected_geos").copy()

fig2 = px.line(
    subset,
    x="date", y="ppi_yoy", color="geo",
    title="Semiconductor PPI YoY by Country",
    labels={"date": "Month", "ppi_yoy": "PPI YoY (%)"},
    hover_data={"geo": True, "date": "|%Y-%m", "ppi_yoy":":.1f"},
)

# Add vertical event markers (same dates)
for label, d in events.items():
    fig2.add_vline(x=pd.Timestamp(d), line_width=1, line_dash="dot")
    fig2.add_annotation(x=pd.Timestamp(d), y=1, xref="x", yref="paper",
                        text=label, showarrow=False, yanchor="bottom", textangle=90)

fig2.update_layout(template="plotly_white", hovermode="x unified")
fig2.show()
print("✅ Country YoY comparison figure created")

