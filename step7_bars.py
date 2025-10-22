# step7_bars.py — Part 1/2: pre vs post bars for 2022-02-28
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

# --- helper (import from your file if you prefer)
def event_window(df, event_date, pre=12, post=12):
    event_date = pd.Timestamp(event_date)
    pre_start = event_date - pd.DateOffset(months=pre)
    post_end  = event_date + pd.DateOffset(months=post)
    subset = df.query("date >= @pre_start and date <= @post_end").copy()
    rows = []
    for geo, g in subset.groupby("geo"):
        pre_mask  = (g["date"] < event_date) & (g["date"] >= pre_start)
        post_mask = (g["date"] > event_date) & (g["date"] <= post_end)
        pre_ppi, post_ppi = g.loc[pre_mask, "ppi_yoy"].mean(),  g.loc[post_mask, "ppi_yoy"].mean()
        pre_ipi, post_ipi = g.loc[pre_mask, "ipi_yoy"].mean(),  g.loc[post_mask, "ipi_yoy"].mean()
        rows.append({
            "geo": geo, "event_date": event_date,
            "mean_pre_ppi": pre_ppi, "mean_post_ppi": post_ppi, "delta_ppi_pct": post_ppi - pre_ppi,
            "mean_pre_ipi": pre_ipi, "mean_post_ipi": post_ipi, "delta_ipi_pct": post_ipi - pre_ipi
        })
    return pd.DataFrame(rows)

# --- compute for Russia–Ukraine invasion (12m pre/post)
ev = event_window(panel, "2022-02-28", pre=12, post=12)

# rank by ΔPPI (largest increase at top)
ev = ev.sort_values("delta_ppi_pct", ascending=True)  # ascending so largest is at bottom (easier labels)
geos = ev["geo"].tolist()

fig = go.Figure()

# ΔPPI bars
fig.add_trace(go.Bar(
    x=ev["delta_ppi_pct"], y=geos, orientation="h",
    name="Δ PPI YoY (pp) post - pre",
    hovertemplate="Country: %{y}<br>ΔPPI: %{x:.2f} pp<br>Pre avg: %{customdata[0]:.2f}%<br>Post avg: %{customdata[1]:.2f}%<extra></extra>",
    customdata=ev[["mean_pre_ppi","mean_post_ppi"]].values
))

# ΔIPI bars (side-by-side on same axis)
fig.add_trace(go.Bar(
    x=ev["delta_ipi_pct"], y=geos, orientation="h",
    name="Δ IPI YoY (pp) post - pre",
    hovertemplate="Country: %{y}<br>ΔIPI: %{x:.2f} pp<br>Pre avg: %{customdata[0]:.2f}%<br>Post avg: %{customdata[1]:.2f}%<extra></extra>",
    customdata=ev[["mean_pre_ipi","mean_post_ipi"]].values
))

fig.update_layout(
    barmode="group",
    title="Pre vs Post (12m) — Russia–Ukraine (Event date: 2022-02-28)",
    xaxis_title="Change in YoY percentage points (post − pre)",
    yaxis_title="Country (geo)",
    template="plotly_white",
    legend_title="Metric",
    hovermode="y"
)

fig.show()
print("✅ Event bar chart created")
# --- Part 2: separate ranked bars for ΔPPI and ΔIPI
import plotly.express as px

# Recompute (or reuse) the event window
def event_window(df, event_date, pre=12, post=12):
    event_date = pd.Timestamp(event_date)
    pre_start = event_date - pd.DateOffset(months=pre)
    post_end  = event_date + pd.DateOffset(months=post)
    sub = df.query("date >= @pre_start and date <= @post_end").copy()
    out = []
    for geo, g in sub.groupby("geo"):
        pre_m  = (g["date"] < event_date) & (g["date"] >= pre_start)
        post_m = (g["date"] > event_date) & (g["date"] <= post_end)
        pre_ppi, post_ppi = g.loc[pre_m, "ppi_yoy"].mean(), g.loc[post_m, "ppi_yoy"].mean()
        pre_ipi, post_ipi = g.loc[pre_m, "ipi_yoy"].mean(), g.loc[post_m, "ipi_yoy"].mean()
        out.append({
            "geo": geo, "delta_ppi_pct": post_ppi - pre_ppi, "pre_ppi": pre_ppi, "post_ppi": post_ppi,
            "delta_ipi_pct": post_ipi - pre_ipi, "pre_ipi": pre_ipi, "post_ipi": post_ipi
        })
    return pd.DataFrame(out)

ev = event_window(panel, "2022-02-28", pre=12, post=12)

# --- ΔPPI ranked (descending)
ev_ppi = ev.sort_values("delta_ppi_pct", ascending=False)
fig_ppi = px.bar(
    ev_ppi,
    x="delta_ppi_pct", y="geo", orientation="h",
    title="Δ PPI YoY (pp) — Post 12m minus Pre 12m (2022-02-28)",
    labels={"delta_ppi_pct": "pp change", "geo": "Country"},
    hover_data={"pre_ppi":":.2f", "post_ppi":":.2f", "delta_ppi_pct":":.2f"}
)
fig_ppi.update_layout(template="plotly_white")
fig_ppi.show()

# --- ΔIPI ranked (descending)
ev_ipi = ev.sort_values("delta_ipi_pct", ascending=False)
fig_ipi = px.bar(
    ev_ipi,
    x="delta_ipi_pct", y="geo", orientation="h",
    title="Δ IPI YoY (pp) — Post 12m minus Pre 12m (2022-02-28)",
    labels={"delta_ipi_pct": "pp change", "geo": "Country"},
    hover_data={"pre_ipi":":.2f", "post_ipi":":.2f", "delta_ipi_pct":":.2f"}
)
fig_ipi.update_layout(template="plotly_white")
fig_ipi.show()

print("✅ Separate ranked bar charts created")
