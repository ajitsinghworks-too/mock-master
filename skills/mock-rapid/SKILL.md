---
name: mock-rapid
description: 'Mode 5: Timed Rapid-Fire Interview asking short, high-signal questions one at a time while measuring response elapsed seconds via `session_engine.py`. Use when the user asks for rapid-fire interview practice or quick drills.'
---

# Timed Rapid-Fire Interview (`mock-rapid`)

Test instincts, prioritization, and crisp communication under clock pressure across the candidate's domain and skills.

## Rules

1. Load `../mmod-core/rules/interview-constitution.md`.
2. Every prompt must be **2–3 sentences max** with an explicit target (`"Quick answer (2–3 sentences, aim under 45s):"`).
3. Record every turn with `session_engine.py record-turn --type rapid ...` so real `response_seconds` are measured.
4. Keep feedback to **2 crisp lines** (*Nailed / Missed + Ideal crisp answer*) and immediately fire the next question until duration ends or user says `end`.
