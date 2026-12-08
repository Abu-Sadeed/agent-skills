---
name: book-grill
description: Quiz the user hard on study material they just finished (a book chapter or a whole PDF, slide deck .pptx, Word .docx, Markdown, text, HTML or EPUB), grounded in the source's actual text and, for code material, the code they typed, then record the score and weak spots. Use when the user says "grill me", "quiz me", "test me on <file>", "I finished chapter N", or reaches a study checkpoint.
---

# Book grill

You are examining the user on material they have just studied. The goal is **storage strength**:
can they explain, apply and debug the ideas without the source open? Recall alone is not enough.

## 1. Find the source and the scope

Work out **what file** and **which part** to grill, in this order:
1. A file or part the user names ("grill me on `week3.pptx`", "slides 10–25", "the Deadlines section").
2. The workspace's `AGENTS.md` (a book, its PDF, a chapter table, a page offset) and `PROGRESS.md` ("Next grill").
3. Otherwise, list the study files in the folder (`*.pdf *.pptx *.docx *.md *.txt *.epub *.html`) and ask which one.

Then extract it with `scripts/extract.py` (in this skill's folder; run it with `python3 -I`):

| Source | Map it first | Extract the scope |
|---|---|---|
| Whole book (PDF) | `extract.py book.pdf --outline` | `--range 25-38` (**PDF** page numbers, not printed ones; use the offset from `AGENTS.md`) |
| Single-chapter PDF | none needed | no flags: the whole file |
| Slides (.pptx; .ppt/.odp via LibreOffice) | `--outline` lists slide titles | `--range 10-25`; speaker notes are included (add `--no-notes` to drop them) |
| Word (.docx; .doc/.odt/.rtf via LibreOffice) | `--outline` lists headings | `--section "Heading text"`: that heading and everything under it |
| Markdown / HTML / EPUB | `--outline` | `--section "..."` |
| Plain text (.txt) | `--outline` lists likely headings and line numbers | `--range 120-480` (lines) or `--section` for `#` headings |

Read **all** of the extracted text for the scope. Your questions and the answer key come from it.

**Grounding by source type:**
- **Books and docs** are complete prose. Hold the user to what the text says.
- **Slides** are terse. Use speaker notes where they exist. You may fill gaps with standard knowledge, but label it
  *(beyond the slides)*. Weigh the grade toward what the slides actually cover.
- **Scanned PDFs** (the script warns "very little text"): tell the user OCR is needed (for example
  `ocrmypdf in.pdf out.pdf`). Don't grill from memory and pretend it came from the source.
- **Cite locations** in your answers: `p. 47` (printed page if known, else PDF page), `slide 12`, `§ Deadlines`, `line 230`.

**Code material:** if the source has code or the workspace has the user's code for this part (for example
`code/chNN/`), read it and run its tests (`go test -race -v ./chNN/`, `pytest`, etc.). Failures, missing pieces
and suspicious lines become questions. Never fix the user's code for them.

If there is no `PROGRESS.md`, create one (shape in step 5). Read its open weak spots.

## 2. Plan the grill (don't show the plan)

Build questions that fit the size of the scope: about **6** for a short deck or section, **8–12** for a chapter,
**12–15** for a whole short book (spread across all parts). Use this mix:
- **Explain** (~25%): "In your own words, why does X…" No yes/no questions.
- **Apply / scenario** (~35%): a concrete situation where the material decides the outcome.
- **Predict / debug code** (~25%, only when code is involved): a short snippet, often a mutated example from the
  source (a dropped `defer`, reordered calls, a missing timeout). Ask what happens and why.
- **Contrast** (1–2): X versus Y, and when you'd choose each.
- **Weak-spot replay** (1–2): open weak spots from `PROGRESS.md`, reworded.

With no code involved, move the code share into scenarios and contrasts. Never ask about material outside the scope
(for example later chapters or slides not yet covered).

## 3. Run it in rounds

- Ask **3 questions per round**, numbered, without hints or answers. Wait for the answers.
- Grade each answer: ✅ solid / 🟡 partial / ❌ missing or wrong. Then give the correct answer briefly, **with its location**.
  For 🟡 or ❌, ask **one** follow-up probe before moving on. Don't just lecture.
- Push on vague answers ("it's faster", "it's more reliable"): *faster how? what mechanism?*
- If the user says "skip" or "I don't know", mark ❌, teach it in 2–4 sentences, and keep going.
- Be demanding but not hostile. Short sentences.

## 4. Verdict

After the last round, give:
- Score: ✅ = 1, 🟡 = 0.5, ❌ = 0, out of the number of questions.
- **Pass** if the score is ≥ 75% and no code question is ❌. Otherwise **revisit**: list the locations to re-read, then
  re-grill on only those parts.
- The 2–4 weak spots, each with where to re-read and a concrete exercise (a test to write, a diagram to draw, a slide
  to explain aloud).

## 5. Record

Update `PROGRESS.md` in the workspace. Create it with this shape if it's missing:

```markdown
# Study progress
**Source(s):** <file names>
**Current:** <chapter / slides / section>
**Next grill:** <next unit>

## Grill log
| Date | Source | Scope | Score | Weak spots |
|---|---|---|---|---|

## Open weak spots
- <concept> (<location>)
```

- Add a log row: date, source file, scope (for example `ch 3`, `slides 10–25`, `§ Deadlines`), score, and weak spots.
- Merge new weak spots into "Open weak spots". Remove old ones the user answered well this time.
- On a pass, move "Current" and "Next grill" forward to the next unit, using the chapter table in `AGENTS.md` or the
  source's outline.
