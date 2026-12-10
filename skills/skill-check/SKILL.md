---
name: skill-check
description: Verify the user's real level in one skill (e.g. Go, Kafka, Spring Boot) with a calibrated MCQ plus a hands-on lab with automated tests (plus an interview defense at level 4+), then mark it verified, needs-practice or does-not-know in the local learning profile. Use when the user says "verify my level in X", "skill check", "test me on X", "am I good enough at X", or when learn-session or `lp next` suggests a skill-check (e.g. unverified work skills). Needs the profiling skill.
---
# Skill check

Engine: `LP="python3 -I ~/.agents/skills/profiling/scripts/lp.py"`. Levels and statuses:
`~/.agents/skills/profiling/references/profile-model.md`.

## 1. Set up
- Load the profile (`$LP where`, pull) and the topic (`$LP status --json`). If the topic is missing, propose it with
  family, prereqs and target level, confirm, then `$LP add`.
- **Level to test:** the user's claimed level if unassessed, otherwise the current level + 1 (max 5). Tell the user
  the level and what it means, from the levels table.
- Tell them the rules: about 45 minutes in total (about 60 at level 4+), official docs allowed in the lab, no AI help, and unanswered questions count as wrong.

## 2. Part 1: calibrated MCQ (15 questions)
Use `interactive-mcq` in local mode, with the JSON in `<profile>/exams/` and `topic` = this topic id (or its subtopic ids).
Mix: 4 questions one level below, 8 at the tested level, 3 one level above. Favour scenarios, debugging and "what happens
if" questions over definitions. Get the score from the results JSON or the pasted prompt.

## 3. Part 2: hands-on lab (20–40 minutes)
Build `labs/<topic>/check-YYYY-MM-DD/` the same way as a learn-session lab (README, starter code, failing tests). The task should
need the tested level: a level-3 Go check means a small concurrent service with error handling and tests; a level-4
check adds a design trade-off or a performance constraint. The user solves it. Then run the tests and review the code.
Lab passed = every required test passes and there are no serious design or correctness problems in your review.

## Part 3 (level 4+ only): interview defense (about 15 minutes)
Level 4 means the user can defend trade-offs and alternatives, which an MCQ and a lab can't show. Run `interview-grill` in
`lightning` format at the tested depth, focusing on trade-offs and failure modes, and include one CV claim if the topic is a
CV topic. Use its score as `--interview-score`. Don't record it as a separate interview.

## 4. Record
`$LP record <topic> --type check --score <mcq %> --lab-passed|--lab-failed --level <tested level> [--interview-score <%>] --gap "..." --gap "..."`
- MCQ ≥ 80% and lab passed (and, at level 4+, interview ≥ 75%) → verified at that level. The engine refuses a level-4+
  check that has no interview score.
- MCQ 60–79%, or the lab failed → needs-practice at level − 1.
- Below 60% → needs-practice at level − 1, or does-not-know if the level tested was 0–1.

Add specific gaps (e.g. "context cancellation propagation", "consumer group rebalancing"), not vague ones.

## 5. Report and sync
Give the level, the status, what was strong, the gaps, and the next steps (usually a learn-session on the top gap). Write
`sessions/YYYY-MM-DD-check-<topic>.md`, then `$LP sync -m "check: <topic> level N"`.

**Quick placement** (many topics during profiling, user short on time): an 8–10 question MCQ only, recorded with
`$LP record <topic> --type placement --score N --level <tested>`. This sets a rough level and does not touch the
focus rule. It never sets `verified`.
