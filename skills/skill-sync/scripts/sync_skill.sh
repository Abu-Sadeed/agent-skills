#!/usr/bin/env bash
# Sync one or more skill folders into the agent-skills git repo, install them, commit and push.
# Usage: sync_skill.sh [--dry-run] [--no-push] <skill-dir> [<skill-dir>...]
# Env:   SKILLS_REPO (default ~/Documents/Personal/agent-skills)
#        SKILLS_INSTALL (default ~/.agents/skills)
set -euo pipefail
REPO="${SKILLS_REPO:-$HOME/Documents/Personal/agent-skills}"
INSTALL="${SKILLS_INSTALL:-$HOME/.agents/skills}"
DRY=0; PUSH=1; DIRS=()
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --no-push) PUSH=0 ;;
    -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
    *) DIRS+=("$a") ;;
  esac
done
[ ${#DIRS[@]} -gt 0 ] || { echo "error: no skill dir given" >&2; exit 2; }
git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1 || { echo "error: $REPO is not a git repo" >&2; exit 1; }

EXCL=(--exclude .git --exclude node_modules --exclude __pycache__ --exclude .DS_Store)
NAMES=(); MSGS=()
for d in "${DIRS[@]}"; do
  src="$(cd "$d" && pwd)"
  name="$(basename "$src")"
  [ -f "$src/SKILL.md" ] || { echo "error: $src has no SKILL.md" >&2; exit 1; }
  fm_name="$(awk '/^---/{n++; next} n==1 && /^name:/{sub(/^name:[ \t]*/,""); gsub(/["\x27]/,""); print; exit}' "$src/SKILL.md")"
  [ "$fm_name" = "$name" ] || { echo "error: SKILL.md name '$fm_name' != folder '$name'" >&2; exit 1; }
  dest="$REPO/skills/$name"
  verb=$([ -d "$dest" ] && echo Update || echo Add)
  echo "== $verb skill: $name  ($src)"
  if [ $DRY -eq 1 ]; then
    rsync -a --delete --dry-run --itemize-changes "${EXCL[@]}" "$src/" "$dest/" | grep -v '^\.d' || echo "   (no file changes)"
    continue
  fi
  mkdir -p "$dest"
  rsync -a --delete "${EXCL[@]}" "$src/" "$dest/"
  if [ "$src" != "$(cd "$INSTALL" 2>/dev/null && pwd)/$name" ]; then
    mkdir -p "$INSTALL/$name"; rsync -a --delete "${EXCL[@]}" "$src/" "$INSTALL/$name/"
    echo "   installed to $INSTALL/$name"
  fi
  NAMES+=("$name"); MSGS+=("$verb skill: $name")
done
[ $DRY -eq 1 ] && { echo "(dry run: nothing written)"; exit 0; }

cd "$REPO"
paths=(); for n in "${NAMES[@]}"; do paths+=("skills/$n"); done
git add -A -- "${paths[@]}"
if git diff --cached --quiet -- "${paths[@]}"; then echo "nothing changed in repo; no commit"; exit 0; fi
if [ ${#MSGS[@]} -eq 1 ]; then msg="${MSGS[0]}"; else msg="Sync skills: ${NAMES[*]}"; fi
git commit -q -m "$msg" -- "${paths[@]}"
echo "committed $(git rev-parse --short HEAD): $msg"
other="$(git status --porcelain | grep -v -E "^.. skills/($(IFS='|'; echo "${NAMES[*]}"))/" || true)"
[ -n "$other" ] && { echo "note: repo has other uncommitted changes (left untouched):"; echo "$other"; }
if [ $PUSH -eq 1 ]; then
  branch="$(git rev-parse --abbrev-ref HEAD)"
  git pull --rebase --autostash -q origin "$branch"
  git push origin "$branch"
  echo "pushed to origin/$branch"
fi
