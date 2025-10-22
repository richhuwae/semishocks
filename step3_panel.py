# # # # step3_panel.py — Part 1/5
# # # # Join clean PPI & IPI data on geo and date
# # #
# # # from pathlib import Path
# # # import pandas as pd
# # #
# # # PROC = Path("data/processed")
# # # ppi = pd.read_parquet(PROC / "ppi_clean.parquet")
# # # ipi = pd.read_parquet(PROC / "ipi_clean.parquet")
# # #
# # # print("Loaded shapes → PPI:", ppi.shape, "| IPI:", ipi.shape)
# # #
# # # # Join on geo + date
# # # panel = pd.merge(ppi, ipi, on=["geo", "date"], how="inner", suffixes=("_ppi", "_ipi"))
# # #
# # # print("\n✅ Joined panel")
# # # print("Shape:", panel.shape)
# # # print("Columns:", list(panel.columns))
# # # print("\nSample rows:")
# # # print(panel.head(5).to_string(index=False))
# # # step3_panel.py — Part 2/5
# # # from pathlib import Path
# # # import pandas as pd
# # # import numpy as np
# # #
# # # PROC = Path("data/processed")
# # # ppi = pd.read_parquet(PROC / "ppi_clean.parquet")
# # # ipi = pd.read_parquet(PROC / "ipi_clean.parquet")
# # #
# # # panel = pd.merge(ppi, ipi, on=["geo", "date"], how="inner", suffixes=("_ppi", "_ipi"))
# # #
# # # # --- Define window: 2018-01-31 to latest common month across geos
# # # start = pd.Timestamp("2018-01-31")
# # # # per-geo max; take the min of those → last month everyone reaches
# # # latest_common = panel.groupby("geo")["date"].max().min()
# # # # Ensure month-end
# # # latest_common = latest_common + pd.offsets.MonthEnd(0)
# # #
# # # expected_dates = pd.date_range(start, latest_common, freq="M")
# # # expected_n = len(expected_dates)
# # #
# # # # --- Build completeness mask per-geo
# # # def geo_is_complete(df_geo):
# # #     # 1) every expected month present
# # #     months_ok = set(df_geo["date"]) == set(expected_dates)
# # #     # 2) no NA in ppi or ipi within the window
# # #     no_na = df_geo[["ppi", "ipi"]].notna().all(axis=None)
# # #     return months_ok and no_na
# # #
# # # # Cut to the target window first
# # # panel_w = panel[(panel["date"] >= start) & (panel["date"] <= latest_common)].copy()
# # #
# # # # Check per-geo completeness
# # # complete_geos = []
# # # incomplete_geos = []
# # # for g, gdf in panel_w.groupby("geo"):
# # #     if len(gdf) == expected_n and geo_is_complete(gdf):
# # #         complete_geos.append(g)
# # #     else:
# # #         incomplete_geos.append(g)
# # #
# # # panel_keep = panel_w[panel_w["geo"].isin(complete_geos)].sort_values(["geo", "date"]).reset_index(drop=True)
# # #
# # # # --- Diagnostics
# # # print("=== CONTINUOUS COVERAGE FILTER ===")
# # # print(f"Target window: {start.date()} → {latest_common.date()}  ({expected_n} months)")
# # # print(f"Geos total in join: {panel['geo'].nunique()}")
# # # print(f"Geos kept (continuous, no NAs): {len(complete_geos)}  → {sorted(complete_geos)}")
# # # print(f"Geos dropped: {len(incomplete_geos)}  → {sorted(incomplete_geos)[:10]}{' ...' if len(incomplete_geos)>10 else ''}")
# # # print("Panel kept shape:", panel_keep.shape)
# # #
# # # # Quick sanity: each kept geo has exactly expected_n rows
# # # assert panel_keep.groupby("geo").size().min() == expected_n, "A kept geo doesn't have full months."
# # # assert panel_keep[["ppi","ipi"]].isna().sum().sum() == 0, "NAs slipped through the filter."
# # #
# # # # Small preview
# # # print("\nPreview kept:")
# # # print(panel_keep.head(6).to_string(index=False))
# #
# # # step3_panel.py — Part 3/5
# # from pathlib import Path
# # import pandas as pd
# #
# # PROC = Path("data/processed")
# # ppi = pd.read_parquet(PROC / "ppi_clean.parquet")
# # ipi = pd.read_parquet(PROC / "ipi_clean.parquet")
# # panel = pd.merge(ppi, ipi, on=["geo", "date"], how="inner", suffixes=("_ppi", "_ipi"))
# #
# # # Keep same clean geos as before (we could re-run that logic, but quick reuse is fine)
# # start, end = pd.Timestamp("2018-01-31"), pd.Timestamp("2023-11-30")
# # panel = panel.query('date >= @start and date <= @end and geo in ["DE","EL","ES","FR","IT","LT","TR"]').copy()
# #
# # # --- Compute YoY by geo
# # panel = panel.sort_values(["geo", "date"])
# # panel["ppi_yoy"] = panel.groupby("geo")["ppi"].pct_change(12) * 100
# # panel["ipi_yoy"] = panel.groupby("geo")["ipi"].pct_change(12) * 100
# #
# # # --- Diagnostics
# # print("=== YoY COMPUTATION ===")
# # print(f"Rows: {len(panel):,}")
# # print("Null counts (expected early 12 months):")
# # print(panel[["ppi_yoy","ipi_yoy"]].isna().sum().to_string())
# # print("\nPreview:")
# # print(panel.head(15).to_string(index=False))
# # step3_panel.py — Part 4/5
# from pathlib import Path
# import pandas as pd
#
# PROC = Path("data/processed")
# ppi = pd.read_parquet(PROC / "ppi_clean.parquet")
# ipi = pd.read_parquet(PROC / "ipi_clean.parquet")
# panel = pd.merge(ppi, ipi, on=["geo", "date"], how="inner", suffixes=("_ppi", "_ipi"))
#
# # Focus on our 7 continuous geos and window
# start, end = pd.Timestamp("2018-01-31"), pd.Timestamp("2023-11-30")
# panel = panel.query('date >= @start and date <= @end and geo in ["DE","EL","ES","FR","IT","LT","TR"]').copy()
# panel = panel.sort_values(["geo", "date"])
#
# # Year-over-year % change
# panel["ppi_yoy"] = panel.groupby("geo")["ppi"].pct_change(12) * 100
# panel["ipi_yoy"] = panel.groupby("geo")["ipi"].pct_change(12) * 100
#
# # 12-month rolling std (volatility)
# panel["ppi_yoy_vol_12m"] = panel.groupby("geo")["ppi_yoy"].rolling(window=12).std().reset_index(level=0, drop=True)
# panel["ipi_yoy_vol_12m"] = panel.groupby("geo")["ipi_yoy"].rolling(window=12).std().reset_index(level=0, drop=True)
#
# # --- Diagnostics
# print("=== ROLLING VOLATILITY ===")
# print("Nulls (expected early windows):")
# print(panel[["ppi_yoy_vol_12m","ipi_yoy_vol_12m"]].isna().sum().to_string())
# print("\nPreview:")
# print(panel.tail(10).to_string(index=False))
# step3_panel.py — Part 5/5
from pathlib import Path
import pandas as pd

