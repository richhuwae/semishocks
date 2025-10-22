# step11_scatter.py — Price vs Production after an event
from pathlib import Path
import pandas as pd
import plotly.express as px

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

def event_window(df, event_date, pre=12, post=12):
    event_date = pd.Timestamp(event_date)
    pre_start = event_date - pd.DateOffset(months=pre)
    post_end  = event_date + pd.DateOffset(months=post)
    sub = df.query("date >= @pre_start and date <= @post_end").copy()
    rows = []
    for geo, g in sub.groupby("geo"):
        pre_m  = (g["date"] < event_date) & (g["date"] >= pre_start)
        post_m = (g["date"] > event_date) & (g["date"] <= post_end)
        pre_ppi, post_ppi = g.loc[pre_m, "ppi_yoy"].mean(), g.loc[post_m, "ppi_yoy"].mean()
        pre_ipi, post_ipi = g.loc[pre_m, "ipi_yoy"].mean(), g.loc[post_m, "ipi_yoy"].mean()
        rows.append({
            "geo": geo,
            "avg_post_ppi_yoy": post_ppi,
            "avg_post_ipi_yoy": post_ipi,
        })
    return pd.DataFrame(rows)

# --- Choose event (edit as needed)
EVENT = "2022-02-28"   # Russia–Ukraine invasion (12m post)
ev = event_window(panel, EVENT, pre=12, post=12).dropna()

# Correlation
corr = ev["avg_post_ppi_yoy"].corr(ev["avg_post_ipi_yoy"])

fig = px.scatter(
    ev,
    x="avg_post_ppi_yoy", y="avg_post_ipi_yoy", text="geo",
    title=f"Post-event averages (12m) — {EVENT}<br>PPI YoY (x) vs IPI YoY (y) • corr = {corr:.2f}",
    labels={"avg_post_ppi_yoy":"Avg post PPI YoY (%)", "avg_post_ipi_yoy":"Avg post IPI YoY (%)"},
    hover_data={"geo":True, "avg_post_ppi_yoy":":.1f", "avg_post_ipi_yoy":":.1f"},
)
fig.update_traces(textposition="top center")
fig.update_layout(template="plotly_white")
fig.show()

print("✅ Scatter created. Countries:", ev['geo'].tolist())
print("Correlation (Pearson):", round(corr, 3))
