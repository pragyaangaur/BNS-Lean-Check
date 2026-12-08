"""Check the definitions of an Act for circularity and state the result in Lean 4.

A defined term is a quoted expression at the start of a clause of section 2, or a term in the
table TERMS below, which lists the other definitions in the Act. The text of a definition is
the defining provision with the provisions below it, leaving out Illustrations and quoted
terms. Term A uses term B when the pattern for B occurs in the text of A. A cycle in this
graph is a circular definition.

The script finds the strongly connected components of the graph. It then gives each term a
rank in a topological order of the graph with the cycle edges removed. The Lean file states
that every edge goes from a higher rank to a lower one apart from the listed cycle edges,
which proves that the remaining graph has no cycle, and states the cycle edges themselves.

Writes data/<mod>_definitions.json and lean/IndiaCode/<Mod>/Definitions.lean.

Run: python3 -I scripts/gen_defs.py data/bns.json Bns
"""

import json
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from gen_lean import lstr  # noqa: E402

# Defined terms, the provisions that define them, and a pattern that finds a use of the term.
# The list was made by reading the Act. Section 2 terms are added from the text of section 2.
# The script stops if a listed provision does not exist or does not mention the term.
TERMS = [
    ("abetment", ["45"], r"\babet"),
    ("criminal conspiracy", ["61(1)"], r"criminal conspiracy"),
    ("rape", ["63"], r"\brape\b"),
    ("sexual harassment", ["75(1)"], r"sexual harassment"),
    ("stalking", ["78(1)"], r"\bstalk"),
    ("dowry death", ["80(1)"], r"dowry death"),
    ("cruelty", ["86"], r"\bcruelty\b"),
    ("culpable homicide", ["100"], r"culpable homicide"),
    ("murder", ["101"], r"\bmurder"),
    ("organised crime", ["111(1)"], r"(?<!petty )organised crime(?! syndicate)"),
    ("organised crime syndicate", ["111(1)(explanation1)(i)"], r"organised crime syndicate"),
    ("continuing unlawful activity", ["111(1)(explanation1)(ii)"], r"continuing unlawful activity"),
    ("economic offence", ["111(1)(explanation1)(iii)"], r"economic offence"),
    ("petty organised crime", ["112(1)"], r"petty organised crime"),
    ("terrorist act", ["113(1)"], r"terrorist act"),
    ("hurt", ["114"], r"(?<!grievous )\bhurt\b"),
    ("grievous hurt", ["116"], r"\bgrievous\b"),
    ("wrongful restraint", ["126(1)"], r"wrongful(?:ly)?(?: to)? restrain"),
    ("wrongful confinement", ["127(1)"], r"wrongful(?:ly)?(?: to)? confine"),
    ("force", ["128"], r"(?<!criminal )\b(?:uses?|using|used|use of) force\b"),
    ("criminal force", ["129"], r"criminal force"),
    ("assault", ["130"], r"\bassault"),
    ("kidnapping", ["137(1)"], r"\bkidnap"),
    ("abduction", ["138"], r"\babduct"),
    ("trafficking", ["143(1)"], r"\btraffick"),
    ("unlawful assembly", ["189(1)"], r"unlawful assembly"),
    ("rioting", ["191(1)"], r"\briot"),
    ("affray", ["194(1)"], r"\baffray"),
    ("false evidence", ["227"], r"false evidence"),
    ("fabricating false evidence", ["228"], r"fabricat\w*\s+false evidence"),
    ("public nuisance", ["270"], r"public nuisance"),
    ("theft", ["303(1)"], r"\btheft\b"),
    ("snatching", ["304(1)"], r"\bsnatch"),
    ("extortion", ["308(1)"], r"\bextort"),
    ("robbery", ["309(1)", "309(2)", "309(3)"], r"\brobbery\b"),
    ("dacoity", ["310(1)"], r"\bdacoity\b"),
    ("dishonest misappropriation", ["314"], r"misappropriat"),
    ("criminal breach of trust", ["316(1)"], r"criminal breach of trust"),
    ("stolen property", ["317(1)"], r"stolen property"),
    ("cheating", ["318(1)"], r"\bcheat"),
    ("cheating by personation", ["319(1)"], r"cheat\w* by personation"),
    ("mischief", ["324(1)"], r"\bmischief\b"),
    ("criminal trespass", ["329(1)"], r"criminal trespass"),
    ("house-trespass", ["329(2)"], r"(?<!lurking )house-trespass"),
    ("lurking house-trespass", ["330(1)"], r"lurking house-trespass"),
    ("house-breaking", ["330(2)"], r"house-breaking"),
    ("false document", ["335"], r"false document"),
    ("forgery", ["336(1)"], r"\bforg(?:ery|es|e)\b"),
    ("forged document", ["340(1)"], r"forged document"),
    ("property mark", ["345(1)"], r"property mark"),
    ("criminal intimidation", ["351(1)"], r"criminal intimidation"),
    ("defamation", ["356(1)"], r"\bdefam"),
]


def where_of(s, path):
    return s["num"] + "".join("(" + x + ")" for x in path)


