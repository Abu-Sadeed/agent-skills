#!/usr/bin/env python3
"""Validate an MCQ exam JSON file and build a local, self-contained HTML exam.

Usage: python3 -I build_exam.py exam.json [--out FILE.html] [--no-open]
"""
import argparse
import collections
import datetime
import json
import os
import pathlib
import subprocess
import sys
import webbrowser

TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / "assets" / "exam.html"
PLACEHOLDER = "/*__EXAM_DATA__*/null"


def validate(data):
    errors, warnings = [], []
    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        return ["top level must be an object with a 'questions' list"], warnings
    qs = data["questions"]
    if not qs:
        errors.append("no questions")
    seen = set()
    positions = collections.Counter()
    for i, q in enumerate(qs, 1):
        p = f"Q{i}"
        if not isinstance(q, dict):
            errors.append(f"{p}: not an object")
            continue
        text = str(q.get("question", "")).strip()
        if not text:
            errors.append(f"{p}: empty question")
        elif text.lower() in seen:
            errors.append(f"{p}: duplicate question text")
        seen.add(text.lower())
        opts = q.get("options")
        if not isinstance(opts, list) or len(opts) != 4:
            errors.append(f"{p}: needs exactly 4 options")
            continue
        norm = [str(o).strip().lower() for o in opts]
        if any(not o for o in norm):
            errors.append(f"{p}: empty option")
        if len(set(norm)) != 4:
            errors.append(f"{p}: options are not unique")
        a = q.get("answer")
        if not isinstance(a, int) or isinstance(a, bool) or not 0 <= a <= 3:
            errors.append(f"{p}: 'answer' must be an integer 0-3")
        else:
            positions[a] += 1
            lens = [len(str(o)) for o in opts]
            if len(qs) >= 4 and lens[a] == max(lens) and lens[a] > 1.6 * sorted(lens)[-2]:
                warnings.append(f"{p}: correct option is much longer than the others (length clue)")
        if not str(q.get("explanation", "")).strip():
            errors.append(f"{p}: missing explanation")
        if not str(q.get("topic", "")).strip():
            warnings.append(f"{p}: missing topic tag")
    if len(qs) >= 8 and positions:
        expected = len(qs) / 4
        for pos in range(4):
            if positions[pos] < expected * 0.5 or positions[pos] > expected * 1.6:
                warnings.append(
                    "answer positions unevenly spread: "
                    + ", ".join(f"{'ABCD'[k]}={positions[k]}" for k in range(4))
                )
                break
    return errors, warnings


def open_file(path):
    try:
        if sys.platform.startswith("linux"):
            subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        elif os.name == "nt":
            os.startfile(str(path))  # noqa
        else:
            webbrowser.open(path.as_uri())
        return True
    except Exception:
        return webbrowser.open(path.as_uri())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json_file")
    ap.add_argument("--out")
    ap.add_argument("--no-open", action="store_true")
    args = ap.parse_args()

    src = pathlib.Path(args.json_file)
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"error: cannot read {src}: {e}")

    errors, warnings = validate(data)
    for w in warnings:
        print(f"warning: {w}")
    if errors:
        for e in errors:
            print(f"error: {e}")
        sys.exit(1)

    data.setdefault("title", src.stem.replace("-", " ").title())
    data["generated"] = datetime.date.today().isoformat()
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8")
    if PLACEHOLDER not in html:
        sys.exit("error: template placeholder missing")
    html = html.replace(PLACEHOLDER, payload)

    out = pathlib.Path(args.out) if args.out else src.with_name(f"{src.stem}-{data['generated']}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    out = out.resolve()
    print(f"built: {out} ({len(data['questions'])} questions)")
    if not args.no_open:
        print("opened in browser" if open_file(out) else "could not open a browser; open the file manually")


if __name__ == "__main__":
    main()
