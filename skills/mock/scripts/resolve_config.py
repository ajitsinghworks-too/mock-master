#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Resolve central TOML config for Mock Master."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import emit_json, find_project_root, load_central_config  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Resolve Mock Master central config.")
    ap.add_argument("--project-root", "-p", type=Path, default=None)
    ap.add_argument("--skills-root", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args()
    root = args.project_root.resolve() if args.project_root else find_project_root()
    emit_json(load_central_config(root, args.skills_root.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
