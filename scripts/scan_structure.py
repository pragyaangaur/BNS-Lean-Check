"""Mechanical structure scan of the parsed Act: label sequences, chapter and Explanation
references, defined terms and text hygiene. Writes data/<mod>_structure.json.

Run: python3 -I scripts/scan_structure.py data/bns.json Bns
"""
import collections
import json
import re
import sys

ROM = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi"]
ROMAN_CH = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV",
            "XVI", "XVII", "XVIII", "XIX", "XX"]


def seqs(s):
    """Label sequences per parent: sub-sections, clauses, sub-clauses, provisos, Explanations."""
    out = collections.OrderedDict()
    for p in s["provisions"]:
        if "illustration" in p["path"] or not p["path"]:
            continue
        if p["kind"] in ("sub", "clause", "subclause"):
            key = (p["kind"],) + tuple(p["path"][:-1])
            out.setdefault(key, [])
            if p["path"][-1] not in out[key]:
                out[key].append(p["path"][-1])
        if p["kind"] == "explanation":
            key = ("explanation",) + tuple(p["path"][:-1])
            out.setdefault(key, []).append(p["path"][-1])
    return out


def expected(kind, labels):
    if kind == "sub":
        base = [x for x in labels if re.fullmatch(r"\d+", x)]
        return [str(i) for i in range(1, len(base) + 1)], base
    if kind == "clause":
        return [chr(97 + i) for i in range(len(labels))], labels
    if kind == "subclause":
        return ROM[:len(labels)], labels
    nums = [x.replace("explanation", "") for x in labels]
    if len(nums) == 1:
        return ["1"], nums
    return [str(i) for i in range(1, len(nums) + 1)], nums


def main():
    d = json.load(open(sys.argv[1]))
    mod = sys.argv[2]
    S = {s["num"]: s for s in d["sections"]}
    chapters = [c["num"] for c in d["chapters"]]
    res = {"sequence": [], "chapter_refs": [], "explanation_refs": [], "exception_refs": [], "hygiene": [], "terms": []}
    # 1. label sequences
    for s in d["sections"]:
        for key, labels in seqs(s).items():
            exp, got = expected(key[0], labels)
            res["sequence"].append({"section": s["num"], "parent": list(key[1:]), "kind": key[0], "labels": got,
                                    "ok": got == exp})
    # section numbers 1..N
    nums = [s["num"] for s in d["sections"]]
    res["section_numbers_ok"] = nums == [str(i) for i in range(1, len(nums) + 1)]
    # 2. Chapter, Explanation and Exception references
    for s in d["sections"]:
        for p in s["provisions"]:
            t = p["text"]
            for m in re.finditer(r"\bChapter\s+([IVXL]+)\b", t):
                res["chapter_refs"].append({"from": [s["num"]] + p["path"], "target": m.group(1),
                                            "ok": m.group(1) in chapters, "raw": t[max(0, m.start() - 40):m.end() + 20]})
            for m in re.finditer(r"\bExplanation\s*(\d*)\s+(?:to|of)\s+(?:sub-section\s+\((\d+)\)\s+of\s+)?section\s+(\d+)", t):
                n, sub, sec = m.group(1) or "1", m.group(2), m.group(3)
                tgt = S.get(sec)
                ok = bool(tgt) and any(q["kind"] == "explanation" and q["path"][-1] == "explanation" + n and
                                       (sub is None or q["path"][:1] == [sub]) for q in tgt["provisions"])
                # an unnumbered single Explanation may be cited as "Explanation 1"
                res["explanation_refs"].append({"from": [s["num"]] + p["path"], "target": [sec, sub, n], "ok": ok,
                                                "raw": m.group(0)})
            for m in re.finditer(r"\bException\s*(\d*)\s+(?:to|of)\s+section\s+(\d+)", t):
                n, sec = m.group(1) or "1", m.group(2)
                tgt = S.get(sec, {"text": ""})["text"] if sec in S else ""
                ok = bool(re.search(r"Exception\s*" + (n if m.group(1) else r"\d*") + r"\b", tgt))
                res["exception_refs"].append({"from": [s["num"]] + p["path"], "target": [sec, n], "ok": ok, "raw": m.group(0)})
            # 3. hygiene
            for pat, what in ((r"\b(\w+)\s+\1\b", "doubled word"), (r"\bshall\b[^.;]{0,80}\bshall\b[^.;]{0,30}\bshall\b", "triple shall"),
                              (r"\s[,;:.]", "space before punctuation"), (r"[a-z]\(", "no space before bracket")):
                for m in re.finditer(pat, t, re.I):
                    if what == "doubled word" and m.group(1).lower() in ("that", "had", "is"):
                        continue
                    res["hygiene"].append({"from": [s["num"]] + p["path"], "what": what, "raw": t[max(0, m.start() - 50):m.end() + 50]})
            if t.count("(") != t.count(")"):
                res["hygiene"].append({"from": [s["num"]] + p["path"], "what": "unbalanced brackets", "raw": t[:200]})
            if t.count('"') % 2:
                res["hygiene"].append({"from": [s["num"]] + p["path"], "what": "unbalanced quotes", "raw": t[:200]})
    # 4. defined terms in section 2: used anywhere else?
    body = " ".join(s["text"] for s in d["sections"] if s["num"] != "2").lower()
    for p in S["2"]["provisions"]:
        if p["kind"] == "sub":
            m = re.match(r'^\(\d+\)\s*"([^"]+)"', p["text"])
            if m:
                term = m.group(1).strip(" .").lower()
                stem = term.rstrip("s")
                n = len(re.findall(r"\b" + re.escape(stem), body))
                res["terms"].append({"label": p["path"][0], "term": term, "uses": n})
    json.dump(res, open(f"data/{mod.lower()}_structure.json", "w"), indent=1, ensure_ascii=False)
    bad = lambda k: [x for x in res[k] if not x.get("ok", True)]
    print("sections 1..N:", res["section_numbers_ok"])
    for k in ("sequence", "chapter_refs", "explanation_refs", "exception_refs"):
        print(k, len(res[k]), "bad", len(bad(k)))
        for x in bad(k):
            print("   ", x)
    print("hygiene", len(res["hygiene"]))
    for x in res["hygiene"]:
        print("   ", x["what"], ".".join(x["from"]), "|", x["raw"])
    print("unused terms", [t for t in res["terms"] if t["uses"] == 0])


if __name__ == "__main__":
    main()
