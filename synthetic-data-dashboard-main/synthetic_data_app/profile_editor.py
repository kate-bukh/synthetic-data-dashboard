"""Utilities for rendering and parsing editable intermediate profiles."""
from __future__ import annotations

import copy
import json
from typing import Any

from synthetic_data_app.validators import ValidationError


def render_profile_text(profile: dict[str, Any]) -> str:
    """Render a profile as stable, editable JSON."""
    return json.dumps(profile, indent=2)


def parse_profile_text(profile_text: str) -> dict[str, Any]:
    """Parse profile JSON entered in the review UI."""
    try:
        parsed = json.loads(profile_text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValidationError("Profile JSON must be an object.")
    return parsed


def profile_to_editor_rows(profile: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten profile column metadata into rows for Streamlit's structured editor."""
    rows: list[dict[str, Any]] = []
    for column in profile.get("columns", []):
        generation_hint = column.get("generation_hint", {})
        rows.append(
            {
                "column": column.get("name", ""),
                "physical_type": column.get("physical_type", ""),
                "semantic_type": column.get("semantic_type", ""),
                "pii": bool(column.get("pii", False)),
                "nullable": bool(column.get("nullable", False)),
                "unique_like": bool(column.get("unique_like", False)),
                "strategy": generation_hint.get("strategy", ""),
                "provider": generation_hint.get("provider", ""),
                "pattern_mask": generation_hint.get("pattern_mask", ""),
                "allowed_values": format_allowed_values(generation_hint.get("allowed_values", [])),
            }
        )
    return rows


def apply_editor_rows(
    profile: dict[str, Any],
    editor_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Apply structured review edits back onto a profile without changing statistics."""
    updated_profile = copy.deepcopy(profile)
    columns_by_name = {column["name"]: column for column in updated_profile.get("columns", [])}

    for row in editor_rows:
        column_name = str(row.get("column", ""))
        if column_name not in columns_by_name:
            continue

        column = columns_by_name[column_name]
        original_physical_type = column.get("physical_type")
        for field in ("physical_type", "semantic_type"):
            value = _clean_string(row.get(field))
            if value:
                column[field] = value

        for field in ("pii", "nullable", "unique_like"):
            column[field] = bool(row.get(field, False))

        generation_hint = dict(column.get("generation_hint", {}))
        strategy = _clean_string(row.get("strategy"))
        if strategy:
            generation_hint["strategy"] = strategy

        _set_optional_string(generation_hint, "provider", row.get("provider"))
        _set_optional_string(generation_hint, "pattern_mask", row.get("pattern_mask"))

        allowed_values = parse_allowed_values(row.get("allowed_values", ""))
        if allowed_values:
            generation_hint["allowed_values"] = allowed_values
        else:
            generation_hint.pop("allowed_values", None)
            # If closed_enum strategy but no allowed_values, auto-switch to generic_category
            if generation_hint.get("strategy") == "closed_enum":
                generation_hint["strategy"] = "generic_category"

        column["generation_hint"] = generation_hint
        _normalize_statistics_for_editor_edits(
            column,
            original_physical_type=original_physical_type,
            allowed_values=allowed_values,
        )

    updated_profile["privacy"]["contains_pii"] = any(
        column.get("pii") is True for column in updated_profile.get("columns", [])
    )
    return updated_profile


def format_allowed_values(allowed_values: Any) -> str:
    """Render enum values as a comma-separated editor string."""
    if not isinstance(allowed_values, list):
        return ""
    return ", ".join(str(value) for value in allowed_values)


def parse_allowed_values(value: Any) -> list[str]:
    """Parse comma-separated enum values from the structured editor."""
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if value is None:
        return []
    return [item.strip() for item in str(value).split(",") if item.strip()]


def _clean_string(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _set_optional_string(target: dict[str, Any], key: str, value: Any) -> None:
    cleaned = _clean_string(value)
    if cleaned:
        target[key] = cleaned
    else:
        target.pop(key, None)


def _normalize_statistics_for_editor_edits(
    column: dict[str, Any],
    original_physical_type: Any,
    allowed_values: list[str],
) -> None:
    physical_type = column.get("physical_type")
    generation_hint = column.get("generation_hint", {})
    statistics = dict(column.get("statistics", {}))
    base_statistics = {
        "null_rate": statistics.get("null_rate", 0.0),
        "distinct_count": statistics.get("distinct_count", 0),
    }

    if physical_type != original_physical_type:
        statistics = base_statistics

    # Check allowed_values from generation_hint (not just the parameter)
    # This ensures statistics are updated even when user doesn't edit allowed_values field
    hint_allowed_values = generation_hint.get("allowed_values", [])
    if generation_hint.get("strategy") == "closed_enum" and hint_allowed_values:
        statistics["distinct_count"] = len(hint_allowed_values)
        statistics["frequency_proportions"] = [round(1 / len(hint_allowed_values), 4)] * len(hint_allowed_values)
        statistics["frequency_proportions"][-1] = round(
            1.0 - sum(statistics["frequency_proportions"][:-1]),
            4,
        )

    pattern_mask = generation_hint.get("pattern_mask")
    if generation_hint.get("strategy") == "pattern_mask" and isinstance(pattern_mask, str):
        statistics.setdefault("min_length", len(pattern_mask))
        statistics.setdefault("max_length", len(pattern_mask))
        statistics.setdefault("avg_length", float(len(pattern_mask)))

    column["statistics"] = statistics
