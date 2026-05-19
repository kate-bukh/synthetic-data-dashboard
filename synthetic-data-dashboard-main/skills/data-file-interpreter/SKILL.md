---
name: data-file-interpreter
description: Inspect CSV or Excel files for a synthetic data workflow and produce a privacy-safe intermediate JSON profile. Use when Codex needs to infer column types, semantic meaning, PII, dates, times, places, identifiers, categories, missingness, uniqueness, and aggregate statistics from a user-provided data file while emitting no raw values, examples, samples, or hashes.
---

# Data File Interpreter

Interpret an uploaded data file and produce the intermediate JSON profile described in `../../shared/intermediate-json-contract.md` (`shared/intermediate-json-contract.md` from the repository root).

For detailed profiling guidance, read `../../references/interpreter-profiling.md` when implementing or modifying interpreter behavior.

## Role

This is the only skill in the workflow that may read the original source file. Its output is a machine-readable JSON profile that can be reviewed by a user and later consumed by the synthetic data generator.

## Inputs

Support these v1 input files:

- CSV
- Excel workbook

For Excel workbooks, inspect the user-selected sheet in v1.

## Output

Write a JSON profile that follows the shared contract:

- include source metadata, column profiles, aggregate statistics, privacy flags, and generation hints
- preserve column order
- use `schema_version` `"1.0"`
- use generic categorical summaries without source labels

Do not include raw values, example values, sampled rows, hashes, or copied categorical labels.

## Interpretation Workflow

1. Load the file enough to infer the schema and aggregate statistics.
2. Determine each column's physical type: integer, float, decimal, boolean, string, date, time, datetime, or category.
3. Infer semantic type from column names, parseability, formats, and aggregate patterns.
4. Detect likely PII, including email, phone, person names, addresses, cities, countries, postal codes, IDs, and similar sensitive fields.
5. Compute only aggregate statistics needed for generation.
6. Assign a generation hint for each column.
7. Validate that the JSON profile contains no forbidden values before returning it.

## Statistics To Capture

Capture the minimum useful aggregate profile:

- all columns: null rate, distinct count, nullable, unique-like flag
- numeric columns: min, max, mean, standard deviation, quartiles, integer-only flag
- date/time columns: min, max, granularity, weekday or hour distribution when useful
- string columns: length ranges, average length, simple pattern flags, semantic hints
- boolean columns: true and false rates
- category columns: distinct count and frequency proportions only

## PII Rules

Mark a column as PII when its name, format, or aggregate shape suggests sensitive content. For PII columns, emit semantic type and generation hint only; never emit source values or reversible representations.

## Validation

Before finalizing the profile, verify:

- the JSON conforms to the shared contract
- every column has a physical type, semantic type, statistics object, and generation hint
- no raw source value appears in the output
- category labels are represented generically or omitted
