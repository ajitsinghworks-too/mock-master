# Mock Master — Complete User Guide

Welcome! **Mock Master** helps anyone prepare for job interviews in *any* field—whether you are in Digital Marketing, Accounting, Finance, HR, Sales, Software, Healthcare, Operations, or a specialized niche.

---

## 1. How to Install (60 Seconds)

1. **Get the folder:** Click **Code → Download ZIP** on GitHub and extract it (or `git clone`).
2. **Run the installer** inside the extracted `mock-master` folder:
   - **Windows (PowerShell):** `powershell -ExecutionPolicy Bypass -File .\install.ps1`
   - **Mac / Linux (Terminal):** `chmod +x install.sh && ./install.sh`
3. Pick your AI tool (`1` Antigravity, `2` Claude Code, `3` Cursor, `4` Codex, `5` All) and choose **`1` (Global)**.
4. Restart or refresh your AI tool if `/mock` commands don't appear immediately.

---

## 2. How an Interview Works

1. **Tell `/mock` about yourself** (or just type naturally in one sentence, e.g., *"Prepare me for a Senior Digital Marketing Manager interview, 5 years experience, SEO/Google Ads/Analytics, 30 minutes"*):
   - Domain/Industry, Target Role, Years of Experience, Current Level, Target Level, Key Skills, Areas to Improve, and Duration.
2. **Answer one real-world question at a time:**
   - Every turn starts with a live header showing your **Mode**, **Question #**, **Difficulty (`L1`–`L5`)**, and **Elapsed Time**.
   - You can type your answer—or use your device/IDE's **voice dictation** to speak naturally.
3. **Expect realistic follow-up challenges:**
   - Just like a real human interviewer, Mock Master won't immediately hand you the textbook answer. It first asks *"Why did you choose that? What if budget drops? What alternatives did you consider?"*, then gives clear feedback (`after-probe` mode—or saves all feedback until the end if you prefer strict exam mode).
4. **Control the clock anytime:**
   - Type **`pause`** to freeze the timer, **`resume`** to continue, or **`end`** to jump straight to your **7-Criterion Scorecard & Personalized Learning Plan**.

---

## 3. Commands Cheat Sheet

| Command | What It Does |
|---|---|
| **`/mock`** | Onboard your 8-field profile, pick a mode (1–7), or check saved progress |
| **`/mock-coach`** | Run Full Mock, Technical/Domain, Scenario, Weak-Area, or Expert Challenge rounds |
| **`/mock-panel`** | Practice in front of **two interviewers** (Hiring Lead + Technical/Strategic Challenger) |
| **`/mock-rapid`** | Fast, timed rapid-fire questions tracking how quickly you respond |
| **`/mock-behavioral`** | HR, leadership, teamwork, and conflict interviews with deep STAR probing |
| **`/mock-debrief`** | Generate your 7-dimension scorecard, learning plan, and optional HTML report |
| **`/mock-resume`** | Build or tailor an ATS-safe resume (exports `.md`, `.txt`, `.html`→PDF, and `.docx`) + "Defend Your Resume" interview drill |
| **`/mock-customize`** | Customize feedback timing, default duration, or interviewer personas |

---

## 4. How Self-Learning Makes You Stronger Every Session

When you initialize `_mock/` in a folder (`mock` setup), Mock Master remembers across sessions:
- Concepts you **nailed** vs. concepts you **missed or misunderstood**.
- Rolling scores across **7 criteria** (Accuracy, Depth, Practical Application, Problem-Solving, Critical Thinking, Communication, Decision-Making).
- How you performed under tough follow-up pressure.

Next time you start a **Weak-Area Improvement** drill (or a **Full Mock**), Mock Master automatically focuses on your past blind spots until you master them!
