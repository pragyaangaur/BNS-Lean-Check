"""Write the parsed text of an Act as one plain text file per chapter, for reading.

Each provision is printed on one line as [section.path] (kind) text.

Run: python3 -I scripts/write_text.py data/bns.json data/bns_text
"""

import json
import os
import sys


def main():
    d = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for ch in d["chapters"]:
        lines = [f"CHAPTER {ch['num']}: {ch['title']}", ""]
        for s in d["sections"]:
            if s["chapter"] != ch["num"]:
                continue
            lines.append("")
            lines.append(f"=== Section {s['num']}. {s['heading']}")
            for p in s["provisions"]:
                lines.append(f"[{'.'.join([s['num']] + p['path'])}] ({p['kind']}) {p['text']}")
        open(os.path.join(out, f"chapter_{ch['num']}.txt"), "w").write("\n".join(lines))


if __name__ == "__main__":
    main()
