# # step2_ipi.py — Part 1/4
# # Goal: read the IPI CSV and keep only the needed columns.
#
# from pathlib import Path
# import pandas as pd
#
# RAW = Path("data/raw")
# ipi_csv = RAW / "STS_INPR_M.csv"
#
# usecols = ["geo", "TIME_PERIOD", "nace_r2", "s_adj", "unit", "OBS_VALUE"]
# df = pd.read_csv(ipi_csv, usecols=usecols)
#
# # Light validation
# assert set(usecols).issubset(df.columns), "Missing required columns"
#
# print("✅ Loaded IPI CSV")
# print("Shape:", df.shape)
# print("Columns:", list(df.columns))
# print("\nPreview:")
# print(df.head(5).to_string(index=False))
# step2_ipi.py — Part 2/4
# from pathlib import Path
# import pandas as pd
#
# ipi_csv = Path("data/raw/STS_INPR_M.csv")
# usecols = ["geo", "TIME_PERIOD", "nace_r2", "s_adj", "unit", "OBS_VALUE"]
# df = pd.read_csv(ipi_csv, usecols=usecols)
#
# print("Unique checks (before filtering):")
# print(" - nace_r2:", df["nace_r2"].dropna().unique())
# print(" - s_adj  :", df["s_adj"].dropna().unique())
# print(" - unit   :", df["unit"].dropna().unique())
#
# REQ_NACE = "C261"
# REQ_SADJ = "NSA"
# REQ_UNIT = "I21"  # 2021=100
#
# has_req_unit = (df["unit"] == REQ_UNIT).any()
# if not has_req_unit:
#     raise SystemExit(f"❗ Required unit {REQ_UNIT} not found. "
#                      f"Available units: {sorted(df['unit'].dropna().unique())}. "
#                      f"Try 'I10' (2015=100) if necessary.")
#
# df = df.query('nace_r2 == @REQ_NACE and s_adj == @REQ_SADJ and unit == @REQ_UNIT').copy()
#
# print("\nAfter filters:")
# print("Shape:", df.shape)
# print("# geos with any data:", df["geo"].nunique())
# print("Preview:")
# print(df.head(5).to_string(index=False))

# step2_ipi.py — Part 3/4
from pathlib import Path
import pandas as pd
from pandas.tseries.offsets import MonthEnd

ipi_csv = Path("data/raw/STS_INPR_M.csv")
usecols = ["geo", "TIME_PERIOD", "nace_r2", "s_adj", "unit", "OBS_VALUE"]
df = pd.read_csv(ipi_csv, usecols=usecols)

# Filters aligned with PPI step
df = df.query('nace_r2 == "C261" and s_adj == "NSA" and unit == "I21"').copy()

# Month-end date + rename
df["date"] = pd.to_datetime(df["TIME_PERIOD"], errors="coerce") + MonthEnd(0)
df = df.rename(columns={"OBS_VALUE": "ipi"})

# Keep tidy columns, sorted
df = df[["geo", "date", "nace_r2", "s_adj", "unit", "ipi"]].sort_values(["geo", "date"]).reset_index(drop=True)

# Diagnostics
assert df["date"].notna().all(), "Found unparsable dates."
dup = df.duplicated(["geo", "date"]).sum()
nulls = df[["geo", "date", "ipi"]].isna().sum()
date_min, date_max = df["date"].min(), df["date"].max()
geo_count = df["geo"].nunique()

print("=== IPI SUMMARY ===")
print(f"Date range: {date_min.date()} → {date_max.date()}")
print(f"# geos with any data: {geo_count}")
print(f"Duplicate (geo,date) rows: {dup}")
print("Null counts:\n", nulls.to_string())

print("\nHead:")
print(df.head(5).to_string(index=False))
print("\nTail:")
print(df.tail(5).to_string(index=False))
# Save tidy IPI for reuse
out = Path("data/processed")
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "ipi_clean.parquet", index=False)
print("✅ Saved:", (out / "ipi_clean.parquet").as_posix())
