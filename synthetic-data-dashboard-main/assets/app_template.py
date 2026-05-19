"""
Streamlit shell for the v1 synthetic data dashboard.

Run with: streamlit run app.py

This template reflects the three-skill workflow:
1. Upload CSV or Excel.
2. Interpret the file into an intermediate JSON profile.
3. Let the user review and confirm the profile.
4. Generate synthetic data from the reviewed profile only.
5. Preview and download CSV or JSON.
"""
from __future__ import annotations

import json
import random
from typing import Any

import pandas as pd
import streamlit as st

# Wire these to the application modules when implementing the app.
# from synthetic_data_app.interpreter import interpret_file
# from synthetic_data_app.generator import generate_synthetic_data
# from synthetic_data_app.exports import export_csv, export_json
# from synthetic_data_app.validation import validate_profile, validate_generated_data


def _placeholder_profile(file_name: str, file_type: str, sheet_name: str | None = None) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "source": {
            "file_type": file_type,
            "sheet_name": sheet_name,
            "row_count": 0,
            "column_count": 0,
        },
        "privacy": {
            "raw_values_allowed": False,
            "contains_pii": False,
        },
        "columns": [],
        "notes": [
            f"Replace this placeholder by interpreting {file_name}.",
            "The profile must not contain raw values, sample rows, hashes, or copied category labels.",
        ],
    }


st.set_page_config(page_title="Synthetic Data Studio", layout="wide")

st.title("Synthetic Data Studio")

with st.sidebar:
    st.header("Input")
    uploaded_file = st.file_uploader(
        "Source file",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=False,
    )

    sheet_name = None
    if uploaded_file and uploaded_file.name.lower().endswith((".xlsx", ".xls")):
        sheet_name = st.text_input("Excel sheet name", value="")
        sheet_name = sheet_name or None

    st.header("Generation")
    row_count = st.number_input("Synthetic rows", min_value=1, max_value=1_000_000, value=1_000, step=100)
    locale = st.selectbox("Locale", ["en_US", "en_GB", "uk_UA", "de_DE", "fr_FR", "pl_PL"], index=0)

    seed_col, random_col = st.columns([3, 1])
    seed = seed_col.number_input("Seed", min_value=0, max_value=2**31 - 1, value=42)
    if random_col.button("Random", help="Randomize seed"):
        st.session_state["seed"] = random.randint(0, 2**31 - 1)
        st.rerun()

tab_upload, tab_review, tab_generate, tab_download = st.tabs(
    ["Upload", "Review profile", "Generate", "Download"]
)

with tab_upload:
    st.subheader("Upload and interpret")
    st.caption("V1 accepts CSV and Excel files. The interpreter is the only stage that reads the source file.")

    if uploaded_file:
        file_type = "excel" if uploaded_file.name.lower().endswith((".xlsx", ".xls")) else "csv"
        st.success(f"Ready to interpret {uploaded_file.name}")

        if st.button("Interpret file"):
            # Replace this placeholder with interpret_file(uploaded_file, file_type, sheet_name).
            st.session_state["profile"] = _placeholder_profile(uploaded_file.name, file_type, sheet_name)
            st.session_state["profile_confirmed"] = False
            st.session_state.pop("synthetic_data", None)
            st.rerun()
    else:
        st.info("Upload a CSV or Excel file to begin.")

with tab_review:
    st.subheader("Review intermediate JSON profile")

    profile = st.session_state.get("profile")
    if not profile:
        st.info("Interpret a file first.")
    else:
        profile_text = st.text_area(
            "Editable profile JSON",
            value=json.dumps(profile, indent=2),
            height=420,
        )

        review_col, confirm_col = st.columns([1, 1])
        if review_col.button("Validate profile"):
            try:
                st.session_state["profile"] = json.loads(profile_text)
                st.success("Profile JSON is valid.")
            except json.JSONDecodeError as exc:
                st.error(f"Invalid JSON: {exc}")

        if confirm_col.button("Confirm profile"):
            try:
                st.session_state["profile"] = json.loads(profile_text)
                st.session_state["profile_confirmed"] = True
                st.success("Profile confirmed. Generation is unlocked.")
            except json.JSONDecodeError as exc:
                st.error(f"Invalid JSON: {exc}")

with tab_generate:
    st.subheader("Generate synthetic data")

    if not st.session_state.get("profile_confirmed"):
        st.warning("Confirm the intermediate JSON profile before generating synthetic data.")
    elif st.button("Generate synthetic data"):
        # Replace this placeholder with generate_synthetic_data(profile, row_count, seed, locale).
        st.session_state["synthetic_data"] = pd.DataFrame(
            {
                "synthetic_column": [f"value_{i + 1}" for i in range(min(row_count, 10))],
            }
        )
        st.success("Synthetic data generated.")

    synthetic_data = st.session_state.get("synthetic_data")
    if synthetic_data is not None:
        st.dataframe(synthetic_data.head(50), use_container_width=True)

with tab_download:
    st.subheader("Download synthetic data")

    synthetic_data = st.session_state.get("synthetic_data")
    if synthetic_data is None:
        st.info("Generate synthetic data before downloading.")
    else:
        output_format = st.radio("Format", ["CSV", "JSON"], horizontal=True)
        if output_format == "CSV":
            data = synthetic_data.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download CSV",
                data=data,
                file_name="synthetic_data.csv",
                mime="text/csv",
            )
        else:
            data = synthetic_data.to_json(orient="records", indent=2).encode("utf-8")
            st.download_button(
                "Download JSON",
                data=data,
                file_name="synthetic_data.json",
                mime="application/json",
            )
