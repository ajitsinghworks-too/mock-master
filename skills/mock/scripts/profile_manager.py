#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Manage 8-field Candidate Interview Profiles and starting difficulty calibration."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import RUNTIME_DIR, emit_json, find_project_root, scrub_pii  # noqa: E402

LEVEL_LABELS = ("entry", "junior", "intermediate", "senior", "lead", "executive")
FEEDBACK_TIMINGS = ("after-probe", "per-turn", "end-only")


def _slugify(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    return slug or "default"


def _profiles_dir(project_root: Path) -> Path:
    return project_root / RUNTIME_DIR / "memory" / "profiles"


def recommend_start_difficulty(target_level: str, years_experience: float) -> int:
    """Map target level + years of experience to initial difficulty L1..L5."""
    lvl = target_level.lower().strip()
    if lvl in ("entry", "beginner", "fresher") or years_experience < 1:
        return 1
    if lvl in ("junior", "associate") or years_experience < 2:
        return 2
    if lvl in ("intermediate", "mid", "mid-level") or years_experience < 5:
        return 3
    if lvl in ("senior", "staff", "principal"):
        return 4
    if lvl in ("lead", "architect", "manager", "director", "executive"):
        return 5
    return 3


def save_profile(
    project_root: Path,
    *,
    profile_id: str = "",
    domain: str,
    role: str,
    years_experience: float,
    current_level: str,
    target_level: str,
    skills: list[str],
    improvement_areas: list[str],
    duration_minutes: int = 30,
    feedback_timing: str = "after-probe",
    allow_create: bool = False,
) -> dict[str, Any]:
    """Validate and save an 8-field candidate profile under `_mock/memory/profiles/`."""
    if not allow_create and not (project_root / RUNTIME_DIR).is_dir():
        return {"saved": False, "reason": "`_mock/` not initialized; keeping profile inline for this session."}

    pid = _slugify(profile_id or f"{domain}-{role}")
    start_diff = recommend_start_difficulty(target_level, years_experience)
    timing = feedback_timing if feedback_timing in FEEDBACK_TIMINGS else "after-probe"

    profile = {
        "profile_id": pid,
        "domain": scrub_pii(domain.strip()),
        "role": scrub_pii(role.strip()),
        "years_experience": float(years_experience),
        "current_level": scrub_pii(current_level.strip()),
        "target_level": scrub_pii(target_level.strip()),
        "skills": [scrub_pii(s.strip()) for s in skills if s.strip()],
        "improvement_areas": [scrub_pii(a.strip()) for a in improvement_areas if a.strip()],
        "duration_minutes": max(5, int(duration_minutes)),
        "feedback_timing": timing,
        "recommended_start_difficulty": start_diff,
    }

    pdir = _profiles_dir(project_root)
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / f"{pid}.json").write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (pdir / "active.txt").write_text(pid + "\n", encoding="utf-8")
    return {"saved": True, "profile": profile}


def load_profile(project_root: Path | None, profile_id: str | None = None) -> dict[str, Any]:
    """Load a named or active candidate profile, or return empty status."""
    if project_root is None:
        return {"found": False, "profiles": []}
    pdir = _profiles_dir(project_root)
    if not pdir.is_dir():
        return {"found": False, "profiles": []}

    available = sorted(p.stem for p in pdir.glob("*.json"))
    chosen = _slugify(profile_id) if profile_id else ""
    if not chosen and (pdir / "active.txt").is_file():
        chosen = (pdir / "active.txt").read_text(encoding="utf-8").strip()

    if chosen and (pdir / f"{chosen}.json").is_file():
        data = json.loads((pdir / f"{chosen}.json").read_text(encoding="utf-8"))
        return {"found": True, "profile": data, "available_profiles": available}
    return {"found": False, "available_profiles": available}


def main() -> int:
    ap = argparse.ArgumentParser(description="Manage 8-field interview candidate profiles.")
    ap.add_argument("--project-root", "-p", type=Path, default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sv = sub.add_parser("save", help="Save/activate an 8-field candidate profile.")
    sv.add_argument("--id", default="")
    sv.add_argument("--domain", required=True)
    sv.add_argument("--role", required=True)
    sv.add_argument("--years", type=float, default=3.0)
    sv.add_argument("--current-level", default="intermediate")
    sv.add_argument("--target-level", default="intermediate")
    sv.add_argument("--skills", default="")
    sv.add_argument("--improve", default="")
    sv.add_argument("--duration", type=int, default=30)
    sv.add_argument("--feedback", default="after-probe", choices=FEEDBACK_TIMINGS)
    sv.add_argument("--allow-create", action="store_true")

    ld = sub.add_parser("load", help="Load active or named profile.")
    ld.add_argument("--id", default=None)

    args = ap.parse_args()
    root = (args.project_root or find_project_root() or Path.cwd()).resolve()

    if args.cmd == "save":
        emit_json(
            save_profile(
                root,
                profile_id=args.id,
                domain=args.domain,
                role=args.role,
                years_experience=args.years,
                current_level=args.current_level,
                target_level=args.target_level,
                skills=[s for s in args.skills.split(",") if s.strip()],
                improvement_areas=[a for a in args.improve.split(",") if a.strip()],
                duration_minutes=args.duration,
                feedback_timing=args.feedback,
                allow_create=args.allow_create,
            )
        )
    else:
        emit_json(load_profile(root, args.id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
