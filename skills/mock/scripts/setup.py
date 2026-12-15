#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Initialize or refresh `_mock/` runtime folder for persistent profiles, timers, and self-learning."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import CUSTOM_DIR, OUTPUT_DIR, RUNTIME_DIR, emit_json, find_project_root, load_toml  # noqa: E402

SHARED_SCRIPTS = (
    "config_utils.py",
    "profile_manager.py",
    "session_engine.py",
    "learning_memory.py",
    "knowledge.py",
    "resolve_config.py",
    "resolve_customization.py",
    "resume_lint.py",
    "resume_export.py",
    "setup.py",
)


def init_or_refresh(project_root: Path, skill_dir: Path, *, feedback_timing: str = "after-probe") -> dict[str, object]:
    """Create `_mock/` and `_mock-output/`, copy runtime scripts, and seed `_mock/config.toml`."""
    mock_dir = project_root / RUNTIME_DIR
    scripts_dest = mock_dir / "scripts"
    custom_dest = mock_dir / CUSTOM_DIR
    memory_dest = mock_dir / "memory"
    output_dest = project_root / OUTPUT_DIR
    for d in (scripts_dest, custom_dest, memory_dest, output_dest):
        d.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []
    src = skill_dir / "scripts"
    for name in SHARED_SCRIPTS:
        f = src / name
        if f.is_file():
            shutil.copy2(f, scripts_dest / name)
            copied.append(name)

    cfg_path = mock_dir / "config.toml"
    created = False
    if not cfg_path.exists():
        cfg_path.write_text(
            (
                "# Managed by `mock` setup. Override in `_mock/custom/config.toml` or `config.user.toml`.\n\n"
                "[core]\n"
                f'output_folder = "{OUTPUT_DIR}"\n\n'
                "[modules.core]\n"
                f'feedback_timing = "{feedback_timing}"\n'
                "default_duration_minutes = 30\n"
                "auto_learn = true\n"
            ),
            encoding="utf-8",
        )
        created = True

    return {
        "status": "initialized" if created else "refreshed",
        "project_root": str(project_root),
        "runtime_dir": str(mock_dir),
        "scripts_copied": copied,
        "config": load_toml(cfg_path),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Initialize or refresh `_mock/` runtime.")
    ap.add_argument("--project-root", "-p", type=Path, default=None)
    ap.add_argument("--skill", "-s", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--feedback", default="after-probe")
    args = ap.parse_args()
    root = (args.project_root or find_project_root() or Path.cwd()).resolve()
    emit_json(init_or_refresh(root, args.skill.resolve(), feedback_timing=args.feedback))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
