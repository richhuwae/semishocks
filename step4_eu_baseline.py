# # step4_eu_baseline.py — Part 1/2
# from pathlib import Path
# import pandas as pd
#
# PROC = Path("data/processed")
# panel = pd.read_parquet(PROC / "panel.parquet")
#
# # --- EU baseline: mean across countries each month
# eu = (
#     panel.groupby("date", as_index=False)[["ppi_yoy", "ipi_yoy"]]
#           .mean()
#           .rename(columns={"ppi_yoy": "eu_ppi_yoy", "ipi_yoy": "eu_ipi_yoy"})
# )
# print("✅ EU baseline ready")
# print("Shape:", eu.shape)
# print("Date span:", eu["date"].min().date(), "→", eu["date"].max().date())
# print("\nPreview:")
# print(eu.head(6).to_string(index=False))
# step4_eu_baseline.py — Part 2/2
from pathlib import Path
import pandas as pd
import numpy as np

PROC = Path("data/processed")
panel = pd.read_parquet(PROC / "panel.parquet")

# EU baseline (mean across geos per month)
eu = (
    panel.groupby("date", as_index=False)[["ppi_yoy", "ipi_yoy"]]
         .mean()
         .rename(columns={"ppi_yoy": "eu_ppi_yoy", "ipi_yoy": "eu_ipi_yoy"})
)

# Merge back
panel2 = panel.merge(eu, on="date", how="left")

# Gaps vs EU
panel2["gap_ppi_yoy"] = panel2["ppi_yoy"] - panel2["eu_ppi_yoy"]
panel2["gap_ipi_yoy"] = panel2["ipi_yoy"] - panel2["eu_ipi_yoy"]

# Quick validations
assert set(["eu_ppi_yoy","eu_ipi_yoy","gap_ppi_yoy","gap_ipi_yoy"]).issubset(panel2.columns)
# pick a month where YoY exists (>= 2019-01)
sample_dt = pd.Timestamp("2019-01-31")
chk = panel2.query("date == @sample_dt").copy()

print("✅ Merged EU baseline and computed gaps")
print("Shape:", panel2.shape)
print("Date span:", panel2["date"].min().date(), "→", panel2["date"].max().date())
print("\nSample validation @ 2019-01-31 (first month YoY appears):")
print(chk[["geo","ppi_yoy","eu_ppi_yoy","gap_ppi_yoy","ipi_yoy","eu_ipi_yoy","gap_ipi_yoy"]]
      .sort_values("geo").to_string(index=False))

# Save updated panel with EU columns
out = PROC / "panel.parquet"
panel2.to_parquet(out, index=False)
print("💾 Saved with EU columns →", out.as_posix())
