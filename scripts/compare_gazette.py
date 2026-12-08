"""Compare the parsed text of the BNS with the official Gazette copy, word by word.

The Gazette PDF is converted to plain text with pdftotext (poppler). Both texts are
lowercased, punctuation is removed, and the two word sequences are aligned. The Gazette
also contains marginal headings, Act numbers printed in the margin, page headers and
"Illustrations" headings, which appear as insertions or as short moved spans. Every span
where the parsed text has words that the Gazette does not have at that point is written
to the output file for review by hand.

Run: python3 -I scripts/compare_gazette.py data/bns.json sources/GazetteBNS2023.txt data/bns_gazette_diff.json
"""

import difflib
import json
import re
import sys


def norm(t):
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"[‐-—-]+", " ", t)
    return re.sub(r"[^\w'\"]+", " ", t.lower()).split()


def main():
    d = json.load(open(sys.argv[1]))
    g = open(sys.argv[2]).read()
    g = g[g.find("CHAPTER I"):]
    ours = [w for s in d["sections"] for p in s["provisions"] for w in norm(p["text"])]
    gw = norm(g)
    sm = difflib.SequenceMatcher(None, ours, gw, autojunk=False)
    matched = sum(b.size for b in sm.get_matching_blocks())
    spans = [{"op": op, "parsed": " ".join(ours[a1:a2]), "gazette": " ".join(gw[b1:b2]),
              "context": " ".join(ours[max(0, a1 - 10):a1])}
             for op, a1, a2, b1, b2 in sm.get_opcodes() if op in ("replace", "delete")]
    json.dump({"parsed_words": len(ours), "gazette_words": len(gw), "matched": matched, "spans": spans},
              open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
    print(f"parsed words {len(ours)} matched in order {matched} ({matched / len(ours):.2%}) spans to review {len(spans)}")


if __name__ == "__main__":
    main()
