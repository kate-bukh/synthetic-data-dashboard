from __future__ import annotations

import csv
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from synthetic_data_app.exports import export_csv, export_json
from synthetic_data_app.generator import generate_synthetic_data
from synthetic_data_app.interpreter import interpret_file
from synthetic_data_app.validators import ValidationError


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_CSV = ROOT / "examples/customers.csv"
EXAMPLE_PROFILE = ROOT / "examples/customers_profile.json"


def load_example_profile() -> dict[str, object]:
    return json.loads(EXAMPLE_PROFILE.read_text())


class WorkflowAcceptanceTests(unittest.TestCase):
    def test_profile_contains_no_raw_category_labels(self) -> None:
        profile = interpret_file(EXAMPLE_CSV, "csv")
        profile_text = json.dumps(profile)

        with EXAMPLE_CSV.open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        raw_region_labels = {row["region"] for row in rows}

        for label in raw_region_labels:
            self.assertNotIn(label, profile_text)

    def test_generator_uses_reviewed_profile_without_source_data(self) -> None:
        profile = load_example_profile()

        with patch("synthetic_data_app.interpreter.interpret_file") as interpret_file_mock:
            data = generate_synthetic_data(profile, row_count=5, seed=42, locale="en_US")

        interpret_file_mock.assert_not_called()
        self.assertEqual(len(data), 5)

    def test_same_seed_gives_same_output(self) -> None:
        profile = load_example_profile()

        first = generate_synthetic_data(profile, row_count=10, seed=101, locale="en_US")
        second = generate_synthetic_data(profile, row_count=10, seed=101, locale="en_US")

        self.assertEqual(first.to_dict(orient="records"), second.to_dict(orient="records"))

    def test_requested_row_count_is_respected(self) -> None:
        profile = load_example_profile()

        data = generate_synthetic_data(profile, row_count=7, seed=42, locale="en_US")

        self.assertEqual(len(data), 7)

    def test_csv_and_json_exports_work(self) -> None:
        profile = load_example_profile()
        data = generate_synthetic_data(profile, row_count=5, seed=42, locale="en_US")

        csv_bytes = export_csv(data)
        json_bytes = export_json(data)

        exported_csv = pd.read_csv(io.BytesIO(csv_bytes))
        exported_json = json.loads(json_bytes.decode("utf-8"))

        self.assertEqual(list(exported_csv.columns), list(data.columns))
        self.assertEqual(len(exported_csv), 5)
        self.assertIsInstance(exported_json, list)
        self.assertEqual(len(exported_json), 5)
        self.assertEqual(set(exported_json[0]), set(data.columns))

    def test_generation_is_blocked_until_profile_validation_passes(self) -> None:
        invalid_profile = load_example_profile()
        invalid_profile["privacy"]["raw_values_allowed"] = True

        with self.assertRaisesRegex(ValidationError, "raw_values_allowed"):
            generate_synthetic_data(invalid_profile, row_count=5, seed=42, locale="en_US")


if __name__ == "__main__":
    unittest.main()
