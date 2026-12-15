#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""ATS structure, anti-AI-slop, date consistency, and zero-fabrication JD gap linter."""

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

from config_utils import emit_json  # noqa: E402

STANDARD_SECTIONS = ("summary", "work experience", "skills", "education")
SECTION_ALIASES = {
    "professional summary": "summary",
    "summary": "summary",
    "professional experience": "work experience",
    "work experience": "work experience",
    "experience": "work experience",
    "technical skills": "skills",
    "core skills": "skills",
    "skills": "skills",
    "education": "education",
}

BANNED_SLOP_PHRASES = (
    "spearheaded",
    "synergistic",
    "synergy",
    "dynamic",
    "leveraged",
    "orchestrated",
    "accelerated time-to-market",
    "results-driven",
    "detail-oriented self-starter",
    "thought leader",
    "rockstar",
    "ninja",
    "guru",
    "proven track record of success",
)

_HEADING_RE = re.compile(r"^#{1,2}\s+(.+?)\s*$", re.MULTILINE)
_TABLE_RE = re.compile(r"^\s*\|.+\|\s*$\n\s*\|[-:| ]+\|\s*$", re.MULTILINE)
_HTML_TABLE_RE = re.compile(r"<table\b|<iframe\b", re.IGNORECASE)
_SHORT_YEAR_RE = re.compile(r"(?:^|\s)'\d{2}\b")
_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_STOPWORDS = frozenset(
    {
        "about", "above", "after", "against", "align", "also", "among", "and", "another", "apply",
        "are", "around", "based", "build", "business", "candidate", "collaborate", "company",
        "create", "cross", "data", "define", "deliver", "design", "develop", "drive", "ensure",
        "experience", "field", "focus", "from", "have", "help", "high", "including", "into",
        "lead", "looking", "manage", "management", "must", "need", "other", "our", "over",
        "partner", "people", "position", "preferred", "process", "product", "project", "proven",
        "required", "requirements", "responsibilities", "role", "skills", "solutions", "strong",
        "support", "team", "teams", "that", "their", "them", "this", "through", "using", "with",
        "work", "working", "years", "your",
    }
)


def _extract_jd_terms(jd_text: str) -> list[str]:
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9+.#/-]{2,}\b", jd_text)
    seen: list[str] = []
    seen_low: set[str] = set()
    for tok in tokens:
        low = tok.lower().strip(".,;:/-")
        if len(low) < 3 or low in _STOPWORDS or low in seen_low:
            continue
        seen_low.add(low)
        seen.append(tok.strip(".,;:/-"))
    return seen[:40]


def lint_resume(
    markdown_text: str,
    *,
    jd_text: str = "",
    verified_skills: list[str] | None = None,
) -> dict[str, Any]:
    """Audit a Markdown resume for ATS safety, AI clichés, date formatting, and truthful JD fit."""
    warnings: list[str] = []
    errors: list[str] = []
    low_text = markdown_text.lower()

    # 1. Standard ATS headings
    headings_raw = [h.strip() for h in _HEADING_RE.findall(markdown_text)]
    canonical_found = {SECTION_ALIASES[h.lower()] for h in headings_raw if h.lower() in SECTION_ALIASES}
    missing_sections = [sec for sec in STANDARD_SECTIONS if sec not in canonical_found]
    if missing_sections:
        warnings.append(f"Missing standard ATS headings: {', '.join(missing_sections)}")

    # 2. Layout traps (tables, HTML tables, emojis/icons)
    if _TABLE_RE.search(markdown_text) or _HTML_TABLE_RE.search(markdown_text):
        errors.append("ATS_LAYOUT_TRAP: Tables detected. Use strict single-column plain bullets and headings only.")
    if _EMOJI_RE.search(markdown_text):
        errors.append("ATS_ICON_TRAP: Emoji/icon characters detected; ATS parsers often scramble icon glyphs.")

    # 3. Anti-AI-slop & em-dash check
    slop_hits = [phrase for phrase in BANNED_SLOP_PHRASES if re.search(rf"\b{re.escape(phrase)}\b", low_text)]
    if slop_hits:
        warnings.append(f"AI_SLOP_PHRASES: Replace generic buzzwords with concrete actions: {', '.join(slop_hits)}")
    em_dash_count = markdown_text.count("—")
    if em_dash_count > 3:
        warnings.append(f"EM_DASH_OVERUSE: Found {em_dash_count} em dashes (`—`); vary punctuation naturally.")

    # 4. Date shorthand check
    if _SHORT_YEAR_RE.search(markdown_text):
        warnings.append("DATE_FORMAT_RISK: Avoid `'23`-style year shorthand; use `Month YYYY` (e.g., `June 2023`).")

    # 5. Quantitative impact check
    bullet_lines = [ln for ln in markdown_text.splitlines() if ln.lstrip().startswith(("- ", "* ", "• "))]
    bullets_with_numbers = [ln for ln in bullet_lines if re.search(r"\d", ln)]
    if bullet_lines and len(bullets_with_numbers) < max(1, len(bullet_lines) // 3):
        warnings.append("LOW_METRICS: Fewer than 1/3 of bullets include concrete scope or numbers—verify if real metrics exist.")

    # 6. Truthful JD gap & unverified-claim guard
    jd_report: dict[str, Any] = {}
    if jd_text.strip():
        jd_terms = _extract_jd_terms(jd_text)
        matched = [t for t in jd_terms if re.search(rf"\b{re.escape(t.lower())}\b", low_text)]
        missing = [t for t in jd_terms if t not in matched]
        jd_report = {"matched_terms": matched, "true_gaps_not_in_resume": missing}

        if verified_skills is not None:
            ver_low = {s.lower().strip() for s in verified_skills if s.strip()}
            unverified = [t for t in matched if t.lower() not in ver_low and not any(t.lower() in v for v in ver_low)]
            if unverified:
                jd_report["terms_to_confirm_with_candidate"] = unverified

    passed = len(errors) == 0
    return {
        "ats_passed": passed,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "bullet_count": len(bullet_lines),
        "quantified_bullets": len(bullets_with_numbers),
        "jd_analysis": jd_report,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint a Markdown resume for ATS safety, AI slop, and JD gaps.")
    ap.add_argument("--resume", "-r", required=True, type=Path, help="Path to Markdown resume file.")
    ap.add_argument("--jd", type=Path, default=None, help="Optional Job Description text file.")
    ap.add_argument("--verified-skills", default="", help="Comma-separated verified candidate skills.")
    args = ap.parse_args()

    md_text = args.resume.read_text(encoding="utf-8-sig")
    jd_text = args.jd.read_text(encoding="utf-8-sig") if args.jd else ""
    skills = [s for s in args.verified_skills.split(",") if s.strip()] if args.verified_skills else None
    result = lint_resume(md_text, jd_text=jd_text, verified_skills=skills)
    emit_json(result)
    return 0 if result["ats_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
