---
name: profiling
description: Build and maintain the user's local learning profile of skills, levels, gaps and what they use at work, kept in a private git repo synced to GitHub, and recommend what to learn next. Use when the user says "profile me", "set up my learning profile", "what are my gaps", "what should I learn next", "update my profile", or when learn-session or skill-check finds no profile. Agents only; everything stays on the local device plus the user's private GitHub repo.
---
# Learning profile

This is the foundation for `learn-session` (runs learning, MCQ and lab sessions), `skill-check` (verifies a level)
and `interview-grill` (mock technical interviews). All four share one engine and one data model:

- Engine: `LP="python3 -I ~/.agents/skills/profiling/scripts/lp.py"` (run `$LP -h`)
- Model: statuses, levels, prerequisites, spacing: [references/profile-model.md](references/profile-model.md). Read it before changing topics.
- Data: `~/Documents/Personal/learning-profile/` (override with `LEARNING_PROFILE_DIR`). `profile.json` is the
  truth and `PROFILE.md` is rendered from it. Only change it through `$LP`.

## 1. Locate or create the profile
1. `$LP where`. If it exits 0, the profile exists: run `git -C <dir> pull --rebase` if it has a remote, then go to section 4.
2. First run: ask the user for the **GitHub URL of their profile repo**.
   - URL given: `git clone <url> ~/Documents/Personal/learning-profile`. If it contains `profile.json`, you're done; go to section 4.
     If the repo is empty, scaffold into the clone (step 3).
   - No repo, or the clone fails: say why, then set one up (step 3).
3. Scaffold: `$LP init --name "<name>"`. Then create a **private** remote. Confirm with the user before running:
   `gh repo create learning-profile --private --source ~/Documents/Personal/learning-profile --remote origin`.
   If `gh` is missing or not logged in, give the user the manual steps. Before the first push, check
   `gh repo view <repo> --json visibility` shows PRIVATE. **Never push the profile to a public repo**, and never
   put profile data in the agent-skills repo.

## 2. Gather evidence
Ask for and collect, one step at a time:
- **Resume/CV**: a path or pasted text. Save a copy in `sources/` (the repo is private).
- **Chat history**: `python3 -I ~/.agents/skills/profiling/scripts/scan_chats.py --out <dir>/sources/chat-evidence.md`
  summarises local Claude Code and Codex history: technologies per project, files edited, and prompts showing
  confusion or learning intent. Read it. Mentions show exposure, not skill.
- **Work alignment**: what they use at work daily (languages, frameworks, infra), and what they're responsible for.
- **Goals**: target role or expertise in 6–12 months, and time available per week.

Privacy: summarise work facts ("uses Go, Kafka and MQTT in a ride-tracking service"). Never copy proprietary code,
secrets, hostnames or credentials into the profile.

## 3. Draft, confirm, decide
1. Draft topics from the evidence: id, family, parent, prereqs (see the model's conventions), `claimed_level`,
   `work`, `cv` (listed on their CV: these need target 4, so they can be defended in interviews), `target_level` from goals,
   and one evidence line each. Split big areas into sessionable subtopics.
2. Show the draft as a table (topic, claimed level, work?, target, why) and **ask the user to correct it**.
   Ask specifically about anything inferred from chats.
3. Write it: `$LP add <id> --name ... --family ... --prereq x:3 --claimed N --target N --work --cv --evidence "..."`,
   and `$LP user --summary ... --role ... --goal ...`. Remove an outdated goal with `--rm-goal <number or text>`.
   If the user wants their current topic (for example a book) ahead of the pending skill-checks, set `$LP user --focus-first`.
4. Only after the user explicitly confirms: `$LP user --verified`.
5. Decide: run `$LP next` and `$LP status`. Tell the user their gaps (work topics that are unverified or below
   target, missing prereqs on the path to their goals) and the first 3 steps. Unverified work topics go to `skill-check` first.
6. `$LP sync -m "profile: initial"`.

## 4. Ongoing use
- **"What next / my gaps"**: `$LP next`. Explain each item in plain words, then offer to start it with `learn-session`,
  `skill-check` or `interview-grill`.
- **"Update my profile"** (new job, new tech at work, new goal): add or adjust topics, show the change, then confirm and sync.
- Statuses and levels change only through recorded sessions. `verified` comes only from `skill-check`.
  Use a manual `$LP set` only when the user asks for it, and add a note.
- Re-run the chat scan every month or two, and propose new work topics it reveals.
- Always end with `$LP sync`. If the push fails, show git's message. Don't force-push.
