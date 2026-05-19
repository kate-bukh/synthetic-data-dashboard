# Interpreter Profiling Reference

Use this reference with `skills/data-file-interpreter/SKILL.md`.

## Goal

Produce a `schema_version: "1.0"` intermediate JSON profile from a CSV or user-selected Excel sheet. The profile must follow `shared/intermediate-json-contract.md` and must not contain raw source values, examples, hashes, sampled rows, or copied category labels.

## Type Inference

Infer a column's `physical_type` from parse success rates, null handling, and value shape:

- `integer`: numeric values parse as whole numbers.
- `float` or `decimal`: numeric values include fractional parts or money-like precision.
- `boolean`: values consistently map to true/false.
- `date`, `time`, `datetime`: values parse to temporal values with stable granularity.
- `category`: low-cardinality strings or repeated symbolic values.
- `string`: text that does not fit a more specific type.

Prefer conservative inference. If two interpretations are plausible, mark the safer type and expose the uncertainty through `semantic_type: "unknown"` or a generation hint that the dashboard user can correct.

## Semantic Detection

Use column names, parseability, aggregate patterns, and format signals to infer `semantic_type`.

Common semantic types:

- `email`
- `phone`
- `person_name`
- `city`
- `country`
- `postal_code`
- `identifier`
- `currency`
- `date`
- `time`
- `free_text`
- `unknown`

Do not store examples to justify the classification. The dashboard review step is where users correct mistakes.

## PII Detection

Set `pii: true` when a column name or aggregate pattern suggests sensitive content. This includes emails, phone numbers, names, addresses, precise locations, IDs, and similar personal identifiers.

For PII columns, include only aggregate statistics and provider hints. Do not include any source value or reversible representation.

## Category Handling

For categorical columns, store:

- null rate
- distinct count
- frequency proportions

Do not store source labels. The generator will emit generic labels such as `category_1`, `category_2`, and `category_3` according to the proportions.

## Validation Before Return

Before returning the profile:

- ensure every column has `physical_type`, `semantic_type`, `statistics`, and `generation_hint`
- ensure `privacy.raw_values_allowed` is `false`
- scan the JSON for obvious copied source strings
- confirm category statistics contain proportions only, not labels
- preserve source column order
