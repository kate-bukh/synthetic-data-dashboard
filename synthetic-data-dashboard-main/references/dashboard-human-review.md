# Dashboard Human Review Reference

Use this reference with `skills/synthetic-data-dashboard/SKILL.md`.

## Goal

Build a Streamlit dashboard that orchestrates the three-skill workflow:

1. Upload CSV or Excel.
2. Interpret the source file into a privacy-safe JSON profile.
3. Let the user review and edit the profile.
4. Require confirmation before generation.
5. Generate synthetic data from the reviewed profile only.
6. Preview generated rows.
7. Download CSV or JSON.

## V1 UI

Use Streamlit by default. Keep the first version practical and direct:

- upload control for `.csv`, `.xlsx`, and `.xls`
- sheet selector for Excel workbooks
- JSON profile editor or structured column editor
- explicit confirmation control
- row count, seed, and locale controls
- preview table
- output format selector with CSV and JSON
- framework-native download buttons

## Privacy Boundary

The dashboard may hold the uploaded file long enough to run interpretation and review-time statistic refreshes after type corrections. After profile confirmation, pass only the reviewed JSON profile, row count, seed, and locale to generation.

Do not derive download bytes from the original file. Download bytes must be serialized from generated synthetic data only.

## Download Behavior

For single-table v1 output:

- CSV download produces `synthetic_data.csv` with UTF-8 encoding and a header row.
- JSON download produces `synthetic_data.json` with a list of row objects.

Disable downloads until generation succeeds and basic validation passes.

## Review Behavior

The user should be able to correct:

- physical type
- semantic type
- PII flag
- nullable flag
- uniqueness flag
- generation strategy or provider hint
- safe aggregate statistics when needed

The app should make it clear that the reviewed profile is the source of truth for generation.

When structured review changes a column's type, the dashboard should refresh that column's safe aggregate statistics from the uploaded source and write the refreshed statistics back into the reviewed intermediate JSON profile.
