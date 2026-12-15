#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Deterministic Interview Session Engine: real timer, pause/resume, 5-level difficulty, and 7-criterion scoring."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from config_utils import RUNTIME_DIR, emit_json, find_project_root, scrub_pii  # noqa: E402

MODES = ("full", "domain", "scenario", "behavioral", "rapid", "weak-areas", "expert")
DIFFICULTY_NAMES = {
    1: "L1 – Fundamentals",
    2: "L2 – Practical Knowledge",
    3: "L3 – Problem Solving",
    4: "L4 – Advanced Scenarios",
    5: "L5 – Expert Challenges",
}
CRITERIA = (
    "accuracy",
    "depth",
    "practical",
    "problem_solving",
    "critical_thinking",
    "communication",
    "decision_making",
)
OUTCOMES = ("excellent", "good_incomplete", "average", "incorrect")


def _sessions_dir(project_root: Path) -> Path:
    return project_root / RUNTIME_DIR / "memory" / "sessions"


def _now_utc(override: datetime | None = None) -> datetime:
    return override or datetime.now(timezone.utc)


def _format_mmss(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def _elapsed_seconds(state: dict[str, Any], now: datetime) -> float:
    accumulated = float(state.get("accumulated_active_seconds", 0.0))
    if state.get("status") == "active" and state.get("resumed_at"):
        started = datetime.fromisoformat(state["resumed_at"])
        accumulated += max(0.0, (now - started).total_seconds())
    return round(accumulated, 1)


def _status_header(state: dict[str, Any], now: datetime) -> str:
    elapsed = _elapsed_seconds(state, now)
    target = int(state.get("duration_minutes", 30)) * 60
    diff = int(state.get("difficulty", 3))
    q_num = int(state.get("questions_asked", 0)) + (1 if state.get("current_question_started_at") else 0)
    return (
        f"Mode: {state['mode']} | Q{max(1, q_num)} | "
        f"Difficulty: {DIFFICULTY_NAMES.get(diff, f'L{diff}')} | "
        f"Time: {_format_mmss(elapsed)} / {_format_mmss(target)} | Status: {state['status']}"
    )


def _load_active(project_root: Path) -> dict[str, Any]:
    path = _sessions_dir(project_root) / "active.json"
    if not path.is_file():
        raise FileNotFoundError("No active interview session found.")
    return json.loads(path.read_text(encoding="utf-8"))


def _save_active(project_root: Path, state: dict[str, Any]) -> None:
    sdir = _sessions_dir(project_root)
    sdir.mkdir(parents=True, exist_ok=True)
    (sdir / "active.json").write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def start_session(
    project_root: Path,
    *,
    profile_id: str,
    mode: str,
    start_difficulty: int,
    duration_minutes: int,
    feedback_timing: str = "after-probe",
    now: datetime | None = None,
    allow_create: bool = False,
) -> dict[str, Any]:
    """Start a new timed interview session."""
    if not allow_create and not (project_root / RUNTIME_DIR).is_dir():
        raise RuntimeError("`_mock/` not initialized; pass `--allow-create` or run `mock` setup.")
    if mode not in MODES:
        raise ValueError(f"Invalid mode {mode!r}; expected one of {MODES}")

    ref = _now_utc(now)
    diff = max(1, min(5, int(start_difficulty)))
    if mode == "expert" and diff < 4:
        diff = 4

    state: dict[str, Any] = {
        "session_id": uuid.uuid4().hex[:10],
        "profile_id": profile_id,
        "mode": mode,
        "status": "active",
        "difficulty": diff,
        "difficulty_trajectory": [diff],
        "duration_minutes": max(5, int(duration_minutes)),
        "feedback_timing": feedback_timing,
        "started_at": ref.isoformat(timespec="seconds"),
        "resumed_at": ref.isoformat(timespec="seconds"),
        "accumulated_active_seconds": 0.0,
        "current_question_started_at": ref.isoformat(timespec="seconds"),
        "questions_asked": 0,
        "consecutive_misses": 0,
        "asked_topics": [],
        "turns": [],
    }
    _save_active(project_root, state)
    return {"session": state, "header": _status_header(state, ref)}


def pause_session(project_root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Freeze the session wall-clock timer."""
    ref = _now_utc(now)
    state = _load_active(project_root)
    if state["status"] == "active":
        state["accumulated_active_seconds"] = _elapsed_seconds(state, ref)
        state["resumed_at"] = None
        state["status"] = "paused"
        _save_active(project_root, state)
    return {"status": state["status"], "elapsed_seconds": state["accumulated_active_seconds"], "header": _status_header(state, ref)}


def resume_session(project_root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Resume a paused session timer."""
    ref = _now_utc(now)
    state = _load_active(project_root)
    if state["status"] == "paused":
        state["resumed_at"] = ref.isoformat(timespec="seconds")
        if not state.get("current_question_started_at"):
            state["current_question_started_at"] = ref.isoformat(timespec="seconds")
        state["status"] = "active"
        _save_active(project_root, state)
    return {"status": state["status"], "elapsed_seconds": _elapsed_seconds(state, ref), "header": _status_header(state, ref)}


def next_difficulty(current: int, outcome: str, consecutive_misses: int) -> tuple[int, bool, int]:
    """Adaptive difficulty transition: returns (new_difficulty, probe_recommended, new_consecutive_misses)."""
    if outcome == "excellent":
        return min(5, current + 1), False, 0
    if outcome == "good_incomplete":
        return current, True, 0
    if outcome == "average":
        return current, True, consecutive_misses
    # incorrect
    new_misses = consecutive_misses + 1
    new_diff = max(1, current - 1) if (new_misses >= 1 and current > 1) else current
    return new_diff, False, new_misses


def record_turn(
    project_root: Path,
    *,
    topic: str,
    question_type: str,
    outcome: str,
    scores: dict[str, float],
    probe_used: bool = False,
    summary_note: str = "",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Record an evaluated answer, compute response time, adjust difficulty, and update rolling criteria."""
    if outcome not in OUTCOMES:
        raise ValueError(f"Invalid outcome {outcome!r}; expected {OUTCOMES}")
    ref = _now_utc(now)
    state = _load_active(project_root)
    if state["status"] == "paused":
        state["resumed_at"] = ref.isoformat(timespec="seconds")
        state["status"] = "active"

    q_start = state.get("current_question_started_at")
    q_secs = round(max(0.0, (ref - datetime.fromisoformat(q_start)).total_seconds()), 1) if q_start else 0.0

    clean_scores = {c: round(max(0.0, min(10.0, float(scores.get(c, 5.0)))), 1) for c in CRITERIA}
    avg_score = round(sum(clean_scores.values()) / len(CRITERIA), 2)

    cur_diff = int(state["difficulty"])
    new_diff, probe_rec, new_misses = next_difficulty(cur_diff, outcome, int(state.get("consecutive_misses", 0)))

    turn = {
        "question_index": len(state["turns"]) + 1,
        "topic": scrub_pii(topic.strip()),
        "question_type": question_type,
        "difficulty_asked": cur_diff,
        "outcome": outcome,
        "probe_used": probe_used,
        "response_seconds": q_secs,
        "scores": clean_scores,
        "overall_score": avg_score,
        "note": scrub_pii(summary_note.strip()),
    }
    state["turns"].append(turn)
    state["questions_asked"] = len(state["turns"])
    state["difficulty"] = new_diff
    state["difficulty_trajectory"].append(new_diff)
    state["consecutive_misses"] = new_misses
    if turn["topic"] not in state["asked_topics"]:
        state["asked_topics"].append(turn["topic"])
    state["current_question_started_at"] = ref.isoformat(timespec="seconds")
    _save_active(project_root, state)

    elapsed = _elapsed_seconds(state, ref)
    target = int(state["duration_minutes"]) * 60
    return {
        "turn": turn,
        "next_difficulty": new_diff,
        "next_difficulty_label": DIFFICULTY_NAMES[new_diff],
        "probe_recommended": probe_rec and not probe_used,
        "elapsed_seconds": elapsed,
        "time_exceeded": elapsed >= target,
        "header": _status_header(state, ref),
    }


def end_session(project_root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Finalize session timer, compute 7-criterion averages, archive session, and return summary."""
    ref = _now_utc(now)
    state = _load_active(project_root)
    state["accumulated_active_seconds"] = _elapsed_seconds(state, ref)
    state["resumed_at"] = None
    state["current_question_started_at"] = None
    state["status"] = "completed"
    state["ended_at"] = ref.isoformat(timespec="seconds")

    turns = state["turns"]
    criterion_avgs = {}
    for c in CRITERIA:
        vals = [t["scores"][c] for t in turns if c in t.get("scores", {})]
        criterion_avgs[c] = round(sum(vals) / len(vals), 2) if vals else 0.0
    overall = round(sum(criterion_avgs.values()) / len(CRITERIA), 2) if turns else 0.0

    summary = {
        "session_id": state["session_id"],
        "profile_id": state["profile_id"],
        "mode": state["mode"],
        "questions_completed": len(turns),
        "elapsed_mmss": _format_mmss(state["accumulated_active_seconds"]),
        "difficulty_trajectory": state["difficulty_trajectory"],
        "criterion_averages": criterion_avgs,
        "overall_score": overall,
        "strong_topics": [t["topic"] for t in turns if t["outcome"] == "excellent"],
        "weak_topics": [t["topic"] for t in turns if t["outcome"] in ("average", "incorrect")],
        "incomplete_topics": [t["topic"] for t in turns if t["outcome"] == "good_incomplete"],
    }

    sdir = _sessions_dir(project_root)
    (sdir / f"session-{state['session_id']}.json").write_text(
        json.dumps({"session": state, "summary": summary}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    active_file = sdir / "active.json"
    if active_file.is_file():
        active_file.unlink()
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Deterministic interview timer & adaptive state engine.")
    ap.add_argument("--project-root", "-p", type=Path, default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)

    st = sub.add_parser("start")
    st.add_argument("--profile-id", default="default")
    st.add_argument("--mode", default="full", choices=MODES)
    st.add_argument("--difficulty", type=int, default=3)
    st.add_argument("--duration", type=int, default=30)
    st.add_argument("--feedback", default="after-probe")
    st.add_argument("--allow-create", action="store_true")

    sub.add_parser("pause")
    sub.add_parser("resume")
    sub.add_parser("status")
    sub.add_parser("end")

    rt = sub.add_parser("record-turn")
    rt.add_argument("--topic", required=True)
    rt.add_argument("--type", default="scenario")
    rt.add_argument("--outcome", required=True, choices=OUTCOMES)
    rt.add_argument("--scores", required=True, help="JSON dict of 7 criteria scores 0-10.")
    rt.add_argument("--probe-used", action="store_true")
    rt.add_argument("--note", default="")

    args = ap.parse_args()
    root = (args.project_root or find_project_root() or Path.cwd()).resolve()

    if args.cmd == "start":
        emit_json(
            start_session(
                root,
                profile_id=args.profile_id,
                mode=args.mode,
                start_difficulty=args.difficulty,
                duration_minutes=args.duration,
                feedback_timing=args.feedback,
                allow_create=args.allow_create,
            )
        )
    elif args.cmd == "pause":
        emit_json(pause_session(root))
    elif args.cmd == "resume":
        emit_json(resume_session(root))
    elif args.cmd == "status":
        state = _load_active(root)
        emit_json({"header": _status_header(state, _now_utc()), "state": state})
    elif args.cmd == "record-turn":
        emit_json(
            record_turn(
                root,
                topic=args.topic,
                question_type=args.type,
                outcome=args.outcome,
                scores=json.loads(args.scores),
                probe_used=args.probe_used,
                summary_note=args.note,
            )
        )
    else:
        emit_json(end_session(root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
