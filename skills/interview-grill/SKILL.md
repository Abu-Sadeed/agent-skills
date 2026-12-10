---
name: interview-grill
description: Hardcore mock technical interview on one skill from the user's learning profile or CV (e.g. Kafka, Go concurrency, Spring Boot, Postgres, WebSockets). A demanding senior interviewer drills every answer down a depth ladder (what → how to use it → how it works inside → why this design, the alternatives and why not → failure modes and edge cases), challenges claims from the CV, and keeps pushing until the knowledge breaks. Then it scores the depth reached, writes model answers to rehearse and records the result in the profile. Use when the user says "interview me on X", "mock interview", "grill me like an interviewer", "hardcore grill", "make X interview-proof", "can I defend X in an interview", "CV defense", or when `lp next` or skill-check asks for an interview. For a book chapter use book-grill; for a plan or decision use grilling. Needs the profiling skill.
---

# Interview grill

The goal: no question about a topic on the user's CV can stop them, and their confidence is **earned** because they
have held up under real pressure. This is not a lesson. Teaching comes in the debrief, not during the interview.

Engine: `LP="python3 -I ~/.agents/skills/profiling/scripts/lp.py"`. Levels and statuses:
`~/.agents/skills/profiling/references/profile-model.md`. Question design: [references/depth-ladder.md](references/depth-ladder.md).
Read it before planning.

## 1. Set up
1. Load the profile: `$LP where`, then `git -C <dir> pull --rebase -q` if it has a remote, then `$LP status --json`.
   If the topic is missing, propose it (family, prereqs, target, `--cv` if it's on the CV), confirm, then `$LP add`.
2. **Target depth** = the topic's `target_level` (usually 4 for CV topics), capped at 5. If the topic is far below it
   (`level` + 2 < target), say so and offer the lower depth. An interview at a depth the user can't reach yet only shows gaps
   that a learn-session would teach faster.
3. **Read the evidence**: the topic's evidence lines, `sources/resume*` (what the CV *claims*), and past
   `interviews/*-<topic>.md` (old breaking points to re-test). If the evidence says the user's real role was narrower than
   the CV wording (for example "feature work in a senior-led codebase"), grill the CV wording anyway, because a real interviewer will.
4. **Format**, ask once with defaults:
   - `full` (default): about 40 minutes, 5–7 threads.
   - `lightning`: about 15 minutes, 3 threads (the interview part of a level-4+ skill-check uses this).
   - `cv-defense`: only the CV bullets that involve this topic.
   - `loop`: several CV topics in one interview, the way a real onsite mixes them. Record each topic separately.
5. State the rules: no notes, no docs, no AI. "I don't know" is allowed and costs far less than a bluff. Say "pause" to stop
   and get scored on what's done. Each "hint" request costs points.

## 2. Plan (silently)
Follow `references/depth-ladder.md`: choose the threads, write a ladder of probes for each one down to the target rung, and
prepare the challenges. Ground every expected answer in authoritative sources (official docs, specs, source code, standard
books). If you're unsure of a fact or it depends on the version, check it before asking, or don't ask it. Never grade
against something you invented.

## 3. Run the interview
- **One question at a time**, like a real interviewer. Wait for the answer.
- **Drill down**: after each answer, ask the next rung of the same thread ("why?", "what happens underneath?", "what
  would you use instead, and why not that?"), until the user holds the target rung solidly or the answer breaks.
  Use at most 4 follow-ups per thread, then move on.
- **Don't teach, hint or nod** during the interview. No "great!", no correcting. A neutral "noted" and the next question.
  If the user asks for the answer, say it's coming in the debrief.
- **Pressure that real interviews apply**: "how do you know?", "give me a number", "what if the node dies right
  there?", "at 100× the traffic?", "your teammate says <plausible wrong claim>: convince them".
  Now and then challenge a **correct** answer ("are you sure?") to test conviction. Holding firm on a right answer is a skill.
- **Scorecard (private)** per thread: rung reached (D1–D5), and flags: `bluff` (confident and wrong), `vague`
  (no mechanism), `held` (kept a correct answer when challenged), `caved` (dropped a correct answer), `recovered`
  (corrected themselves), `hint`.
- Be firm, terse and professional. Never insulting, never fake-friendly.

## 4. Debrief
After the last thread, or "pause":
1. **Scorecard table**: thread | rung reached / target | flags | verdict.
2. **Score**: each thread scores `min(reached / target, 1)`. A `bluff` halves that thread and each `hint` costs 0.1.
   Overall % = mean × 100, rounded down.
   **Pass** = ≥ 75% with no bluff on the core-mechanism thread. **Depth held** = the highest rung held in at least half the threads.
3. **At each breaking point**: the model answer in 3–6 sentences, plus one primary-source link. Write CV-claim answers as
   situation → what I did → how it works → trade-off → result.
4. **Confidence calibration**: list where they were right and held firm (keep that confidence), where they were right
   but caved (trust it more), and where they bluffed (the habit to kill). Confidence comes only from this evidence, never from praise.
5. **CV honesty**: if a CV bullet couldn't be defended, offer two options: learn it up to the claim (name the
   sessions), or reword the bullet to something true and defensible ("contributed to…", "implemented X within…").
   Never help fabricate experience.
6. **Drill list**: 3–5 concrete actions (a learn-session on the top gap, a lab, a diagram to draw from memory, a 2-minute
   spoken explanation to record).

Save it all to `<profile>/interviews/YYYY-MM-DD-<topic>.md` (create the folder if needed): format, target, scorecard,
breaking points, model answers, calibration and the drill list. That file is the user's rehearsal sheet.

## 5. Record and sync
1. `$LP record <topic> --type interview --score <overall %> --level <target depth> --gap "<specific breaking point>" ...`
   (for `loop`, once per topic). Gaps must be specific, e.g. "Kafka: ISR shrink + acks=all durability" and not "Kafka internals".
   Never round up.
   - The engine reschedules the topic's review, demotes a verified topic after a failed interview (under 60%), and gives an
     unassessed topic a rough level only. Interviews never set `verified`. Only skill-check does.
2. Write a short `sessions/YYYY-MM-DD-interview-<topic>.md` that points to the interviews file.
3. Tell the user the score, the depth held, the top gap and the next step. Re-interview the same topic after 1–2 weeks of drills.
4. `$LP sync -m "interview: <topic> <score>%"`.

**Inside a skill-check** (level 4+): run `lightning` on the trade-off and failure threads, and don't record it separately.
Hand the % back to skill-check for `--interview-score`.