def collect(d):
    S = {s["num"]: s for s in d["sections"]}
    defs = {}

    def body(where):
        m = re.fullmatch(r"(\d+[A-Z]?)((?:\([^)]+\))*)", where)
        s = S[m.group(1)]
        path = re.findall(r"\(([^)]+)\)", m.group(2))
        provs = [p for p in s["provisions"] if p["path"][:len(path)] == path
                 and p["kind"] != "illustration" and "illustration" not in p["path"]]
        if not provs:
            raise SystemExit(f"no provision {where}")
        return " ".join(p["text"] for p in provs)

    for p in S["2"]["provisions"]:
        if len(p["path"]) == 1 and re.fullmatch(r"\d+", p["path"][0]):
            for t in re.findall(r'"([^"]+)"', p["text"][:120])[:2]:
                term = t.lower()
                defs[term] = {"where": [where_of(S["2"], p["path"])], "text": body(where_of(S["2"], p["path"])),
                              "pattern": r"(?<![\w-])" + re.escape(term) + r"(?![\w-])"}
    for term, wheres, pattern in TERMS:
        text = " ".join(body(w) for w in wheres)
        if not re.search(pattern, text, re.I):
            raise SystemExit(f"{term}: {wheres} does not mention the term")
        defs[term] = {"where": wheres, "text": text, "pattern": pattern}
    return defs


def graph(defs):
    edges = []
    for a, va in defs.items():
        body = re.sub(r'"[^"]+"', " ", va["text"])
        for b, vb in defs.items():
            if b == a or vb["where"] == va["where"]:
                continue
            if re.search(vb["pattern"], body, re.I):
                edges.append((a, b))
    return edges


def sccs(nodes, edges):
    adj = {n: [b for a, b in edges if a == n] for n in nodes}
    index, low, stack, on, out, counter = {}, {}, [], set(), [], [0]

    def visit(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in adj[v]:
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            out.append(comp)

    sys.setrecursionlimit(10000)
    for n in nodes:
        if n not in index:
            visit(n)
    return out


def main():
    d = json.load(open(sys.argv[1]))
    mod = sys.argv[2]
    defs = collect(d)
    nodes = list(defs)
    edges = graph(defs)
    comps = sccs(nodes, edges)
    comp_of = {n: i for i, c in enumerate(comps) for n in c}
    cycle_edges = [(a, b) for a, b in edges if comp_of[a] == comp_of[b]]
    # Tarjan's algorithm lists components in reverse topological order, so a term that is used
    # gets a lower rank than the term that uses it.
    rank = {n: comp_of[n] * 1000 + i for i, n in enumerate(nodes)}
    for a, b in edges:
        assert (a, b) in cycle_edges or rank[a] > rank[b], (a, b)

    json.dump({"terms": {k: v["where"] for k, v in defs.items()}, "edges": edges,
               "cycles": [c for c in comps if len(c) > 1]}, open(f"data/{mod.lower()}_definitions.json", "w"),
              indent=1, ensure_ascii=False)

    pair = lambda e: f"({lstr(e[0])}, {lstr(e[1])})"
    out = ["import IndiaCode.Basic\n", f"/-! Definitions in the {d['act']} and the terms each one uses.\n"
           "Generated by scripts/gen_defs.py. -/\n", f"namespace IndiaCode.{mod}\n"]
    out.append("/-- Each defined term and the provision that defines it. -/")
    out.append("def definedTerms : List (String × String) :=\n  [" +
               ",\n   ".join(f"({lstr(k)}, {lstr(', '.join(v['where']))})" for k, v in defs.items()) + "]\n")
    out.append("/-- Term `a` uses term `b` when `b` occurs in the definition of `a`. -/")
    out.append("def definitionEdges : List (String × String) :=\n  [" + ",\n   ".join(pair(e) for e in edges) + "]\n")
    out.append("/-- A rank for each term in a topological order of the graph without its cycle edges. -/")
    out.append("def definitionRank (t : String) : Nat :=\n  match t with\n" +
               "\n".join(f"  | {lstr(n)} => {rank[n]}" for n in nodes) + "\n  | _ => 0\n")
    up = [e for e in edges if not rank[e[1]] < rank[e[0]]]
    out.append("set_option maxRecDepth 100000 in")
    out.append("/-- Only these edges fail to go down in rank. Without them every edge goes down, so the rest\n"
               "of the graph has no cycle. Each of them closes a cycle, as `definition_cycles_exist` shows. -/")
    out.append("theorem definition_edges_up :\n    definitionEdges.filter (fun e => !decide (definitionRank e.2 < definitionRank e.1)) =\n    [" +
               ", ".join(pair(e) for e in up) + "] := by decide\n")
    out.append("set_option maxRecDepth 100000 in")
    out.append("/-- Each of those edges is matched by an edge in the opposite direction, so each is a cycle of two terms. -/")
    out.append("theorem definition_cycles_exist :\n    [" + ", ".join(pair(e) for e in up) +
               "].all (fun e => definitionEdges.contains (e.2, e.1)) = true := by decide\n")
    out.append(f"end IndiaCode.{mod}\n")
    open(f"lean/IndiaCode/{mod}/Definitions.lean", "w").write("\n".join(out))
    print("terms", len(defs), "edges", len(edges), "cycles", [c for c in comps if len(c) > 1])


if __name__ == "__main__":
    main()
