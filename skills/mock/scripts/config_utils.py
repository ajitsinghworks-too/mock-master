#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Shared strict TOML loading, `_mock/` root discovery, and layered merge utilities."""

from __future__ import annotations

import copy
import fnmatch
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

RUNTIME_DIR = "_mock"
CUSTOM_DIR = "custom"
OUTPUT_DIR = "_mock-output"
KEYED_MERGE_FIELDS = ("code", "id")

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)")
_SSN_CARD_RE = re.compile(r"\b(?:\d{3}-\d{2}-\d{4}|(?:\d[ -]*?){13,16})\b")
_BEARER_RE = re.compile(r"(Bearer|Authorization\s*:\s*)\s*[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


class ConfigError(ValueError):
    """Raised when a configuration layer cannot be parsed or merged safely."""


def scrub_pii(text: str) -> str:
    """Mask accidental emails, phone numbers, IDs, or tokens before saving memory."""
    if not text:
        return text
    cleaned = _BEARER_RE.sub(r"\1 [REDACTED_TOKEN]", text)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)
    return _SSN_CARD_RE.sub("[REDACTED_ID]", cleaned)


def find_project_root(start: Path | None = None, *, fallback_to_git: bool = True) -> Path | None:
    """Locate nearest ancestor directory containing `_mock/`, with linked git worktree fallback."""
    base = (start or Path.cwd()).resolve()
    if base.is_file():
        base = base.parent
    for candidate in (base, *base.parents):
        if (candidate / RUNTIME_DIR).is_dir():
            return candidate
    if not fallback_to_git:
        return None
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=str(base),
            capture_output=True,
            text=True,
            timeout=5,
        )
        if out.returncode == 0 and out.stdout.strip():
            common_parent = Path(out.stdout.strip()).resolve().parent
            for candidate in (common_parent, *common_parent.parents):
                if (candidate / RUNTIME_DIR).is_dir():
                    return candidate
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def load_toml(path: Path, *, required: bool = False) -> dict[str, Any]:
    """Parse a TOML file safely."""
    if not path.is_file():
        if required:
            raise ConfigError(f"Required TOML file not found: {path}")
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"Invalid TOML in {path}: {exc}") from exc


def _merge_keyed_list(base: list[Any], override: list[Any], key_field: str) -> list[Any]:
    result = [copy.deepcopy(item) for item in base]
    index_by_key = {
        item[key_field]: idx for idx, item in enumerate(result) if isinstance(item, dict) and key_field in item
    }
    for item in override:
        if isinstance(item, dict) and key_field in item and item[key_field] in index_by_key:
            pos = index_by_key[item[key_field]]
            result[pos] = structural_merge(result[pos], item)
        else:
            if isinstance(item, dict) and key_field in item:
                index_by_key[item[key_field]] = len(result)
            result.append(copy.deepcopy(item))
    return result


def structural_merge(base: Any, override: Any) -> Any:
    """Merge TOML layers: scalars replace, dicts merge by key, keyed lists merge by code/id, lists append."""
    if isinstance(base, dict) and isinstance(override, dict):
        merged = copy.deepcopy(base)
        for k, v in override.items():
            merged[k] = structural_merge(merged[k], v) if k in merged else copy.deepcopy(v)
        return merged
    if isinstance(base, list) and isinstance(override, list):
        for key_field in KEYED_MERGE_FIELDS:
            if any(isinstance(x, dict) and key_field in x for x in base + override):
                return _merge_keyed_list(base, override, key_field)
        return copy.deepcopy(base) + copy.deepcopy(override)
    return copy.deepcopy(override)


def merge_layers(layers: list[dict[str, Any]]) -> dict[str, Any]:
    acc: dict[str, Any] = {}
    for layer in layers:
        if layer:
            acc = structural_merge(acc, layer)
    return acc


def load_central_config(project_root: Path | None, skills_root: Path | None = None) -> dict[str, Any]:
    """Merge module defaults, `_mock/config.toml`, `_mock/custom/config.toml`, and `_mock/custom/config.user.toml`."""
    layers: list[dict[str, Any]] = []
    if skills_root and skills_root.is_dir():
        mod_defaults: dict[str, Any] = {}
        for mod_file in sorted(skills_root.glob("mmod-*/module.toml")):
            data = load_toml(mod_file)
            mmod = data.get("mmod", {})
            code = mmod.get("code")
            defaults = mmod.get("config_defaults")
            if code and isinstance(defaults, dict):
                mod_defaults.setdefault("modules", {})[code] = defaults
        if mod_defaults:
            layers.append(mod_defaults)
    if project_root:
        mock_dir = project_root / RUNTIME_DIR
        layers.append(load_toml(mock_dir / "config.toml"))
        layers.append(load_toml(mock_dir / CUSTOM_DIR / "config.toml"))
        layers.append(load_toml(mock_dir / CUSTOM_DIR / "config.user.toml"))
    return merge_layers(layers)


def _matching_rules(custom_dir: Path, skill_name: str, is_user: bool) -> list[dict[str, Any]]:
    data = load_toml(custom_dir / ("rules.user.toml" if is_user else "rules.toml"))
    matched: list[dict[str, Any]] = []
    for rule in data.get("rules", []) if isinstance(data.get("rules"), list) else []:
        if not isinstance(rule, dict):
            continue
        if fnmatch.fnmatch(skill_name, str(rule.get("match", "*"))):
            snippet = {k: rule[k] for k in ("agent", "workflow") if k in rule and isinstance(rule[k], dict)}
            if snippet:
                matched.append(snippet)
    return matched


def load_customization(skill_dir: Path, project_root: Path | None) -> dict[str, Any]:
    """Five-layer skill merge: customize.toml < rules.toml < skill.toml < rules.user.toml < skill.user.toml."""
    skill_name = skill_dir.name
    layers: list[dict[str, Any]] = [load_toml(skill_dir / "customize.toml")]
    if project_root:
        custom_dir = project_root / RUNTIME_DIR / CUSTOM_DIR
        if custom_dir.is_dir():
            layers.extend(_matching_rules(custom_dir, skill_name, is_user=False))
            layers.append(load_toml(custom_dir / f"{skill_name}.toml"))
            layers.extend(_matching_rules(custom_dir, skill_name, is_user=True))
            layers.append(load_toml(custom_dir / f"{skill_name}.user.toml"))
    return merge_layers(layers)


def emit_json(payload: Any) -> None:
    reconf = getattr(sys.stdout, "reconfigure", None)
    if reconf is not None:
        reconf(encoding="utf-8", errors="replace")
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
