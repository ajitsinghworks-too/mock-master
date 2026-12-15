<p align="center">
  <img src="assets/icon.png" alt="Mock Master Logo" width="128" height="128" />
</p>

<h1 align="center">Mock Master (<code>mock-master</code>)</h1>

<p align="center">
  <strong>Universal, Adaptive, Self-Learning AI Interview Preparation Plugin</strong><br/>
  Any Domain &bull; 5 Progressive Levels &bull; 7 Interview Modes &bull; Real Session Timer &bull; 7-Criterion Scoring
</p>

<p align="center">
  <a href="#quick-install-1-command">Quick Install</a> &bull;
  <a href="USER-GUIDE.md">User Guide</a> &bull;
  <a href="#7-interview-modes">Interview Modes</a> &bull;
  <a href="#5-level-adaptive-engine">Adaptive Engine</a>
</p>

> **New to Mock Master?** Read the plain-English **[Complete User Guide](USER-GUIDE.md)** for a 60-second setup, example prompts, and tips.

---

## Quick Install (1 Command)

Clone or download ZIP, extract, then run one command inside `mock-master`:

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### macOS / Linux (Bash)

```bash
chmod +x install.sh && ./install.sh
```

Supports **Antigravity**, **Claude Code**, **Cursor**, and **Codex** (`global` or `project`). Works immediately in chat even without Python; **Python 3.11+** enables the real wall-clock timer, pause/resume state, and cross-session self-learning memory.

---

## Core Capabilities

- **Any Domain or Role (Zero Restrictions):** Built-in scenario packs for Digital Marketing, Sales, Support, Finance, Accounting, Banking, Software Dev, QA, Data Analytics, Cybersecurity, HR, Operations, Project/Business Management, Business Analysis, Healthcare, and Engineering—plus dynamic calibration for *any* custom industry or job title.
- **8-Field Candidate Profile (`profile_manager.py`):** Domain, Role, Years of Experience, Current Level, Target Interview Level, Skills/Tools, Improvement Areas, and Preferred Duration.
- **Best-Learning Probing Loop (`after-probe` Default):** Never spoils the ideal answer prematurely—challenges you with follow-ups (*"Why this approach? What alternatives? What if scale/budget shifts?"*) before giving structured feedback.
- **5-Level Adaptive Difficulty (`L1`–`L5`):** Scales conceptual complexity up or down dynamically based on real answer quality (`session_engine.py`).
- **Real Wall-Clock Timer & Controls:** Live header (`Mode | Q# | Difficulty | Time MM:SS / Target | Status`) with `pause`, `resume`, and `end` anytime.
- **Cross-Session Self-Learning (`learning_memory.py`):** Remembers strengths, weak areas, recurring misconceptions, communication notes, stress performance, and 7-criterion rolling averages to drive future sessions and Mode 6 drills.
- **ATS-Safe Resume Builder (`/mock-resume`):** Interviews you to uncover real impact, checks Job Description gaps honestly without fabricating skills, strips AI clichés via `resume_lint.py`, exports 4 downloadable formats (`.md`, `.txt`, Print-to-PDF `.html`, and native `.docx`), and lets you stress-test your bullets in a live mock interview.

---

## 7 Interview Modes

| Mode | Command / Route | Best For |
|---|---|---|
| **1. Full Mock Interview** | `/mock` → `mock-coach` | Complete realistic end-to-end simulation |
| **2. Technical / Domain** | `/mock-coach` | Deep practical expertise in your tools & domain |
| **3. Scenario-Based** | `/mock-coach` | Mandatory real-world business & problem-solving cases |
| **4. HR & Behavioral** | `/mock-behavioral` | STAR probing, leadership, conflict, and ownership |
| **5. Rapid-Fire** | `/mock-rapid` | Short, fast, timed drills measuring response speed |
| **6. Weak-Area Improvement** | `/mock-coach` | Drills targeting concepts you previously missed |
| **7. Expert Challenge** | `/mock-coach` / `/mock-panel` | `L4–L5` strategic, executive, and panel curveballs |

---

## Running Tests & Publishing to Git

```powershell
python -B -m unittest discover -s tests -v
```

```powershell
git init
git add .
git commit -m "feat: initial mock-master universal interview plugin"
```
