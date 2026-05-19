"""
Streamlit app for the v1 synthetic data dashboard.

Run with:
    streamlit run app.py
"""
from __future__ import annotations

import random
from typing import Any

import streamlit as st

from synthetic_data_app.exports import export_csv, export_json
from synthetic_data_app.generator import generate_synthetic_data
from synthetic_data_app.interpreter import (
    interpret_file,
    list_excel_sheets,
    reprofile_reviewed_profile,
)
from synthetic_data_app.profile_editor import (
    apply_editor_rows,
    parse_profile_text,
    profile_to_editor_rows,
    render_profile_text,
)
from synthetic_data_app.profile_schema import (
    ALLOWED_GENERATION_STRATEGIES,
    ALLOWED_PHYSICAL_TYPES,
    RECOMMENDED_SEMANTIC_TYPES,
)
from synthetic_data_app.validators import (
    ValidationError,
    validate_generated_data,
    validate_profile,
)


LOCALES = ["en_US", "en_GB", "uk_UA", "de_DE", "fr_FR", "pl_PL"]


def _uploaded_file_key(uploaded_file: Any) -> str | None:
    if uploaded_file is None:
        return None
    size = getattr(uploaded_file, "size", None)
    return f"{uploaded_file.name}:{size}"


def _initialize_state() -> None:
    st.session_state.setdefault("seed", 42)
    st.session_state.setdefault("profile_confirmed", False)
    st.session_state.setdefault("profile_text", "")
    st.session_state.setdefault("profile_editor_version", 0)
    st.session_state.setdefault("generation_validation_errors", [])
    st.session_state.setdefault("profile_reprofile_warnings", [])
    pending_profile_text = st.session_state.pop("_pending_profile_text", None)
    if pending_profile_text is not None:
        st.session_state["profile_text"] = pending_profile_text


def _reset_generated_state() -> None:
    st.session_state["profile_confirmed"] = False
    st.session_state.pop("synthetic_data", None)
    st.session_state["generation_validation_errors"] = []


def _reset_workflow_state() -> None:
    st.session_state.pop("profile", None)
    st.session_state["profile_text"] = ""
    st.session_state["profile_reprofile_warnings"] = []
    _reset_generated_state()


def _mark_profile_dirty() -> None:
    st.session_state["profile_confirmed"] = False
    st.session_state.pop("synthetic_data", None)
    st.session_state["generation_validation_errors"] = []
    st.session_state["profile_reprofile_warnings"] = []


def _store_profile_state(
    profile: dict[str, Any],
    reprofile_warnings: list[str] | None = None,
    update_profile_text: bool = True,
) -> None:
    st.session_state["profile"] = profile
    rendered_profile = render_profile_text(profile)
    if update_profile_text:
        st.session_state["profile_text"] = rendered_profile
    else:
        st.session_state["_pending_profile_text"] = rendered_profile
    st.session_state["profile_editor_version"] += 1
    st.session_state["profile_reprofile_warnings"] = reprofile_warnings or []
    _reset_generated_state()


def _store_profile(profile: dict[str, Any], update_profile_text: bool = True) -> None:
    _store_profile_state(profile, update_profile_text=update_profile_text)


def _profile_summary(profile: dict[str, Any]) -> tuple[int, int, int]:
    columns = profile.get("columns", [])
    pii_columns = sum(1 for column in columns if column.get("pii") is True)
    row_count = int(profile.get("source", {}).get("row_count", 0))
    return row_count, len(columns), pii_columns


def _apply_structured_profile_edits(
    editor_rows: Any,
    uploaded_file: Any,
    file_type: str | None,
    sheet_name: str | None,
) -> dict[str, Any]:
    profile = st.session_state.get("profile")
    if not profile:
        raise ValidationError("Interpret a file before editing the profile.")
    if uploaded_file is None or file_type is None:
        raise ValidationError("The original source file is required to refresh profile statistics.")

    if hasattr(editor_rows, "to_dict"):
        rows = editor_rows.to_dict(orient="records")
    else:
        rows = list(editor_rows)

    updated_profile = apply_editor_rows(profile, rows)
    updated_profile, reprofile_warnings = reprofile_reviewed_profile(
        uploaded_file,
        file_type,
        updated_profile,
        sheet_name,
    )
    validate_profile(updated_profile)
    _store_profile_state(updated_profile, reprofile_warnings)
    return updated_profile


st.set_page_config(page_title="Synthetic Data Studio", layout="wide")
_initialize_state()

st.title("Synthetic Data Studio")

