# Profile model

Shared by `profiling`, `learn-session` and `skill-check`. The engine (`scripts/lp.py`) enforces these rules.
Never edit `profile.json` by hand.

## Topics
- **id**: kebab-case, stable (`go`, `go-concurrency`, `spring-boot`, `kafka`). MCQ topic tags must use these ids.
- **family**: groups related topics (`go`, `jvm`, `messaging`, `databases`). **parent**: the broader topic for a subtopic.
- Split big topics into subtopics a session can cover: `go` → `go-concurrency`, `go-testing`, `go-http`, `go-generics`.
- **prereqs**: `{topic-id: minimum level}`. Add them whenever one topic builds on another. A topic cannot start
  until every prereq has that level *and* has been assessed.
- **work**: true if the user uses it at their job. Work topics are verified first and get priority.
- **evidence**: where a claim comes from (resume line, project, chat history). **gaps**: specific weak points.

## Levels (0–5)
| Level | Name | The user can… |
|---|---|---|
| 0 | none | not use it |
| 1 | aware | explain what it is and when to use it |
| 2 | beginner | do guided tasks and read existing code with help |
| 3 | working | build and debug ordinary features alone (job-ready) |
| 4 | advanced | design systems with it, reason about trade-offs and performance, review others' work |
| 5 | expert | handle edge cases and internals, teach it, make architectural calls |

Default target: 3, and 4–5 for the user's core work stack or stated goals.

## Statuses
`unassessed` → `does-not-know` → `learning` → `needs-practice` → `verified`

| Status | Meaning | Set by |
|---|---|---|
| unassessed | claimed or suspected, never tested | profiling |
| does-not-know | tested or confirmed unknown | skill-check, or an MCQ under 40% |
| learning | the one active new topic | first learn session (`lp start`) |
| needs-practice | knows it, but it isn't reliable yet | 2 passed practice sessions, a partial skill-check, or a failed review of a verified topic |
| verified | MCQ ≥ 80% **and** a hands-on lab passed at a given level | skill-check only |

**Focus rule:** only one topic may be `learning` at a time. Reviews of other topics can still be mixed in.

## Spaced repetition (Leitner)
Boxes 1–7, review after 1, 3, 7, 14, 30, 60 and 120 days.
- Pass (≥ 80%): move up one box.
- 60–79%: stay in the same box.
- Under 60% or a failed lab: back to box 1.
- A passed skill-check jumps to at least box 4.
- `lp due` lists topics whose review date has arrived. Reviews come before new material.

## Prerequisite conventions (examples)
- `java:3` before `spring-boot`. `go:2` before `go-concurrency`. `go-concurrency:3` before `kafka` or `mqtt` consumers in Go.
- `sql:2` before `postgres-internals`. `http:2` before `websockets`. `docker:2` before `kubernetes`.
- Language basics before frameworks, and single-node before distributed.
- Confusable siblings (e.g. `kafka` vs `rabbitmq`, `java` vs `kotlin`) are never both new at once.
  Learn one to needs-practice, then the other, then a comparison session.
