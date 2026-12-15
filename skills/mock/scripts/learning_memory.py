#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Cross-session Self-Learning Engine for Mock Master.

Maintains per-profile evolving memory:
- strong_areas & weak_areas (with severity/misses)
- recurring misconceptions
- 7-criterion rolling averages
- communication & stress-scenario performance notes
- personalized improvement plans
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import RUNTIME_DIR, emit_json, find_project_root, scrub_pii  # noqa: E402
from session_engine import CRITERIA  # noqa: E402


def _learning_file(project_root: Path, profile_id: str) -> Path:
    return project_root / RUNTIME_DIR / "memory" / f"learning-{profile_id}.json"


def _default_state(profile_id: str) -> dict[str, Any]:
    return {
        "profile_id": profile_id,
        "sessions_completed": 0,
        "strong_areas": {},
        "weak_areas": {},
        "misconceptions": [],
        "communication_notes": [],
        "stress_performance": [],
        "criterion_totals": {c: {"sum": 0.0, "count": 0} for c in CRITERIA},
        "improvement_plans": [],
    }


def _load(path: Path, profile_id: str) -> dict[str, Any]:
    if not path.is_file():
        return _default_state(profile_id)
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ingest_session_summary(
    project_root: Path,
    *,
    profile_id: str,
    session_summary: dict[str, Any],
    misconceptions: list[str] | None = None,
    communication_note: str = "",
    stress_note: str = "",
    improvement_actions: list[str] | None = None,
    allow_create: bool = False,
) -> dict[str, Any]:
    """Fold a completed session's outcomes into the candidate's evolving learning memory."""
    if not allow_create and not (project_root / RUNTIME_DIR).is_dir():
        return {"saved": False, "reason": "`_mock/` not initialized; skipping disk persistence."}

    path = _learning_file(project_root, profile_id)
    state = _load(path, profile_id)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    state["sessions_completed"] += 1

    for topic in session_summary.get("strong_topics", []):
        clean = scrub_pii(topic)
        entry = state["strong_areas"].setdefault(clean, {"wins": 0})
        entry["wins"] += 1
        entry["last_seen"] = ts
        if clean in state["weak_areas"]:
            state["weak_areas"][clean]["misses"] = max(0, state["weak_areas"][clean]["misses"] - 1)
            if state["weak_areas"][clean]["misses"] == 0:
                del state["weak_areas"][clean]

    for topic in session_summary.get("weak_topics", []) + session_summary.get("incomplete_topics", []):
        clean = scrub_pii(topic)
        entry = state["weak_areas"].setdefault(clean, {"misses": 0})
        entry["misses"] += 1
        entry["last_seen"] = ts

    for c in CRITERIA:
        val = session_summary.get("criterion_averages", {}).get(c)
        if val is not None and session_summary.get("questions_completed", 0) > 0:
            bucket = state["criterion_totals"][c]
            bucket["sum"] = round(bucket["sum"] + float(val), 2)
            bucket["count"] += 1

    for m in misconceptions or []:
        clean_m = scrub_pii(m.strip())
        if clean_m and clean_m not in state["misconceptions"]:
            state["misconceptions"] = (state["misconceptions"] + [clean_m])[-15:]

    if communication_note.strip():
        state["communication_notes"] = (state["communication_notes"] + [scrub_pii(communication_note.strip())])[-10:]
    if stress_note.strip():
        state["stress_performance"] = (state["stress_performance"] + [scrub_pii(stress_note.strip())])[-10:]
    if improvement_actions:
        state["improvement_plans"].append(
            {
                "timestamp": ts,
                "session_id": session_summary.get("session_id", ""),
                "actions": [scrub_pii(a.strip()) for a in improvement_actions if a.strip()],
            }
        )
        state["improvement_plans"] = state["improvement_plans"][-10:]

    _save(path, state)
    return {"saved": True, "recall": recall_learning(project_root, profile_id)}


def recall_learning(project_root: Path | None, profile_id: str) -> dict[str, Any]:
    """Return prioritized weak areas, strengths, misconceptions, and 7-criterion averages."""
    if project_root is None:
        return {"found": False}
    path = _learning_file(project_root, profile_id)
    if not path.is_file():
        return {"found": False}
    state = _load(path, profile_id)
    avgs = {
        c: round(b["sum"] / b["count"], 2) if b["count"] else 0.0 for c, b in state["criterion_totals"].items()
    }
    ranked_weak = sorted(
        [{"topic": k, **v} for k, v in state["weak_areas"].items()],
        key=lambda x: -x["misses"],
    )
    return {
        "found": True,
        "profile_id": profile_id,
        "sessions_completed": state["sessions_completed"],
        "priority_weak_areas": ranked_weak[:8],
        "strong_areas": sorted(state["strong_areas"].keys()),
        "misconceptions": state["misconceptions"][-5:],
        "criterion_rolling_averages": avgs,
        "recent_communication_notes": state["communication_notes"][-3:],
        "recent_stress_notes": state["stress_performance"][-3:],
        "latest_plan": state["improvement_plans"][-1] if state["improvement_plans"] else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Cross-session self-learning memory for Mock Master.")
    ap.add_argument("--project-root", "-p", type=Path, default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)

    rcl = sub.add_parser("recall")
    rcl.add_argument("--profile-id", default="default")

    ing = sub.add_parser("ingest")
    ing.add_argument("--profile-id", default="default")
    ing.add_argument("--summary-json", required=True)
    ing.add_argument("--misconceptions", default="")
    ing.add_argument("--comm-note", default="")
    ing.add_argument("--stress-note", default="")
    ing.add_argument("--actions", default="")
    ing.add_argument("--allow-create", action="store_true")

    args = ap.parse_args()
    root = (args.project_root or find_project_root() or Path.cwd()).resolve()

    if args.cmd == "recall":
        emit_json(recall_learning(root, args.profile_id))
    else:
        emit_json(
            ingest_session_summary(
                root,
                profile_id=args.profile_id,
                session_summary=json.loads(args.summary_json),
                misconceptions=[m for m in args.misconceptions.split(";") if m.strip()],
                communication_note=args.comm_note,
                stress_note=args.stress_note,
                improvement_actions=[a for a in args.actions.split(";") if a.strip()],
                allow_create=args.allow_create,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
