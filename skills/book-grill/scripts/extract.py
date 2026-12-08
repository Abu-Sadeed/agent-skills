#!/usr/bin/env python3
"""Extract study text from a source file, with location markers for citations.

Usage:
  extract.py <file> --outline                 # map of the source: pages / slides / headings
  extract.py <file>                           # full text
  extract.py <file> --range 25-38             # PDF pages, PPTX slides, or TXT lines (1-based, inclusive)
  extract.py <file> --section "TCP"           # DOCX/MD/HTML/EPUB/TXT: heading text (case-insensitive substring),
                                              # returns that heading and everything under it
  extract.py <file> --no-notes                # PPTX: omit speaker notes

Supported: .pdf (needs pdftotext), .pptx, .docx, .md/.markdown, .txt, .html/.htm, .epub
Legacy .ppt/.doc/.odt/.odp/.rtf are converted with LibreOffice (soffice) when available.
Output markers:  === [page N] ===   === [slide N: title] ===   # / ## headings for documents.
Standard library only.
"""
import argparse, html, os, re, shutil, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def parse_range(s, maximum):
    if not s:
        return 1, maximum
    m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", s)
    if not m:
        die(f"bad --range '{s}' (use N or A-B)")
    a = int(m.group(1)); b = int(m.group(2) or a)
    if a < 1 or b < a:
        die(f"bad --range '{s}'")
    return a, min(b, maximum)


# ---------- block model: list of (kind, level, text) ; kind in heading|para|unit ----------

def section_filter(blocks, query):
    """Keep the first heading matching query and everything until the next heading of same/higher level."""
    q = query.lower()
    out, active, lvl = [], False, None
    for kind, level, text in blocks:
        if kind == "heading":
            if active and level <= lvl:
                break
            if not active and q in text.lower():
                active, lvl = True, level
        if active:
            out.append((kind, level, text))
    if not out:
        heads = [t for k, _, t in blocks if k == "heading"]
        die(f"no heading matches '{query}'. Headings: " + "; ".join(heads[:60]))
    return out


def render(blocks):
    lines = []
    for kind, level, text in blocks:
        if kind == "heading":
            lines.append("\n" + "#" * max(1, min(level, 6)) + " " + text)
        else:
            lines.append(text)
    return "\n".join(lines).strip() + "\n"


def outline_blocks(blocks):
    heads = [(lvl, t) for k, lvl, t in blocks if k == "heading"]
    words = sum(len(t.split()) for _, _, t in blocks)
    print(f"{words} words, {len(heads)} headings")
    for lvl, t in heads:
        print("  " * (lvl - 1) + f"- {t}")


# ---------- PDF ----------

def pdf(path, args):
    if not shutil.which("pdftotext"):
        die("pdftotext not found (install poppler-utils)")
    n = None
    if shutil.which("pdfinfo"):
        info = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout
        m = re.search(r"^Pages:\s+(\d+)", info, re.M)
        n = int(m.group(1)) if m else None
    a, b = parse_range(args.range, n or 10**6)
    cmd = ["pdftotext", "-layout", "-f", str(a), "-l", str(b), path, "-"]
    pages = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.split("\f")
    if args.outline:
        print(f"PDF, {n} pages. First line of each page (PDF page numbers; printed page numbers may differ):")
        for i, pg in enumerate(pages):
            first = next((l.strip() for l in pg.splitlines() if l.strip()), "")
            if first:
                print(f"  p{a + i}: {re.sub(r'\s{2,}', '  ', first)[:90]}")
        total = sum(len(p.split()) for p in pages)
        if total < 5 * max(1, len(pages)):
            print("warning: very little text; this PDF may be scanned images (needs OCR).")
        return
    for i, pg in enumerate(pages):
        if pg.strip():
            print(f"=== [page {a + i}] ===\n{pg.rstrip()}\n")


# ---------- PPTX ----------

def _rels(z, part):
    d, f = os.path.split(part)
    rp = f"{d}/_rels/{f}.rels"
    if rp not in z.namelist():
        return {}
    root = ET.fromstring(z.read(rp))
    out = {}
    for r in root.findall("rel:Relationship", NS):
        tgt = r.get("Target")
        if r.get("TargetMode") == "External":
            continue
        out[r.get("Id")] = (r.get("Type"), os.path.normpath(os.path.join(d, tgt)).replace("\\", "/"))
    return out


