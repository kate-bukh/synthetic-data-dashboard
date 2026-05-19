"""Source-file interpretation entrypoint."""
from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any, BinaryIO

import pandas as pd
from pandas.api import types as pandas_types

from synthetic_data_app.profile_schema import SCHEMA_VERSION
from synthetic_data_app.reference_data import is_country_column, get_reference_values
from synthetic_data_app.validators import ValidationError, validate_profile


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TIME_RE = re.compile(r"^\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?(\s?(AM|PM|am|pm))?$")
SSN_LIKE_RE = re.compile(r"^\d{3}-\d{2}-\d{4}$")
FOUR_BLOCK_CARD_RE = re.compile(r"^\d{4}[ -]\d{4}[ -]\d{4}[ -]\d{4}$")

TRUE_VALUES = {"1", "true", "t", "yes", "y"}
FALSE_VALUES = {"0", "false", "f", "no", "n"}

PII_SEMANTIC_TYPES = {
    "address",
    "city",
    # Note: "country" is NOT PII - country codes and names are safe domain data
    "credit_card_cvc",
    "credit_card_expiration",
    "credit_card_number",
    "email",
    "first_name",
    "last_name",
    "person_name",
    "phone",
    "postal_code",
}

SENSITIVE_IDENTIFIER_WORDS = {
    "account",
    "card",
    "driver",
    "iban",
    "license",
    "national",
    "passport",
    "routing",
    "social",
    "ssn",
    "tax",
}

FAKER_PROVIDER_BY_SEMANTIC_TYPE = {
    "address": "street_address",
    "city": "city",
    "country": "country",
    "email": "email",
    "first_name": "first_name",
    "last_name": "last_name",
    "person_name": "name",
    "phone": "phone_number",
    "postal_code": "postcode",
    "state": "state",
    "state_abbr": "state_abbr",
}

US_STATE_ABBREVIATIONS = {
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "FL",
    "GA",
    "HI",
    "IA",
    "ID",
    "IL",
    "IN",
    "KS",
    "KY",
    "LA",
    "MA",
    "MD",
    "ME",
    "MI",
    "MN",
    "MO",
    "MS",
    "MT",
    "NC",
    "ND",
    "NE",
    "NH",
    "NJ",
    "NM",
    "NV",
    "NY",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VA",
    "VT",
    "WA",
    "WI",
    "WV",
    "WY",
    "DC",
}


def interpret_file(
    uploaded_file: BinaryIO | str | Path,
    file_type: str,
    sheet_name: str | None = None,
) -> dict[str, Any]:
    """Interpret a CSV or Excel file into a privacy-safe intermediate profile."""
    normalized_file_type = _normalize_file_type(file_type)
    dataframe, selected_sheet_name = _read_table(uploaded_file, normalized_file_type, sheet_name)

    columns = [_profile_column(dataframe[column_name], str(column_name)) for column_name in dataframe.columns]
    profile = {
        "schema_version": SCHEMA_VERSION,
        "source": {
            "file_type": normalized_file_type,
            "sheet_name": selected_sheet_name,
            "row_count": int(len(dataframe)),
            "column_count": int(len(dataframe.columns)),
        },
        "privacy": {
            "raw_values_allowed": False,
            "contains_pii": any(column["pii"] for column in columns),
        },
        "columns": columns,
    }
    validate_profile(profile)
    return profile


