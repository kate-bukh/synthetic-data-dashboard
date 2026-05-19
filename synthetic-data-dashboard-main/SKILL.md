# Synthetic Data Skill Suite

This repository contains three separate Codex skills for a privacy-preserving synthetic data workflow. The root `SKILL.md` is an overview only; use the skill files under `skills/` for agent execution.

## Skills

- `skills/data-file-interpreter/SKILL.md` inspects CSV or Excel input and writes a privacy-safe intermediate JSON profile.
- `skills/synthetic-data-generator/SKILL.md` creates synthetic data from the intermediate JSON profile only.
- `skills/synthetic-data-dashboard/SKILL.md` builds the Streamlit dashboard that orchestrates upload, profile review, generation, preview, and CSV/JSON download.

## Shared Contract

All three skills use `shared/intermediate-json-contract.md` as the handoff contract. The interpreter is the only stage that reads the original file. The generator receives only the reviewed JSON profile and must never read the original file.

## V1 Scope

- Input files: CSV and Excel.
- Dashboard stack: Streamlit.
- Output downloads: CSV and JSON.
- Category labels: generic generated labels such as `category_1`, because the intermediate JSON must not include original values.
