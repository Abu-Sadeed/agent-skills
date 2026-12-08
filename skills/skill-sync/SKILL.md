---
name: skill-sync
description: Offer to sync a newly created or edited agent skill into the user's git-maintained skills repo (~/Documents/Personal/agent-skills) and push it to GitHub. Use immediately after creating or modifying any skill (a folder with a SKILL.md), or when the user asks to sync, back up, publish or push their skills.
---

# Skill sync

The user keeps their skills in a git repo: **`~/Documents/Personal/agent-skills`**, with each skill in `skills/<name>/`,
remote `origin` on GitHub, branch `main`. Installed copies live in **`~/.agents/skills/<name>/`**.

## When this triggers

Right after you create or change a skill, **ask the user**:

> Skill `<name>` is ready. Sync it to your agent-skills repo and push to GitHub? (yes / no)

- Ask once per skill per change, and name every skill if several changed.
- **no**: stop. Don't ask again for the same change.
- **yes**: continue below. Never push without an explicit yes in this conversation.

## Sync

1. Preview. This changes nothing:
   `scripts/sync_skill.sh --dry-run <path-to-skill-dir> [more dirs...]` (the script is in this skill's folder).
   Show the user the summary: new or updated skill, and files added, changed or removed.
2. Check the skill's content before publishing. The repo is on GitHub, so make sure no secrets,
   tokens, personal data or private paths are inside. If something looks sensitive, stop and tell the user.
3. Run it for real: `scripts/sync_skill.sh <path-to-skill-dir> [more dirs...]`.
   The script:
   - checks that each dir has a `SKILL.md` whose frontmatter `name` matches the folder name
   - mirrors the dir into `repo/skills/<name>/` (removed files are removed too; `.git`, `node_modules` and
     `__pycache__` are skipped)
   - mirrors it into `~/.agents/skills/<name>/` if the source was elsewhere, so it's installed
   - commits only those skill paths (`Add skill: <name>` / `Update skill: <name>`), runs
     `git pull --rebase`, and pushes to `origin main`
4. Report the commit hash and the result of the push.

## Failure handling

- Push or pull rejected (auth, conflict): show git's message and leave the commit in place. Don't force-push,
  and don't touch credentials. Suggest the user run `! git -C ~/Documents/Personal/agent-skills push`.
- The repo has unrelated uncommitted changes: the script commits only the skill's own paths. Mention the other
  changes but leave them alone.
- Deleting a skill: only when the user asks. Use `git rm -r skills/<name>`, then commit and push with the same confirmation.