with st.sidebar:
    st.header("Input")
    uploaded_file = st.file_uploader(
        "Source file",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=False,
    )

    current_file_key = _uploaded_file_key(uploaded_file)
    if st.session_state.get("uploaded_file_key") != current_file_key:
        st.session_state["uploaded_file_key"] = current_file_key
        _reset_workflow_state()

    file_type = None
    sheet_name = None
    excel_sheet_error = None
    if uploaded_file:
        is_excel = uploaded_file.name.lower().endswith((".xlsx", ".xls"))
        file_type = "excel" if is_excel else "csv"

        if is_excel:
            try:
                sheet_names = list_excel_sheets(uploaded_file)
                sheet_name = st.selectbox("Sheet", sheet_names)
            except Exception as exc:  # Streamlit should show file-format errors inline.
                excel_sheet_error = str(exc)
                st.error(excel_sheet_error)

    st.header("Generation")
    row_count = st.number_input(
        "Synthetic rows",
        min_value=1,
        max_value=1_000_000,
        value=10,
        step=10,
    )
    locale = st.selectbox("Locale", LOCALES, index=0)

    # Seed input without Random button (Random button code commented out)
    seed = st.number_input("Seed", min_value=0, max_value=2**31 - 1, key="seed")
    
    # seed_col, random_col = st.columns([2.5, 1.5])
    # seed = seed_col.number_input("Seed", min_value=0, max_value=2**31 - 1, key="seed")
    # if random_col.button("Random", help="Randomize seed", use_container_width=True):
    #     st.session_state["seed"] = random.randint(0, 2**31 - 1)
    #     st.session_state.pop("synthetic_data", None)
    #     st.session_state["generation_validation_errors"] = []
    #     st.rerun()

tab_upload, tab_review, tab_generate, tab_download = st.tabs(
    ["Upload", "Review profile", "Generate", "Download"]
)

with tab_upload:
    st.subheader("Upload and interpret")

    if uploaded_file:
        st.write(uploaded_file.name)

        interpret_disabled = excel_sheet_error is not None
        if st.button("Interpret file", disabled=interpret_disabled):
            try:
                _store_profile(interpret_file(uploaded_file, file_type or "csv", sheet_name))
                st.rerun()
            except ValidationError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not interpret file: {exc}")

        profile = st.session_state.get("profile")
        if profile:
            row_total, column_total, pii_total = _profile_summary(profile)
            metric_cols = st.columns(3)
            metric_cols[0].metric("Rows", row_total)
            metric_cols[1].metric("Columns", column_total)
            metric_cols[2].metric("PII columns", pii_total)
    else:
        st.info("Upload a CSV or Excel file to begin.")

