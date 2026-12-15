---
name: mock-customize
description: 'Safely customize Mock Master defaults (feedback timing, interview duration, interviewer names, custom domain rubrics) under `_mock/custom/` without editing shipped plugin files.'
---

# Customize Mock Master (`mock-customize`)

Write sparse TOML overrides under `{project-root}/_mock/custom/` (`config.toml` / `<skill>.toml` for team, `*.user.toml` for personal). Confirm target path and diff with the user before writing, then verify via `resolve_config.py` or `resolve_customization.py`.
