"""Check every quotation in a report against the source it is quoted from.

The report marks each quotation with a macro that names its source: \\gq and \\gi for the
Gazette of India copy of the Sanhita, \\iq and \\ii for the India Code copy of the Indian
Penal Code, and \\mi for the India Code copy of the Maharashtra Control of Organised Crime
Act, 1999, section 2 (the India Code item record, whose metadata holds the text). Both texts are normalised (quotes, dashes, spacing, case). A quotation passes
when its words occur in the source in order with at most a few words of page furniture
(running heads, marginal notes, page numbers) between neighbouring words.

Run: python3 -I scripts/verify_quotes.py docs/BNS-2023-Drafting-Defects-Report.tex
"""

import re
import subprocess
import sys

SOURCES = {"g": "sources/GazetteBNS2023.pdf", "i": "sources/IPC_A1860-45_indiacode.pdf",
           "m": "sources/MCOCA_1999_s2_indiacode.json"}
MACROS = {"gq": "g", "gi": "g", "iq": "i", "ii": "i", "mi": "m"}
GAP = 15


def words(t):
    t = t.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    t = re.sub(r"``|''", '"', t)
    t = t.replace("~", " ").replace("\\&", "&")
    t = re.sub(r"[\u2013\u2014-]", " ", t)
    return re.findall(r"[a-z0-9]+", t.lower())


def found(q, src, index):
    for start in index.get(q[0], []):
        pos, ok = start, True
        for w in q[1:]:
            nxt = next((j for j in range(pos + 1, min(pos + 1 + GAP, len(src))) if src[j] == w), None)
            if nxt is None:
                ok = False
                break
            pos = nxt
        if ok:
            return True
    return False


def main():
    tex = open(sys.argv[1]).read()
    texts = {}
    for k, path in SOURCES.items():
        try:
            if path.endswith(".json"):
                # India Code item record. The text of the section is in its metadata.
                import html, json
                meta = json.load(open(path))["metadata"]["dc.identifier.section_page_note"][0]["value"]
                raw = html.unescape(re.sub(r"<[^>]+>", " ", meta))
            else:
                raw = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
        except (FileNotFoundError, KeyError, subprocess.CalledProcessError):
            raw = None
        if raw is not None:
            w = words(raw)
            idx = {}
            for i, x in enumerate(w):
                idx.setdefault(x, []).append(i)
            texts[k] = (w, idx)
    total = bad = skipped = 0
    for m in re.finditer(r"\\(gq|gi|iq|ii|mi)\{", tex):
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(tex[i], 0)
            i += 1
        body = tex[m.end():i - 1]
        src = MACROS[m.group(1)]
        total += 1
        if src not in texts:
            skipped += 1
            print("SKIP (no source)", body[:70])
            continue
        if not found(words(body), *texts[src]):
            bad += 1
            print("FAIL", m.group(1), body[:100])
    print(f"quotations {total}, failed {bad}, skipped {skipped}")
    sys.exit(1 if bad or skipped else 0)


if __name__ == "__main__":
    main()
