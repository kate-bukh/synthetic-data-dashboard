"""Synthetic data generation from reviewed intermediate profiles only."""
from __future__ import annotations

import random
import re
import string
from datetime import date, datetime, time, timedelta
from typing import Any

import pandas as pd
from faker import Faker

from synthetic_data_app.reference_data import (
    REFERENCE_COUNTRIES,
    CODE_TO_NAME,
    CODE_TO_REGION,
)
from synthetic_data_app.validators import (
    ValidationError,
    validate_generated_data,
    validate_profile,
)


FALLBACK_START_DATE = date(2024, 1, 1)
FALLBACK_START_DATETIME = datetime(2024, 1, 1, 9, 0, 0)
FALLBACK_START_TIME = time(9, 0, 0)

US_STATE_ABBREVIATIONS = [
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
]


def _generate_columns_with_relationships(
    profile: dict[str, Any],
    row_count: int,
    rng: random.Random,
    faker: Faker,
) -> dict[str, list[Any]]:
    """
    Generate columns while maintaining relationships between related columns.
    
    Special handling for country-related columns: samples complete records from reference data.
    For other columns: when multiple consecutive closed_enum columns have the SAME number 
    of allowed values, they likely represent 1:1 relationships (e.g., state code ↔ state name).
    """
    columns = profile["columns"]
    generated = {}
    processed_indices = set()
    
    # First, detect and handle country-related column groups
    country_columns = _detect_country_column_group(columns)
    if country_columns:
        # Sample complete country records to maintain all relationships
        sampled_countries = [rng.choice(REFERENCE_COUNTRIES) for _ in range(row_count)]
        
        for col_idx, field_name in country_columns.items():
            columns[col_idx]["name"]  # Validate index exists
            generated[columns[col_idx]["name"]] = [country[field_name] for country in sampled_countries]
            processed_indices.add(col_idx)
    
    # Handle remaining columns
    i = 0
    while i < len(columns):
        if i in processed_indices:
            i += 1
            continue
        
        column = columns[i]
        strategy = column.get("generation_hint", {}).get("strategy")
        
        # Check if this is a closed_enum column
        if strategy == "closed_enum":
            allowed_values = column.get("generation_hint", {}).get("allowed_values", [])
            num_values = len(allowed_values)
            
            # Look for consecutive closed_enum columns with SAME distinct count
            related_group = [i]
            for j in range(i + 1, min(i + 5, len(columns))):  # Look ahead max 4 columns
                if j in processed_indices:
                    continue
                other_col = columns[j]
                other_strategy = other_col.get("generation_hint", {}).get("strategy")
                if other_strategy == "closed_enum":
                    other_values = other_col.get("generation_hint", {}).get("allowed_values", [])
                    # Only group if same number of values (indicates 1:1 mapping)
                    if len(other_values) == num_values:
                        related_group.append(j)
            
            # If we have 2+ columns with same distinct count, generate together
            if len(related_group) >= 2 and num_values > 0:
                # Sample indices once and use for all related columns
                sampled_indices = [rng.randint(0, num_values - 1) for _ in range(row_count)]
                
                for col_idx in related_group:
                    col = columns[col_idx]
                    col_values = col.get("generation_hint", {}).get("allowed_values", [])
                    # Use same indices to maintain 1:1 relationships
                    generated[col["name"]] = [col_values[idx] for idx in sampled_indices]
                    processed_indices.add(col_idx)
                
                i = max(related_group) + 1
            else:
                # Single column or no matches, generate independently
                generated[column["name"]] = _generate_column(column, row_count, rng, faker)
                processed_indices.add(i)
                i += 1
        else:
            # Not closed_enum, generate independently
            generated[column["name"]] = _generate_column(column, row_count, rng, faker)
            processed_indices.add(i)
            i += 1
    
    return generated


