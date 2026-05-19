# Generator From Profile Reference

Use this reference with `skills/synthetic-data-generator/SKILL.md`.

## Goal

Generate synthetic rows from the reviewed intermediate JSON profile only. The generator must not read the original CSV, Excel file, dataframe, samples, or source values.

## Required Inputs

- intermediate JSON profile conforming to `shared/intermediate-json-contract.md`
- requested row count
- random seed
- locale or provider settings when available

The generator should primarily work from the JSON profile. If original data is available for reference to improve quality, use it carefully (see Sampling Guidelines below).

## Sampling Guidelines (When Using Original Data)

**CRITICAL RULE: Maintain Column Relationships**

When sampling from original data to improve generation quality:

✅ **DO: Sample complete rows together**
```python
# Correct - maintains relationships
sampled_indices = np.random.choice(len(df), size=1000, replace=True)
synthetic_data = df.iloc[sampled_indices].reset_index(drop=True)
```

❌ **DON'T: Sample each column independently**
```python
# WRONG - destroys relationships!
synthetic_data = pd.DataFrame({
    col: np.random.choice(df[col], size=1000)  # Creates nonsense combinations
    for col in df.columns
})
```

**Why this matters:**
- Independent sampling creates illogical combinations (e.g., France with Asia region)
- Related columns (IDs, names, regions, dates) must stay together
- Breaking relationships destroys data quality and makes results unusable

## Default Generation Strategies

Use the profile's `generation_hint.strategy` first, then fall back to type-aware generation:

- `faker`: generate PII-like fields such as email, phone, name, city, country, postal code, and address.
- `numeric_distribution`: sample within observed min/max and use aggregate mean, standard deviation, or quartiles when available.
- `date_range`, `time_range`, `datetime_range`: sample within observed temporal bounds.
- `boolean_rate`: sample true/false using stored rates.
- `generic_category`: generate `category_1`, `category_2`, etc. using stored frequency proportions.
- `string_pattern`: generate strings that match length and pattern summaries.
- `free_text`: generate synthetic sentences or paragraphs, never copied text.

## Determinism

Use a single seed-controlled random source or consistently seeded provider instances. The same profile, row count, seed, and locale should produce the same output.

## Nulls And Uniqueness

Apply `statistics.null_rate` after generating base values unless a column is non-nullable.

For `unique_like` columns, prefer deterministic unique values. If the requested row count exceeds a safe uniqueness range, report the limitation rather than silently producing duplicates.

## Validation

Before returning synthetic data:

- row count equals the requested count
- column names and order match the profile
- values broadly match declared physical types
- categories use generic labels only
- no original file or source values were used
