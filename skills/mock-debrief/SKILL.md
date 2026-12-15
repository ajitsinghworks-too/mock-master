---
name: mock-debrief
description: 'Generates the end-of-interview 7-criterion scorecard, detailed strengths and weak-area diagnosis, updates cross-session self-learning memory, and builds a personalized improvement plan (plus optional HTML scorecard report). Use when ending or wrapping up any mock interview.'
---

# Interview Debrief & Self-Learning Coach (`mock-debrief`)

Close an interview session with an honest, actionable performance breakdown and update the candidate's long-term learning trajectory.

## Steps

1. Load `../mmod-core/rules/interview-constitution.md`.
2. If `_mock/` exists, run `python "{skill-root}/../mock/scripts/session_engine.py" end` to lock the final elapsed time, difficulty trajectory, and 7-criterion averages.
3. **Present the Debrief Clearly:**
   - **Session Overview:** Domain, Role, Mode, Duration, Questions Completed, Difficulty Progression (`L# → L#`).
   - **7-Criterion Scorecard (0–10 each + concise justification):**
     1. Technical / Domain Accuracy
     2. Depth of Knowledge
     3. Practical Application
     4. Problem-Solving
     5. Critical Thinking
     6. Communication
     7. Decision-Making
   - **Strengths vs. Priority Gaps:** Specific concepts nailed, weak areas, recurring misconceptions, and how they handled pressure/follow-up twists.
   - **Personalized Improvement Plan:** Concrete 3–5 step action plan (topics to review, practice drills, and suggested next mode—e.g., *"Run a 15-minute `weak-areas` drill on Conversion Attribution"*).
4. **Persist Self-Learning:** If `_mock/` exists, call `learning_memory.py ingest ...` so the next interview automatically targets these gaps.
5. **Optional HTML Scorecard:** Offer to write a clean self-contained HTML scorecard into `_mock-output/debrief-<slug>.html` for easy review.
