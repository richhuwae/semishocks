# # step1_ppi.py — Part 1/4
# # Goal: load the raw PPI CSV and inspect its basic structure
#
# from pathlib import Path
# import pandas as pd
#
# # Path to the PPI CSV inside our project
# ppi_csv = Path("data/raw/STS_INPPD_M.csv")
#
# # Load only needed columns
# usecols = ["geo", "TIME_PERIOD", "nace_r2", "s_adj", "unit", "OBS_VALUE"]
# df = pd.read_csv(ppi_csv, usecols=usecols)
#
# print("✅ Loaded PPI CSV")
# print("Shape:", df.shape)
# print("Columns:", list(df.columns)[:10])  # first few column names
# print("\nPreview:")
# print(df.head(5).to_string(index=False))
# step1_ppi.py — Part 2/4
# from pathlib import Path
# import pandas as pd
#
# ppi_csv = Path("data/raw/STS_INPPD_M.csv")
# usecols = ["geo", "TIME_PERIOD", "nace_r2", "s_adj", "unit", "OBS_VALUE"]
# df = pd.read_csv(ppi_csv, usecols=usecols)
#
# print("Unique checks (before filtering):")
# print(" - nace_r2:", df["nace_r2"].dropna().unique())
# print(" - s_adj  :", df["s_adj"].dropna().unique())
# print(" - unit   :", df["unit"].dropna().unique())
#
# # Required filters
# REQ_NACE = "C261"
# REQ_SADJ = "NSA"
# REQ_UNIT = "I21"  # 2021=100. If missing, we’ll detect and stop.
#
# has_req_unit = (df["unit"] == REQ_UNIT).any()
# if not has_req_unit:
#     raise SystemExit(f"❗ Required unit {REQ_UNIT} not found in this file. "
#                      f"Available units: {sorted(df['unit'].dropna().unique())}. "
#                      f"If your dataset is indexed to 2015=100, set REQ_UNIT='I10' and rerun.")
#
# # Apply filters
# df = df.query('nace_r2 == @REQ_NACE and s_adj == @REQ_SADJ and unit == @REQ_UNIT').copy()
#
# print("\nAfter filters:")
# print("Shape:", df.shape)
# print("# geos with any data:", df["geo"].nunique())
# print("Preview:")
# print(df.head(5).to_string(index=False))
# step1_ppi.py — Part 3/4
# Add month-end date, rename value -> ppi, and print diagnostics.

from pathlib import Path
import pandas as pd
from pandas.tseries.offsets import MonthEnd

ppi_csv = Path("data/raw/STS_INPPD_M.csv")
usecols = ["geo", "TIME_PERIOD", "nace_r2", "s_adj", "unit", "OBS_VALUE"]
df = pd.read_csv(ppi_csv, usecols=usecols)

# Filters (as agreed)
df = df.query('nace_r2 == "C261" and s_adj == "NSA" and unit == "I21"').copy()

# Create month-end date & rename value
df["date"] = pd.to_datetime(df["TIME_PERIOD"], errors="coerce") + MonthEnd(0)
df = df.rename(columns={"OBS_VALUE": "ppi"})

# Keep tidy columns only and sort
df = df[["geo", "date", "nace_r2", "s_adj", "unit", "ppi"]].sort_values(["geo", "date"]).reset_index(drop=True)

# --- Light validation & summary
assert df["date"].notna().all(), "Found unparsable dates."
dup = df.duplicated(["geo", "date"]).sum()
nulls = df[["geo", "date", "ppi"]].isna().sum()
date_min, date_max = df["date"].min(), df["date"].max()
geo_count = df["geo"].nunique()

print("=== PPI SUMMARY ===")
print(f"Date range: {date_min.date()} → {date_max.date()}")
print(f"# geos with any data: {geo_count}")
print(f"Duplicate (geo,date) rows: {dup}")
print("Null counts:\n", nulls.to_string())

print("\nHead:")
print(df.head(5).to_string(index=False))
print("\nTail:")
print(df.tail(5).to_string(index=False))
# Save tidy PPI for reuse
out = Path("data/processed")
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "ppi_clean.parquet", index=False)
print("✅ Saved:", (out / "ppi_clean.parquet").as_posix())
