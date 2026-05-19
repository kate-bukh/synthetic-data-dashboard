---
name: synthetic-data-dashboard
description: Build the user-facing dashboard for a three-skill synthetic data workflow. Use when Codex needs to create or modify an app that lets users upload CSV or Excel files, run the data-file-interpreter skill, review and edit the intermediate JSON profile, choose how many synthetic rows to generate, run the synthetic-data-generator skill using only that reviewed JSON profile, preview generated data, and download the synthetic output in a user-selected format such as CSV or JSON.
---

# Synthetic Data Dashboard

Build the orchestration UI for the synthetic data workflow. This skill does not define the interpreter or generator internals; it coordinates them through the intermediate JSON profile described in `../../shared/intermediate-json-contract.md` (`shared/intermediate-json-contract.md` from the repository root).

For detailed dashboard guidance, read `../../references/dashboard-human-review.md` when implementing or modifying the user experience.

## Application Flow

Implement the dashboard as a human-in-the-loop workflow:

1. Upload a source file.
2. Accept CSV and Excel files in v1.
3. Send the uploaded file to the data-file-interpreter stage.
4. Receive an intermediate JSON profile that contains data types and statistical summaries, but no raw source values.
5. Show the JSON profile in an editable review screen.
6. Require the user to confirm or correct the interpreted column metadata before generation.
7. Let the user choose the number of synthetic rows to generate.
8. Send only the reviewed intermediate JSON profile to the synthetic-data-generator stage.
9. Preview the generated synthetic data.
10. Let the user select an output format and download the generated data.

## Privacy Boundary

Keep the original uploaded file in the interpreter stage only. The dashboard must not pass the original file to the synthetic-data-generator stage.

The editable intermediate JSON profile must not contain raw values, example values, hashes, or source-record samples. It may contain column names, inferred data types, semantic types, null rates, min/max values, length ranges, date/time ranges, numeric summaries, cardinality counts, category counts without labels, and generation hints.

The generator stage must receive only the reviewed JSON profile, requested row count, seed, and locale or provider settings.

## Required UI

Use Streamlit by default unless the user asks for another framework.

Include these core areas:

- **Upload**: CSV or Excel file uploader.
- **Interpretation Review**: editable view of the intermediate JSON profile.
- **Generation Settings**: row count, random seed, locale, and any supported generator options.
- **Preview**: first rows of the synthetic dataset after generation.
- **Download**: output format selector and download button.

The generation button must stay disabled until the user reviews and confirms the intermediate JSON profile.

## Download Requirements

Downloading generated synthetic data is a required feature.

Provide an output format selector with at least:

- `CSV`
- `JSON`

For single-table output:

- CSV download must produce a `.csv` file with header row and UTF-8 encoding.
- JSON download must produce a `.json` file containing a list of row objects.

For multi-sheet Excel input or future multi-table workflows:

- CSV download must package one CSV per generated table or sheet in a `.zip` file.
- JSON download must produce an object keyed by table or sheet name.

Use framework-native download controls when available. In Streamlit, use `st.download_button` with correct filenames and MIME types:

- CSV: `text/csv`
- JSON: `application/json`
- ZIP: `application/zip`

The dashboard must regenerate download bytes from the synthetic output, not from the original input file.

## Validation Before Download

Disable download controls until generation succeeds and basic validation passes:

- requested row count was produced
- required columns are present
- generated values match the reviewed intermediate JSON profile
- no raw source values are present
- output serialization succeeds for the selected format

Show clear validation errors in the UI when download is blocked.

## Implementation Notes

Keep UI orchestration separate from file interpretation, synthetic generation, and export serialization. Prefer modules such as:

```text
app.py
core/
  workflow.py
  profile_editor.py
  download_formats.py
  validators.py
```

The dashboard may call local functions, scripts, APIs, or agent stages for interpretation and generation, but the contract remains the same: original file goes into interpretation, reviewed JSON goes into generation, generated synthetic data goes into preview and download.

## Acceptance Criteria

The dashboard is complete when:

- a user can upload a CSV file
- a user can upload an Excel file
- the app displays an editable intermediate JSON profile
- generation cannot start before profile confirmation
- the user can choose the synthetic row count
- generated data can be previewed
- generated data can be downloaded as CSV
- generated data can be downloaded as JSON
- the generator receives only the reviewed intermediate JSON profile