def reprofile_reviewed_profile(
    uploaded_file: BinaryIO | str | Path,
    file_type: str,
    profile: dict[str, Any],
    sheet_name: str | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Refresh safe aggregate statistics from source data using reviewed column types."""
    normalized_file_type = _normalize_file_type(file_type)
    dataframe, selected_sheet_name = _read_table(uploaded_file, normalized_file_type, sheet_name)
    refreshed_profile = copy.deepcopy(profile)
    warnings: list[str] = []

    source = dict(refreshed_profile.get("source", {}))
    source.update(
        {
            "file_type": normalized_file_type,
            "sheet_name": selected_sheet_name,
            "row_count": int(len(dataframe)),
            "column_count": int(len(dataframe.columns)),
        }
    )
    refreshed_profile["source"] = source

    dataframe_columns = {str(column_name): column_name for column_name in dataframe.columns}
    for column in refreshed_profile.get("columns", []):
        column_name = column.get("name")
        if not isinstance(column_name, str) or column_name not in dataframe_columns:
            raise ValidationError(f"Reviewed column {column_name!r} was not found in the source file.")

        warnings.extend(
            _refresh_reviewed_column_statistics(
                column,
                dataframe[dataframe_columns[column_name]],
            )
        )

    privacy = dict(refreshed_profile.get("privacy", {}))
    privacy["contains_pii"] = any(
        column.get("pii") is True for column in refreshed_profile.get("columns", [])
    )
    refreshed_profile["privacy"] = privacy
    validate_profile(refreshed_profile)
    return refreshed_profile, warnings


def list_excel_sheets(uploaded_file: BinaryIO | str | Path) -> list[str]:
    """Return sheet names for an Excel file without exposing sheet data."""
    _seek_start(uploaded_file)
    workbook = pd.ExcelFile(uploaded_file)
    _seek_start(uploaded_file)
    return list(workbook.sheet_names)


def _normalize_file_type(file_type: str) -> str:
    normalized = file_type.lower().strip()
    if normalized in {"xlsx", "xls", "excel"}:
        return "excel"
    if normalized == "csv":
        return "csv"
    raise ValidationError("file_type must be 'csv' or 'excel'.")


def _read_table(
    uploaded_file: BinaryIO | str | Path,
    file_type: str,
    sheet_name: str | None,
) -> tuple[pd.DataFrame, str | None]:
    _seek_start(uploaded_file)
    if file_type == "csv":
        return pd.read_csv(uploaded_file, dtype=object, keep_default_na=False), None

    _seek_start(uploaded_file)
    workbook = pd.ExcelFile(uploaded_file)
    if sheet_name is None:
        selected_sheet_name = workbook.sheet_names[0]
    else:
        selected_sheet_name = sheet_name
        if selected_sheet_name not in workbook.sheet_names:
            raise ValidationError(
                f"Excel sheet {selected_sheet_name!r} was not found. "
                f"Available sheets: {', '.join(workbook.sheet_names)}."
            )

    dataframe = pd.read_excel(workbook, sheet_name=selected_sheet_name, dtype=object, keep_default_na=False)
    return dataframe, selected_sheet_name


def _profile_column(series: pd.Series, column_name: str) -> dict[str, Any]:
    non_null = _non_null_series(series)
    non_null_count = int(len(non_null))
    row_count = int(len(series))
    distinct_count = int(non_null.nunique(dropna=True))
    null_rate = _rate(row_count - non_null_count, row_count)
    semantic_type = _infer_semantic_type(column_name, non_null)
    if semantic_type in {"credit_card_type", "gender"}:
        distinct_count = int(_canonical_category_values(non_null, semantic_type).nunique(dropna=True))
    physical_type = _infer_physical_type(series, non_null, semantic_type)
    pii = _is_pii(column_name, semantic_type)
    unique_like = _is_unique_like(column_name, semantic_type, distinct_count, non_null_count)

    statistics = _build_statistics(
        series=series,
        non_null=non_null,
        physical_type=physical_type,
        semantic_type=semantic_type,
        pii=pii,
        null_rate=null_rate,
        distinct_count=distinct_count,
    )

    generation_hint = _generation_hint(column_name, non_null, physical_type, semantic_type)
    
    # Safety check: ensure closed_enum always has allowed_values
    if generation_hint.get("strategy") == "closed_enum" and "allowed_values" not in generation_hint:
        # Fix invalid closed_enum by falling back to generic_category or string_pattern
        if physical_type == "category":
            generation_hint = {"strategy": "generic_category"}
        else:
            generation_hint = {"strategy": "string_pattern"}
    
    # If generation_hint has expanded allowed_values from reference data,
    # update statistics to match the new count
    if generation_hint.get("strategy") == "closed_enum":
        allowed_values = generation_hint.get("allowed_values", [])
        if len(allowed_values) != distinct_count:
            # Reference data was used - update statistics
            distinct_count = len(allowed_values)
            # Generate uniform frequency proportions
            if distinct_count > 0:
                uniform_prop = 1.0 / distinct_count
                frequency_proportions = [uniform_prop] * distinct_count
                # Adjust last value to ensure sum is exactly 1.0
                frequency_proportions[-1] = 1.0 - sum(frequency_proportions[:-1])
                statistics["distinct_count"] = distinct_count
                statistics["frequency_proportions"] = frequency_proportions

    return {
        "name": column_name,
        "physical_type": physical_type,
        "semantic_type": semantic_type,
        "pii": pii,
        "nullable": null_rate > 0,
        "unique_like": unique_like,
        "statistics": statistics,
        "generation_hint": generation_hint,
    }


def _refresh_reviewed_column_statistics(
    column: dict[str, Any],
    series: pd.Series,
) -> list[str]:
    column_name = str(column["name"])
    physical_type = str(column["physical_type"])
    semantic_type = str(column["semantic_type"])
    non_null = _non_null_series(series)
    row_count = int(len(series))
    non_null_count = int(len(non_null))
    null_rate = _rate(row_count - non_null_count, row_count)
    distinct_count = _reviewed_distinct_count(non_null, physical_type, semantic_type)
    warnings = _reviewed_type_warnings(column_name, non_null, physical_type)

    # Build statistics from source data
    statistics = _build_statistics(
        series=series,
        non_null=non_null,
        physical_type=physical_type,
        semantic_type=semantic_type,
        pii=bool(column.get("pii", False)),
        null_rate=null_rate,
        distinct_count=distinct_count,
    )
    
    # If generation_hint has expanded allowed_values (from reference data),
    # update statistics to match
    generation_hint = column.get("generation_hint", {})
    if generation_hint.get("strategy") == "closed_enum":
        allowed_values = generation_hint.get("allowed_values", [])
        if len(allowed_values) != distinct_count and len(allowed_values) > 0:
            # Reference data was used - update statistics to match
            statistics["distinct_count"] = len(allowed_values)
            uniform_prop = 1.0 / len(allowed_values)
            frequency_proportions = [uniform_prop] * len(allowed_values)
            # Adjust last value to ensure sum is exactly 1.0
            frequency_proportions[-1] = 1.0 - sum(frequency_proportions[:-1])
            statistics["frequency_proportions"] = frequency_proportions
    
    column["statistics"] = statistics
    return warnings


def _infer_physical_type(
    series: pd.Series,
    non_null: pd.Series,
    semantic_type: str,
) -> str:
    if non_null.empty:
        return "string"

    if pandas_types.is_datetime64_any_dtype(series):
        return _datetime_physical_type(non_null)

    if pandas_types.is_bool_dtype(series) or _boolean_parse_rate(non_null) >= 0.95:
        return "boolean"

    if semantic_type in {"date", "time", "datetime"}:
        temporal_type = _infer_temporal_type(non_null, semantic_type)
        if temporal_type is not None:
            return temporal_type

    if semantic_type in PII_SEMANTIC_TYPES | {"free_text"}:
        return "string"

    if pandas_types.is_numeric_dtype(series):
        return "integer" if _is_integer_series(non_null) else "float"

    numeric_values = pd.to_numeric(_string_values(non_null), errors="coerce")
    numeric_parse_rate = _rate(int(numeric_values.notna().sum()), len(non_null))
    if numeric_parse_rate >= 0.95:
        return "integer" if _is_integer_series(numeric_values.dropna()) else "float"

    if _looks_temporal_like(non_null):
        temporal_type = _infer_temporal_type(non_null, semantic_type)
        if temporal_type is not None:
            return temporal_type

    # Check if it's an identifier BEFORE checking category
    # This prevents IDs from being misclassified as categories
    if semantic_type == "identifier":
        return "string"

    if _is_category_like(non_null):
        return "category"

    return "string"


def _infer_semantic_type(column_name: str, non_null: pd.Series) -> str:
    name = _normalized_name(column_name)
    words = set(name.split("_"))

    if name in {"fname", "first_name", "firstname", "given_name"}:
        return "first_name"
    if name in {"lname", "last_name", "lastname", "surname", "maiden_name"}:
        return "last_name"
    if words & {"gender", "sex"}:
        return "gender"
    if _is_credit_card_number_name(name):
        return "credit_card_number"
    if _is_credit_card_type_name(name):
        return "credit_card_type"
    if _is_credit_card_cvc_name(name):
        return "credit_card_cvc"
    if _is_credit_card_expiration_name(name):
        return "credit_card_expiration"
    if "email" in words or "mail" in words:
        return "email"
    if words & {"phone", "mobile", "cell", "telephone", "tel"}:
        return "phone"
    if "postal" in words or "postcode" in words or "zipcode" in words or "zip" in words:
        return "postal_code"
    if words & {"city", "town"}:
        return "city"
    if "state" in words or name in {"province", "region_state"}:
        return _infer_state_semantic_type(non_null)
    if "country" in words:
        return "country"
    if words & {"address", "street"}:
        return "address"
    if "name" in words and not words & {"username", "filename"}:
        return "person_name"
    if _name_has_identifier_signal(name):
        return "identifier"
    if words & {"amount", "cost", "currency", "price", "revenue", "salary", "spend", "total"}:
        return "currency"
    if "datetime" in words or "timestamp" in words:
        return "datetime"
    if "date" in words or name.endswith("date") or name.endswith("_date"):
        return "date"
    if "time" in words:
        return "time"
    if words & {"comment", "description", "note", "notes", "summary", "text"}:
        return "free_text"

    strings = _string_values(non_null)
    if not strings.empty:
        email_rate = _rate(int(strings.map(lambda value: EMAIL_RE.fullmatch(value) is not None).sum()), len(strings))
        if email_rate >= 0.8:
            return "email"

        phone_rate = _rate(int(strings.map(_looks_like_phone).sum()), len(strings))
        if phone_rate >= 0.8:
            return "phone"

        ssn_like_rate = _rate(int(strings.map(lambda value: SSN_LIKE_RE.fullmatch(value) is not None).sum()), len(strings))
        if ssn_like_rate >= 0.8:
            return "identifier"

        average_length = float(strings.str.len().mean())
        if average_length >= 80:
            return "free_text"

    return "unknown"


def _is_pii(column_name: str, semantic_type: str) -> bool:
    if semantic_type in PII_SEMANTIC_TYPES:
        return True

    name = _normalized_name(column_name)
    words = set(name.split("_"))
    return semantic_type == "identifier" and bool(words & SENSITIVE_IDENTIFIER_WORDS)


def _is_unique_like(
    column_name: str,
    semantic_type: str,
    distinct_count: int,
    non_null_count: int,
) -> bool:
    if non_null_count == 0:
        return False

    if semantic_type in {"credit_card_number", "email", "identifier", "phone"}:
        return distinct_count == non_null_count

    if _name_has_identifier_signal(_normalized_name(column_name)):
        return distinct_count == non_null_count

    return non_null_count >= 20 and _rate(distinct_count, non_null_count) >= 0.98


def _build_statistics(
    series: pd.Series,
    non_null: pd.Series,
    physical_type: str,
    semantic_type: str,
    pii: bool,
    null_rate: float,
    distinct_count: int,
) -> dict[str, Any]:
    statistics: dict[str, Any] = {
        "null_rate": null_rate,
        "distinct_count": distinct_count,
    }

    if pii:
        if physical_type == "string":
            statistics.update(_string_length_statistics(non_null))
        return statistics

    if physical_type in {"integer", "float", "decimal"}:
        statistics.update(_numeric_statistics(non_null, physical_type))
    elif physical_type == "boolean":
        statistics.update(_boolean_statistics(non_null))
    elif physical_type == "category":
        statistics.update(_category_statistics(non_null, semantic_type))
    elif physical_type == "string":
        statistics.update(_string_length_statistics(non_null))
        pattern_flags = _pattern_flags(non_null)
        if pattern_flags:
            statistics["pattern_flags"] = pattern_flags
    elif physical_type in {"date", "time", "datetime"}:
        statistics.update(_temporal_statistics(series, non_null, physical_type))

    return statistics


def _numeric_statistics(non_null: pd.Series, physical_type: str) -> dict[str, Any]:
    numeric = pd.to_numeric(non_null, errors="coerce").dropna()
    if numeric.empty:
        return {"integer_only": physical_type == "integer"}

    quartiles = numeric.quantile([0.25, 0.5, 0.75]).tolist()
    return {
        "min": _python_number(numeric.min(), force_int=physical_type == "integer"),
        "max": _python_number(numeric.max(), force_int=physical_type == "integer"),
        "mean": _rounded_float(numeric.mean()),
        "standard_deviation": _rounded_float(numeric.std(ddof=0)),
        "median": _rounded_float(numeric.median()),
        "quartiles": [_rounded_float(value) for value in quartiles],
        "integer_only": physical_type == "integer",
    }


def _reviewed_distinct_count(
    non_null: pd.Series,
    physical_type: str,
    semantic_type: str,
) -> int:
    if non_null.empty:
        return 0

    if physical_type in {"integer", "float", "decimal"}:
        numeric = pd.to_numeric(non_null, errors="coerce").dropna()
        return int(numeric.nunique(dropna=True))
    if physical_type == "boolean":
        parsed = _parsed_boolean_values(non_null)
        return int(parsed.nunique(dropna=True))
    if physical_type in {"date", "time", "datetime"}:
        parsed = pd.to_datetime(_string_values(non_null), errors="coerce").dropna()
        if physical_type == "date":
            return int(parsed.dt.date.nunique(dropna=True))
        if physical_type == "time":
            return int(parsed.dt.time.nunique(dropna=True))
        return int(parsed.nunique(dropna=True))
    if physical_type == "category" or semantic_type in {"credit_card_type", "gender"}:
        return int(_canonical_category_values(non_null, semantic_type).nunique(dropna=True))
    return int(_string_values(non_null).nunique(dropna=True))


def _reviewed_type_warnings(
    column_name: str,
    non_null: pd.Series,
    physical_type: str,
) -> list[str]:
    if non_null.empty:
        return []

    if physical_type in {"integer", "float", "decimal"}:
        return _numeric_type_warnings(column_name, non_null, physical_type)
    if physical_type == "boolean":
        return _parse_rate_warning(
            column_name=column_name,
            physical_type=physical_type,
            parse_rate=_boolean_parse_rate(non_null),
        )
    if physical_type in {"date", "time", "datetime"}:
        return _temporal_type_warnings(column_name, non_null, physical_type)
    return []


def _numeric_type_warnings(
    column_name: str,
    non_null: pd.Series,
    physical_type: str,
) -> list[str]:
    numeric = pd.to_numeric(non_null, errors="coerce")
    parse_rate = _rate(int(numeric.notna().sum()), len(non_null))
    warnings = _parse_rate_warning(
        column_name=column_name,
        physical_type=physical_type,
        parse_rate=parse_rate,
    )

    if physical_type == "integer":
        parsed = numeric.dropna()
        if not parsed.empty:
            integer_rate = _rate(int((parsed % 1 == 0).sum()), len(parsed))
            if integer_rate == 0:
                raise ValidationError(
                    f"Column {column_name!r} cannot be refreshed as integer because none "
                    "of its parsed numeric values are whole numbers."
                )
            if integer_rate < 1:
                warnings.append(
                    f"Column {column_name!r} was refreshed as integer, but only "
                    f"{integer_rate:.0%} of parsed numeric values are whole numbers."
                )

    return warnings


def _temporal_type_warnings(
    column_name: str,
    non_null: pd.Series,
    physical_type: str,
) -> list[str]:
    strings = _string_values(non_null)
    if physical_type == "time":
        parse_rate = _rate(int(strings.map(lambda value: TIME_RE.fullmatch(value) is not None).sum()), len(strings))
    else:
        parsed = pd.to_datetime(strings, errors="coerce")
        parse_rate = _rate(int(parsed.notna().sum()), len(strings))

    return _parse_rate_warning(
        column_name=column_name,
        physical_type=physical_type,
        parse_rate=parse_rate,
    )


def _parse_rate_warning(
    column_name: str,
    physical_type: str,
    parse_rate: float,
) -> list[str]:
    if parse_rate == 0:
        raise ValidationError(
            f"Column {column_name!r} cannot be refreshed as {physical_type} because no "
            "non-empty source values parse as that type."
        )
    if parse_rate < 0.95:
        return [
            f"Column {column_name!r} was refreshed as {physical_type}, but only "
            f"{parse_rate:.0%} of non-empty source values parse as that type."
        ]
    return []


def _boolean_statistics(non_null: pd.Series) -> dict[str, Any]:
    parsed = _parsed_boolean_values(non_null)
    if parsed.empty:
        return {
            "true_rate": 0.5,
            "false_rate": 0.5,
        }

    true_count = int(parsed.sum())
    false_count = int(len(parsed) - true_count)
    return {
        "true_rate": _rate(true_count, len(parsed)),
        "false_rate": _rate(false_count, len(parsed)),
    }


def _category_statistics(non_null: pd.Series, semantic_type: str) -> dict[str, Any]:
    if non_null.empty:
        return {"frequency_proportions": [1.0]}

    counts = _canonical_category_values(non_null, semantic_type).value_counts(dropna=True)
    proportions = [float(value) for value in (counts / counts.sum()).tolist()]
    return {"frequency_proportions": _normalize_proportions(proportions)}


def _string_length_statistics(non_null: pd.Series) -> dict[str, Any]:
    if non_null.empty:
        return {}

    lengths = _string_values(non_null).str.len()
    return {
        "min_length": int(lengths.min()),
        "max_length": int(lengths.max()),
        "avg_length": _rounded_float(lengths.mean()),
    }


def _temporal_statistics(
    series: pd.Series,
    non_null: pd.Series,
    physical_type: str,
) -> dict[str, Any]:
    if physical_type == "time":
        parsed = pd.to_datetime(_string_values(non_null), errors="coerce").dropna()
        if parsed.empty:
            return {"granularity": "second"}
        return {
            "min": parsed.min().time().isoformat(),
            "max": parsed.max().time().isoformat(),
            "granularity": "second" if parsed.dt.second.any() else "minute",
            "hour_distribution": _rate_distribution(parsed.dt.hour),
        }

    parsed = pd.to_datetime(series, errors="coerce").dropna()
    if parsed.empty:
        return {"granularity": "day"}

    min_value = parsed.min()
    max_value = parsed.max()
    if physical_type == "date":
        return {
            "min": min_value.date().isoformat(),
            "max": max_value.date().isoformat(),
            "granularity": "day",
            "weekday_distribution": _rate_distribution(parsed.dt.weekday),
        }

    return {
        "min": min_value.isoformat(),
        "max": max_value.isoformat(),
        "granularity": "second" if parsed.dt.second.any() else "minute",
        "timezone_aware": bool(getattr(parsed.dt, "tz", None) is not None),
        "weekday_distribution": _rate_distribution(parsed.dt.weekday),
        "hour_distribution": _rate_distribution(parsed.dt.hour),
    }


def _generation_hint(
    column_name: str,
    non_null: pd.Series,
    physical_type: str,
    semantic_type: str,
) -> dict[str, Any]:
    # First, check if this is a country-related column using reference data
    unique_sample = non_null.unique().tolist()[:20]  # Sample first 20 unique values
    country_type = is_country_column(column_name, unique_sample)
    if country_type:
        # Use predefined country reference data
        reference_values = get_reference_values(country_type)
        return {"strategy": "closed_enum", "allowed_values": reference_values}
    
    # Try closed_enum for specific semantic types and general categories
    if semantic_type in {"credit_card_type", "gender"} or physical_type == "category":
        allowed_values = _safe_closed_enum_values(non_null, semantic_type)
        # Only use closed_enum if we have actual valid values
        if isinstance(allowed_values, list) and len(allowed_values) > 0:
            return {"strategy": "closed_enum", "allowed_values": allowed_values}
        # If we attempted closed_enum but failed, explicitly fall back
        if physical_type == "category":
            # Category type but no safe closed_enum values -> use generic_category
            return {"strategy": "generic_category"}
        # For semantic types that failed closed_enum, continue to other strategies below

    if semantic_type == "credit_card_number":
        return {"strategy": "pattern_mask", "pattern_mask": "DDDD DDDD DDDD DDDD"}

    pattern_mask = _common_pattern_mask(non_null)
    if pattern_mask and (
        semantic_type
        in {
            "credit_card_cvc",
            "credit_card_expiration",
            "identifier",
            "phone",
            "postal_code",
        }
        or _name_has_identifier_signal(_normalized_name(column_name))
    ):
        return {"strategy": "pattern_mask", "pattern_mask": pattern_mask}

    provider = FAKER_PROVIDER_BY_SEMANTIC_TYPE.get(semantic_type)
    if provider is not None:
        return {"strategy": "faker", "provider": provider}

    if physical_type in {"integer", "float", "decimal"}:
        return {"strategy": "numeric_distribution"}
    if physical_type == "boolean":
        return {"strategy": "boolean_rate"}
    if physical_type == "category":
        # Final fallback for category types
        return {"strategy": "generic_category"}
    if physical_type == "date":
        return {"strategy": "date_range"}
    if physical_type == "time":
        return {"strategy": "time_range"}
    if physical_type == "datetime":
        return {"strategy": "datetime_range"}
    if semantic_type == "free_text":
        return {"strategy": "free_text"}
    if pattern_mask:
        return {"strategy": "pattern_mask", "pattern_mask": pattern_mask}
    return {"strategy": "string_pattern"}


def _non_null_series(series: pd.Series) -> pd.Series:
    return series[~series.map(_is_missing)]


def _is_missing(value: Any) -> bool:
    if pd.isna(value):
        return True
    return isinstance(value, str) and value.strip() == ""


def _string_values(series: pd.Series) -> pd.Series:
    return series.map(lambda value: str(value).strip())


def _canonical_category_values(series: pd.Series, semantic_type: str) -> pd.Series:
    strings = _string_values(series)
    if semantic_type in {"credit_card_type", "gender"}:
        return strings.str.lower()
    return strings


def _normalized_name(column_name: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", column_name).strip("_").lower()
    normalized = re.sub(r"([a-z])([A-Z])", r"\1_\2", normalized).lower()
    return normalized


def _name_has_identifier_signal(normalized_name: str) -> bool:
    words = normalized_name.split("_")
    return (
        normalized_name == "id"
        or normalized_name.endswith("_id")
        or normalized_name.startswith("id_")
        or normalized_name.endswith("id")  # Catches: customerid, userid, orderid
        or "identifier" in words
        or "uuid" in words
        or "guid" in words
        or "key" in words  # Primary key, foreign key
        or normalized_name.startswith("pk_")
        or normalized_name.startswith("fk_")
    )


def _is_credit_card_number_name(normalized_name: str) -> bool:
    compact = normalized_name.replace("_", "")
    return compact in {"ccnumber", "creditcardnumber", "cardnumber"} or (
        ("cc" in normalized_name.split("_") or "card" in normalized_name.split("_"))
        and "number" in normalized_name.split("_")
    )


def _is_credit_card_type_name(normalized_name: str) -> bool:
    words = normalized_name.split("_")
    compact = normalized_name.replace("_", "")
    return compact in {"cctype", "cctypes", "creditcardtype", "creditcardtypes", "cardtype"} or (
        ("cc" in words or "card" in words) and bool({"type", "types"} & set(words))
    )


def _is_credit_card_cvc_name(normalized_name: str) -> bool:
    words = set(normalized_name.split("_"))
    return bool(words & {"cvc", "cvv"}) or normalized_name.replace("_", "") in {"cccvc", "cccvv"}


def _is_credit_card_expiration_name(normalized_name: str) -> bool:
    compact = normalized_name.replace("_", "")
    words = set(normalized_name.split("_"))
    return compact in {"ccexpiredate", "ccexpirationdate", "creditcardexpiration"} or (
        ("cc" in words or "card" in words) and bool(words & {"expire", "expiry", "expiration"})
    )


def _infer_state_semantic_type(non_null: pd.Series) -> str:
    strings = _string_values(non_null)
    if strings.empty:
        return "state"
    upper_values = strings.str.upper()
    abbreviation_rate = _rate(int(upper_values.isin(US_STATE_ABBREVIATIONS).sum()), len(strings))
    return "state_abbr" if abbreviation_rate >= 0.8 else "state"


def _boolean_parse_rate(non_null: pd.Series) -> float:
    strings = _string_values(non_null).str.lower()
    boolean_like = strings.isin(TRUE_VALUES | FALSE_VALUES)
    return _rate(int(boolean_like.sum()), len(strings))


def _parsed_boolean_values(non_null: pd.Series) -> pd.Series:
    if pandas_types.is_bool_dtype(non_null):
        return non_null.astype(bool)

    strings = _string_values(non_null).str.lower()
    parsed = strings.map(
        lambda value: True if value in TRUE_VALUES else False if value in FALSE_VALUES else pd.NA
    )
    return parsed.dropna().astype(bool)


def _is_integer_series(series: pd.Series) -> bool:
    numeric = pd.to_numeric(series, errors="coerce").dropna()
    if numeric.empty:
        return False
    return bool((numeric % 1 == 0).all())


def _infer_temporal_type(non_null: pd.Series, semantic_type: str) -> str | None:
    strings = _string_values(non_null)
    if strings.empty:
        return None

    time_rate = _rate(int(strings.map(lambda value: TIME_RE.fullmatch(value) is not None).sum()), len(strings))
    if semantic_type == "time" or time_rate >= 0.9:
        if time_rate >= 0.9:
            return "time"

    parsed = pd.to_datetime(strings, errors="coerce")
    parse_rate = _rate(int(parsed.notna().sum()), len(strings))
    if parse_rate < 0.9:
        return None

    if semantic_type == "datetime":
        return "datetime"
    if semantic_type == "date":
        return "date"

    has_time_signal = strings.str.contains(r"T|\d\s+\d{1,2}:\d{2}|:\d{2}", regex=True).any()
    return "datetime" if has_time_signal else "date"


def _looks_temporal_like(non_null: pd.Series) -> bool:
    strings = _string_values(non_null)
    if strings.empty:
        return False

    temporal_pattern = re.compile(
        r"^(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|"
        r"\d{1,2}:\d{2})"
    )
    temporal_matches = strings.map(lambda value: temporal_pattern.search(value) is not None)
    return _rate(int(temporal_matches.sum()), len(strings)) >= 0.8


def _datetime_physical_type(non_null: pd.Series) -> str:
    parsed = pd.to_datetime(non_null, errors="coerce").dropna()
    if parsed.empty:
        return "datetime"
    has_non_midnight_time = bool((parsed.dt.hour + parsed.dt.minute + parsed.dt.second).any())
    return "datetime" if has_non_midnight_time else "date"


def _is_category_like(non_null: pd.Series) -> bool:
    """
    Determine if a column should be treated as a category.
    Categories have a limited set of distinct values relative to total rows.
    """
    if non_null.empty:
        return False

    distinct_count = int(_string_values(non_null).nunique(dropna=True))
    total = int(len(non_null))
    
    if distinct_count <= 1:
        return True
    
    # For small datasets, be more lenient
    # If we have <= 100 distinct values, treat as category
    if distinct_count <= 100:
        # For very small datasets (< 20 rows), distinct_count alone is enough
        if total < 20:
            return True
        # Otherwise require some repetition (< 50% unique)
        return _rate(distinct_count, total) <= 0.5
    
    # For larger distinct counts, require more repetition
    return distinct_count <= 200 and _rate(distinct_count, total) <= 0.3


def _looks_like_phone(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    return 7 <= len(digits) <= 15 and bool(re.fullmatch(r"[\d\s().+\-xX]+", value))


def _pattern_flags(non_null: pd.Series) -> dict[str, bool]:
    strings = _string_values(non_null)
    if strings.empty:
        return {}

    return {
        "mostly_numeric": _rate(int(strings.str.fullmatch(r"\d+").sum()), len(strings)) >= 0.9,
        "mostly_alphanumeric": _rate(
            int(strings.str.fullmatch(r"[A-Za-z0-9_-]+").sum()),
            len(strings),
        )
        >= 0.9,
    }


def _safe_closed_enum_values(non_null: pd.Series, semantic_type: str) -> list[str]:
    """
    Extract safe closed enum values for categories.
    Returns actual values for non-PII categories with reasonable distinct counts.
    """
    values = _canonical_category_values(non_null, semantic_type)
    if values.empty:
        return []

    counts = values.value_counts(dropna=True)
    # Preserve original order by using unique() then filtering by counts
    # This ensures related columns have synchronized indices
    unique_ordered = non_null.dropna().unique().tolist()
    allowed_values = [str(v) for v in unique_ordered if str(v) in counts.index]
    
    if len(allowed_values) > 100:  # Increased limit for richer datasets
        return []

    # Allow specific semantic types that passed validation
    if semantic_type in {"gender", "credit_card_type"}:
        if semantic_type == "gender" and set(allowed_values) <= {"f", "m"}:
            return allowed_values
        if semantic_type == "credit_card_type":
            if all(re.fullmatch(r"[A-Za-z]", value) is not None for value in allowed_values):
                return allowed_values
        return []
    
    # For other categories (like countries, regions), allow if they're non-PII
    # Check if values are reasonably short and safe (not containing obvious PII patterns)
    max_length = max(len(str(v)) for v in allowed_values) if allowed_values else 0
    if max_length > 50:  # Skip if any value is too long
        return []
    
    # Check for email patterns (PII)
    if any("@" in str(v) for v in allowed_values):
        return []
    
    # Check for phone-like patterns (PII)
    if any(sum(c.isdigit() for c in str(v)) >= 7 for v in allowed_values):
        return []
    
    return allowed_values


def _common_pattern_mask(non_null: pd.Series) -> str | None:
    """
    Detect a common pattern mask across the column values.
    Returns None if no consistent pattern is found or if the pattern is invalid.
    """
    strings = _string_values(non_null)
    if strings.empty:
        return None

    masks = strings.map(_mask_for_value)
    counts = masks.value_counts(dropna=True)
    if counts.empty:
        return None

    top_mask = str(counts.index[0])
    top_rate = _rate(int(counts.iloc[0]), len(strings))
    if top_rate < 0.75:
        return None
    if "D" not in top_mask and "A" not in top_mask and "a" not in top_mask:
        return None
    
    # Validate the mask uses only allowed characters
    if not re.fullmatch(r"[DAaX\-/ .():]+", top_mask):
        return None
    
    # Reject if mask is too long
    if len(top_mask) > 80:
        return None
    
    return top_mask


def _mask_for_value(value: str) -> str:
    """
    Generate a pattern mask for a value.
    Only includes characters that are allowed by the validator.
    """
    # Allowed special characters in pattern masks
    allowed_special = {'-', '/', ' ', '.', '(', ')', ':'}
    
    mask = []
    for character in value:
        if character.isdigit():
            mask.append("D")
        elif character.isupper():
            mask.append("A")
        elif character.islower():
            mask.append("a")
        elif character.isalnum():
            mask.append("X")
        elif character in allowed_special:
            mask.append(character)
        else:
            # For unsupported special characters, use X as generic placeholder
            mask.append("X")
    return "".join(mask)


def _rate_distribution(values: pd.Series) -> dict[str, float]:
    counts = values.value_counts(dropna=True).sort_index()
    total = counts.sum()
    if total == 0:
        return {}
    return {str(key): _rate(int(count), int(total)) for key, count in counts.items()}


def _normalize_proportions(proportions: list[float]) -> list[float]:
    if not proportions:
        return []

    rounded = [_rounded_float(proportion) for proportion in proportions]
    difference = _rounded_float(1.0 - sum(rounded))
    rounded[-1] = _rounded_float(rounded[-1] + difference)
    return rounded


def _rate(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return _rounded_float(numerator / denominator)


def _rounded_float(value: Any) -> float:
    if pd.isna(value):
        return 0.0
    return round(float(value), 4)


def _python_number(value: Any, force_int: bool = False) -> int | float:
    if force_int:
        return int(value)
    return _rounded_float(value)


def _seek_start(uploaded_file: BinaryIO | str | Path) -> None:
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
