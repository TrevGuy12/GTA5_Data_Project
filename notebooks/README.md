# Data Testing & Sanity Check Sandbox

This folder is strictly isolated for **testing, inspecting, and sanity-checking** review data.

### Purpose
Use this sandbox to verify data before anything is exported to PostgreSQL:
- Check for NULLs, missing values, or corrupt records.
- Verify that normalized scores actually fall between `0.0` and `100.0`.
- Verify review dates (ensuring no timestamps are dated before GTA V's 2013 release or in the future).
- Inspect extreme outliers (e.g., review-bomb periods).
- Spot-check random sample rows against raw Steam/OpenCritic pages.

### Files
- `data_sanity_check.py`: Pre-configured script with interactive cell blocks (`# %%`). You can run it directly in your IDE's Interactive Notebook mode or via terminal with pure Python and Pandas.
- `data_sanity_check.ipynb`: Jupyter Notebook equivalent.
