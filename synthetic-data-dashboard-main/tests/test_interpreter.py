from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from synthetic_data_app.interpreter import (
    interpret_file,
    list_excel_sheets,
    reprofile_reviewed_profile,
)
from synthetic_data_app.profile_editor import render_profile_text
from synthetic_data_app.validators import ValidationError, validate_profile


ROOT = Path(__file__).resolve().parents[1]


class InterpreterTests(unittest.TestCase):
    def test_interprets_customer_csv_profile(self) -> None:
        profile = interpret_file(ROOT / "examples/customers.csv", "csv")

        validate_profile(profile)
        self.assertEqual(profile["schema_version"], "1.0")
        self.assertEqual(profile["source"]["file_type"], "csv")
        self.assertEqual(profile["source"]["sheet_name"], None)
        self.assertEqual(profile["source"]["row_count"], 12)
        self.assertEqual(profile["source"]["column_count"], 6)

        columns = {column["name"]: column for column in profile["columns"]}
        self.assertEqual(list(columns), [
            "customer_id",
            "email",
            "signup_date",
            "region",
            "total_spend",
            "is_active",
        ])

        self.assertEqual(columns["customer_id"]["physical_type"], "integer")
        self.assertEqual(columns["customer_id"]["semantic_type"], "identifier")
        self.assertTrue(columns["customer_id"]["unique_like"])
        self.assertFalse(columns["customer_id"]["pii"])

        self.assertEqual(columns["email"]["physical_type"], "string")
        self.assertEqual(columns["email"]["semantic_type"], "email")
        self.assertTrue(columns["email"]["pii"])
        self.assertEqual(columns["email"]["generation_hint"]["strategy"], "faker")

        self.assertEqual(columns["signup_date"]["physical_type"], "date")
        self.assertEqual(columns["region"]["physical_type"], "category")
        self.assertEqual(columns["region"]["generation_hint"]["strategy"], "generic_category")
        self.assertEqual(columns["region"]["statistics"]["distinct_count"], 3)
        self.assertAlmostEqual(
            sum(columns["region"]["statistics"]["frequency_proportions"]),
            1.0,
            places=4,
        )

        self.assertEqual(columns["total_spend"]["physical_type"], "float")
        self.assertEqual(columns["total_spend"]["semantic_type"], "currency")
        self.assertEqual(columns["is_active"]["physical_type"], "boolean")
        self.assertEqual(columns["is_active"]["statistics"]["true_rate"], 0.75)

    def test_profile_does_not_include_copied_source_values(self) -> None:
        profile = interpret_file(ROOT / "examples/customers.csv", "csv")

        profile_text = json.dumps(profile)

        self.assertNotIn("north", profile_text)
        self.assertNotIn("south", profile_text)
        self.assertNotIn("west", profile_text)
        self.assertNotIn("customer01@example.test", profile_text)

    def test_interprets_selected_excel_sheet(self) -> None:
        source = pd.read_csv(ROOT / "examples/customers.csv")
        decoy = pd.DataFrame({"ignored": [1, 2, 3]})

        with tempfile.NamedTemporaryFile(suffix=".xlsx") as workbook:
            with pd.ExcelWriter(workbook.name) as writer:
                decoy.to_excel(writer, sheet_name="decoy", index=False)
                source.to_excel(writer, sheet_name="customers", index=False)

            profile = interpret_file(workbook.name, "excel", sheet_name="customers")

        validate_profile(profile)
        self.assertEqual(profile["source"]["file_type"], "excel")
        self.assertEqual(profile["source"]["sheet_name"], "customers")
        self.assertEqual(profile["source"]["row_count"], 12)
        self.assertEqual(profile["columns"][0]["name"], "customer_id")

    def test_lists_excel_sheets(self) -> None:
        source = pd.read_csv(ROOT / "examples/customers.csv")

        with tempfile.NamedTemporaryFile(suffix=".xlsx") as workbook:
            with pd.ExcelWriter(workbook.name) as writer:
                source.to_excel(writer, sheet_name="customers", index=False)
                source.to_excel(writer, sheet_name="backup", index=False)

            self.assertEqual(list_excel_sheets(workbook.name), ["customers", "backup"])

    def test_interprets_structured_codes_and_domain_columns(self) -> None:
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
        columns = {column["name"]: column for column in profile["columns"]}

        self.assertEqual(columns["id"]["generation_hint"]["pattern_mask"], "DDD-DD-DDDD")
        self.assertEqual(columns["gender"]["semantic_type"], "gender")
        self.assertEqual(columns["gender"]["generation_hint"]["strategy"], "closed_enum")
        self.assertEqual(set(columns["gender"]["generation_hint"]["allowed_values"]), {"m", "f"})
        self.assertEqual(columns["fname"]["semantic_type"], "first_name")
        self.assertEqual(columns["lname"]["semantic_type"], "last_name")
        self.assertEqual(columns["state"]["semantic_type"], "state_abbr")
        self.assertEqual(columns["state"]["generation_hint"], {"strategy": "faker", "provider": "state_abbr"})
        self.assertEqual(columns["cc_type"]["semantic_type"], "credit_card_type")
        self.assertEqual(columns["cc_type"]["generation_hint"]["strategy"], "closed_enum")
        self.assertEqual(columns["cc_number"]["semantic_type"], "credit_card_number")
        self.assertEqual(
            columns["cc_number"]["generation_hint"]["pattern_mask"],
            "DDDD DDDD DDDD DDDD",
        )

    def test_reprofiles_reviewed_numeric_type_from_source_data(self) -> None:
        source = io.StringIO("description\n10.5\n20.25\n5.0\n")
        profile = interpret_file(source, "csv")
        column = profile["columns"][0]
        self.assertEqual(column["physical_type"], "string")

        column["physical_type"] = "float"
        column["semantic_type"] = "currency"
        column["generation_hint"] = {"strategy": "numeric_distribution"}

        refreshed_profile, warnings = reprofile_reviewed_profile(source, "csv", profile)

        validate_profile(refreshed_profile)
        self.assertEqual(warnings, [])
        refreshed_column = refreshed_profile["columns"][0]
        self.assertEqual(refreshed_column["statistics"]["min"], 5.0)
        self.assertEqual(refreshed_column["statistics"]["max"], 20.25)
        self.assertEqual(refreshed_column["statistics"]["distinct_count"], 3)
        refreshed_json = json.loads(render_profile_text(refreshed_profile))
        refreshed_json_column = refreshed_json["columns"][0]
        self.assertEqual(refreshed_json_column["physical_type"], "float")
        self.assertEqual(refreshed_json_column["statistics"]["max"], 20.25)

    def test_reprofiles_reviewed_category_type_from_source_data(self) -> None:
        source = io.StringIO("notes\nalpha\nbeta\nalpha\n")
        profile = interpret_file(source, "csv")
        column = profile["columns"][0]
        self.assertEqual(column["physical_type"], "string")

        column["physical_type"] = "category"
        column["generation_hint"] = {"strategy": "generic_category"}

        refreshed_profile, warnings = reprofile_reviewed_profile(source, "csv", profile)

        validate_profile(refreshed_profile)
        self.assertEqual(warnings, [])
        refreshed_column = refreshed_profile["columns"][0]
        self.assertEqual(refreshed_column["statistics"]["distinct_count"], 2)
        self.assertEqual(refreshed_column["statistics"]["frequency_proportions"], [0.6667, 0.3333])

    def test_reprofile_warns_when_reviewed_type_only_partly_parses(self) -> None:
        source = io.StringIO("description\n10\nnot numeric\n20\n")
        profile = interpret_file(source, "csv")
        column = profile["columns"][0]
        column["physical_type"] = "float"
        column["generation_hint"] = {"strategy": "numeric_distribution"}

        refreshed_profile, warnings = reprofile_reviewed_profile(source, "csv", profile)

        validate_profile(refreshed_profile)
        self.assertEqual(len(warnings), 1)
        self.assertIn("description", warnings[0])
        self.assertEqual(refreshed_profile["columns"][0]["statistics"]["min"], 10.0)

    def test_reprofile_rejects_incompatible_reviewed_type(self) -> None:
        source = io.StringIO("description\none\ntwo\n")
        profile = interpret_file(source, "csv")
        column = profile["columns"][0]
        column["physical_type"] = "integer"
        column["generation_hint"] = {"strategy": "numeric_distribution"}

        with self.assertRaises(ValidationError):
            reprofile_reviewed_profile(source, "csv", profile)


if __name__ == "__main__":
    unittest.main()
