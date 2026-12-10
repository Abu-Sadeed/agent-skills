---
name: learn-session
description: Run one personalised study session (a learning lesson, an MCQ practice, a hands-on lab or a spaced review) chosen from the user's local learning profile, then update the profile. Sessions follow prerequisites and the one-new-topic focus rule, and are built for long-term retention. Use when the user says "start a session", "teach me something", "what should I study today", "let's practice", "give me a lab", "review time", or "quiz me on my weak topics". Needs the profiling skill. To verify a level, use skill-check; for interview practice, use interview-grill.
---
# Learning session

Engine: `LP="python3 -I ~/.agents/skills/profiling/scripts/lp.py"`. Data model:
`~/.agents/skills/profiling/references/profile-model.md`. How to design each session:
[references/session-design.md](references/session-design.md). Read it before running the session.

## 1. Load
- `$LP where`. If there is no profile, or `$LP next` says the profile is unconfirmed, switch to the `profiling` skill first.
- `git -C "$($LP where)" pull --rebase -q` if it has a remote. Then run `$LP next` and `$LP status`.

## 2. Choose the session
- If the user asked for something specific, check it fits: `$LP prereqs <topic>`. Also check the focus rule (one topic in `learning`).
  If it's blocked, say what blocks it and offer the prerequisite or the active topic instead. Go ahead only if the user
  insists, and then pass `--force`.
- Otherwise take the top item of `$LP next`:
  - `review`: due topics first, so knowledge doesn't fade
  - `skill-check`: hand over to the `skill-check` skill. If it's marked "deferred: focus-first is on", skip it and
    continue the active topic unless the user asks for the check
  - `interview`: hand over to the `interview-grill` skill
  - `learn`, `mcq` or `lab`: continue the active topic in the learn → mcq → lab cycle
  - `start`: a new topic whose prerequisites are met. Confirm the choice with the user, then run a learn session
- **Book-driven topics**: if the active topic is a book the user is reading (the topic's evidence names a book, or its
  workspace has `AGENTS.md` / `PROGRESS.md`), the cycle follows the chapters: the user reads a chapter, then `book-grill` grills
  that chapter, and that grill counts as the mcq step. The learn step clarifies the chapter's hard parts using the
  internals ladder, and the lab builds the chapter's ideas from scratch. Record a book-grill as
  `$LP record <topic> --type mcq --score <grill %> --note "book-grill ch N"`.
- State the plan in one line: type, topic, goal, about 25 minutes. Then begin.

## 3. Run it
Follow the matching section of `references/session-design.md`. Open with retrieval and end with retrieval plus an explain-back.
Material lives in the profile repo: `lessons/`, `exams/`, `labs/`. Open HTML files locally, and never publish them to the cloud.

## 4. Record and sync
1. `$LP record ...` or `$LP record-results ...` with the real score. Never round up and never record a session that wasn't done.
2. Write `sessions/YYYY-MM-DD-<type>-<topic>.md` (format in the design reference).
3. Tell the user what changed (status, level, next review date) and the next recommended session.
4. `$LP sync -m "session: <type> <topic>"`.
