# step8_heatmap.py — PPI YoY heatmap
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

# Use the continuous window we built
df = panel.copy()

# Pivot: rows = geo, cols = month (YYYY-MM)
df["month"] = df["date"].dt.to_period("M").astype(str)
mat = df.pivot_table(index="geo", columns="month", values="ppi_yoy", aggfunc="mean")

# Clip extremes for readability
mat_clipped = mat.clip(lower=-60, upper=60)

# Optional: order rows by average YoY in 2022–2023 to surface hotspots
cols_22_23 = [c for c in mat_clipped.columns if c[:4] in {"2022", "2023"}]
row_order = mat_clipped[cols_22_23].mean(axis=1).sort_values(ascending=False).index
mat_plot = mat_clipped.loc[row_order]

fig = px.imshow(
    mat_plot,
    aspect="auto",
    color_continuous_scale="RdBu_r",
    origin="upper",
    labels=dict(color="PPI YoY (%)"),
    title="Semiconductor PPI YoY (%) — Country × Month (clipped to ±60)",
)

# Better hover: show exact date and value
fig.update_traces(
    hovertemplate="Country: %{y}<br>Month: %{x}<br>PPI YoY: %{z:.1f}%<extra></extra>"
)

fig.update_layout(template="plotly_white")
fig.show()

print("✅ Heatmap created. Shape:", mat_plot.shape)
print("Value range after clipping: [", np.nanmin(mat_plot.values), ",", np.nanmax(mat_plot.values), "]")
