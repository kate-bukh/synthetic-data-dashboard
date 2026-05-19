"""Validation helpers for profiles and generated synthetic output."""
from __future__ import annotations

import math
import re
from typing import Any

from synthetic_data_app.profile_schema import (
    ALLOWED_GENERATION_STRATEGIES,
    ALLOWED_PHYSICAL_TYPES,
    ALLOWED_SOURCE_FILE_TYPES,
    ALLOWED_STATISTICS_BY_PHYSICAL_TYPE,
    FORBIDDEN_PROFILE_KEYS,
    PII_SAFE_STATISTICS,
    REQUIRED_COLUMN_FIELDS,
    REQUIRED_PRIVACY_FIELDS,
    REQUIRED_SOURCE_FIELDS,
    SCHEMA_VERSION,
)


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(Exception):
    """Raised when profile or generated-data validation fails."""


def validate_profile(profile: dict[str, Any]) -> list[str]:
    """Validate the v1 intermediate JSON contract used by all app stages."""
    errors = collect_profile_errors(profile)
    if errors:
        raise ValidationError("\n".join(errors))
    return []


def collect_profile_errors(profile: Any) -> list[str]:
    """Return all profile validation errors without raising."""
    errors: list[str] = []

    if not isinstance(profile, dict):
        return ["Profile must be a JSON object."]

    errors.extend(_scan_for_forbidden_keys(profile))

    if profile.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION!r}.")

    source = profile.get("source")
    if not isinstance(source, dict):
        errors.append("source must be an object.")
    else:
        errors.extend(_validate_source(source))

    privacy = profile.get("privacy")
    if not isinstance(privacy, dict):
        errors.append("privacy must be an object.")
    else:
        errors.extend(_validate_privacy(privacy))

    columns = profile.get("columns")
    if not isinstance(columns, list):
        errors.append("columns must be a list.")
    else:
        source_column_count = source.get("column_count") if isinstance(source, dict) else None
        if isinstance(source_column_count, int) and not isinstance(source_column_count, bool):
            if source_column_count != len(columns):
                errors.append(
                    f"source.column_count ({source_column_count}) must match columns length "
                    f"({len(columns)})."
                )

        seen_names: set[str] = set()
        for index, column in enumerate(columns):
            errors.extend(_validate_column(column, index))
            if isinstance(column, dict) and isinstance(column.get("name"), str):
                column_name = column["name"]
                if column_name in seen_names:
                    errors.append(f"columns[{index}].name duplicates an earlier column: {column_name!r}.")
                seen_names.add(column_name)

        if isinstance(privacy, dict) and privacy.get("contains_pii") is False:
            if any(isinstance(column, dict) and column.get("pii") is True for column in columns):
                errors.append("privacy.contains_pii must be true when any column has pii=true.")

    return errors


def validate_generated_data(
    data: Any,
    profile: dict[str, Any],
    requested_row_count: int,
) -> list[str]:
    """Return validation errors for generated data without raising."""
    errors: list[str] = []
    try:
        validate_profile(profile)
    except ValidationError as exc:
        return [f"Reviewed profile is invalid: {exc}"]

    if len(data) != requested_row_count:
        errors.append(
            f"Generated row count {len(data)} does not match requested {requested_row_count}."
        )

    profile_columns = [column["name"] for column in profile.get("columns", [])]
    data_columns = list(getattr(data, "columns", []))
    if profile_columns and data_columns != profile_columns:
        errors.append("Generated columns do not match the reviewed profile order.")

    for column in profile.get("columns", []):
        column_name = column["name"]
        if column_name not in data_columns:
            continue

        values = _column_values(data, column_name)
        errors.extend(_validate_generated_column_values(values, column))

    return errors


