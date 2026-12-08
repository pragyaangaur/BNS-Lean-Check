"""Parse the Bharatiya Nyaya Sanhita, 2023 from the Indian Kanoon Akoma Ntoso style HTML.

Output: data/bns.json with chapters, sections, the provision tree of each section
(sub-sections, clauses, sub-clauses, provisos, explanations, illustrations) and
every cross-reference found in the text.

Run: python3 -I scripts/parse_bns.py sources/bns_indiankanoon_149679501.html data/bns.json
"""

import html
import json
import os
import re
import sys
from html.parser import HTMLParser

ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii",
         "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"]


class Blocks(HTMLParser):
    """Turn the act body into a flat list of (kind, text) blocks in document order."""

    BLOCK_CLASSES = {"akn-chapter", "akn-section", "akn-subsection", "akn-paragraph", "akn-p", "akn-li"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_body = False
        self.stack = []  # (tag, class or None)
        self.cur = None
        self.blocks = []
        self.remark_depth = None  # editorial notes added by Indian Kanoon, not statute text

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class", "") or ""
        if "akn-akomaNtoso" in cls:
            self.in_body = True
        if not self.in_body:
            return
        if tag in ("br",):
            return
        if "akn-remark" in cls and self.remark_depth is None:
            self.remark_depth = len(self.stack)
        kind = next((c for c in cls.split() if c in self.BLOCK_CLASSES), None)
        if kind and self.cur is None:
            self.cur = [kind, [], len(self.stack)]
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.in_body or not self.stack:
            return
        self.stack.pop()
        if self.remark_depth is not None and len(self.stack) == self.remark_depth:
            self.remark_depth = None
        if self.cur is not None and len(self.stack) == self.cur[2]:
            text = re.sub(r"\s+", " ", "".join(self.cur[1])).strip()
            if text:
                self.blocks.append((self.cur[0], text))
            self.cur = None
        if not self.stack:
            self.in_body = False

    def handle_data(self, data):
        if self.cur is not None and self.remark_depth is None:
            self.cur[1].append(data)


def norm(s):
    s = html.unescape(s)
    s = s.replace("—", "-").replace("–", "-").replace("’", "'").replace("‘", "'")
    s = s.replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()


SEC_HEAD = re.compile(r"^(\d+[A-Z]?)\.\s*(.*?)\s*-?\s*$")
LEAD = re.compile(r"^\((\d+[A-Z]?|[a-z]{1,2}|[ivxl]+)\)\s*")
# A run-in list such as "committed by-(a) any citizen" or "namely:-(a)".
RUNIN = re.compile(r"(?<=[-:,])\s*(?=\((?:a|i|1)\)\s)")
SPLIT_NEXT = re.compile(r"(?<=[;:-])\s+(?=\((?:[b-z]|[ivx]+|\d+)\)\s)")


def classify(label, prev_clause):
    """Return the level of a bracketed label: sub (number), clause (letter) or subclause (roman)."""
    if re.fullmatch(r"\d+[A-Z]?", label):
        return "sub"
    if re.fullmatch(r"[ivxl]+", label):
        # (i), (v), (x) are letters when they continue a letter run.
        if prev_clause and len(prev_clause) == 1 and ord(label[0]) == ord(prev_clause) + 1 and len(label) == 1:
            return "clause"
        return "subclause"
    return "clause"


REFWORD = re.compile(r"(?:clauses?|sub-clauses?|sections?|sub-sections?|items?|paragraphs?|and|or|of|to|,)\s*$", re.I)


def split_runins(text):
    parts = RUNIN.split(text)
    out = []
    for p in parts:
        out.extend(SPLIT_NEXT.split(p))
    # Also split a run-in list glued to its stem, as in "done(a) an illegal act" or "(6) (a) The".
    res = []
    for p in out:
        cut = [0]
        for m in re.finditer(r"\((?:a|i)\)\s", p):
            if m.start() == 0 or REFWORD.search(p[:m.start()]):
                continue
            if re.match(r"^\(\d+[A-Z]?\)\s*$", p[:m.start()]) or re.search(r"[A-Za-z,\-:]\s?$", p[:m.start()]):
                cut.append(m.start())
        cut.append(len(p))
        res.extend(p[a:b] for a, b in zip(cut, cut[1:]))
    return [p.strip() for p in res if p.strip()]


def parse(path):
    raw = open(path, encoding="utf-8").read()
    b = Blocks()
    b.feed(raw)
    chapters, sections = [], []
    chapter = None
    sec = None
    for kind, text in b.blocks:
        text = norm(text)
        if kind == "akn-chapter":
            mis = re.match(r"Chapter (\d+[A-Z]?\.\s.*)", text)
            if mis:  # a section heading mis-tagged as a chapter in the source HTML
                kind, text = "akn-section", mis.group(1)
            elif re.match(r"Chapter Of\b", text):
                continue  # a sub-heading inside a chapter
        if kind == "akn-chapter":
            m = re.match(r"Chapter ([IVXL]+)\s*(.*)", text, re.I)
            chapter = {"num": m.group(1) if m else text, "title": (m.group(2) if m else "").strip()}
            chapters.append(chapter)
            continue
        if kind == "akn-section":
            m = SEC_HEAD.match(text)
            if not m:
                raise ValueError("bad section head: " + text)
            heading, stem = m.group(2), None
            cut = re.search(r"\.\s+(?=[A-Z][a-z]+\b)", heading)
            if cut:  # the opening words of the section were run into the heading
                heading, stem = heading[:cut.start() + 1], heading[cut.end():]
            sec = {"num": m.group(1), "heading": heading.rstrip(".- ").strip(),
                   "chapter": chapter["num"] if chapter else None, "blocks": []}
            if stem:
                sec["blocks"].append(stem.strip().rstrip("-").strip() + "-")
            sections.append(sec)
            continue
        if sec is None:
            continue  # long title and enacting formula
        for piece in split_runins(text):
            sec["blocks"].append(piece)
    patches = os.path.join(os.path.dirname(os.path.abspath(path)), "..", "data", "bns_patches.json")
    if os.path.exists(patches):
        for pt in json.load(open(patches)):
            sec = next(x for x in sections if x["num"] == pt["section"])
            if "insert_before_first_provision" in pt:
                sec["blocks"].insert(0, pt["insert_before_first_provision"])
            else:
                # Replace consecutive blocks with the Gazette wording. Fail loudly if the
                # source no longer has the expected blocks, so a stale patch is never applied.
                old, new = pt["replace_blocks"], pt["with"]
                i = next(k for k in range(len(sec["blocks"])) if sec["blocks"][k:k + len(old)] == old)
                sec["blocks"][i:i + len(old)] = new
            sec.setdefault("patched", []).append(pt["why"])
    for s in sections:
        s["provisions"] = build_tree(s)
        s["text"] = " ".join(s["blocks"])
    return chapters, sections


def build_tree(s):
    """Assign each block a path like ['2', 'b', 'i'] or ['2', 'proviso1'] or ['2', 'explanation2'].
    Lettered Illustrations get paths like ['3', 'illustration', 'a'] and kind 'illustration'."""
    provs = []
    sub = clause = subclause = None
    prov_n = {}
    last_clause = {}  # parent tuple -> last clause letter seen under it
    in_illus = False
    for blk in s["blocks"]:
        m = LEAD.match(blk)
        if re.match(r"^Illustrations?\b", blk):
            in_illus = True
            provs.append({"path": ([sub] if sub else []) + ["illustration"], "kind": "illustration", "text": blk})
            continue
        if m and in_illus and re.fullmatch(r"[a-z]{1,2}", m.group(1)) and classify(m.group(1), None) != "sub":
            provs.append({"path": ([sub] if sub else []) + ["illustration", m.group(1)], "kind": "illustration", "text": blk})
            continue
        if in_illus and not m and not re.match(r"^(Provided|Explanation)\b", blk):
            provs.append({"path": ([sub] if sub else []) + ["illustration"], "kind": "illustration", "text": blk})
            continue
        in_illus = False
        if m:
            label = m.group(1)
            level = classify(label, clause)
            if level == "sub":
                sub, clause, subclause = label, None, None
                path = [sub]
            elif level == "clause":
                prev = chr(ord(label[0]) - 1) if len(label) == 1 and label != "a" else None
                if prev and sub and last_clause.get((sub,)) != prev and last_clause.get(()) == prev:
                    sub = None  # an outer list resumes after a nested numbered list
                clause, subclause = label, None
                last_clause[(sub,) if sub else ()] = label
                path = ([sub] if sub else []) + [clause]
            else:
                subclause = label
                path = ([sub] if sub else []) + ([clause] if clause else []) + [subclause]
            kind = level
        elif re.match(r"^Provided\b", blk):
            key = tuple([sub] if sub else [])
            prov_n[key] = prov_n.get(key, 0) + 1
            path = list(key) + ["proviso%d" % prov_n[key]]
            kind = "proviso"
            clause = subclause = None
        elif re.match(r"^Explanation\b", blk):
            m2 = re.match(r"^Explanation\s*(\d*)", blk)
            n = m2.group(1) or "1"
            path = ([sub] if sub else []) + ["explanation" + n]
            kind = "explanation"
            clause = subclause = None
        else:
            path = ([sub] if sub else []) + ([clause] if clause else []) + ([subclause] if subclause else [])
            kind = "text"
        provs.append({"path": [p for p in path if p], "kind": kind, "text": blk})
    return provs


# ---------- cross references ----------

ACT_NAME = r"(?:the\s+)?(?:(?:[A-Z(][A-Za-z().,'&-]*|of|and|for|the|in)\s+){1,14}(?:Act|Code|Sanhita|Adhiniyam|Constitution|Ordinance|Rules|Regulations)(?:,\s*\d{4})?"
REF = re.compile(
    r"(?P<pre>(?:(?:clause|sub-clause|item|paragraph)\s+\([a-z0-9]+\)\s+of\s+)*(?:sub-section\s+\(\d+[A-Z]?\)\s+of\s+)?)"
    r"(?P<kw>sections?|sub-sections?|clauses?)\s+"
    r"(?P<body>(?:\d+[A-Z]?(?:\s*\(\d+[A-Z]?\))?(?:\s*\([a-z]{1,2}\))?(?:\s*\([ivx]+\))?|\(\d+[A-Z]?\)(?:\s*\([a-z]{1,2}\))?|\([a-z]{1,2}\)(?:\s*\([ivx]+\))?)"
    r"(?:\s*(?:,|and|or|to|,\s*and|,\s*or)\s*(?:\d+[A-Z]?(?:\s*\(\d+[A-Z]?\))?(?:\s*\([a-z]{1,2}\))?|\(\d+[A-Z]?\)|\([a-z]{1,2}\)))*)",
    re.I)
EXTERNAL_AFTER = re.compile(r"^\s*(?:,\s*)?of\s+(?P<act>" + ACT_NAME + r")")
SAME_ACT_AFTER = re.compile(r"^\s*of\s+this\s+(?:Sanhita|Act)")


def expand_body(kw, body):
    """Split '63 to 69', '(2) and (3)', '115(2)' into a list of label paths."""
    items = []
    tokens = re.split(r"\s*(,\s*and|,\s*or|,|\band\b|\bor\b|\bto\b)\s*", body)
    seps = tokens[1::2]
    vals = tokens[0::2]
    for i, v in enumerate(vals):
        labels = re.findall(r"\d+[A-Z]?|\([^)]*\)", v)
        labels = [l.strip("()") for l in labels]
        items.append({"labels": labels, "range_from_prev": i > 0 and seps[i - 1].strip() == "to"})
    out = []
    for i, it in enumerate(items):
        if it["range_from_prev"] and out and kw.lower().startswith("section"):
            a = out[-1]["labels"]
            b = it["labels"]
            if len(a) == 1 and len(b) == 1 and a[0].isdigit() and b[0].isdigit():
                for n in range(int(a[0]) + 1, int(b[0]) + 1):
                    out.append({"labels": [str(n)], "range": True})
                continue
        out.append({"labels": it["labels"], "range": it["range_from_prev"]})
    return out


def find_refs(sec):
    refs = []
    for pi, prov in enumerate(sec["provisions"]):
        t = prov["text"]
        for m in REF.finditer(t):
            kw = m.group("kw").lower()
            # Skip a chain such as "or sub-section (2)" so that a trailing "of section 64"
            # applies to every member of the chain.
            chain = re.match(r"(?:\s*(?:,|or|and)\s*(?:sub-sections?|clauses?|sub-clauses?)\s+\([^)]+\)(?:\s*,\s*\([^)]+\))*)*", t[m.end():])
            after = t[m.end() + chain.end():m.end() + chain.end() + 160]
            if re.match(r"^\s*of\s+that\s+(?:section|sub-section)", after):
                refs.append({"from": [sec["num"]] + prov["path"], "prov": pi, "kind": "anaphoric",
                             "raw": t[m.start():m.end() + chain.end() + 20].strip(), "targets": []})
                continue
            ext = EXTERNAL_AFTER.match(after)
            if ext and not SAME_ACT_AFTER.match(after):
                target_act = ext.group("act").strip()
                if not re.search(r"this Sanhita", target_act):
                    refs.append({"from": [sec["num"]] + prov["path"], "prov": pi, "kind": "external", "act": target_act,
                                 "raw": t[m.start():m.end() + ext.end()].strip(), "targets": []})
                    continue
            pre = m.group("pre") or ""
            pre_labels = [x for x in re.findall(r"\(([^)]*)\)", pre)]
            pre_sub = re.search(r"sub-section\s+\((\d+[A-Z]?)\)", pre)
            pre_clause = re.findall(r"(?:clause|sub-clause)\s+\(([a-z0-9]+)\)", pre)
            targets = []
            for item in expand_body(kw, m.group("body")):
                labels = item["labels"]
                if kw.startswith("section"):
                    path = labels[:1] + labels[1:]
                    if pre_sub:
                        path = labels[:1] + [pre_sub.group(1)] + list(reversed(pre_clause))
                    elif pre_clause:
                        path = labels[:1] + list(reversed(pre_clause))
                    scope = "act"
                elif kw.startswith("sub-section"):
                    # relative to the current section unless followed by "of section N"
                    of = re.match(r"^\s*of\s+section\s+(\d+[A-Z]?)", after)
                    base = of.group(1) if of else sec["num"]
                    path = [base] + labels + list(reversed(pre_clause))
                    scope = "act" if of else "section"
                else:  # clause
                    of = re.match(r"^\s*of\s+(sub-section\s+\((\d+[A-Z]?)\)\s+of\s+)?section\s+(\d+[A-Z]?)", after)
                    of_sub = re.match(r"^\s*of\s+sub-section\s+\((\d+[A-Z]?)\)(?!\s+of\s+section)", after)
                    if of:
                        path = [of.group(3)] + ([of.group(2)] if of.group(2) else []) + labels
                        scope = "act"
                    elif of_sub:
                        path = [sec["num"], of_sub.group(1)] + labels
                        scope = "section"
                    else:
                        here = [p for p in prov["path"] if re.fullmatch(r"\d+[A-Z]?", p)]
                        path = [sec["num"]] + here[:1] + labels
                        scope = "local"
                targets.append({"path": path, "range": item["range"], "scope": scope})
            refs.append({"from": [sec["num"]] + prov["path"], "prov": pi, "kind": "internal",
                         "raw": t[m.start():m.end()].strip(), "targets": targets})
    return refs


def main():
    src, out = sys.argv[1], sys.argv[2]
    chapters, sections = parse(src)
    for s in sections:
        s["refs"] = find_refs(s)
        del s["blocks"]
    json.dump({"act": "Bharatiya Nyaya Sanhita, 2023", "act_no": "45 of 2023", "source": src,
               "chapters": chapters, "sections": sections}, open(out, "w"), indent=1, ensure_ascii=False)
    nref = sum(len(s["refs"]) for s in sections)
    print("chapters", len(chapters), "sections", len(sections), "refs", nref)


if __name__ == "__main__":
    main()
