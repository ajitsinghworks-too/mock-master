#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Resolve 5-layer skill customization for Mock Master."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import emit_json, find_project_root, load_customization  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Resolve skill customization layers.")
    ap.add_argument("--skill", "-s", required=True, type=Path)
    ap.add_argument("--project-root", "-p", type=Path, default=None)
    args = ap.parse_args()
    root = args.project_root.resolve() if args.project_root else find_project_root()
    emit_json(load_customization(args.skill.resolve(), root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
