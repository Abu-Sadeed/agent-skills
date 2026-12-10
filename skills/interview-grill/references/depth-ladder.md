# Depth ladder

Every thread is grilled down this ladder. The rungs line up with the profile's levels, so the target depth is the topic's target level.

| Rung | Probe | The answer must show | Level |
|---|---|---|---|
| D1 What | "What is X? What problem does it solve?" | A precise definition and the problem it exists for | 1 aware |
| D2 Use | "How would you use it for <scenario>? Write / sketch it." | The real API and config, code or commands from memory, the usual pitfalls | 2 beginner |
| D3 How | "What happens underneath when you do that? Step by step." | The mechanism (data flow, state, protocol messages, memory and threads), and how to debug it | 3 working |
| D4 Why / alternatives | "Why is it designed this way? What else could you use? Why not that?" | Design rationale, 2+ alternatives with honest trade-offs, when NOT to use X, performance and scaling numbers | 4 advanced |
| D5 Edge / failure | "What breaks? Partitions, crashes, overload, version quirks, at 100× scale?" | Failure modes, guarantees and their limits, internals (source or spec level), real incident reasoning | 5 expert |

## Choosing threads (5–7 for `full`)
Cover, for the topic:
1. **Core mechanism**: the one thing every interviewer asks (Kafka: partitions, offsets and consumer groups; Go: goroutines
   and the scheduler; Postgres: MVCC and indexes; WebSockets: the upgrade handshake and framing).
2. **Design or trade-off**: a "design X using this tool" or "why this tool here" question, set in the user's kind of system.
3. **Failure / debugging**: a production symptom to diagnose ("consumer lag keeps growing", "goroutine count climbs").
4. **Comparison**: the closest alternative (Kafka vs RabbitMQ vs MQTT, WebSockets vs SSE vs long polling, Redis vs
   Memcached, gRPC vs REST). The user must say when they would pick each.
5. **CV claim**: a bullet from `sources/resume*` that involves the topic: "walk me through it", "what would you change", "numbers?".
6. **Code from memory** (when the topic has code): a small snippet to write or a buggy snippet to fix, with no compiler.
7. **Old weak spot**: a gap from the profile or a previous interview's breaking point, asked from a new angle.

`lightning` uses 1 (core), 2 or 4 (trade-off) and 3 (failure). `cv-defense` uses 5 for each bullet, and drills each down to 3 and 4.

## Writing probes
- Write probes for each rung in advance. Skip lower rungs when the opening answer already covers them, because real interviewers jump.
- Make questions concrete: a situation with numbers, not "explain X in general".
- Plan the trap follow-ups: the common misconceptions for the topic (for example "Kafka guarantees global ordering",
  "Go maps are safe for concurrent reads and writes", "an index always makes queries faster", "Redis persistence means no data loss").
- Prepare one plausible-but-wrong teammate claim per thread for the "convince them" challenge.

## Grading a rung
- **Held**: correct, with the mechanism or a reason, without leading. Small slips that the user corrects themselves still count.
- **Partial**: right direction but vague ("it's faster", "it handles it"). Probe once more. If it's still vague, it's not held.
- **Broken**: wrong, "I don't know", or a bluff. The thread ends at the last rung held.
