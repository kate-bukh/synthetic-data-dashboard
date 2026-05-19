# Synthetic Data Dashboard

Streamlit app for generating privacy-preserving synthetic tabular data from CSV or Excel files.

The workflow is:

1. Upload a CSV or Excel file.
2. Interpret the file into a privacy-safe intermediate JSON profile.
3. Review and correct the profile in a structured editor; corrected types refresh the intermediate JSON statistics from the uploaded source.
4. Generate synthetic data from the reviewed profile only.
5. Preview and download the result as CSV or JSON.

The uploaded source file is used during interpretation and review-time statistic refreshes. The generator receives only the reviewed intermediate JSON profile, row count, seed, and locale.

## Requirements

- Python 3.11 or newer
- `uv` recommended, or `pip`

## Run With uv

From the repository root:

```bash
uv run streamlit run app.py
```

Then open:

```text
http://localhost:8501
```

## Run With pip

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
streamlit run app.py
```

If your Python executable is named differently, use any Python version `>=3.11`.

## Try The Example

Use the committed fixture:

```text
examples/customers.csv
```

Recommended first run:

1. Upload `examples/customers.csv`.
2. Click `Interpret file`.
3. Open `Review profile`.
4. Inspect or adjust the structured column profile.
5. Click `Apply edits`, `Validate`, or `Confirm profile` to refresh the reviewed intermediate JSON.
6. Open `Generate`.
7. Keep the default row count or choose another valid count.
8. Click `Generate synthetic data`.
9. Download CSV or JSON from the `Download` tab.

## Run Tests

```bash
uv run --extra dev python -m unittest discover -s tests
uv run --extra dev ruff check .
```

## Privacy Notes

- Profiles must not contain raw source values, sample rows, hashes, or arbitrary copied category labels.
- Safe closed enums, such as `m`/`f` or one-character type codes, may be preserved when needed for faithful generation.
- `sample-data.csv` is intentionally ignored by git and should stay local.