def _shape_paras(xml_bytes):
    root = ET.fromstring(xml_bytes)
    title, paras = None, []
    for sp in root.iter(f"{{{NS['p']}}}sp"):
        ph = sp.find(".//p:nvPr/p:ph", NS)
        is_title = ph is not None and ph.get("type") in ("title", "ctrTitle")
        for para in sp.iter(f"{{{NS['a']}}}p"):
            t = "".join(x.text or "" for x in para.iter(f"{{{NS['a']}}}t")).strip()
            if not t:
                continue
            lvl = para.find("a:pPr", NS)
            indent = int(lvl.get("lvl", "0")) if lvl is not None else 0
            if is_title and title is None:
                title = t
            else:
                paras.append("  " * indent + "- " + t)
    for tbl in root.iter(f"{{{NS['a']}}}tbl"):
        for tr in tbl.iter(f"{{{NS['a']}}}tr"):
            cells = ["".join(x.text or "" for x in tc.iter(f"{{{NS['a']}}}t")).strip() for tc in tr.findall("a:tc", NS)]
            paras.append("| " + " | ".join(cells) + " |")
    return title, paras


def pptx(path, args):
    with zipfile.ZipFile(path) as z:
        pres = ET.fromstring(z.read("ppt/presentation.xml"))
        rels = _rels(z, "ppt/presentation.xml")
        order = [rels[s.get(f"{{{NS['r']}}}id")][1] for s in pres.findall("p:sldIdLst/p:sldId", NS)]
        a, b = parse_range(args.range, len(order))
        if args.outline:
            print(f"PPTX, {len(order)} slides:")
        for i in range(a, b + 1):
            part = order[i - 1]
            title, paras = _shape_paras(z.read(part))
            title = title or (paras[0].lstrip(" -") if paras else "(untitled)")
            if args.outline:
                print(f"  slide {i}: {title}")
                continue
            print(f"=== [slide {i}: {title}] ===")
            print("\n".join(paras) if paras else "(no text; may be image-only)")
            if not args.no_notes:
                for typ, tgt in _rels(z, part).values():
                    if typ.endswith("/notesSlide") and tgt in z.namelist():
                        _, notes = _shape_paras(z.read(tgt))
                        notes = [n for n in notes if not re.fullmatch(r"- \d+", n.strip())]  # drop slide-number box
                        if notes:
                            print("Speaker notes:\n" + "\n".join(notes))
            print()


# ---------- DOCX ----------

