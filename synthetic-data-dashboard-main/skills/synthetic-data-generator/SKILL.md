---
name: synthetic-data-generator
description: Generate synthetic data from the privacy-safe intermediate JSON profile only. Use when Codex needs to create synthetic rows from aggregate statistics, semantic types, PII flags, and generation hints without reading, requesting, or depending on the original CSV or Excel source file.
---

# Synthetic Data Generator

Generate synthetic data from the intermediate JSON profile described in `../../shared/intermediate-json-contract.md` (`shared/intermediate-json-contract.md` from the repository root).

For detailed generation guidance, read `../../references/generator-from-profile.md` when implementing or modifying generation behavior.

## Role

This skill consumes the reviewed JSON profile and produces synthetic rows.
It should use the profile's, semantic types, PII flags, and generation hints to create new synthetic values that follow the same structure and characteristics as the original data without copying source values. 
Generated data should be as much realistic as possible.

## Inputs

Accept only:

- reviewed intermediate JSON profile
- requested row count
- random seed
- locale or provider settings when available
- requested output target when relevant

If the original CSV, Excel workbook, dataframe, or sampled source values are provided, use them as reference to improve generation quality.

**CRITICAL: When using original data for reference:**
- ✅ **ALWAYS sample COMPLETE ROWS** to maintain relationships between columns (e.g., countrycode=FR must stay with countryname=France and region=Western Europe)
- ❌ **NEVER sample each column independently** - this creates nonsensical combinations (e.g., FR/China/North America)
- Use `df.iloc[sampled_indices]` or equivalent, NOT `{col: sample(col) for col in columns}`

## Output

Produce synthetic data that follows the profile:

- same column names and order
- requested row count
- generated values compatible with physical and semantic types
- nulls sampled according to null rates
- categories generated as `category_1`, `category_2`, etc. using frequency proportions
- PII-like fields generated through synthetic providers rather than copied values

## Generation Workflow

1. Validate the JSON profile against the shared contract.
2. Initialize deterministic random generators from the provided seed.
3. Build one generator per column from `physical_type`, `semantic_type`, `statistics`, and `generation_hint`.
4. Generate rows using the generators and any provided reference data.
5. Validate generated rows against the reviewed profile.
6. Return the generated dataset for preview or export.

## Strategy Guidance

Use these default strategies:

- `faker`: emails, phone numbers, names, locations, postal codes, and similar PII-like fields
- `numeric_distribution`: numeric values within observed aggregate ranges
- `date_range`, `time_range`, `datetime_range`: temporal values within observed min/max ranges
- `boolean_rate`: booleans sampled by true/false rates
- `generic_category`: generic labels sampled by stored category frequencies
- `string_pattern`: synthetic strings matching aggregate length and pattern hints
- `free_text`: synthetic paragraphs or sentences that do not copy source content

## Privacy Rules

Use the original file to improve fidelity. If the profile lacks enough statistics for a high-quality field, use a conservative generic generator and report the limitation.

The generator must create outputs that are fake but very realistic to the values from raw source values, hashed values, copied category labels, or sampled rows.

## Validation

Before returning output, verify:

- row count matches the request
- every profile column exists in the generated data
- generated values match declared physical types where practical
- null rates are approximately respected
- category values use generic labels only
- PII-like fields do not contain copied values or direct transformations of source data
