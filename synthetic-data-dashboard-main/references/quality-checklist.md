# Quality Checklist

Use this checklist before considering the three-skill workflow ready.

## Skill Boundaries

- The interpreter is the only stage that reads source CSV or Excel files.
- The intermediate JSON follows `shared/intermediate-json-contract.md`.
- The intermediate JSON contains no raw values, examples, hashes, sampled rows, or copied category labels.
- The generator accepts only the reviewed JSON profile and generation settings.
- The dashboard passes only the reviewed profile to the generator.

## Interpreter

- CSV input works.
- Excel input works with user-selected sheet.
- Column order is preserved.
- PII-like columns are flagged.
- Category labels are omitted and represented only by frequency proportions.
- Every column has a physical type, semantic type, statistics object, and generation hint.

## Generator

- Same seed and profile produce repeatable output.
- Requested row count is respected.
- Column names and order match the profile.
- Generic categories are used for categorical columns.
- PII-like values are synthetically generated.
- Missing values roughly follow null rates.
- **When sampling from original data, complete rows are sampled together (not columns independently).**
- **Generated data maintains logical relationships between related columns** (e.g., country codes match country names).

## Dashboard

- Users can upload CSV and Excel files.
- Users can review and edit the profile before generation.
- Generation is blocked until profile confirmation.
- Users can choose row count, seed, and locale.
- Generated data can be previewed.
- CSV and JSON downloads work and are generated from synthetic output only.

## Examples And Assets

- `assets/app_template.py` reflects the v1 flow.
- `assets/intermediate_profile_example.json` conforms to the shared contract.
- `examples/customers.csv` is a safe input fixture.
- `examples/customers_profile.json` is a no-raw-values expected profile fixture.
