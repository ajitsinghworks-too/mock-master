---
name: mock-resume
description: 'Builds, tailors, and stress-tests ATS-safe, human-sounding resumes across any industry or role. Extracts real impact via short questions, checks Job Description gaps honestly without fabricating skills, lints out AI clichés and ATS traps, exports downloadable Markdown, Plain-Text, Print-to-PDF HTML, and Word (.docx), and hands off to "Defend Your Resume" mock interview mode. Use when the user asks to build, review, or tailor a resume or CV.'
---

# Mock Master Resume Builder (`mock-resume`)

Build an authentic, recruiter-ready, ATS-safe resume grounded strictly in the candidate's **real** experience—never fabricating skills or metrics, and never shipping "AI slop."

## Core Rules

1. **Zero Fabrication (Mandatory):** Never invent metrics, job titles, tools, or achievements to match a Job Description (JD). Missing JD skills go into an honest **Gap & Prep Report** (`mock-coach` helps prepare bridge answers)—never silently inserted onto the resume.
2. **Fact-Mining Before Writing:**
   - Load the candidate's active profile (`profile_manager.py load`) and past interview strengths/achievements (`learning_memory.py recall`) if `_mock/` exists.
   - If building from scratch or upgrading weak bullets, ask **short, focused questions** (1–2 at a time) about real scope, actions, constraints, and measurable outcomes (CAR/XYZ). Tag any unconfirmed numbers `[CONFIRM NUMBER]` rather than guessing.
3. **Strict ATS-Safe Single-Column Structure:**
   - Order: `# Full Name` → contact line in main body (`City, State | Phone | Email | LinkedIn/Portfolio`) → `## Summary` → `## Work Experience` → `## Skills` → `## Education`.
   - Consistent `Month YYYY – Month YYYY` dates.
   - **Never** use Markdown/HTML tables, multi-column layouts, text boxes, progress bars, headers/footers, or emojis/icons inside the resume.
4. **Anti-AI-Slop Voice:** Avoid corporate clichés (`spearheaded`, `synergistic`, `dynamic`, `leveraged`, `orchestrated`, `results-driven`, `proven track record of success`) and excessive em dashes (`—`). Write crisp, natural human prose.
5. **Lint & Export All 4 Downloadable Formats:**
   - Run `python "{skill-root}/../mock/scripts/resume_lint.py" --resume <draft.md>` (add `--jd <jd.txt>` and `--verified-skills "..."` when tailoring) and fix every `ATS_*` error or AI-slop warning before finalizing.
   - Run `python "{skill-root}/../mock/scripts/resume_export.py" --input <draft.md> --slug <name-role>` to write all **4 downloadable files** into `_mock-output/resumes/<slug>/` (or `--out-dir` if user specifies):
     - `.md` (editable Markdown source)
     - `.txt` (exact linear ATS copy-paste preview)
     - `.html` (single-column print-ready view with **Print / Save as PDF** button)
     - `.docx` (native Word document)
6. **Closed-Loop "Defend Your Resume" Handoff:**
   - Once exported, offer to launch `mock-coach` / `mock-panel` to grill the candidate on their 3 strongest bullets so they walk into the interview ready to defend every word.
