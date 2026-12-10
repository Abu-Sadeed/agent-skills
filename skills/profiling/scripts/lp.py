#!/usr/bin/env python3
"""lp: the learning-profile engine shared by the profiling, learn-session, skill-check and interview-grill skills.

All state lives in a local git repo (default ~/Documents/Personal/learning-profile, override with
LEARNING_PROFILE_DIR). profile.json is the source of truth; PROFILE.md is rendered from it.
Run `lp.py -h` or `lp.py <command> -h` for usage.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(os.environ.get("LEARNING_PROFILE_DIR", "~/Documents/Personal/learning-profile")).expanduser()
PROFILE = ROOT / "profile.json"
STATUSES = ["unassessed", "does-not-know", "learning", "needs-practice", "verified"]
LEVELS = ["none", "aware", "beginner", "working", "advanced", "expert"]
INTERVALS = [1, 3, 7, 14, 30, 60, 120]  # Leitner boxes 1..7, in days
PASS, PARTIAL = 80, 60
INTERVIEW_PASS = 75
DIRS = ["sessions", "lessons", "labs", "exams", "interviews", "sources"]


def today():
    return dt.date.today()


def die(msg):
    sys.exit(f"error: {msg}")


def load():
    if not PROFILE.exists():
        die(f"no profile at {PROFILE}. Run the profiling skill (lp.py init) first.")
    return json.loads(PROFILE.read_text(encoding="utf-8"))


def save(p):
    p["updated"] = dt.datetime.now().isoformat(timespec="seconds")
    PROFILE.write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    render(p)


def topic(p, tid):
    t = p["topics"].get(tid)
    if not t:
        die(f"unknown topic '{tid}'. Known: {', '.join(sorted(p['topics'])) or '(none)'}")
    return t


def new_topic(name):
    return {"name": name, "family": None, "parent": None, "status": "unassessed", "level": 0,
            "claimed_level": None, "target_level": 3, "work": False, "prereqs": {}, "evidence": [],
            "gaps": [], "box": 0, "next_review": None, "sessions": 0, "history": [],
            "cv": False, "interview": None}


def parse_prereqs(items):
    out = {}
    for it in items or []:
        tid, _, lvl = it.partition(":")
        out[tid.strip()] = int(lvl) if lvl else 2
    return out


def lvl(v):
    v = int(v)
    if not 0 <= v <= 5:
        die("levels are 0-5: " + ", ".join(f"{i}={n}" for i, n in enumerate(LEVELS)))
    return v


# ---------- rules ----------

def unmet_prereqs(p, tid):
    missing = []
    for pid, need in topic(p, tid)["prereqs"].items():
        pt = p["topics"].get(pid)
        have = pt["level"] if pt else None
        if have is None or have < need or (pt and pt["status"] in ("unassessed", "does-not-know")):
            missing.append(f"{pid} (needs level {need}, has {'unknown' if have is None else have}"
                           f"{', ' + pt['status'] if pt else ', not in profile'})")
    return missing


def active_topics(p, exclude=None):
    return [k for k, t in p["topics"].items() if t["status"] == "learning" and k != exclude]


def start(p, tid, force=False):
    t = topic(p, tid)
    if t["status"] in ("learning", "needs-practice", "verified"):
        return
    miss = unmet_prereqs(p, tid)
    if miss and not force:
        die(f"prerequisites not met for {tid}: " + "; ".join(miss) + ". Learn those first or pass --force.")
    act = active_topics(p, exclude=tid)
    if act and not force:
        die(f"focus rule: '{act[0]}' is still being learned (one new topic at a time). "
            f"Bring it to needs-practice first, or pass --force.")
    t["status"] = "learning"


def schedule(t, box):
    t["box"] = max(1, min(7, box))
    t["next_review"] = (today() + dt.timedelta(days=INTERVALS[t["box"] - 1])).isoformat()


def rough_level(score, level):
    """Placement-style rough level from one score at a tested level."""
    if score >= PASS:
        return level
    return max(level - 1, 0) if score >= 40 else max(level - 2, 0)


def apply_record(p, tid, kind, score=None, passed=None, level=None, note="", gaps=None, force=False,
                 interview=None):
    t = topic(p, tid)
    if score is not None and not 0 <= score <= 100:
        die("score is a percentage 0-100")
    if kind == "interview":
        passed = None
    if passed is None and score is not None:
        passed = score >= (INTERVIEW_PASS if kind == "interview" else PASS)
    entry = {"date": today().isoformat(), "type": kind, "score": score, "passed": passed}
    if level is not None:
        entry["level"] = level
    if note:
        entry["note"] = note
    msgs = []
    before = (t["status"], t["level"], t["box"])

    if kind == "learn":
        if t["status"] in ("unassessed", "does-not-know"):
            start(p, tid, force)
        if t["box"] == 0:
            schedule(t, 1)
    elif kind in ("mcq", "lab", "review"):
        if score is None and passed is None:
            die(f"{kind} needs --score and/or --passed/--failed")
        if t["status"] in ("unassessed", "does-not-know"):
            if (score if score is not None else (100 if passed else 0)) < 40:
                t["status"] = "does-not-know"
            else:
                start(p, tid, force)
        low = (score is not None and score < PARTIAL) or passed is False
        if passed:
            schedule(t, t["box"] + 1)
        elif low:
            schedule(t, 1)
        else:
            schedule(t, max(1, t["box"]))
        if t["status"] == "verified" and low:
            t["status"] = "needs-practice"
            msgs.append("demoted verified -> needs-practice (failed a review); run skill-check again later")
        if t["status"] == "learning":
            wins = sum(1 for h in t["history"] + [entry] if h["type"] in ("mcq", "lab", "review") and h.get("passed"))
            if wins >= 2:
                t["status"] = "needs-practice"
                t["level"] = max(t["level"], 2)
                msgs.append("promoted learning -> needs-practice (2 passed practice sessions)")
    elif kind == "placement":
        if score is None or level is None:
            die("placement needs --score and --level (level tested)")
        if t["status"] == "verified":
            die("topic is verified; use a review or a skill-check instead")
        t["level"] = rough_level(score, level)
        if t["status"] != "learning":
            t["status"] = "needs-practice" if t["level"] >= 2 else "does-not-know"
        schedule(t, 1)
        msgs.append("placement sets a rough level only; run skill-check to verify")
    elif kind == "interview":
        if score is None or level is None:
            die("interview needs --score (%) and --level (depth level grilled to)")
        t["interview"] = {"date": entry["date"], "level": level, "score": score, "passed": passed}
        if t["status"] in ("unassessed", "does-not-know"):
            t["level"] = rough_level(score, level)
            t["status"] = "needs-practice" if t["level"] >= 2 else "does-not-know"
            schedule(t, 1)
            msgs.append("interview on an unassessed topic sets a rough level only; run skill-check to verify")
        elif passed:
            schedule(t, t["box"] + 1)
        elif score < PARTIAL:
            schedule(t, 1)
            if t["status"] == "verified":
                t["status"] = "needs-practice"
                msgs.append("demoted verified -> needs-practice (failed an interview); run skill-check again later")
        else:
            schedule(t, max(1, t["box"]))
    elif kind == "check":
        if score is None or passed is None or level is None:
            die("check needs --score (MCQ %), --lab-passed/--lab-failed and --level (level tested)")
        if level >= 4 and interview is None:
            die("level 4+ checks also need --interview-score (the interview-defense part)")
        entry["lab_passed"] = passed
        entry["passed"] = passed and score >= PASS and (interview is None or interview >= INTERVIEW_PASS)
        if interview is not None:
            entry["interview_score"] = interview
            t["interview"] = {"date": entry["date"], "level": level, "score": interview,
                              "passed": interview >= INTERVIEW_PASS}
        if entry["passed"]:
            t["status"], t["level"] = "verified", max(t["level"], level)
            schedule(t, max(t["box"], 4))
            if t["level"] >= t["target_level"] and t["target_level"] < 5:
                msgs.append(f"reached target level {t['target_level']}; consider raising the target")
        elif score >= PARTIAL:
            t["status"], t["level"] = "needs-practice", max(level - 1, 0)
            schedule(t, 1)
        else:
            t["level"] = max(level - 1, 0)
            t["status"] = "does-not-know" if level <= 1 or t["level"] == 0 else "needs-practice"
            schedule(t, 1)
    else:
        die(f"unknown session type {kind}")

    for g in gaps or []:
        if g not in t["gaps"]:
            t["gaps"].append(g)
    t["sessions"] += 1
    t["history"].append(entry)
    after = (t["status"], t["level"], t["box"])
    msgs.insert(0, f"{tid}: status {before[0]}->{after[0]}, level {before[1]}->{after[1]}, "
                   f"box {before[2]}->{after[2]}, next review {t['next_review']}")
    return msgs


def due(p, on=None):
    on = on or today().isoformat()
    out = [(t["next_review"], k) for k, t in p["topics"].items()
           if t["next_review"] and t["next_review"] <= on and t["status"] != "unassessed"]
    return [k for _, k in sorted(out)]


def suggestions(p):
    s, T = [], p["topics"]
    if not p.get("verified_by_user"):
        s.append({"action": "profile", "why": "profile not yet confirmed by the user: finish profiling first"})
        return s
    d = due(p)
    if d:
        s.append({"action": "review", "topics": d[:6], "why": f"{len(d)} topic(s) due for spaced review"})
    checks = []
    for k, t in T.items():
        if t["work"] and t["status"] == "unassessed":
            checks.append({"action": "skill-check", "topic": k, "why": "used at work but level not verified"})
    for k, t in T.items():
        if t.get("cv") and not t["work"] and t["status"] == "unassessed":
            checks.append({"action": "skill-check", "topic": k, "why": "on your CV but level not verified"})
    act = active_topics(p)
    cont = []
    for k in act:
        last = next((h["type"] for h in reversed(T[k]["history"]) if h["type"] not in ("review", "interview")), None)
        nxt = {"learn": "mcq", "mcq": "lab", "lab": "learn"}.get(last, "learn")
        cont.append({"action": nxt, "topic": k, "why": f"continue active topic (last session: {last or 'none'})"})
    focus_first = p["user"].get("focus_first")
    if focus_first:
        for c in checks:
            c["why"] += " (deferred: focus-first is on)"
    s += cont + checks if focus_first else checks + cont
    for k, t in T.items():
        iv = t.get("interview") or {}
        if t.get("cv") and t["status"] == "verified" and not (iv.get("passed") and iv.get("level", 0) >= t["level"]):
            s.append({"action": "interview", "topic": k,
                      "why": f"CV topic verified at {t['level']} but not yet defended in an interview at that depth"})
    for k, t in T.items():
        if t["status"] == "needs-practice":
            recent = [h for h in t["history"][-6:] if h["type"] in ("mcq", "lab", "review") and h.get("passed")]
            if len(recent) >= 3 and t["level"] < t["target_level"]:
                s.append({"action": "skill-check", "topic": k, "why": "3+ recent passes: ready to verify"})
            elif t["work"]:
                s.append({"action": "lab", "topic": k, "why": "work skill that needs practice"})
    if not act:
        cands = [k for k, t in T.items() if t["status"] in ("does-not-know", "unassessed") and not t["work"]
                 and t["level"] < t["target_level"] and not unmet_prereqs(p, k)]
        cands.sort(key=lambda k: (-int(any(k in T[o]["prereqs"] for o in T if T[o]["work"])),
                                  -(T[k]["target_level"] - T[k]["level"]), k))
        for k in cands[:3]:
            if T[k]["status"] == "unassessed" and (T[k]["claimed_level"] or 0) >= 1:
                s.append({"action": "skill-check", "topic": k,
                          "why": f"you claim level {T[k]['claimed_level']}: verify before teaching from zero"})
            else:
                s.append({"action": "start", "topic": k, "why": "prerequisites met; next on the path"})
    for k, t in T.items():
        if t["status"] in ("does-not-know", "unassessed") and unmet_prereqs(p, k):
            s.append({"action": "blocked", "topic": k, "why": "waiting on: " + "; ".join(unmet_prereqs(p, k))})
    return s


def path_order(p):
    T = p["topics"]
    todo = {k for k, t in T.items() if t["level"] < t["target_level"] or t["status"] != "verified"}
    order, seen = [], set()

    def visit(k, stack=()):
        if k in seen or k not in T:
            return
        if k in stack:
            return
        for pre in T[k]["prereqs"]:
            visit(pre, stack + (k,))
        seen.add(k)
        if k in todo:
            order.append(k)
    for k in sorted(todo, key=lambda k: (not T[k]["work"], not T[k].get("cv"), k)):
        visit(k)
    return order


# ---------- output ----------

def render(p):
    T = p["topics"]
    u = p.get("user", {})
    L = [f"# Learning profile: {u.get('name') or 'user'}", "",
         f"_Generated from profile.json on {p.get('updated', '')}. Do not edit by hand; use lp.py._", ""]
    if u.get("summary"):
        L += [u["summary"], ""]
    if u.get("roles"):
        L += ["**Roles:** " + ", ".join(u["roles"]), ""]
    if u.get("goals"):
        L += ["**Goals:**", *[f"- {g}" for g in u["goals"]], ""]
    L += [f"**Confirmed by user:** {'yes' if p.get('verified_by_user') else 'NO, profile is a draft'}", ""]
    if u.get("focus_first"):
        L += ["**Focus first:** on (the active topic comes before pending skill-checks)", ""]
    act, d = active_topics(p), due(p)
    L += [f"**Active topic:** {', '.join(act) or 'none'}  ", f"**Due for review:** {', '.join(d) or 'none'}", ""]
    L += ["## Skills", "", "| Topic | Status | Level (target) | Work / CV | Interview | Next review | Gaps |",
          "|---|---|---|---|---|---|---|"]
    for k in sorted(T, key=lambda k: (T[k]["family"] or "", T[k]["parent"] or "", k)):
        t = T[k]
        name = t["name"] + (f" ({k})" if k != t["name"].lower() else "")
        lv = f"{t['level']} {LEVELS[t['level']]} ({t['target_level']})"
        if t.get("claimed_level") is not None and t["status"] == "unassessed":
            lv += f", claims {t['claimed_level']}"
        wc = ", ".join(x for x, on in (("work", t["work"]), ("cv", t.get("cv"))) if on)
        iv = t.get("interview")
        ivs = f"L{iv['level']} {iv['score']}% {'pass' if iv['passed'] else 'fail'}" if iv else ""
        L.append(f"| {name} | {t['status']} | {lv} | {wc} | {ivs} | {t['next_review'] or ''} "
                 f"| {'; '.join(t['gaps'][:3])} |")
    order = path_order(p)
    if order:
        L += ["", "## Learning path (prerequisites first)", ""]
        for i, k in enumerate(order, 1):
            pre = ", ".join(f"{a}≥{b}" for a, b in T[k]["prereqs"].items())
            L.append(f"{i}. **{T[k]['name']}** [{T[k]['status']}]" + (f" needs {pre}" if pre else ""))
    L += ["", f"Levels: " + ", ".join(f"{i} {n}" for i, n in enumerate(LEVELS)), ""]
    (ROOT / "PROFILE.md").write_text("\n".join(L), encoding="utf-8")


def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    if check and r.returncode:
        die(f"git {' '.join(args)} failed:\n{r.stderr.strip()}")
    return r


# ---------- commands ----------

def cmd_init(a):
    if PROFILE.exists():
        die(f"profile already exists at {PROFILE}")
    ROOT.mkdir(parents=True, exist_ok=True)
    for d in DIRS:
        (ROOT / d).mkdir(exist_ok=True)
        (ROOT / d / ".gitkeep").touch()
    (ROOT / "README.md").write_text(
        "# Learning profile\n\nPrivate learning profile maintained by the `profiling`, `learn-session` and "
        "`skill-check` agent skills.\n\n- `profile.json`: source of truth (edit through `lp.py`)\n"
        "- `PROFILE.md`: readable summary\n- `sessions/`: one log per session\n- `lessons/`, `labs/`, "
        "`exams/`: session material\n- `sources/`: resume and other inputs used to build the profile\n",
        encoding="utf-8")
    (ROOT / ".gitignore").write_text("**/node_modules/\n**/bin/\n**/__pycache__/\n.DS_Store\n", encoding="utf-8")
    p = {"schema": 1, "user": {"name": a.name or "", "summary": "", "roles": [], "goals": []},
         "verified_by_user": False, "topics": {}}
    save(p)
    if not (ROOT / ".git").exists():
        git("init", "-q", "-b", "main")
    print(f"initialised {ROOT}")


def cmd_add(a):
    p = load()
    t = p["topics"].setdefault(a.id, new_topic(a.name or a.id))
    if a.name: t["name"] = a.name
    if a.family: t["family"] = a.family
    if a.parent: t["parent"] = a.parent
    if a.prereq: t["prereqs"].update(parse_prereqs(a.prereq))
    if a.claimed is not None: t["claimed_level"] = lvl(a.claimed)
    if a.target is not None: t["target_level"] = lvl(a.target)
    if a.work is not None: t["work"] = a.work
    if a.cv is not None: t["cv"] = a.cv
    for e in a.evidence or []:
        if e not in t["evidence"]: t["evidence"].append(e)
    save(p)
    print(f"saved topic {a.id}")


def cmd_set(a):
    p = load()
    t = topic(p, a.id)
    if a.status:
        if a.status == "learning":
            start(p, a.id, a.force)
        else:
            t["status"] = a.status
    if a.level is not None: t["level"] = lvl(a.level)
    if a.target is not None: t["target_level"] = lvl(a.target)
    if a.clear_gaps: t["gaps"] = []
    for g in a.gap or []:
        if g not in t["gaps"]: t["gaps"].append(g)
    if a.rm_prereq:
        for r in a.rm_prereq: t["prereqs"].pop(r, None)
    save(p)
    print(f"updated {a.id}: {t['status']}, level {t['level']}, target {t['target_level']}")


def cmd_rm(a):
    p = load()
    topic(p, a.id)
    users = [k for k, t in p["topics"].items() if a.id in t["prereqs"]]
    if users and not a.force:
        die(f"{a.id} is a prerequisite of {', '.join(users)}; pass --force")
    del p["topics"][a.id]
    save(p)
    print(f"removed {a.id}")


def cmd_user(a):
    p = load()
    u = p["user"]
    if a.name: u["name"] = a.name
    if a.summary: u["summary"] = a.summary
    for r in a.role or []:
        if r not in u["roles"]: u["roles"].append(r)
    for g in a.rm_goal or []:
        if g.isdigit() and 1 <= int(g) <= len(u["goals"]):
            u["goals"].pop(int(g) - 1)
        elif g in u["goals"]:
            u["goals"].remove(g)
        else:
            die(f"no goal '{g}'. Goals: " + "; ".join(f"{i}. {x}" for i, x in enumerate(u["goals"], 1)))
    for g in a.goal or []:
        if g not in u["goals"]: u["goals"].append(g)
    if a.focus_first is not None: u["focus_first"] = a.focus_first
    if a.verified: p["verified_by_user"] = True
    save(p)
    print("user updated" + (" and marked confirmed" if a.verified else ""))


def cmd_start(a):
    p = load()
    start(p, a.id, a.force)
    save(p)
    print(f"{a.id} is now the active topic")


def cmd_record(a):
    p = load()
    passed = True if a.passed else False if a.failed else None
    for m in apply_record(p, a.id, a.type, a.score, passed, None if a.level is None else lvl(a.level),
                          a.note or "", a.gap, a.force, a.interview_score):
        print(m)
    save(p)


def cmd_record_results(a):
    p = load()
    r = json.loads(pathlib.Path(a.file).read_text(encoding="utf-8"))
    by = r.get("by_topic") or {}
    if not by:
        die("results file has no by_topic section")
    missed = {}
    for m in r.get("missed", []):
        missed.setdefault(m.get("topic"), []).append(m.get("question", "")[:80])
    unknown = [k for k in by if k not in p["topics"]]
    if unknown:
        die("MCQ topic tags must be profile topic ids; unknown: " + ", ".join(unknown))
    for k, v in by.items():
        score = round(100 * (v["total"] - v["wrong"]) / v["total"])
        for m in apply_record(p, k, a.type, score, None, None, f"{r.get('title', '')}: {v['total'] - v['wrong']}/{v['total']}",
                              [f"missed: {q}" for q in missed.get(k, [])][:3] if a.gaps else None, a.force):
            print(m)
    save(p)


def cmd_prereqs(a):
    p = load()
    miss = unmet_prereqs(p, a.id)
    print("all prerequisites met" if not miss else "unmet: " + "; ".join(miss))
    sys.exit(1 if miss else 0)


def cmd_next(a):
    p = load()
    s = suggestions(p)
    if a.json:
        print(json.dumps(s, indent=2))
        return
    if not s:
        print("nothing pending: add topics or raise targets")
    for i, x in enumerate(s, 1):
        what = x.get("topic") or ", ".join(x.get("topics", []))
        print(f"{i}. {x['action']:<11} {what:<24} {x['why']}")


def cmd_status(a):
    p = load()
    render(p)
    if a.json:
        print(json.dumps(p, indent=2, ensure_ascii=False))
    else:
        print((ROOT / "PROFILE.md").read_text(encoding="utf-8"))


def cmd_due(a):
    p = load()
    print("\n".join(due(p, a.on)) or "nothing due")


def cmd_sync(a):
    if not (ROOT / ".git").exists():
        die(f"{ROOT} is not a git repo")
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode:
        git("commit", "-q", "-m", a.message or f"profile update {today().isoformat()}")
        print("committed")
    else:
        print("no local changes")
    if not git("remote", check=False).stdout.strip():
        print("no remote configured: stored locally only")
        return
    if a.no_push:
        return
    r = git("pull", "--rebase", "-q", check=False)
    if r.returncode:
        die("pull --rebase failed; resolve manually:\n" + r.stderr.strip())
    r = git("push", "-q", "-u", "origin", "HEAD", check=False)
    if r.returncode:
        die("push failed:\n" + r.stderr.strip())
    print("pushed")


def cmd_where(a):
    print(ROOT)
    sys.exit(0 if PROFILE.exists() else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    sp.add_parser("where", help="print the profile dir; exit 1 if no profile yet").set_defaults(f=cmd_where)
    x = sp.add_parser("init", help="scaffold a new profile repo"); x.add_argument("--name"); x.set_defaults(f=cmd_init)

    x = sp.add_parser("add", help="add or update a topic")
    x.add_argument("id"); x.add_argument("--name"); x.add_argument("--family"); x.add_argument("--parent")
    x.add_argument("--prereq", action="append", help="id:level, repeatable")
    x.add_argument("--claimed", type=int); x.add_argument("--target", type=int)
    x.add_argument("--work", action=argparse.BooleanOptionalAction, default=None)
    x.add_argument("--cv", action=argparse.BooleanOptionalAction, default=None, help="listed on the user's CV")
    x.add_argument("--evidence", action="append"); x.set_defaults(f=cmd_add)

    x = sp.add_parser("set", help="change status/level/target/gaps (user-confirmed changes)")
    x.add_argument("id"); x.add_argument("--status", choices=STATUSES); x.add_argument("--level", type=int)
    x.add_argument("--target", type=int); x.add_argument("--gap", action="append"); x.add_argument("--clear-gaps", action="store_true")
    x.add_argument("--rm-prereq", action="append"); x.add_argument("--force", action="store_true"); x.set_defaults(f=cmd_set)

    x = sp.add_parser("rm", help="remove a topic"); x.add_argument("id"); x.add_argument("--force", action="store_true"); x.set_defaults(f=cmd_rm)

    x = sp.add_parser("user", help="update user info")
    x.add_argument("--name"); x.add_argument("--summary"); x.add_argument("--role", action="append")
    x.add_argument("--goal", action="append"); x.add_argument("--verified", action="store_true", help="user confirmed the profile")
    x.add_argument("--rm-goal", action="append", help="remove a goal by its exact text or 1-based number")
    x.add_argument("--focus-first", action=argparse.BooleanOptionalAction, default=None,
                   help="list the active topic before pending skill-checks")
    x.set_defaults(f=cmd_user)

    x = sp.add_parser("start", help="make a topic the active one (checks prereqs + focus rule)")
    x.add_argument("id"); x.add_argument("--force", action="store_true"); x.set_defaults(f=cmd_start)

    x = sp.add_parser("record", help="record a finished session")
    x.add_argument("id"); x.add_argument("--type", required=True, choices=["learn", "mcq", "lab", "review", "check", "placement", "interview"])
    x.add_argument("--score", type=int, help="percent 0-100 (MCQ part for check)")
    g = x.add_mutually_exclusive_group()
    g.add_argument("--passed", "--lab-passed", action="store_true"); g.add_argument("--failed", "--lab-failed", action="store_true")
    x.add_argument("--level", type=int, help="level tested (check/placement/interview)"); x.add_argument("--note"); x.add_argument("--gap", action="append")
    x.add_argument("--interview-score", type=int, help="interview-defense %% (check at level 4+)")
    x.add_argument("--force", action="store_true"); x.set_defaults(f=cmd_record)

    x = sp.add_parser("record-results", help="record an interactive-mcq results JSON (topic tags = topic ids)")
    x.add_argument("file"); x.add_argument("--type", default="mcq", choices=["mcq", "review"])
    x.add_argument("--gaps", action="store_true", help="store missed questions as gaps"); x.add_argument("--force", action="store_true")
    x.set_defaults(f=cmd_record_results)

    x = sp.add_parser("prereqs", help="check a topic's prerequisites"); x.add_argument("id"); x.set_defaults(f=cmd_prereqs)
    x = sp.add_parser("next", help="what to do next"); x.add_argument("--json", action="store_true"); x.set_defaults(f=cmd_next)
    x = sp.add_parser("status", help="render and print PROFILE.md"); x.add_argument("--json", action="store_true"); x.set_defaults(f=cmd_status)
    x = sp.add_parser("due", help="topics due for review"); x.add_argument("--on"); x.set_defaults(f=cmd_due)
    x = sp.add_parser("sync", help="commit, pull --rebase and push the profile repo")
    x.add_argument("-m", "--message"); x.add_argument("--no-push", action="store_true"); x.set_defaults(f=cmd_sync)

    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
