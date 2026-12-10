#!/usr/bin/env python3
"""Summarise local Claude Code and Codex chat history into skill evidence for the learning profile.

Reads only local files (~/.claude/projects/*/*.jsonl and ~/.codex/sessions/**/*.jsonl), prints a compact
Markdown report: per project (working directory) the sessions, dates, file types edited, technologies
mentioned, and the user's own prompts that show learning intent or confusion. Nothing leaves the machine.

Usage: python3 -I scan_chats.py [--days N] [--max-prompts N] [--out FILE]
"""
import argparse
import collections
import datetime as dt
import json
import os
import pathlib
import re

HOME = pathlib.Path.home()
TECH = {
    "Go": r"\bgolang\b|\bgo (?:mod|test|build|run|routine)s?\b|\bgoroutines?\b|\.go\b|go\.mod",
    "Java": r"\bjava\b(?!script)|\.java\b|\bjvm\b|\bmaven\b|\bgradle\b",
    "Spring Boot": r"spring ?boot|\bspring\b",
    "Python": r"\bpython3?\b|\.py\b|\bpip\b|\bdjango\b|\bfastapi\b|\bflask\b",
    "JavaScript/TypeScript": r"\btypescript\b|\bjavascript\b|\.tsx?\b|\.jsx?\b|\bnode(?:\.?js)?\b|\bnpm\b",
    "React": r"\breact\b|\bnext\.?js\b",
    "Rust": r"\brust\b|\bcargo\b|\.rs\b",
    "C/C++": r"\bc\+\+|\bcpp\b|\.c\b|\.cpp\b|\.h\b|\bgcc\b",
    "SQL": r"\bsql\b|\bpostgres(?:ql)?\b|\bmysql\b|\bsqlite\b",
    "MongoDB": r"\bmongo(?:db)?\b",
    "Redis": r"\bredis\b",
    "Kafka": r"\bkafka\b",
    "RabbitMQ": r"\brabbit ?mq\b|\bamqp\b",
    "MQTT": r"\bmqtt\b",
    "WebSockets": r"\bwebsockets?\b|\bws://|\bwss://",
    "gRPC/Protobuf": r"\bgrpc\b|\bprotobuf\b|\.proto\b",
    "REST/HTTP": r"\brest(?:ful)? api\b|\bhttp handler\b|\bmiddleware\b",
    "Docker": r"\bdocker(?:file)?\b|\bcompose\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b|\bkubectl\b|\bhelm\b",
    "Git": r"\bgit (?:rebase|merge|cherry-pick|bisect|reset|stash)\b",
    "Linux/Shell": r"\bbash\b|\bshell script\b|\bsystemd\b|\bfish\b",
    "Networking": r"\btcp\b|\budp\b|\bsocket\b|\bdns\b|\bnetwork programming\b",
    "Concurrency": r"\bconcurrency\b|\bmutex\b|\bchannels?\b|\brace condition\b|\bdeadlock\b",
    "Testing": r"\bunit tests?\b|\btesting\b|\btestify\b|\bmocks?\b|\bpytest\b|\bjunit\b",
    "Observability": r"\bprometheus\b|\bgrafana\b|\bopentelemetry\b|\btracing\b",
    "Cloud/AWS": r"\baws\b|\bs3\b|\blambda\b|\bgcp\b|\bazure\b",
    "Maps/Geo": r"\bgeohash\b|\bh3\b|\bpostgis\b|\bosrm\b|\bgeospatial\b",
    "LaTeX": r"\blatex\b|\.tex\b",
    "LLM/Agents": r"\bllm\b|\bprompt\b|\bagent skills?\b|\bmcp\b",
}
TECH_RE = {k: re.compile(v, re.I) for k, v in TECH.items()}
INTENT = re.compile(r"\b(learn|master|understand|explain|what is|why does|how does|confus|teach|practice|"
                    r"don'?t know|not sure|struggl|study|interview|quiz)\w*", re.I)
NOISE = re.compile(r"^\s*(<|\[|\{)|<command-|<system-reminder>|<environment_context>|<local-command")
EXT = re.compile(r"\.([a-zA-Z0-9]{1,6})$")


class Proj:
    def __init__(self):
        self.sessions, self.dates, self.ext = set(), set(), collections.Counter()
        self.tech, self.prompts, self.tools = collections.Counter(), [], set()


def short(path):
    p = str(path)
    return "~" + p[len(str(HOME)):] if p.startswith(str(HOME)) else p


def add_text(pr, text, is_user):
    for k, rx in TECH_RE.items():
        n = len(rx.findall(text))
        if n:
            pr.tech[k] += n * (3 if is_user else 1)
    if is_user and not NOISE.search(text) and INTENT.search(text):
        pr.prompts.append(" ".join(text.split())[:240])


