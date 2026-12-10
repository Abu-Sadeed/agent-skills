# Session design

The aim is **storage strength**: the user can still use the skill weeks later, under pressure, in real code.
Being able to recall it right after a lesson (fluency) is not the goal.

## Principles (apply to every session)
1. **Retrieval first.** Open with 2–3 quick recall questions on the previous session or a due topic, asked before anything is shown.
2. **One new idea family per session.** New material uses blocked practice on a single topic. Interleave only in
   reviews, and only across topics that are already `needs-practice` or `verified`. Never introduce two
   confusable topics in one session (Kafka + RabbitMQ, goroutines + async/await).
3. **Zone of proximal development.** Start from the user's level and gaps in the profile. If they get everything right, go harder.
   If they miss most of it, step back to the prerequisite.
4. **Worked example → faded example → solve alone.** Show one fully, then a version with parts blank, then a fresh problem.
5. **Generation.** Ask the user to predict the output or behaviour before revealing it. Being wrong first helps it stick.
6. **Elaborate and explain back.** Ask "why does this work?" and "when would you NOT use it?". End with the user explaining it
   in 2–3 sentences, then correct their explanation.
7. **Tie it to work.** Frame examples on the kind of systems the user builds at work (from profile evidence). Write
   fresh generic code and never paste proprietary code into the profile repo.
8. **Short.** About 25 minutes, one tangible win. Stop while the user still has focus.
9. **Close with retrieval and gaps.** 3 closing questions. Record misses as gaps. Name the next session.

## Session types

### learn: new knowledge
- Output: `lessons/NNNN-<topic>-<slug>.html` (local, then open it with `xdg-open`, `open` or `start`), or in chat if it's short.
  Number = highest existing + 1.
- Structure: why it matters for the user's work (1 paragraph) → the core concept with one diagram or snippet →
  worked example → faded example → 3 predict-the-output or explain-why questions answered in chat → one primary source link
  (official docs, the spec, or a reputable book) → glossary terms.
- Record: `$LP record <topic> --type learn --note "<what was covered>"`. This makes the topic the active one.
  The engine refuses if prerequisites are missing or another topic is active: explain why and offer the right session instead.

### mcq: retrieval practice
- Use the `interactive-mcq` skill, local mode. Write the JSON in `<profile>/exams/`. **Tag every question's `topic`
  with a profile topic id.** Use 10–15 questions on the active topic, mostly application and scenarios. The 2–3 hardest
  should target the recorded gaps.
- After the user submits, they paste the next-exam prompt or give you the results JSON path. Then run
  `$LP record-results <file> --gaps`. With a pasted prompt only, use `$LP record <topic> --type mcq --score N`.

### lab: hands-on skill
- Output: `labs/<topic>/NNNN-<slug>/` with `README.md` (scenario, tasks, constraints, time box), starter code and
  **automated tests** in the topic's native tool (`go test`, `pytest`, JUnit, a shell check script…). Tests must fail
  on the starter code. Build it as several small tasks of rising difficulty, and add a stretch task.
- Mirror real work problems: a worker pool with graceful shutdown, an idempotent Kafka consumer, a rate-limited HTTP
  client, a SQL query to optimise.
- Hint ladder, given only when asked: 1 = point to the concept, 2 = point to the line or API, 3 = a partial solution.
  Note in the session log how many hints were used.
- Grade: run the tests yourself. Score = % of tests passing. Passed = all required tests pass with at most 2 hints.
  Review the code for idiom and design, and add style or design problems as gaps.
- Record: `$LP record <topic> --type lab --score N --passed|--failed --gap "..."`.

### review: spaced repetition
- For topics from `$LP due`. Interleaved MCQ via `interactive-mcq`: 2–3 questions per due topic, 15 at most, mixed
  order, tags = topic ids, and new questions rather than repeats. For a verified skill add one small timed coding task.
- Record: `$LP record-results <file> --type review --gaps`.

## Path within a topic
A new topic usually takes 3–6 sessions: learn → mcq → lab → learn (next subtopic) → … The engine promotes it to
`needs-practice` after 2 passed practice sessions. After 3 recent passes, `$LP next` suggests a `skill-check` to verify.
Only then does the next new topic start.

## Towards expert (levels 4–5)
Add advanced material when a topic is verified at 3: read stdlib or framework source, write design docs comparing
trade-offs, use performance profiling and benchmark labs, run failure-injection labs (timeouts, retries, partitions),
build a capstone project that recreates a work system from scratch, and have the user teach it back (write a short
explainer graded against the model). Repeat skill-check at level 4 and later level 5.

## Session log
Write `sessions/YYYY-MM-DD-<type>-<topic>.md`: goal, what was done, score, hints, gaps found, user's own
explanation (1–2 lines) and the next session. Keep it short.
