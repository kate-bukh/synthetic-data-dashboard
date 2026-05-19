from __future__ import annotations

import json
import unittest
from pathlib import Path

from synthetic_data_app.validators import (
    ValidationError,
    validate_generated_data,
    validate_profile,
)


ROOT = Path(__file__).resolve().parents[1]


class Table:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self.rows = rows
        self.columns = list(rows[0]) if rows else []

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, column_name: str) -> list[object]:
        return [row[column_name] for row in self.rows]


def load_profile(name: str) -> dict[str, object]:
    return json.loads((ROOT / name).read_text())


class ProfileContractTests(unittest.TestCase):
    def test_example_profile_is_valid(self) -> None:
        profile = load_profile("examples/customers_profile.json")

        self.assertEqual(validate_profile(profile), [])

    def test_category_labels_are_rejected(self) -> None:
        profile = load_profile("examples/customers_profile.json")
        category = profile["columns"][3]
        category["statistics"]["labels"] = ["North", "South", "West"]

        with self.assertRaisesRegex(ValidationError, "labels"):
            validate_profile(profile)

    def test_raw_sample_keys_are_rejected_anywhere(self) -> None:
        profile = load_profile("examples/customers_profile.json")
        profile["columns"][0]["statistics"]["sample_values"] = [1, 2, 3]

        with self.assertRaisesRegex(ValidationError, "sample_values"):
            validate_profile(profile)

    def test_pii_min_max_statistics_are_rejected(self) -> None:
        profile = load_profile("examples/customers_profile.json")
        email = profile["columns"][1]
        email["statistics"]["min"] = "a@example.com"
        email["statistics"]["max"] = "z@example.com"

        with self.assertRaisesRegex(ValidationError, "pii=true"):
            validate_profile(profile)

    def test_generated_categories_must_be_generic(self) -> None:
        profile = load_profile("examples/customers_profile.json")
        table = Table(
            [
                {
                    "customer_id": 1,
                    "email": "person@example.com",
                    "signup_date": "2024-01-01",
                    "region": "North",
                    "total_spend": 10.0,
                    "is_active": True,
                }
            ]
        )

        errors = validate_generated_data(table, profile, requested_row_count=1)

        self.assertTrue(any("generic category_N" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
