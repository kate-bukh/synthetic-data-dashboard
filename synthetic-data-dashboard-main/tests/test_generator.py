from __future__ import annotations

import json
import re
import unittest
import io
from datetime import date, datetime, time
from pathlib import Path

from synthetic_data_app.generator import generate_synthetic_data
from synthetic_data_app.interpreter import interpret_file
from synthetic_data_app.validators import ValidationError, validate_generated_data


ROOT = Path(__file__).resolve().parents[1]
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


def load_profile(name: str) -> dict[str, object]:
    return json.loads((ROOT / name).read_text())


class GeneratorTests(unittest.TestCase):
    def test_generates_profile_shaped_data(self) -> None:
        profile = load_profile("examples/customers_profile.json")

        data = generate_synthetic_data(profile, row_count=12, seed=123, locale="en_US")

        self.assertEqual(len(data), 12)
        self.assertEqual(list(data.columns), [column["name"] for column in profile["columns"]])
        self.assertEqual(validate_generated_data(data, profile, requested_row_count=12), [])

        self.assertEqual(len(set(data["customer_id"].tolist())), 12)
        self.assertTrue(all(isinstance(value, int) for value in data["customer_id"].tolist()))
        self.assertTrue(all("@" in value for value in data["email"].tolist()))
        self.assertTrue(
            all(value in {"category_1", "category_2", "category_3"} for value in data["region"])
        )

    def test_generation_is_deterministic_for_same_seed(self) -> None:
        profile = load_profile("examples/customers_profile.json")

        first = generate_synthetic_data(profile, row_count=12, seed=777, locale="en_US")
        second = generate_synthetic_data(profile, row_count=12, seed=777, locale="en_US")
        third = generate_synthetic_data(profile, row_count=12, seed=778, locale="en_US")

        self.assertEqual(first.to_dict(orient="records"), second.to_dict(orient="records"))
        self.assertNotEqual(first.to_dict(orient="records"), third.to_dict(orient="records"))

    def test_generator_does_not_emit_source_category_labels(self) -> None:
        profile = load_profile("examples/customers_profile.json")

        data = generate_synthetic_data(profile, row_count=12, seed=123, locale="en_US")
        output_text = data.to_json(orient="records")

        self.assertNotIn("north", output_text)
        self.assertNotIn("south", output_text)
        self.assertNotIn("west", output_text)
        self.assertNotIn("customer01@example.test", output_text)

    def test_unique_integer_range_limitation_is_reported(self) -> None:
        profile = load_profile("examples/customers_profile.json")

        with self.assertRaisesRegex(ValidationError, "unique-like"):
            generate_synthetic_data(profile, row_count=13, seed=123, locale="en_US")

    def test_generates_temporal_and_free_text_values(self) -> None:
        profile = {
            "schema_version": "1.0",
            "source": {
                "file_type": "csv",
                "sheet_name": None,
                "row_count": 4,
                "column_count": 4,
            },
            "privacy": {
                "raw_values_allowed": False,
                "contains_pii": False,
            },
            "columns": [
                {
                    "name": "event_date",
                    "physical_type": "date",
                    "semantic_type": "date",
                    "pii": False,
                    "nullable": False,
                    "unique_like": False,
                    "statistics": {
                        "null_rate": 0.0,
                        "distinct_count": 4,
                        "min": "2024-01-01",
                        "max": "2024-01-31",
                        "granularity": "day",
                    },
                    "generation_hint": {"strategy": "date_range"},
                },
                {
                    "name": "event_time",
                    "physical_type": "time",
                    "semantic_type": "time",
                    "pii": False,
                    "nullable": False,
                    "unique_like": False,
                    "statistics": {
                        "null_rate": 0.0,
                        "distinct_count": 4,
                        "min": "09:00:00",
                        "max": "17:00:00",
                        "granularity": "second",
                    },
                    "generation_hint": {"strategy": "time_range"},
                },
                {
                    "name": "event_at",
                    "physical_type": "datetime",
                    "semantic_type": "datetime",
                    "pii": False,
                    "nullable": False,
                    "unique_like": False,
                    "statistics": {
                        "null_rate": 0.0,
                        "distinct_count": 4,
                        "min": "2024-01-01T09:00:00",
                        "max": "2024-01-31T17:00:00",
                        "granularity": "second",
                    },
                    "generation_hint": {"strategy": "datetime_range"},
                },
                {
                    "name": "comment",
                    "physical_type": "string",
                    "semantic_type": "free_text",
                    "pii": False,
                    "nullable": False,
                    "unique_like": False,
                    "statistics": {
                        "null_rate": 0.0,
                        "distinct_count": 4,
                        "min_length": 30,
                        "max_length": 120,
                        "avg_length": 75.0,
                    },
                    "generation_hint": {"strategy": "free_text"},
                },
            ],
        }

        data = generate_synthetic_data(profile, row_count=4, seed=42, locale="en_US")

        self.assertEqual(validate_generated_data(data, profile, requested_row_count=4), [])
        for value in data["event_date"]:
            date.fromisoformat(value)
        for value in data["event_time"]:
            time.fromisoformat(value)
        for value in data["event_at"]:
            datetime.fromisoformat(value)
        self.assertTrue(all(isinstance(value, str) and len(value) > 20 for value in data["comment"]))

    def test_generates_structured_codes_and_domain_values_from_interpreted_profile(self) -> None:
        source = io.StringIO(
            "\n".join(
                [
                    "id,gender,birthdate,maiden_name,lname,fname,address,city,state,zip,"
                    "phone,email,cc_type,cc_number,cc_cvc",
                    "172-32-1176,m,4/21/1958,Smith,White,Johnson,10932 Bigge Rd,"
                    "Menlo Park,CA,94025,408-496-7223,jwhite@example.test,m,"
                    "5270 4267 6450 5516,123",
                    "514-14-8905,f,12/22/1944,Amaker,Borden,Ashley,4469 Sherman Street,"
                    "Goff,KS,66428,785-939-6046,aborden@example.test,v,"
                    "5370 4638 8881 3020,713",
                    "213-46-8915,f,4/21/1958,Pinson,Green,Marjorie,309 63rd St. #411,"
                    "Oakland,CA,94618,415-986-7020,mgreen@example.test,a,"
                    "4916 9766 5240 6147,258",
                ]
            )
        )
        profile = interpret_file(source, "csv")

        data = generate_synthetic_data(profile, row_count=10, seed=123, locale="en_US")

        self.assertTrue(all(re.fullmatch(r"\d{3}-\d{2}-\d{4}", value) for value in data["id"]))
        self.assertTrue(all(value in {"m", "f"} for value in data["gender"]))
        self.assertTrue(all(isinstance(value, str) and value for value in data["fname"]))
        self.assertTrue(all(isinstance(value, str) and value for value in data["lname"]))
        self.assertTrue(set(data["state"]) <= US_STATE_ABBREVIATIONS)
        self.assertTrue(all(value in {"m", "v", "a"} for value in data["cc_type"]))
        self.assertTrue(
            all(re.fullmatch(r"\d{4} \d{4} \d{4} \d{4}", value) for value in data["cc_number"])
        )


if __name__ == "__main__":
    unittest.main()
