"""Shared profile contract constants for the v1 intermediate JSON."""
from __future__ import annotations

SCHEMA_VERSION = "1.0"

ALLOWED_SOURCE_FILE_TYPES = {"csv", "excel"}

REQUIRED_SOURCE_FIELDS = {
    "file_type",
    "sheet_name",
    "row_count",
    "column_count",
}

REQUIRED_PRIVACY_FIELDS = {
    "raw_values_allowed",
    "contains_pii",
}

ALLOWED_PHYSICAL_TYPES = {
    "integer",
    "float",
    "decimal",
    "boolean",
    "string",
    "date",
    "time",
    "datetime",
    "category",
}

RECOMMENDED_SEMANTIC_TYPES = {
    "address",
    "city",
    "country",
    "credit_card_cvc",
    "credit_card_expiration",
    "credit_card_number",
    "credit_card_type",
    "currency",
    "date",
    "datetime",
    "email",
    "first_name",
    "free_text",
    "gender",
    "identifier",
    "last_name",
    "person_name",
    "phone",
    "postal_code",
    "state",
    "state_abbr",
    "time",
    "unknown",
}

ALLOWED_GENERATION_STRATEGIES = {
    "closed_enum",
    "faker",
    "numeric_distribution",
    "date_range",
    "time_range",
    "datetime_range",
    "boolean_rate",
    "generic_category",
    "pattern_mask",
    "string_pattern",
    "free_text",
}

ALLOWED_STATISTICS_BY_PHYSICAL_TYPE = {
    "integer": {
        "null_rate",
        "distinct_count",
        "min",
        "max",
        "mean",
        "standard_deviation",
        "median",
        "quartiles",
        "integer_only",
    },
    "float": {
        "null_rate",
        "distinct_count",
        "min",
        "max",
        "mean",
        "standard_deviation",
        "median",
        "quartiles",
        "integer_only",
    },
    "decimal": {
        "null_rate",
        "distinct_count",
        "min",
        "max",
        "mean",
        "standard_deviation",
        "median",
        "quartiles",
        "integer_only",
    },
    "boolean": {
        "null_rate",
        "distinct_count",
        "true_rate",
        "false_rate",
    },
    "string": {
        "null_rate",
        "distinct_count",
        "min_length",
        "max_length",
        "avg_length",
        "pattern_flags",
    },
    "date": {
        "null_rate",
        "distinct_count",
        "min",
        "max",
        "granularity",
        "weekday_distribution",
    },
    "time": {
        "null_rate",
        "distinct_count",
        "min",
        "max",
        "granularity",
        "timezone_aware",
        "timezone_awareness",
        "hour_distribution",
    },
    "datetime": {
        "null_rate",
        "distinct_count",
        "min",
        "max",
        "granularity",
        "timezone_aware",
        "timezone_awareness",
        "weekday_distribution",
        "hour_distribution",
    },
    "category": {
        "null_rate",
        "distinct_count",
        "frequency_proportions",
    },
}

PII_SAFE_STATISTICS = {
    "null_rate",
    "distinct_count",
    "min_length",
    "max_length",
    "avg_length",
    "pattern_flags",
}

FORBIDDEN_PROFILE_KEYS = {
    "categories",
    "category_labels",
    "category_names",
    "example",
    "example_value",
    "example_values",
    "examples",
    "hash",
    "hashed_value",
    "hashed_values",
    "hashes",
    "labels",
    "mode",
    "most_common",
    "raw",
    "raw_value",
    "raw_values",
    "record",
    "records",
    "row",
    "rows",
    "sample",
    "sample_rows",
    "sample_values",
    "samples",
    "source_values",
    "top_values",
    "unique_values",
    "value",
    "values",
}

REQUIRED_COLUMN_FIELDS = {
    "name",
    "physical_type",
    "semantic_type",
    "pii",
    "nullable",
    "unique_like",
    "statistics",
    "generation_hint",
}