def add_path(pr, fp):
    m = EXT.search(str(fp or ""))
    if m:
        pr.ext[m.group(1).lower()] += 1


def scan_claude(projects, cutoff):
    base = HOME / ".claude" / "projects"
    for f in base.glob("*/*.jsonl"):
        if dt.date.fromtimestamp(f.stat().st_mtime) < cutoff:
            continue
        cwd = None
        for line in f.open(encoding="utf-8", errors="ignore"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            cwd = d.get("cwd") or cwd
            pr = projects["claude", cwd or f.parent.name]
            pr.sessions.add(f.stem)
            if d.get("timestamp"):
                pr.dates.add(d["timestamp"][:10])
            msg = d.get("message") or {}
            content = msg.get("content")
            if d.get("type") == "user" and not d.get("isMeta"):
                if isinstance(content, str):
                    add_text(pr, content, True)
                elif isinstance(content, list):
                    for c in content:
                        if c.get("type") == "text":
                            add_text(pr, c.get("text", ""), True)
            elif d.get("type") == "assistant" and isinstance(content, list):
                for c in content:
                    if c.get("type") == "text":
                        add_text(pr, c.get("text", ""), False)
                    elif c.get("type") == "tool_use":
                        inp = c.get("input") or {}
                        pr.tools.add(c.get("name"))
                        add_path(pr, inp.get("file_path") or inp.get("path"))
                        if inp.get("command"):
                            add_text(pr, inp["command"], False)


def scan_codex(projects, cutoff):
    base = HOME / ".codex" / "sessions"
    for f in base.rglob("*.jsonl"):
        if dt.date.fromtimestamp(f.stat().st_mtime) < cutoff:
            continue
        cwd = None
        for line in f.open(encoding="utf-8", errors="ignore"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            p = d.get("payload") or {}
            if d.get("type") in ("session_meta", "turn_context"):
                cwd = p.get("cwd") or cwd
                continue
            pr = projects["codex", cwd or "unknown"]
            pr.sessions.add(f.stem)
            if d.get("timestamp"):
                pr.dates.add(d["timestamp"][:10])
            if p.get("type") == "message" and p.get("role") in ("user", "assistant"):
                for c in p.get("content") or []:
                    t = c.get("text") or ""
                    add_text(pr, t, p["role"] == "user")
            elif p.get("type") in ("function_call", "custom_tool_call", "local_shell_call"):
                raw = p.get("arguments") or p.get("input") or json.dumps(p.get("action") or {})
                add_text(pr, str(raw), False)
                for m in re.finditer(r"[\w./-]+\.(?:go|py|java|ts|tsx|js|rs|sql|proto|tex|kt|yaml|yml|md)\b", str(raw)):
                    add_path(pr, m.group(0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--max-prompts", type=int, default=8)
    ap.add_argument("--out")
    a = ap.parse_args()
    cutoff = dt.date.today() - dt.timedelta(days=a.days)
    projects = collections.defaultdict(Proj)
    scan_claude(projects, cutoff)
    scan_codex(projects, cutoff)

    total = collections.Counter()
    work_total = collections.Counter()
    L = [f"# Chat-history evidence (last {a.days} days, local only)", ""]
    for (tool, cwd), pr in sorted(projects.items(), key=lambda kv: -len(kv[1].sessions)):
        if not pr.sessions or not (pr.tech or pr.ext):
            continue
        total.update(pr.tech)
        if "/work/" in str(cwd):
            work_total.update(pr.tech)
        ds = sorted(pr.dates)
        L += [f"## {short(cwd)}  ({tool}, {len(pr.sessions)} sessions, {ds[0] if ds else '?'} to {ds[-1] if ds else '?'})",
              "- technologies (weighted mentions): " + ", ".join(f"{k} {v}" for k, v in pr.tech.most_common(10)),
              "- file types edited/referenced: " + (", ".join(f".{k} {v}" for k, v in pr.ext.most_common(8)) or "none")]
        if pr.prompts:
            L.append("- learning-intent / confusion prompts:")
            seen = []
            for q in pr.prompts:
                if q not in seen:
                    seen.append(q)
            L += [f"  - \"{q}\"" for q in seen[: a.max_prompts]]
        L.append("")
    L[2:2] = ["## Totals", "- all projects: " + ", ".join(f"{k} {v}" for k, v in total.most_common(15)),
              "- projects under /work/: " + (", ".join(f"{k} {v}" for k, v in work_total.most_common(10)) or "none"),
              "", "Mentions show exposure, not skill. Treat them as hypotheses to confirm with the user and verify "
              "with skill-check.", ""]
    out = "\n".join(L)
    if a.out:
        pathlib.Path(a.out).write_text(out, encoding="utf-8")
        print(f"wrote {a.out}")
    else:
        print(out)


if __name__ == "__main__":
    main()
