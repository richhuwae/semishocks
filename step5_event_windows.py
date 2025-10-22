# step5_event_windows.py — Part 1/2
from pathlib import Path
import pandas as pd

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

def event_window(df, event_date, pre=12, post=12):
    """
    Compute pre/post 12-month averages and deltas for PPI/IPI YoY by geo.
    event_date: pd.Timestamp or 'YYYY-MM-DD'
    pre, post: number of months before/after the event to average.
    """
    event_date = pd.Timestamp(event_date)
    pre_start = event_date - pd.DateOffset(months=pre)
    post_end  = event_date + pd.DateOffset(months=post)

    # Restrict window for performance
    subset = df.query("date >= @pre_start and date <= @post_end").copy()
    results = []

    for geo, g in subset.groupby("geo"):
        pre_mask = (g["date"] < event_date) & (g["date"] >= pre_start)
        post_mask = (g["date"] > event_date) & (g["date"] <= post_end)

        mean_pre_ppi = g.loc[pre_mask, "ppi_yoy"].mean()
        mean_post_ppi = g.loc[post_mask, "ppi_yoy"].mean()
        mean_pre_ipi = g.loc[pre_mask, "ipi_yoy"].mean()
        mean_post_ipi = g.loc[post_mask, "ipi_yoy"].mean()

        results.append({
            "geo": geo,
            "event_date": event_date,
            "mean_pre_ppi": mean_pre_ppi,
            "mean_post_ppi": mean_post_ppi,
            "delta_ppi_pct": mean_post_ppi - mean_pre_ppi,
            "mean_pre_ipi": mean_pre_ipi,
            "mean_post_ipi": mean_post_ipi,
            "delta_ipi_pct": mean_post_ipi - mean_pre_ipi
        })

    return pd.DataFrame(results)

# --- Test run: COVID-19 declaration (2020-03-31)
covid_test = event_window(panel, "2020-03-31")
covid_test = covid_test.sort_values("delta_ppi_pct", ascending=False)

print("✅ Event window test (2020-03-31): top/bottom 3 by delta_ppi_pct")
print(covid_test.head(3).to_string(index=False))
print("\nBottom 3:")
print(covid_test.tail(3).to_string(index=False))