def docx_blocks(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        style_names = {}
        if "word/styles.xml" in z.namelist():
            for s in ET.fromstring(z.read("word/styles.xml")).findall("w:style", NS):
                nm = s.find("w:name", NS)
                style_names[s.get(f"{{{NS['w']}}}styleId")] = (nm.get(f"{{{NS['w']}}}val") if nm is not None else "")
    body = root.find("w:body", NS)
    blocks = []

    def ptext(p):
        parts = []
        for el in p.iter():
            if el.tag == f"{{{NS['w']}}}t":
                parts.append(el.text or "")
            elif el.tag in (f"{{{NS['w']}}}tab",):
                parts.append("\t")
            elif el.tag in (f"{{{NS['w']}}}br", f"{{{NS['w']}}}cr"):
                parts.append("\n")
        return "".join(parts).strip()

    for el in body:
        if el.tag == f"{{{NS['w']}}}p":
            t = ptext(el)
            if not t:
                continue
            ps = el.find("w:pPr/w:pStyle", NS)
            sid = ps.get(f"{{{NS['w']}}}val") if ps is not None else ""
            name = (style_names.get(sid) or sid or "").lower()
            m = re.match(r"heading\s*(\d)", name)
            if m:
                blocks.append(("heading", int(m.group(1)), t))
            elif name == "title":
                blocks.append(("heading", 1, t))
            else:
                bullet = el.find("w:pPr/w:numPr", NS) is not None
                blocks.append(("para", 0, ("- " if bullet else "") + t))
        elif el.tag == f"{{{NS['w']}}}tbl":
            for tr in el.iter(f"{{{NS['w']}}}tr"):
                cells = [ptext(tc) for tc in tr.findall("w:tc", NS)]
                blocks.append(("para", 0, "| " + " | ".join(cells) + " |"))
    return blocks


# ---------- Markdown / text / HTML / EPUB ----------

def md_blocks(text):
    blocks, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        m = None if fence else re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            blocks.append(("heading", len(m.group(1)), m.group(2)))
        else:
            blocks.append(("para", 0, line))
    return blocks


class _HTML(HTMLParser):
    BLOCK = {"p", "div", "li", "br", "tr", "pre", "section", "article", "blockquote", "td", "th"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.buf, self.head, self.skip = [], [], None, 0

    def flush(self):
        t = re.sub(r"[ \t]+", " ", "".join(self.buf)).strip()
        self.buf = []
        if t:
            self.blocks.append(("heading", self.head, t) if self.head else ("para", 0, t))

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif re.fullmatch(r"h[1-6]", tag):
            self.flush(); self.head = int(tag[1])
        elif tag in self.BLOCK:
            self.flush()
            if tag == "li":
                self.buf.append("- ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif re.fullmatch(r"h[1-6]", tag):
            self.flush(); self.head = None
        elif tag in self.BLOCK:
            self.flush()

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data)


def html_blocks(text):
    p = _HTML(); p.feed(text); p.flush()
    return p.blocks


def epub_blocks(path):
    with zipfile.ZipFile(path) as z:
        cont = ET.fromstring(z.read("META-INF/container.xml"))
        opf = next(e.get("full-path") for e in cont.iter() if e.tag.endswith("rootfile"))
        root = ET.fromstring(z.read(opf))
        base = os.path.dirname(opf)
        items = {e.get("id"): e.get("href") for e in root.iter() if e.tag.endswith("}item")}
        blocks = []
        for ref in (e for e in root.iter() if e.tag.endswith("}itemref")):
            href = items.get(ref.get("idref"))
            if href:
                p = os.path.normpath(os.path.join(base, href)).replace("\\", "/")
                if p in z.namelist():
                    blocks += html_blocks(z.read(p).decode("utf-8", "replace"))
        return blocks


def lines_range(text, args):
    lines = text.splitlines()
    a, b = parse_range(args.range, len(lines))
    if args.outline:
        print(f"TXT, {len(lines)} lines, {len(text.split())} words. Likely headings:")
        for i, l in enumerate(lines, 1):
            s = l.strip()
            if s and (re.match(r"^(#{1,6}\s|(chapter|part|section|lesson|unit|module)\b)", s, re.I)
                      or re.match(r"^\d+(\.\d+)*\s+\S", s) or (s.isupper() and 3 < len(s) < 80)):
                print(f"  line {i}: {s[:90]}")
        return
    for i in range(a, b + 1):
        print(f"{i:>6}  {lines[i - 1]}")


# ---------- dispatch ----------

def convert_legacy(path, target):
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        die(f"{os.path.splitext(path)[1]} needs LibreOffice to convert; save it as .{target} or .pdf instead")
    out = tempfile.mkdtemp(prefix="bookgrill-")
    subprocess.run([office, "--headless", "--convert-to", target, "--outdir", out, path],
                   capture_output=True, check=True)
    conv = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + "." + target)
    if not os.path.exists(conv):
        die("LibreOffice conversion failed")
    return conv


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--outline", action="store_true")
    ap.add_argument("--range")
    ap.add_argument("--section")
    ap.add_argument("--no-notes", action="store_true")
    args = ap.parse_args()
    path = args.file
    if not os.path.isfile(path):
        die(f"no such file: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in (".ppt", ".odp"):
        path, ext = convert_legacy(path, "pptx"), ".pptx"
    elif ext in (".doc", ".odt", ".rtf"):
        path, ext = convert_legacy(path, "docx"), ".docx"

    if ext == ".pdf":
        return pdf(path, args)
    if ext == ".pptx":
        return pptx(path, args)
    known = (".docx", ".md", ".markdown", ".html", ".htm", ".epub")
    if ext not in known and not args.section:
        text = open(path, encoding="utf-8", errors="replace").read()
        return lines_range(text, args)

    if ext == ".docx":
        blocks = docx_blocks(path)
    elif ext in (".md", ".markdown") or ext not in known:  # .txt etc. with --section: treat '#' lines as headings
        blocks = md_blocks(open(path, encoding="utf-8", errors="replace").read())
    elif ext in (".html", ".htm"):
        blocks = html_blocks(open(path, encoding="utf-8", errors="replace").read())
    elif ext == ".epub":
        blocks = epub_blocks(path)
    else:
        die(f"unsupported file type: {ext}")
    if args.range:
        die("--range applies to PDF pages, PPTX slides and TXT lines; use --section for this format")
    if args.outline:
        return outline_blocks(blocks)
    if args.section:
        blocks = section_filter(blocks, args.section)
    sys.stdout.write(render(blocks))


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        pass
    except (zipfile.BadZipFile, ET.ParseError, KeyError) as e:
        die(f"could not parse file ({e.__class__.__name__}: {e}); is it corrupted or password-protected?")