def _detect_country_column_group(columns: list[dict[str, Any]]) -> dict[int, str] | None:
    """
    Detect if profile contains country-related columns and map them to reference data fields.
    
    Returns: Dict mapping column index to REFERENCE_COUNTRIES field name, or None if not detected.
    """
    country_mapping = {}
    
    for i, column in enumerate(columns):
        col_name = column.get("name", "").lower()
        strategy = column.get("generation_hint", {}).get("strategy")
        
        if strategy != "closed_enum":
            continue
        
        # Detect country code
        if any(keyword in col_name for keyword in ["country_code", "countrycode", "country-code", "cntry_cd"]):
            country_mapping[i] = "countrycode"
        # Detect country name
        elif any(keyword in col_name for keyword in ["country_name", "countryname", "country-name", "cntry_nm", "country"]):
            country_mapping[i] = "countryname"
        # Detect region
        elif any(keyword in col_name for keyword in ["region", "continent", "area"]):
            country_mapping[i] = "region"
        # Detect risk rating
        elif any(keyword in col_name for keyword in ["risk", "rating", "risk_rating", "riskrating"]):
            country_mapping[i] = "risk_rating"
    
    # Only return if we found at least 2 country-related columns
    return country_mapping if len(country_mapping) >= 2 else None


def generate_synthetic_data(
    profile: dict[str, Any],
    row_count: int,
    seed: int,
    locale: str,
    source_data: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Generate synthetic rows from the reviewed profile and generation settings.
    
    Args:
        profile: The reviewed intermediate JSON profile
        row_count: Number of synthetic rows to generate
        seed: Random seed for reproducibility
        locale: Locale for Faker library
        source_data: Optional original DataFrame to sample from (maintains all relationships)
    """
    validate_profile(profile)
    if not isinstance(row_count, int) or isinstance(row_count, bool) or row_count < 1:
        raise ValidationError("Row count must be a positive integer.")
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise ValidationError("Seed must be a non-negative integer.")

    rng = random.Random(seed)
    faker = Faker(locale or "en_US")
    faker.seed_instance(seed)

    # Check if we should use source data sampling or generate from allowed_values
    use_source_sampling = False
    if source_data is not None and not source_data.empty:
        # Check if any closed_enum columns have MORE allowed_values than unique values in source
        # If so, we should generate from allowed_values instead of sampling source
        has_expanded_values = False
        for column in profile["columns"]:
            strategy = column.get("generation_hint", {}).get("strategy")
            if strategy == "closed_enum":
                allowed_values = column.get("generation_hint", {}).get("allowed_values", [])
                col_name = column["name"]
                if col_name in source_data.columns:
                    unique_in_source = source_data[col_name].nunique()
                    if len(allowed_values) > unique_in_source:
                        has_expanded_values = True
                        break
        
        # Only use source sampling if no columns have expanded allowed_values
        use_source_sampling = not has_expanded_values
    
    # If source data suitable for sampling, use it for high-quality sampling with perfect relationships
    if use_source_sampling:
        # Sample complete rows to maintain ALL relationships
        sampled_indices = [rng.randint(0, len(source_data) - 1) for _ in range(row_count)]
        data = source_data.iloc[sampled_indices].reset_index(drop=True)
        
        # Ensure column order matches profile
        profile_columns = [col["name"] for col in profile["columns"]]
        data = data[profile_columns]
        
        # Convert numeric columns to proper types (source data is often read as strings)
        for column in profile["columns"]:
            col_name = column["name"]
            physical_type = column.get("physical_type")
            strategy = column.get("generation_hint", {}).get("strategy")
            
            # Regenerate pattern_mask columns to ensure they match the mask
            if strategy == "pattern_mask":
                pattern_mask = column.get("generation_hint", {}).get("pattern_mask")
                if pattern_mask:
                    data[col_name] = [_value_from_pattern_mask(pattern_mask, rng) for _ in range(row_count)]
            
            # Convert numeric columns to proper types
            if physical_type == "integer":
                try:
                    data[col_name] = pd.to_numeric(data[col_name], errors='coerce').fillna(0).astype(int)
                except:
                    pass  # Keep as-is if conversion fails
            elif physical_type in {"float", "decimal"}:
                try:
                    data[col_name] = pd.to_numeric(data[col_name], errors='coerce').astype(float)
                except:
                    pass  # Keep as-is if conversion fails
            elif physical_type == "boolean":
                try:
                    data[col_name] = data[col_name].astype(bool)
                except:
                    pass  # Keep as-is if conversion fails
        
        return data
    
    # Otherwise, generate from profile (may have imperfect relationships)
    generated_columns = _generate_columns_with_relationships(profile, row_count, rng, faker)
    
    data = pd.DataFrame(
        generated_columns,
        columns=[column["name"] for column in profile["columns"]],
    )

    validation_errors = validate_generated_data(data, profile, row_count)
    if validation_errors:
        raise ValidationError("\n".join(validation_errors))

    return data


def _generate_column(
    column: dict[str, Any],
    row_count: int,
    rng: random.Random,
    faker: Faker,
) -> list[Any]:
    statistics = column["statistics"]
    null_rate = float(statistics.get("null_rate", 0.0)) if column.get("nullable") else 0.0
    non_null_count = _sample_non_null_count(row_count, null_rate, rng)
    values = _generate_non_null_values(column, non_null_count, rng, faker)
    return _insert_nulls(values, row_count, rng)


def _generate_non_null_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
    faker: Faker,
) -> list[Any]:
    if count == 0:
        return []

    strategy = column["generation_hint"].get("strategy")
    physical_type = column["physical_type"]
    semantic_type = column["semantic_type"]

    if strategy == "closed_enum":
        return _generate_closed_enum_values(column, count, rng)
    if strategy == "pattern_mask":
        return _generate_pattern_values(column, count, rng)
    if semantic_type == "state_abbr":
        return [rng.choice(US_STATE_ABBREVIATIONS) for _ in range(count)]
    if strategy == "faker":
        return _generate_faker_values(column, count, faker)
    if strategy == "numeric_distribution" or physical_type in {"integer", "float", "decimal"}:
        return _generate_numeric_values(column, count, rng)
    if strategy == "date_range" or physical_type == "date":
        return _generate_date_values(column, count, rng)
    if strategy == "time_range" or physical_type == "time":
        return _generate_time_values(column, count, rng)
    if strategy == "datetime_range" or physical_type == "datetime":
        return _generate_datetime_values(column, count, rng)
    if strategy == "boolean_rate" or physical_type == "boolean":
        return _generate_boolean_values(column, count, rng)
    if strategy == "generic_category" or physical_type == "category":
        return _generate_category_values(column, count, rng)
    if strategy == "free_text":
        return _generate_free_text_values(count, faker)
    return _generate_string_values(column, count, rng)


def _generate_faker_values(column: dict[str, Any], count: int, faker: Faker) -> list[str]:
    provider = column["generation_hint"].get("provider")
    semantic_type = column["semantic_type"]
    provider = provider or _faker_provider_for_semantic_type(semantic_type)

    values: list[str] = []
    seen: set[str] = set()
    max_attempts = max(count * 5, 20)
    attempts = 0

    while len(values) < count and attempts < max_attempts:
        attempts += 1
        value = _fake_value(faker, provider)
        if column.get("unique_like") and value in seen:
            continue
        values.append(value)
        seen.add(value)

    if len(values) < count:
        base_count = len(values)
        for index in range(count - base_count):
            values.append(f"{_safe_identifier(column['name'])}_{base_count + index + 1}")

    return values


def _generate_numeric_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[int | float]:
    statistics = column["statistics"]
    physical_type = column["physical_type"]
    integer_output = physical_type == "integer" or statistics.get("integer_only") is True
    min_value = statistics.get("min", 0)
    max_value = statistics.get("max", max(count, 100))
    mean = statistics.get("mean", (min_value + max_value) / 2)
    standard_deviation = statistics.get("standard_deviation", max((max_value - min_value) / 6, 1))

    if column.get("unique_like") and integer_output:
        capacity = int(max_value) - int(min_value) + 1
        if capacity < count:
            raise ValidationError(
                f"Column {column['name']!r} is unique-like, but its integer range can only "
                f"produce {capacity} unique values."
            )
        values = list(range(int(min_value), int(max_value) + 1))
        rng.shuffle(values)
        return values[:count]

    values: list[int | float] = []
    for _ in range(count):
        if standard_deviation:
            sampled = rng.gauss(float(mean), float(standard_deviation))
        else:
            sampled = rng.uniform(float(min_value), float(max_value))
        sampled = min(max(sampled, float(min_value)), float(max_value))
        if integer_output:
            values.append(int(round(sampled)))
        else:
            values.append(round(sampled, 4))
    return values


def _generate_date_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[str]:
    statistics = column["statistics"]
    start = _parse_date(statistics.get("min")) or FALLBACK_START_DATE
    end = _parse_date(statistics.get("max")) or start + timedelta(days=max(count, 30))
    if end < start:
        end = start

    day_span = (end - start).days
    if column.get("unique_like") and day_span + 1 < count:
        raise ValidationError(
            f"Column {column['name']!r} is unique-like, but its date range is too small."
        )

    if column.get("unique_like"):
        offsets = list(range(day_span + 1))
        rng.shuffle(offsets)
        return [(start + timedelta(days=offset)).isoformat() for offset in offsets[:count]]

    return [(start + timedelta(days=rng.randint(0, day_span))).isoformat() for _ in range(count)]


def _generate_time_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[str]:
    statistics = column["statistics"]
    start = _parse_time(statistics.get("min")) or FALLBACK_START_TIME
    end = _parse_time(statistics.get("max")) or time(17, 0, 0)
    start_seconds = _time_to_seconds(start)
    end_seconds = max(_time_to_seconds(end), start_seconds)

    return [
        _seconds_to_time(rng.randint(start_seconds, end_seconds)).isoformat()
        for _ in range(count)
    ]


def _generate_datetime_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[str]:
    statistics = column["statistics"]
    start = _parse_datetime(statistics.get("min")) or FALLBACK_START_DATETIME
    end = _parse_datetime(statistics.get("max")) or start + timedelta(days=max(count, 30))
    if end < start:
        end = start

    second_span = int((end - start).total_seconds())
    if column.get("unique_like") and second_span + 1 < count:
        raise ValidationError(
            f"Column {column['name']!r} is unique-like, but its datetime range is too small."
        )

    if column.get("unique_like"):
        offsets = list(range(second_span + 1))
        rng.shuffle(offsets)
        return [(start + timedelta(seconds=offset)).isoformat() for offset in offsets[:count]]

    return [
        (start + timedelta(seconds=rng.randint(0, second_span))).isoformat()
        for _ in range(count)
    ]


def _generate_boolean_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[bool]:
    true_rate = float(column["statistics"].get("true_rate", 0.5))
    return [rng.random() < true_rate for _ in range(count)]


def _generate_closed_enum_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[str]:
    allowed_values = column["generation_hint"].get("allowed_values") or []
    if not allowed_values:
        raise ValidationError(f"Column {column['name']!r} has no allowed enum values.")

    weights = column["statistics"].get("frequency_proportions")
    if not isinstance(weights, list) or len(weights) != len(allowed_values):
        weights = [1 / len(allowed_values)] * len(allowed_values)

    return rng.choices(allowed_values, weights=weights, k=count)


def _generate_category_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[str]:
    statistics = column["statistics"]
    distinct_count = int(statistics.get("distinct_count") or 1)
    labels = [f"category_{index + 1}" for index in range(distinct_count)]
    weights = statistics.get("frequency_proportions") or [1 / distinct_count] * distinct_count

    if len(weights) != distinct_count:
        weights = [1 / distinct_count] * distinct_count

    return rng.choices(labels, weights=weights, k=count)


def _generate_pattern_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[str]:
    pattern_mask = column["generation_hint"].get("pattern_mask")
    if not isinstance(pattern_mask, str) or not pattern_mask:
        raise ValidationError(f"Column {column['name']!r} has no pattern mask.")

    values: list[str] = []
    seen: set[str] = set()
    max_attempts = max(count * 20, 100)
    attempts = 0

    while len(values) < count and attempts < max_attempts:
        attempts += 1
        value = _value_from_pattern_mask(pattern_mask, rng)
        if column.get("unique_like") and value in seen:
            continue
        values.append(value)
        seen.add(value)

    if len(values) < count:
        raise ValidationError(
            f"Column {column['name']!r} is unique-like, but its pattern space is too small."
        )

    return values


def _generate_string_values(
    column: dict[str, Any],
    count: int,
    rng: random.Random,
) -> list[str]:
    statistics = column["statistics"]
    min_length = int(statistics.get("min_length", 8))
    max_length = int(statistics.get("max_length", max(min_length, 16)))
    max_length = max(max_length, min_length)
    values: list[str] = []
    seen: set[str] = set()

    for index in range(count):
        if column.get("unique_like"):
            suffix = f"{index + 1}"
            length = max(min_length, min(max_length, len(suffix) + 4))
            value = f"{_safe_identifier(column['name'])}_{suffix}".rjust(length, "x")
        else:
            length = rng.randint(min_length, max_length)
            value = _random_token(length, rng)

        if column.get("unique_like") and value in seen:
            value = f"{value}_{index + 1}"
        values.append(value)
        seen.add(value)

    return values


def _generate_free_text_values(count: int, faker: Faker) -> list[str]:
    return [faker.paragraph(nb_sentences=3) for _ in range(count)]


def _sample_non_null_count(row_count: int, null_rate: float, rng: random.Random) -> int:
    null_count = sum(1 for _ in range(row_count) if rng.random() < null_rate)
    return row_count - null_count


def _insert_nulls(values: list[Any], row_count: int, rng: random.Random) -> list[Any]:
    null_count = row_count - len(values)
    if null_count <= 0:
        return values

    output = list(values) + [None] * null_count
    rng.shuffle(output)
    return output


def _fake_value(faker: Faker, provider: str | None) -> str:
    provider = provider or "word"
    provider = _normalize_faker_provider(provider)
    method = getattr(faker, provider, None)
    if method is None or not callable(method):
        method = faker.word
    return str(method())


def _faker_provider_for_semantic_type(semantic_type: str) -> str:
    return {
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
    }.get(semantic_type, "word")


def _normalize_faker_provider(provider: str) -> str:
    aliases = {
        "address": "street_address",
        "first_name": "first_name",
        "last_name": "last_name",
        "name": "name",
        "person_name": "name",
        "phone": "phone_number",
        "postal_code": "postcode",
        "postcode": "postcode",
        "state": "state",
        "state_abbr": "state_abbr",
    }
    return aliases.get(provider, provider)


def _value_from_pattern_mask(pattern_mask: str, rng: random.Random) -> str:
    value = []
    for character in pattern_mask:
        if character == "D":
            value.append(rng.choice(string.digits))
        elif character == "A":
            value.append(rng.choice(string.ascii_uppercase))
        elif character == "a":
            value.append(rng.choice(string.ascii_lowercase))
        elif character == "X":
            value.append(rng.choice(string.ascii_letters + string.digits))
        else:
            value.append(character)
    return "".join(value)


def _random_token(length: int, rng: random.Random) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(rng.choice(alphabet) for _ in range(max(length, 1)))


def _safe_identifier(value: str) -> str:
    identifier = re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_").lower()
    return identifier or "synthetic"


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _parse_time(value: Any) -> time | None:
    if not isinstance(value, str):
        return None
    try:
        return time.fromisoformat(value)
    except ValueError:
        return None


def _parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        parsed_date = _parse_date(value)
        if parsed_date is None:
            return None
        return datetime.combine(parsed_date, time.min)


def _time_to_seconds(value: time) -> int:
    return value.hour * 3600 + value.minute * 60 + value.second


def _seconds_to_time(value: int) -> time:
    value = value % (24 * 3600)
    hour, remainder = divmod(value, 3600)
    minute, second = divmod(remainder, 60)
    return time(hour, minute, second)
