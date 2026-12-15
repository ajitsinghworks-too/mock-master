#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Discover installed Mock Master modules, routing tables, skill help, and domain packs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import emit_json, load_toml  # noqa: E402


def _parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    meta: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip().strip("'\"")
    return meta


def collect_digest(skills_root: Path) -> dict[str, Any]:
    """Scan `skills/` for `mmod-*` modules, routing tables, skill help, and domain packs."""
    modules: list[dict[str, Any]] = []
    skills_help: dict[str, Any] = {}
    domains: list[dict[str, str]] = []

    for mod_dir in sorted(skills_root.glob("mmod-*")):
        mod_toml = mod_dir / "module.toml"
        if not mod_toml.is_file():
            continue
        mod_data = load_toml(mod_toml)
        mmod = mod_data.get("mmod", {})
        code = mmod.get("code", mod_dir.name.removeprefix("mmod-"))
        routing_path = mod_dir / "help" / "routing.toml"
        routing = load_toml(routing_path) if routing_path.is_file() else {}
        modules.append(
            {
                "code": code,
                "version": mmod.get("version", "1.0.0"),
                "skills": mmod.get("skills", []),
                "role": routing.get("module", {}).get("role", ""),
                "rules": routing.get("module", {}).get("rules", []),
                "routes": routing.get("routes", []),
            }
        )
        help_dir = mod_dir / "help"
        if help_dir.is_dir():
            for md in sorted(help_dir.glob("*.md")):
                meta = _parse_frontmatter(md.read_text(encoding="utf-8-sig"))
                domains.append(
                    {
                        "id": f"{code}/{md.stem}",
                        "title": meta.get("title", md.stem),
                        "when": meta.get("when", ""),
                        "path": str(md),
                    }
                )

    for skill_dir in sorted(skills_root.iterdir()):
        if not skill_dir.is_dir() or skill_dir.name.startswith("mmod-"):
            continue
        manifest = skill_dir / "module.toml"
        if manifest.is_file():
            data = load_toml(manifest)
            help_tbl = data.get("skill", {}).get("help")
            if isinstance(help_tbl, dict):
                skills_help[skill_dir.name] = help_tbl

    return {"modules": modules, "skills": skills_help, "domains": domains}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build live routing & domain digest for Mock Master.")
    ap.add_argument("--skills-root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--digest", action="store_true")
    args = ap.parse_args()
    emit_json(collect_digest(args.skills_root.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
