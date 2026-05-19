# Intermediate JSON Contract

Use this contract as the handoff between the three synthetic data skills. The file is produced by `data-file-interpreter`, optionally edited by the user in `synthetic-data-dashboard`, and consumed by `synthetic-data-generator`.

## Core Rule

The intermediate JSON profile must contain enough metadata and statistics to generate plausible synthetic data without exposing source records.

It must not contain:

- raw source values
- example values
- sampled rows
- hashed values
- copied arbitrary categorical labels
- source-record identifiers that can be linked back to the original file

The profile may preserve safe closed enum codes when the interpreter can determine that the values
are short, non-identifying domain codes needed for faithful generation, such as `m`/`f` gender codes
or one-character credit-card type codes. Arbitrary business labels must still be represented with
generic categories.

## Top-Level Shape

```json
{
  "schema_version": "1.0",
  "source": {
    "file_type": "csv",
    "sheet_name": null,
    "row_count": 1000,
    "column_count": 5
  },
  "privacy": {
    "raw_values_allowed": false,
    "contains_pii": true
  },
  "columns": [
    {
      "name": "email",
      "physical_type": "string",
      "semantic_type": "email",
      "pii": true,
      "nullable": false,
      "unique_like": true,
      "statistics": {
        "null_rate": 0.0,
        "distinct_count": 1000,
        "min_length": 12,
        "max_length": 42,
        "avg_length": 24.5
      },
      "generation_hint": {
        "strategy": "faker",
        "provider": "email"
      }
    },
    {
      "name": "id",
      "physical_type": "string",
      "semantic_type": "identifier",
      "pii": false,
      "nullable": false,
      "unique_like": true,
      "statistics": {
        "null_rate": 0.0,
        "distinct_count": 1000,
        "min_length": 11,
        "max_length": 11,
        "avg_length": 11.0
      },
      "generation_hint": {
        "strategy": "pattern_mask",
        "pattern_mask": "DDD-DD-DDDD"
      }
    },
    {
      "name": "gender",
      "physical_type": "category",
      "semantic_type": "gender",
      "pii": false,
      "nullable": false,
      "unique_like": false,
      "statistics": {
        "null_rate": 0.0,
        "distinct_count": 2,
        "frequency_proportions": [0.5, 0.5]
      },
      "generation_hint": {
        "strategy": "closed_enum",
        "allowed_values": ["m", "f"]
      }
    }
  ]
}
```

## Required Fields

- `schema_version`: Contract version string. Use `"1.0"` for v1.
- `source`: Non-sensitive source metadata.
- `privacy`: Privacy flags for the profile.
- `columns`: Ordered list of column profiles.

Each column profile must include:

- `name`: Original column name.
- `physical_type`: One of `integer`, `float`, `decimal`, `boolean`, `string`, `date`, `time`, `datetime`, or `category`.
- `semantic_type`: More specific meaning when known, such as `email`, `phone`, `first_name`, `last_name`, `person_name`, `city`, `state`, `state_abbr`, `country`, `postal_code`, `currency`, `identifier`, `gender`, `credit_card_type`, `credit_card_number`, `free_text`, or `unknown`.
- `pii`: Boolean PII flag.
- `nullable`: Whether null-like values were observed.
- `unique_like`: Whether values appear unique or identifier-like.
- `statistics`: Type-specific statistical summaries.
- `generation_hint`: Suggested generation strategy for the generator.

## Allowed Statistics

Use only aggregate statistics.

- Numeric: null rate, min, max, mean, standard deviation, median, quartiles, distinct count, integer-only flag.
- Date/time: null rate, min, max, granularity, timezone awareness, weekday distribution, hour distribution.
- String: null rate, min length, max length, average length, distinct count, pattern flags.
- Boolean: null rate, true rate, false rate.
- Category: null rate, distinct count, frequency proportions only. Do not include category names from the source unless the column is a detected safe closed enum.
- PII: semantic type, uniqueness, length ranges, and provider hints only. Do not include source values.

## Generation Hints

Generation hints guide the synthetic generator without prescribing implementation details.

Recommended strategies:

- `faker` for PII-like semantic fields.
- `numeric_distribution` for numeric columns.
- `date_range`, `time_range`, or `datetime_range` for temporal columns.
- `boolean_rate` for boolean columns.
- `generic_category` for categorical columns.
- `string_pattern` for non-PII string columns.
- `free_text` for long text summaries.
- `pattern_mask` for structured strings such as `DDD-DD-DDDD`, phone-like strings, or four-block numeric codes.
- `closed_enum` for safe short code sets such as gender codes or one-character type codes.

For categories, use generic generated labels such as `category_1`, `category_2`, and `category_3`, sampled according to stored frequency proportions.

For safe closed enums, preserve the allowed enum codes in `generation_hint.allowed_values` and sample
according to the stored frequency proportions. Do not use `closed_enum` for arbitrary free-text,
business names, customer labels, or identifying values.

## Human Review

The dashboard may allow users to edit column metadata, statistics, and generation hints before generation. User edits become part of the reviewed profile consumed by the generator.

When the dashboard can still access the uploaded source during review, type corrections should refresh safe aggregate statistics in the reviewed intermediate JSON profile before confirmation. The source file must still not be passed to generation.

The reviewed profile must still obey the no-raw-values rule unless the product owner explicitly changes the privacy policy in a future version.
