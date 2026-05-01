---
title: system_design
app_file: app.py
sdk: gradio
sdk_version: 5.49.1

---

# SysDesign Forge Space Deploy Notes

## Required secret

- `OPENAI_API_KEY` must be set in Hugging Face Space secrets.

## Optional environment variables

- `OPENAI_MODEL` (default: `gpt-4.1-mini`)
- `OPENAI_TIMEOUT_SECONDS` (default: `60`)
- `SYSDESIGN_DB_PATH` (default: `sysdesign.db`)
- `SYSDESIGN_LOCALE` (default: `en`)

## Runtime database behavior

- The SQLite database is expected to be created/used at runtime.
- Do not upload local `sysdesign.db` from your machine.

## Pre-deploy safety checks

- Scan for accidental tokens before deploy (example regex: `hf_[A-Za-z0-9]{20,}`).
- Ensure upload excludes caches, bytecode, local DB files, and local helper scripts.