with tab_review:
    st.subheader("Review profile")

    profile = st.session_state.get("profile")
    if not profile:
        st.info("Interpret a file first.")
    else:
        editor_rows = st.data_editor(
            profile_to_editor_rows(profile),
            key=f"profile_editor_{st.session_state['profile_editor_version']}",
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            on_change=_mark_profile_dirty,
            column_config={
                "column": st.column_config.TextColumn("Column", disabled=True),
                "physical_type": st.column_config.SelectboxColumn(
                    "Physical type",
                    options=sorted(ALLOWED_PHYSICAL_TYPES),
                    required=True,
                ),
                "semantic_type": st.column_config.SelectboxColumn(
                    "Semantic type",
                    options=sorted(RECOMMENDED_SEMANTIC_TYPES),
                    required=True,
                ),
                "pii": st.column_config.CheckboxColumn("PII"),
                "nullable": st.column_config.CheckboxColumn("Nullable"),
                "unique_like": st.column_config.CheckboxColumn("Unique-like"),
                "strategy": st.column_config.SelectboxColumn(
                    "Strategy",
                    options=sorted(ALLOWED_GENERATION_STRATEGIES),
                    required=True,
                ),
                "provider": st.column_config.TextColumn("Provider"),
                "pattern_mask": st.column_config.TextColumn("Pattern mask"),
                "allowed_values": st.column_config.TextColumn("Allowed values"),
            },
        )

        for warning in st.session_state.get("profile_reprofile_warnings", []):
            st.warning(warning)

        apply_col, validate_col, confirm_col, reset_col = st.columns([1, 1, 1, 1])
        if apply_col.button("Apply edits"):
            try:
                _apply_structured_profile_edits(editor_rows, uploaded_file, file_type, sheet_name)
                st.session_state["profile_confirmed"] = False
                st.success("Structured edits applied, statistics refreshed, and JSON updated.")
            except ValidationError as exc:
                st.error(str(exc))

        if validate_col.button("Validate"):
            try:
                _apply_structured_profile_edits(editor_rows, uploaded_file, file_type, sheet_name)
                st.success("Profile is valid and JSON is updated.")
            except ValidationError as exc:
                st.error(str(exc))

        if confirm_col.button("Confirm profile"):
            try:
                updated_profile = _apply_structured_profile_edits(
                    editor_rows,
                    uploaded_file,
                    file_type,
                    sheet_name,
                )
                validate_profile(updated_profile)
                st.session_state["profile_confirmed"] = True
                st.session_state.pop("synthetic_data", None)
                st.session_state["generation_validation_errors"] = []
                st.success("Profile confirmed. Generation is unlocked.")
            except ValidationError as exc:
                st.error(str(exc))

        if reset_col.button("Reset profile"):
            st.session_state["profile_text"] = render_profile_text(profile)
            st.session_state["profile_confirmed"] = False
            st.session_state.pop("synthetic_data", None)
            st.session_state["generation_validation_errors"] = []
            st.session_state["profile_reprofile_warnings"] = []
            st.session_state["profile_editor_version"] += 1
            st.rerun()

        with st.expander("Advanced JSON"):
            profile_text = st.text_area(
                "Editable profile JSON",
                key="profile_text",
                height=360,
                on_change=_mark_profile_dirty,
            )
            json_apply_col, json_validate_col = st.columns([1, 1])
            if json_apply_col.button("Apply JSON"):
                try:
                    parsed_profile = parse_profile_text(profile_text)
                    validate_profile(parsed_profile)
                    _store_profile(parsed_profile, update_profile_text=False)
                    st.success("JSON edits applied.")
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

            if json_validate_col.button("Validate JSON"):
                try:
                    parsed_profile = parse_profile_text(profile_text)
                    validate_profile(parsed_profile)
                    st.success("Profile JSON is valid.")
                except ValidationError as exc:
                    st.error(str(exc))

with tab_generate:
    st.subheader("Generate synthetic data")

    profile = st.session_state.get("profile")
    generation_disabled = not bool(profile and st.session_state.get("profile_confirmed"))
    if st.button("Generate synthetic data", disabled=generation_disabled):
        try:
            # Read source data if available to maintain perfect relationships
            source_df = None
            if uploaded_file is not None and file_type is not None:
                try:
                    import pandas as pd
                    uploaded_file.seek(0)  # Reset file pointer
                    if file_type == "csv":
                        source_df = pd.read_csv(uploaded_file, dtype=object, keep_default_na=False)
                    else:  # excel
                        source_df = pd.read_excel(
                            uploaded_file, 
                            sheet_name=sheet_name, 
                            dtype=object, 
                            keep_default_na=False
                        )
                    uploaded_file.seek(0)  # Reset again for potential reuse
                except Exception:
                    # If reading fails, proceed without source data
                    source_df = None
            
            synthetic_data = generate_synthetic_data(
                profile, int(row_count), int(seed), locale, source_data=source_df
            )
            validation_errors = validate_generated_data(synthetic_data, profile, int(row_count))
            st.session_state["synthetic_data"] = synthetic_data
            st.session_state["generation_validation_errors"] = validation_errors
            if validation_errors:
                st.warning("Synthetic data was generated, but validation found issues.")
            else:
                st.success("Synthetic data generated.")
        except ValidationError as exc:
            st.error(str(exc))

    synthetic_data = st.session_state.get("synthetic_data")
    if synthetic_data is not None:
        st.dataframe(synthetic_data.head(50), use_container_width=True, hide_index=True)

    validation_errors = st.session_state.get("generation_validation_errors", [])
    for error in validation_errors:
        st.error(error)

with tab_download:
    st.subheader("Download synthetic data")

    synthetic_data = st.session_state.get("synthetic_data")
    validation_errors = st.session_state.get("generation_validation_errors", [])
    if synthetic_data is None:
        st.info("Generate synthetic data before downloading.")
    elif validation_errors:
        st.warning("Fix generation validation errors before downloading.")
    else:
        output_format = st.radio("Format", ["CSV", "JSON"], horizontal=True)
        if output_format == "CSV":
            st.download_button(
                "Download CSV",
                data=export_csv(synthetic_data),
                file_name="synthetic_data.csv",
                mime="text/csv",
            )
        else:
            st.download_button(
                "Download JSON",
                data=export_json(synthetic_data),
                file_name="synthetic_data.json",
                mime="application/json",
            )
