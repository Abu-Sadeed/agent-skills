---
name: interactive-mcq
description: Generate an interactive multiple-choice mock exam (default 30 questions, mixed difficulty) from supplied documents, verified internet sources, or general AI knowledge, with a Submit button, scoring, explanations, Retake and Next mock exam. Use when the user asks for an MCQ quiz, mock exam, practice test, multiple-choice questions, or exam preparation/revision. For open-ended grilling after finishing a book chapter, use book-grill instead.
---
# Interactive MCQ examination

## 1. Scope
- Identify topic, source, difficulty and question count. Defaults: **30 questions, mixed difficulty** (about 30% easy, 50% medium, 20% hard).
- Follow-up exams: target the weak topics and missed questions from the previous result (pasted prompt or results JSON). Never repeat a question verbatim.

## 2. Sources
- **Supplied documents:** read them before writing questions and keep their terminology. Cite page, slide or section only if you actually saw it there. Never invent page references.
- **Internet:** research credible sources and verify every answer. Cite the link.
- **General knowledge:** no source is needed. Leave the source field empty.

## 3. Writing questions
- Mix recall, conceptual distinctions, scenarios and application.
- Four plausible options, exactly one best answer, all options unique.
- Spread correct-answer positions evenly. Avoid ambiguity, "all/none of the above", and answer-length clues.
- Give every question a short topic tag (used for grouping and weak-topic analysis) and an explanation of why the answer is right and the tempting distractor is wrong.

## 4. Delivery: pick by environment

### A. Web chat UI with native forms (e.g. ChatGPT web)
This is the primary target. Use the client's native interactive form/widget controls, not an HTML page.
- Render all questions together in one form, optionally grouped by topic, with shared answer state and a progress count (answered / total).
- Do not reveal correctness on selection. Before submission, state that unanswered questions count as incorrect.
- **Submit examination** updates the same interface: lock selections, show the score, and for every question show correct/incorrect, the correct answer, the explanation and the source (if any).
- Offer **Retake** (same questions, cleared) and **Next mock exam** (send weak topics and missed questions to the next turn) where supported.
- Don't claim scores are saved persistently unless verified.

### B. Terminal or agents without form UI (Claude Code, Codex CLI, etc.)
Build a **local** HTML exam from the bundled template. Never publish it to the cloud or as a hosted artifact.
1. Write the questions as JSON (schema below) to `./mcq-exams/<topic-slug>.json` in the current working directory.
2. Build and open it:
   `python3 -I <skill-dir>/scripts/build_exam.py ./mcq-exams/<topic-slug>.json`
   This validates the questions, writes `./mcq-exams/<topic-slug>-<YYYY-MM-DD>.html` and opens it in the default browser. Use `--no-open` if no display is available, and tell the user the path.
3. Tell the user that after submitting, the page offers **Copy next-exam prompt** (paste it back into the chat) and **Download results JSON** (give the agent its path). Either one starts the next, targeted exam.

```json
{
  "title": "Operating Systems: Mock Exam 1",
  "source": "os-notes.pdf",
  "questions": [
    {
      "topic": "Scheduling",
      "question": "Which scheduling algorithm can cause starvation of long jobs?",
      "options": ["Round robin", "Shortest job first", "FCFS", "Multilevel feedback with aging"],
      "answer": 1,
      "explanation": "SJF keeps picking shorter jobs, so a long job may wait forever. Aging prevents this.",
      "source": "p. 42"
    }
  ]
}
```
`answer` is the 0-based index of the correct option. `source` is optional per question.

### C. Neither available
Explain the limitation and offer a numbered list with A–D options. The user replies with answers (e.g. `1B 2D ...`) and you grade after they submit, in the same format as above. Don't use written open-ended questions unless requested.

## 5. Before delivery
Check the question count, one correct answer each, unique options, the answer-position spread and source grounding. For A, check that the scoring and button callbacks work. For B, check that the build script reports no errors.
