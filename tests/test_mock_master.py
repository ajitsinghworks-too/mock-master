#!/usr/bin/env python3
"""Unit tests for Mock Master profile manager, session timer/adaptive engine, learning memory, and manifests."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PLUGIN_ROOT / "skills" / "mock" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import knowledge  # noqa: E402
import learning_memory  # noqa: E402
import profile_manager  # noqa: E402
import session_engine  # noqa: E402
import setup as mock_setup  # noqa: E402


class TestMockMasterEngine(unittest.TestCase):
    def test_profile_and_start_difficulty_calibration(self) -> None:
        self.assertEqual(profile_manager.recommend_start_difficulty("entry", 0), 1)
        self.assertEqual(profile_manager.recommend_start_difficulty("intermediate", 3), 3)
        self.assertEqual(profile_manager.recommend_start_difficulty("senior", 5), 4)
        self.assertEqual(profile_manager.recommend_start_difficulty("executive", 10), 5)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Without _mock/, does not litter disk
            ephemeral = profile_manager.save_profile(
                root,
                domain="Digital Marketing",
                role="Digital Marketing Manager",
                years_experience=5,
                current_level="mid",
                target_level="senior",
                skills=["SEO", "Google Ads"],
                improvement_areas=["Attribution"],
            )
            self.assertFalse(ephemeral["saved"])
            self.assertFalse((root / "_mock").exists())

            mock_setup.init_or_refresh(root, PLUGIN_ROOT / "skills" / "mock")
            saved = profile_manager.save_profile(
                root,
                domain="Digital Marketing",
                role="Digital Marketing Manager",
                years_experience=5,
                current_level="mid",
                target_level="senior",
                skills=["SEO", "Google Ads"],
                improvement_areas=["Attribution"],
            )
            self.assertTrue(saved["saved"])
            self.assertEqual(saved["profile"]["recommended_start_difficulty"], 4)
            loaded = profile_manager.load_profile(root)
            self.assertTrue(loaded["found"])
            self.assertEqual(loaded["profile"]["domain"], "Digital Marketing")

    def test_timer_pause_resume_and_adaptive_difficulty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mock_setup.init_or_refresh(root, PLUGIN_ROOT / "skills" / "mock")
            t0 = datetime(2026, 12, 12, 10, 0, 0, tzinfo=timezone.utc)

            started = session_engine.start_session(
                root, profile_id="dm-mgr", mode="scenario", start_difficulty=3, duration_minutes=30, now=t0
            )
            self.assertEqual(started["session"]["difficulty"], 3)

            # Pause after 60s, resume 5 minutes later -> paused time excluded
            session_engine.pause_session(root, now=t0 + timedelta(seconds=60))
            resumed = session_engine.resume_session(root, now=t0 + timedelta(seconds=360))
            self.assertEqual(resumed["elapsed_seconds"], 60.0)

            # Excellent answer at +30s -> difficulty steps up to L4
            turn1 = session_engine.record_turn(
                root,
                topic="Conversion Drop Diagnosis",
                question_type="scenario",
                outcome="excellent",
                scores={c: 9.0 for c in session_engine.CRITERIA},
                now=t0 + timedelta(seconds=390),
            )
            self.assertEqual(turn1["next_difficulty"], 4)
            self.assertEqual(turn1["elapsed_seconds"], 90.0)

            # Incomplete answer -> holds at L4 and recommends probe
            turn2 = session_engine.record_turn(
                root,
                topic="Attribution Modeling",
                question_type="scenario",
                outcome="good_incomplete",
                scores={c: 7.0 for c in session_engine.CRITERIA},
                now=t0 + timedelta(seconds=420),
            )
            self.assertEqual(turn2["next_difficulty"], 4)
            self.assertTrue(turn2["probe_recommended"])

            # Incorrect answer -> steps down to L3
            turn3 = session_engine.record_turn(
                root,
                topic="ROAS Forecasting",
                question_type="scenario",
                outcome="incorrect",
                scores={c: 4.0 for c in session_engine.CRITERIA},
                now=t0 + timedelta(seconds=450),
            )
            self.assertEqual(turn3["next_difficulty"], 3)

            summary = session_engine.end_session(root, now=t0 + timedelta(seconds=460))
            self.assertEqual(summary["questions_completed"], 3)
            self.assertEqual(summary["difficulty_trajectory"], [3, 4, 4, 3])
            self.assertEqual(summary["elapsed_mmss"], "02:40")

            # Feed into cross-session self-learning memory
            ing = learning_memory.ingest_session_summary(
                root,
                profile_id="dm-mgr",
                session_summary=summary,
                misconceptions=["Confused ROAS with contribution margin"],
                communication_note="Clear structure on diagnostics",
                improvement_actions=["Practice multi-touch attribution cases"],
            )
            self.assertTrue(ing["saved"])
            recalled = learning_memory.recall_learning(root, "dm-mgr")
            self.assertEqual(recalled["sessions_completed"], 1)
            self.assertEqual(recalled["priority_weak_areas"][0]["topic"], "ROAS Forecasting")
            self.assertIn("Conversion Drop Diagnosis", recalled["strong_areas"])

    def test_manifests_modules_domains_and_evals(self) -> None:
        manifests = [PLUGIN_ROOT / "plugin.json", *PLUGIN_ROOT.glob(".*-plugin/plugin.json")]
        self.assertEqual(len(manifests), 5)
        for m in manifests:
            data = json.loads(m.read_text(encoding="utf-8"))
            self.assertEqual(data["name"], "mock-master")

        digest = knowledge.collect_digest(PLUGIN_ROOT / "skills")
        self.assertEqual({m["code"] for m in digest["modules"]}, {"core", "modes", "domains"})
        self.assertEqual(len(digest["domains"]), 7)
        self.assertIn("mock-coach", digest["skills"])
        self.assertIn("mock-resume", digest["skills"])
        self.assertIn("mock-panel", digest["skills"])

        for eval_name in ("interview-traps.json", "resume-traps.json"):
            eval_data = json.loads((PLUGIN_ROOT / "evals" / eval_name).read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(eval_data["cases"]), 3)
        self.assertTrue((PLUGIN_ROOT / "assets" / "icon.png").is_file())


class TestResumeBuilder(unittest.TestCase):
    def test_linter_catches_ats_traps_slop_and_unverified_jd_claims(self) -> None:
        import resume_lint  # noqa: E402

        bad_resume = (
            "# Jane Doe\n"
            "📧 jane@example.com\n\n"
            "## My Journey\n"
            "Spearheaded synergistic initiatives—built—with—dynamic—speed in '23.\n\n"
            "| Skill | Level |\n|---|---|\n| Snowflake | Expert |\n"
        )
        res = resume_lint.lint_resume(
            bad_resume,
            jd_text="Seeking engineer skilled in Python, Snowflake, and Kubernetes.",
            verified_skills=["Python", "PostgreSQL"],
        )
        self.assertFalse(res["ats_passed"])
        joined_errs = " ".join(res["errors"])
        joined_warns = " ".join(res["warnings"])
        self.assertIn("ATS_LAYOUT_TRAP", joined_errs)
        self.assertIn("ATS_ICON_TRAP", joined_errs)
        self.assertIn("AI_SLOP_PHRASES", joined_warns)
        self.assertIn("EM_DASH_OVERUSE", joined_warns)
        self.assertIn("DATE_FORMAT_RISK", joined_warns)
        self.assertIn("Kubernetes", res["jd_analysis"]["true_gaps_not_in_resume"])
        self.assertIn("Snowflake", res["jd_analysis"]["terms_to_confirm_with_candidate"])

    def test_exports_all_4_formats_and_valid_ooxml_docx(self) -> None:
        import xml.etree.ElementTree as ET
        import zipfile
        import resume_export  # noqa: E402
        import resume_lint  # noqa: E402

        clean_md = (
            "# Alex Rivera\n"
            "Austin, TX | alex@example.com | linkedin.com/in/alexrivera\n\n"
            "## Summary\n"
            "Backend engineer with 5 years building payment APIs and high-throughput R&D services.\n\n"
            "## Work Experience\n"
            "### Senior Software Engineer — Acme Pay (June 2022 – Present)\n"
            "- Cut checkout API p99 latency from 420ms to 115ms (<120ms SLA) for 2M daily requests.\n"
            "- Built idempotent retry queues handling $18M/day in R&D settlement volume.\n\n"
            "## Skills\n"
            "- Python, PostgreSQL, REST APIs, Docker, CI/CD\n\n"
            "## Education\n"
            "- B.S. Computer Science, UT Austin (May 2020)\n"
        )
        lint = resume_lint.lint_resume(clean_md)
        self.assertTrue(lint["ats_passed"])

        with tempfile.TemporaryDirectory() as tmp:
            out = resume_export.export_all(clean_md, Path(tmp), "alex-rivera")
            files = out["files"]
            for key in ("markdown", "ats_plain_text", "print_pdf_html", "word_docx"):
                self.assertTrue(Path(files[key]).is_file(), f"Missing {key}")

            html_txt = Path(files["print_pdf_html"]).read_text(encoding="utf-8")
            self.assertNotIn("<table", html_txt.lower())
            self.assertIn("R&amp;D", html_txt)

            txt_preview = Path(files["ats_plain_text"]).read_text(encoding="utf-8")
            self.assertLess(txt_preview.index("SUMMARY"), txt_preview.index("WORK EXPERIENCE"))
            self.assertLess(txt_preview.index("WORK EXPERIENCE"), txt_preview.index("SKILLS"))
            self.assertLess(txt_preview.index("SKILLS"), txt_preview.index("EDUCATION"))

            # Validate OOXML .docx integrity and XML well-formedness
            with zipfile.ZipFile(files["word_docx"], "r") as zf:
                self.assertIsNone(zf.testzip())
                names = set(zf.namelist())
                self.assertEqual(
                    names, {"[Content_Types].xml", "_rels/.rels", "word/styles.xml", "word/document.xml"}
                )
                for name in names:
                    ET.fromstring(zf.read(name))
                doc_xml = zf.read("word/document.xml").decode("utf-8")
                self.assertIn("R&amp;D", doc_xml)
                self.assertNotIn("<w:tbl", doc_xml)


if __name__ == "__main__":
    unittest.main()