def _validate_source(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    missing_fields = sorted(REQUIRED_SOURCE_FIELDS - set(source))
    for field in missing_fields:
        errors.append(f"source.{field} is required.")

    file_type = source.get("file_type")
    if file_type is not None and file_type not in ALLOWED_SOURCE_FILE_TYPES:
        errors.append(f"source.file_type must be one of {sorted(ALLOWED_SOURCE_FILE_TYPES)}.")

    sheet_name = source.get("sheet_name")
    if sheet_name is not None and not isinstance(sheet_name, str):
        errors.append("source.sheet_name must be a string or null.")

    for field in ("row_count", "column_count"):
        value = source.get(field)
        if value is not None and not _is_non_negative_int(value):
            errors.append(f"source.{field} must be a non-negative integer.")

    return errors


def _validate_privacy(privacy: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    missing_fields = sorted(REQUIRED_PRIVACY_FIELDS - set(privacy))
    for field in missing_fields:
        errors.append(f"privacy.{field} is required.")

    if privacy.get("raw_values_allowed") is not False:
        errors.append("privacy.raw_values_allowed must be false.")
    if "contains_pii" in privacy and not isinstance(privacy["contains_pii"], bool):
        errors.append("privacy.contains_pii must be a boolean.")

    return errors


def _validate_column(column: Any, index: int) -> list[str]:
    errors: list[str] = []
    if not isinstance(column, dict):
        return [f"columns[{index}] must be an object."]

    missing_fields = sorted(REQUIRED_COLUMN_FIELDS - set(column))
    for field in missing_fields:
        errors.append(f"columns[{index}].{field} is required.")

    if "name" in column and (not isinstance(column["name"], str) or not column["name"].strip()):
        errors.append(f"columns[{index}].name must be a string.")

    physical_type = column.get("physical_type")
    if physical_type is not None and physical_type not in ALLOWED_PHYSICAL_TYPES:
        errors.append(f"columns[{index}].physical_type is not supported: {physical_type!r}.")

    if "semantic_type" in column and (
        not isinstance(column["semantic_type"], str) or not column["semantic_type"].strip()
    ):
        errors.append(f"columns[{index}].semantic_type must be a non-empty string.")

    for field in ("pii", "nullable", "unique_like"):
        if field in column and not isinstance(column[field], bool):
            errors.append(f"columns[{index}].{field} must be a boolean.")

    statistics = column.get("statistics")
    if statistics is not None and not isinstance(statistics, dict):
        errors.append(f"columns[{index}].statistics must be an object.")
    elif isinstance(statistics, dict) and physical_type in ALLOWED_PHYSICAL_TYPES:
        errors.extend(_validate_statistics(statistics, column, index))

    generation_hint = column.get("generation_hint")
    if generation_hint is not None and not isinstance(generation_hint, dict):
        errors.append(f"columns[{index}].generation_hint must be an object.")
    elif isinstance(generation_hint, dict):
        if "strategy" not in generation_hint:
            errors.append(f"columns[{index}].generation_hint.strategy is required.")
        strategy = generation_hint.get("strategy")
        if strategy is not None and strategy not in ALLOWED_GENERATION_STRATEGIES:
            errors.append(f"columns[{index}].generation_hint.strategy is unsupported: {strategy!r}.")
        provider = generation_hint.get("provider")
        if provider is not None and (not isinstance(provider, str) or not provider.strip()):
            errors.append(f"columns[{index}].generation_hint.provider must be a non-empty string.")
        if "pattern_mask" in generation_hint:
            errors.extend(_validate_pattern_mask_hint(generation_hint["pattern_mask"], index))
        if "allowed_values" in generation_hint:
            errors.extend(_validate_closed_enum_hint(generation_hint["allowed_values"], column, index))
        if strategy == "closed_enum" and "allowed_values" not in generation_hint:
            errors.append(f"columns[{index}].generation_hint.allowed_values is required.")
        if strategy == "pattern_mask" and "pattern_mask" not in generation_hint:
            errors.append(f"columns[{index}].generation_hint.pattern_mask is required.")

    return errors


def _validate_statistics(
    statistics: dict[str, Any],
    column: dict[str, Any],
    column_index: int,
) -> list[str]:
    errors: list[str] = []
    physical_type = column["physical_type"]

    allowed_fields = ALLOWED_STATISTICS_BY_PHYSICAL_TYPE[physical_type]
    unsupported_fields = sorted(set(statistics) - allowed_fields)
    for field in unsupported_fields:
        errors.append(
            f"columns[{column_index}].statistics.{field} is not allowed for "
            f"physical_type={physical_type!r}."
        )

    if "null_rate" not in statistics:
        errors.append(f"columns[{column_index}].statistics.null_rate is required.")
    elif not _is_rate(statistics["null_rate"]):
        errors.append(f"columns[{column_index}].statistics.null_rate must be between 0 and 1.")

    if "distinct_count" in statistics and not _is_non_negative_int(statistics["distinct_count"]):
        errors.append(f"columns[{column_index}].statistics.distinct_count must be a non-negative integer.")

    if column.get("pii") is True:
        unsafe_pii_fields = sorted(set(statistics) - PII_SAFE_STATISTICS)
        for field in unsafe_pii_fields:
            errors.append(
                f"columns[{column_index}].statistics.{field} is not allowed for pii=true columns."
            )

    if physical_type in {"integer", "float", "decimal"}:
        errors.extend(_validate_numeric_statistics(statistics, physical_type, column_index))
    elif physical_type == "boolean":
        errors.extend(_validate_boolean_statistics(statistics, column_index))
    elif physical_type == "string":
        errors.extend(_validate_string_statistics(statistics, column_index))
    elif physical_type in {"date", "time", "datetime"}:
        errors.extend(_validate_temporal_statistics(statistics, column_index))
    elif physical_type == "category":
        errors.extend(_validate_category_statistics(statistics, column_index))

    return errors


def _validate_numeric_statistics(
    statistics: dict[str, Any],
    physical_type: str,
    column_index: int,
) -> list[str]:
    errors: list[str] = []
    number_fields = ("min", "max", "mean", "standard_deviation", "median")
    for field in number_fields:
        if field in statistics and not _is_number(statistics[field]):
            errors.append(f"columns[{column_index}].statistics.{field} must be numeric.")

    if "standard_deviation" in statistics and _is_number(statistics["standard_deviation"]):
        if statistics["standard_deviation"] < 0:
            errors.append(f"columns[{column_index}].statistics.standard_deviation cannot be negative.")

    if "min" in statistics and "max" in statistics and _is_number(statistics["min"]):
        if _is_number(statistics["max"]) and statistics["min"] > statistics["max"]:
            errors.append(f"columns[{column_index}].statistics.min cannot be greater than max.")

    if physical_type == "integer":
        for field in ("min", "max"):
            if field in statistics and not _is_int_like(statistics[field]):
                errors.append(f"columns[{column_index}].statistics.{field} must be integer-like.")

    if "integer_only" in statistics and not isinstance(statistics["integer_only"], bool):
        errors.append(f"columns[{column_index}].statistics.integer_only must be a boolean.")

    quartiles = statistics.get("quartiles")
    if quartiles is not None:
        if not isinstance(quartiles, list) or len(quartiles) != 3:
            errors.append(f"columns[{column_index}].statistics.quartiles must be a list of 3 numbers.")
        elif not all(_is_number(value) for value in quartiles):
            errors.append(f"columns[{column_index}].statistics.quartiles must contain only numbers.")

    return errors


def _validate_boolean_statistics(statistics: dict[str, Any], column_index: int) -> list[str]:
    errors: list[str] = []
    for field in ("true_rate", "false_rate"):
        if field in statistics and not _is_rate(statistics[field]):
            errors.append(f"columns[{column_index}].statistics.{field} must be between 0 and 1.")

    if "true_rate" in statistics and "false_rate" in statistics:
        if _is_number(statistics["true_rate"]) and _is_number(statistics["false_rate"]):
            if not math.isclose(statistics["true_rate"] + statistics["false_rate"], 1.0, abs_tol=0.02):
                errors.append(
                    f"columns[{column_index}].statistics.true_rate and false_rate must sum to 1."
                )

    return errors


def _validate_string_statistics(statistics: dict[str, Any], column_index: int) -> list[str]:
    errors: list[str] = []
    for field in ("min_length", "max_length"):
        if field in statistics and not _is_non_negative_int(statistics[field]):
            errors.append(f"columns[{column_index}].statistics.{field} must be a non-negative integer.")

    avg_length = statistics.get("avg_length")
    if avg_length is not None and (not _is_number(avg_length) or avg_length < 0):
        errors.append(f"columns[{column_index}].statistics.avg_length must be a non-negative number.")

    if "min_length" in statistics and "max_length" in statistics:
        if _is_non_negative_int(statistics["min_length"]) and _is_non_negative_int(
            statistics["max_length"]
        ):
            if statistics["min_length"] > statistics["max_length"]:
                errors.append(
                    f"columns[{column_index}].statistics.min_length cannot be greater than max_length."
                )

    pattern_flags = statistics.get("pattern_flags")
    if pattern_flags is not None and not isinstance(pattern_flags, dict):
        errors.append(f"columns[{column_index}].statistics.pattern_flags must be an object.")

    return errors


def _validate_temporal_statistics(statistics: dict[str, Any], column_index: int) -> list[str]:
    errors: list[str] = []
    for field in ("min", "max", "granularity"):
        if field in statistics and not isinstance(statistics[field], str):
            errors.append(f"columns[{column_index}].statistics.{field} must be a string.")

    for field in ("timezone_aware", "timezone_awareness"):
        if field in statistics and not isinstance(statistics[field], bool):
            errors.append(f"columns[{column_index}].statistics.{field} must be a boolean.")

    for field in ("weekday_distribution", "hour_distribution"):
        if field in statistics:
            errors.extend(_validate_rate_distribution(statistics[field], column_index, field))

    return errors


def _validate_category_statistics(statistics: dict[str, Any], column_index: int) -> list[str]:
    errors: list[str] = []
    if "frequency_proportions" not in statistics:
        errors.append(f"columns[{column_index}].statistics.frequency_proportions is required.")
        return errors

    proportions = statistics["frequency_proportions"]
    if not isinstance(proportions, list) or not proportions:
        errors.append(
            f"columns[{column_index}].statistics.frequency_proportions must be a non-empty list."
        )
        return errors

    if not all(_is_rate(value) for value in proportions):
        errors.append(
            f"columns[{column_index}].statistics.frequency_proportions values must be between 0 and 1."
        )

    distinct_count = statistics.get("distinct_count")
    if _is_non_negative_int(distinct_count) and distinct_count != len(proportions):
        errors.append(
            f"columns[{column_index}].statistics.frequency_proportions length must match "
            "distinct_count."
        )

    if all(_is_number(value) for value in proportions):
        proportion_sum = sum(proportions)
        if not math.isclose(proportion_sum, 1.0, abs_tol=0.02):
            errors.append(
                f"columns[{column_index}].statistics.frequency_proportions must sum to 1."
            )

    return errors


def _validate_rate_distribution(value: Any, column_index: int, field: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"columns[{column_index}].statistics.{field} must be an object."]
    if not all(_is_rate(rate) for rate in value.values()):
        return [f"columns[{column_index}].statistics.{field} values must be between 0 and 1."]
    return []


def _validate_generated_column_values(values: list[Any], column: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    physical_type = column["physical_type"]
    column_name = column["name"]
    generation_hint = column.get("generation_hint", {})
    strategy = generation_hint.get("strategy")

    non_null_values = [value for value in values if not _is_null_like(value)]
    if strategy == "closed_enum":
        allowed_values = generation_hint.get("allowed_values", [])
        invalid_values = [value for value in non_null_values if value not in allowed_values]
        if invalid_values:
            errors.append(f"Generated closed enum column {column_name!r} contains disallowed values.")
    elif "pattern_mask" in generation_hint:
        pattern = _pattern_mask_to_regex(generation_hint["pattern_mask"])
        invalid_values = [
            value
            for value in non_null_values
            if not isinstance(value, str) or re.fullmatch(pattern, value) is None
        ]
        if invalid_values:
            errors.append(f"Generated pattern column {column_name!r} does not match its pattern mask.")
    elif physical_type == "category":
        invalid_categories = [
            value
            for value in non_null_values
            if not isinstance(value, str) or re.fullmatch(r"category_\d+", value) is None
        ]
        if invalid_categories:
            errors.append(f"Generated category column {column_name!r} must use generic category_N labels.")
    elif physical_type == "integer":
        if any(not _is_int_like(value) for value in non_null_values):
            errors.append(f"Generated integer column {column_name!r} contains non-integer values.")
    elif physical_type in {"float", "decimal"}:
        if any(not _is_number(value) for value in non_null_values):
            errors.append(f"Generated numeric column {column_name!r} contains non-numeric values.")
    elif physical_type == "boolean":
        if any(not isinstance(value, bool) for value in non_null_values):
            errors.append(f"Generated boolean column {column_name!r} contains non-boolean values.")
    elif physical_type == "string":
        if any(not isinstance(value, str) for value in non_null_values):
            errors.append(f"Generated string column {column_name!r} contains non-string values.")

    return errors


def _scan_for_forbidden_keys(value: Any, path: str = "profile") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key != "raw_values_allowed" and key.lower() in FORBIDDEN_PROFILE_KEYS:
                errors.append(f"{child_path} is forbidden because profiles must not contain raw values.")
            errors.extend(_scan_for_forbidden_keys(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(_scan_for_forbidden_keys(child, f"{path}[{index}]"))
    return errors


def _validate_closed_enum_hint(
    allowed_values: Any,
    column: dict[str, Any],
    column_index: int,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(allowed_values, list) or not allowed_values:
        return [f"columns[{column_index}].generation_hint.allowed_values must be a non-empty list."]

    if column.get("pii") is True:
        errors.append(f"columns[{column_index}].generation_hint.allowed_values cannot be used for PII.")

    # Check if this is a country-related column (allow more values for safe reference data)
    column_name = column.get("name", "").lower()
    is_country_related = any(
        keyword in column_name
        for keyword in ["country", "region", "continent", "risk", "rating"]
    )
    max_values = 100 if is_country_related else 20
    
    if len(allowed_values) > max_values:
        errors.append(f"columns[{column_index}].generation_hint.allowed_values has too many values.")

    seen: set[str] = set()
    for value_index, value in enumerate(allowed_values):
        if not isinstance(value, str) or not value:
            errors.append(
                f"columns[{column_index}].generation_hint.allowed_values[{value_index}] "
                "must be a non-empty string."
            )
            continue
        if value in seen:
            errors.append(
                f"columns[{column_index}].generation_hint.allowed_values[{value_index}] is duplicated."
            )
        seen.add(value)
        if not _is_safe_closed_enum_value(value):
            errors.append(
                f"columns[{column_index}].generation_hint.allowed_values[{value_index}] "
                "is too detailed for a safe closed enum."
            )

    statistics = column.get("statistics", {})
    proportions = statistics.get("frequency_proportions")
    if isinstance(proportions, list) and len(proportions) != len(allowed_values):
        errors.append(
            f"columns[{column_index}].generation_hint.allowed_values length must match "
            "frequency_proportions length."
        )

    return errors


def _validate_pattern_mask_hint(pattern_mask: Any, column_index: int) -> list[str]:
    if not isinstance(pattern_mask, str) or not pattern_mask:
        return [f"columns[{column_index}].generation_hint.pattern_mask must be a non-empty string."]
    if len(pattern_mask) > 80:
        return [f"columns[{column_index}].generation_hint.pattern_mask is too long."]
    if re.fullmatch(r"[DAaX\-/ .():]+", pattern_mask) is None:
        return [f"columns[{column_index}].generation_hint.pattern_mask contains unsupported symbols."]
    return []


def _is_safe_closed_enum_value(value: str) -> bool:
    """
    Check if a value is safe for closed enum use.
    Allows non-PII categorical values like country names, regions, etc.
    """
    # Reject if too long (likely contains too much detail or is PII)
    if len(value) > 50:
        return False
    
    # Reject emails (PII)
    if EMAIL_RE.fullmatch(value):
        return False
    
    # Reject values with long digit sequences (likely IDs, SSNs, credit cards)
    if re.search(r"\d{7,}", value):
        return False
    
    # Allow alphanumeric with spaces, hyphens, and common punctuation
    # This allows "United Kingdom", "Western Europe", etc.
    return re.fullmatch(r"[A-Za-z0-9 _+\-.,()&]+", value) is not None


def _pattern_mask_to_regex(pattern_mask: str) -> str:
    replacements = {
        "D": r"\d",
        "A": r"[A-Z]",
        "a": r"[a-z]",
        "X": r"[A-Za-z0-9]",
    }
    return "".join(replacements.get(character, re.escape(character)) for character in pattern_mask)


def _column_values(data: Any, column_name: str) -> list[Any]:
    column_data = data[column_name]
    if hasattr(column_data, "tolist"):
        return list(column_data.tolist())
    return list(column_data)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_int_like(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_non_negative_int(value: Any) -> bool:
    return _is_int_like(value) and value >= 0


def _is_rate(value: Any) -> bool:
    return _is_number(value) and 0 <= value <= 1


def _is_null_like(value: Any) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))
