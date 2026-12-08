"""Turn every punishment clause of the BNS into a typed rule.

Reads data/bns.json and writes data/bns_rules.json. Each rule keeps the exact clause
text next to the parsed fields, so a reader can check the parse against the statute.

Run: python3 -I scripts/extract_rules.py data/bns.json data/bns_rules.json
"""

import json
import re
import sys

UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
         "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "twenty-five": 25,
         "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
SCALES = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "crore": 10000000}
NUMWORD = r"(?:(?:" + "|".join(sorted(UNITS, key=len, reverse=True)) + r"|hundred|thousand|lakhs?|crore|and|\d[\d,]*)[\s-]*)+"


def words_to_int(s):
    s = s.replace(",", "").strip().lower()
    if re.fullmatch(r"\d+", s):
        return int(s)
    total, cur = 0, 0
    for w in re.split(r"[\s]+", s):
        if w == "and" or not w:
            continue
        if w in UNITS:
            cur += UNITS[w]
        elif "-" in w and all(x in UNITS for x in w.split("-")):
            cur += sum(UNITS[x] for x in w.split("-"))
        elif w in SCALES:
            if SCALES[w] == 100:
                cur = max(cur, 1) * 100
            else:
                total += max(cur, 1) * SCALES[w]
                cur = 0
        elif re.fullmatch(r"\d+", w):
            cur += int(w)
        else:
            return None
    return total + cur


def months(n, unit):
    unit = unit.lower()
    if unit.startswith("year"):
        return n * 12
    if unit.startswith("month"):
        return n
    if unit.startswith("hour"):
        return 0  # section 355: twenty-four hours, which is less than one month
    return 0 if n < 30 else n // 30  # days, rounded down to whole months


TERM = re.compile(r"(" + NUMWORD + r")\s*(years?|months?|days?|hours?)", re.I)
CLAUSE = re.compile(r"(shall\s+(?:also\s+)?be\s+(?:punished|punishable)|be punished|be liable to a penalty)(.*?)(?=(?:;\s*and\s+(?:shall\s+)?be punished)|(?:\s+and\s+in\s+case\s+of\s+(?:a\s+)?second)|(?:\.\s|\.$)|$)", re.I | re.S)


FLOOR = re.compile(r"the imprisonment with which such offender shall be punished shall not be less than", re.I)


def parse_clause(c):
    low = c.lower()
    # Only the words that impose a punishment count. A clause can go on to describe the act
    # ("if the act by which the death is caused ...") or the offence ("punishable with death").
    r = {"death": bool(re.search(r"(?<!punishable )(?<!punished )\b(?:with|or)\s+death\b|^\W*(?:shall\s+)?(?:also\s+)?be\s+punish\w+\s+(?:either\s+)?with\s+death", low)),
         "life": bool(re.search(r"(?<!punishable with )(?<!punishable )imprisonment for life|extend\s+to\s+life", low)),
         "term_to_life": bool(re.search(r"extend\s+to\s+(?:imprisonment\s+for\s+)?life", low)),
         "life_natural": "natural life" in low,
         "kind": "rigorous" if "rigorous imprisonment" in low else "simple" if "simple imprisonment" in low
         else "either" if "either description" in low else ("unspecified" if "imprisonment" in low else "none"),
         "min_months": None, "max_months": None,
         "fine": "none", "fine_min": None, "fine_max": None,
         "community_service": "community service" in low,
         "relative": bool(re.search(r"same manner|same punishment|punishment provided for|one-half|one-fourth|"
                                    r"punishment of the offence|punished with the punishment|for the offence abetted|"
                                    r"punishment for that offence|provided for that offence|liable to the punishment", low))}
    m = re.search(r"not\s+be\s+less\s+than\s+(" + NUMWORD + r")\s*(years?|months?|days?|hours?)", c, re.I)
    if m and "fine which shall not be less" not in low[max(0, m.start() - 20):m.start() + 30]:
        n = words_to_int(m.group(1))
        if n is not None:
            r["min_months"] = months(n, m.group(2))
    for m in re.finditer(r"(?:may\s+(?:be\s+)?extend(?:ed)?\s+to|not\s+exceeding|for\s+a\s+term\s+of)\s+(?:imprisonment\s+for\s+)?(" + NUMWORD + r")\s*(years?|months?|days?|hours?)", c, re.I):
        n = words_to_int(m.group(1))
        if n is not None:
            v = months(n, m.group(2))
            r["max_months"] = max(r["max_months"] or 0, v)
    # A minimum with no stated upper limit keeps max_months as None. Copying the minimum
    # into the maximum would invent a limit that the statute does not state.
    pm = re.search(r"penalty\s+not\s+exceeding\s+(" + NUMWORD + r")\s*rupees", c, re.I)
    if pm:
        r["fine"], r["fine_max"], r["relative"] = "mandatory", words_to_int(pm.group(1)), False
    if "fine" in low:
        if re.search(r"(shall\s+also\s+be\s+liable\s+to\s+fine|and\s+(?:with|shall\s+also\s+be\s+liable\s+to)\s+fine|and\s+fine)", low):
            r["fine"] = "mandatory"
        else:
            r["fine"] = "optional"
        # The highest stated fine, as a second conviction can carry a higher fine than the first.
        for fm in re.finditer(r"fine\s+(?:which\s+may\s+extend\s+to|not\s+exceeding)\s+(" + NUMWORD + r")\s*rupees", c, re.I):
            v = words_to_int(fm.group(1))
            if v is not None:
                r["fine_max"] = max(r["fine_max"] or 0, v)
        fn = re.search(r"fine\s+which\s+shall\s+not\s+be\s+less\s+than\s+(" + NUMWORD + r")\s*rupees", c, re.I)
        if fn:
            r["fine_min"] = words_to_int(fn.group(1))
    if r["fine"] == "none" and not (r["death"] or r["life"] or r["max_months"] or r["community_service"]):
        r["relative"] = True if not r["relative"] and re.search(r"punish", low) else r["relative"]
    return r


def severity(r):
    """Highest punishment the clause allows, on one ordered scale (months, then life, then death)."""
    if r["death"]:
        return 100002
    if r["life_natural"]:
        return 100001
    if r["life"]:
        return 100000
    return r["max_months"] or 0


def main():
    d = json.load(open(sys.argv[1]))
    rules = []
    for s in d["sections"]:
        for p in s["provisions"]:
            if p["kind"] == "illustration" or (p["path"] and p["path"][0] == "illustration"):
                continue
            for m in CLAUSE.finditer(p["text"]):
                text = (m.group(1) + m.group(2)).strip()
                r = parse_clause(text)
                if FLOOR.search(p["text"]):
                    # Sections 311 and 312 set a floor on the punishment of another offence.
                    r["relative"] = True
                r.update({"section": s["num"], "path": p["path"], "text": text, "provision": p["text"]})
                r["severity"] = severity(r)
                rules.append(r)
    json.dump(rules, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    rel = sum(r["relative"] for r in rules)
    print("rules", len(rules), "relative", rel, "sections with a rule", len({r["section"] for r in rules}))


if __name__ == "__main__":
    main()