PROC = Path("data/processed")
ppi = pd.read_parquet(PROC / "ppi_clean.parquet")
ipi = pd.read_parquet(PROC / "ipi_clean.parquet")

# Focused continuous geos and window
start, end = pd.Timestamp("2018-01-31"), pd.Timestamp("2023-11-30")
panel = (
    pd.merge(ppi, ipi, on=["geo", "date"], how="inner", suffixes=("_ppi", "_ipi"))
      .query('date >= @start and date <= @end and geo in ["DE","EL","ES","FR","IT","LT","TR"]')
      .sort_values(["geo","date"])
      .reset_index(drop=True)
)

# Derived metrics
panel["ppi_yoy"] = panel.groupby("geo")["ppi"].pct_change(12) * 100
panel["ipi_yoy"] = panel.groupby("geo")["ipi"].pct_change(12) * 100
panel["ppi_yoy_vol_12m"] = panel.groupby("geo")["ppi_yoy"].rolling(12).std().reset_index(level=0, drop=True)
panel["ipi_yoy_vol_12m"] = panel.groupby("geo")["ipi_yoy"].rolling(12).std().reset_index(level=0, drop=True)

# Keep tidy columns
keep_cols = ["geo","date","ppi","ipi","ppi_yoy","ipi_yoy","ppi_yoy_vol_12m","ipi_yoy_vol_12m"]
panel = panel[keep_cols]

# Save
out = PROC / "panel.parquet"
panel.to_parquet(out, index=False)
print(f"✅ Saved panel: {out.as_posix()}")

# Summary
print("Rows:", len(panel))
print("Geos:", panel['geo'].unique().tolist())
print("Date range:", panel['date'].min().date(), "→", panel['date'].max().date())
print("Columns:", list(panel.columns))
print("\nPreview:")
print(panel.tail(6).to_string(index=False))
