from __future__ import annotations

import json
import unittest
from pathlib import Path

from synthetic_data_app.profile_editor import apply_editor_rows, profile_to_editor_rows
from synthetic_data_app.validators import validate_profile


ROOT = Path(__file__).resolve().parents[1]


def load_profile(name: str) -> dict[str, object]:
    return json.loads((ROOT / name).read_text())


class ProfileEditorTests(unittest.TestCase):
    def test_profile_to_editor_rows_exposes_generation_controls(self) -> None:
        profile = load_profile("examples/customers_profile.json")

        rows = profile_to_editor_rows(profile)
        by_column = {row["column"]: row for row in rows}

        self.assertEqual(by_column["email"]["strategy"], "faker")
        self.assertEqual(by_column["email"]["provider"], "email")
        self.assertEqual(by_column["region"]["strategy"], "generic_category")

    def test_apply_editor_rows_updates_semantics_and_hints(self) -> None:
        profile = load_profile("examples/customers_profile.json")
        rows = profile_to_editor_rows(profile)

        for row in rows:
            if row["column"] == "region":
                row["semantic_type"] = "state_abbr"
                row["physical_type"] = "string"
                row["strategy"] = "faker"
                row["provider"] = "state_abbr"
                row["allowed_values"] = ""
            elif row["column"] == "customer_id":
                row["physical_type"] = "string"
                row["strategy"] = "pattern_mask"
                row["pattern_mask"] = "DDD-DD-DDDD"

        updated_profile = apply_editor_rows(profile, rows)

        validate_profile(updated_profile)
        by_column = {column["name"]: column for column in updated_profile["columns"]}
        self.assertEqual(by_column["region"]["semantic_type"], "state_abbr")
        self.assertEqual(by_column["region"]["generation_hint"]["provider"], "state_abbr")
        self.assertEqual(by_column["customer_id"]["generation_hint"]["strategy"], "pattern_mask")
        self.assertEqual(by_column["customer_id"]["generation_hint"]["pattern_mask"], "DDD-DD-DDDD")

    def test_apply_editor_rows_updates_closed_enum_values(self) -> None:
        profile = load_profile("examples/customers_profile.json")
        rows = profile_to_editor_rows(profile)

        for row in rows:
            if row["column"] == "region":
                row["semantic_type"] = "gender"
                row["strategy"] = "closed_enum"
                row["allowed_values"] = "m, f, x"

        updated_profile = apply_editor_rows(profile, rows)
        region = next(column for column in updated_profile["columns"] if column["name"] == "region")

        self.assertEqual(region["generation_hint"]["allowed_values"], ["m", "f", "x"])


if __name__ == "__main__":
    unittest.main()
