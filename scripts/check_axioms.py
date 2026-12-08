"""Confirm that no theorem in the Lean model depends on an axiom beyond Lean's standard ones.

Writes a Lean file that runs #print axioms on every theorem in lean/IndiaCode/<Mod>/, runs it,
and fails if any theorem depends on an axiom other than propext, Quot.sound and
Classical.choice, which are part of Lean's foundations. This rules out sorry (sorryAx),
native_decide (Lean.ofReduceBool) and any added axiom.

Run: python3 -I scripts/check_axioms.py Bns
"""

import glob
import os
import re
import subprocess
import sys


def main():
    mod = sys.argv[1]
    names = []
    for f in sorted(glob.glob(f"lean/IndiaCode/{mod}/*.lean")):
        names += re.findall(r"^theorem\s+(\S+)", open(f).read(), re.M)
    path = os.path.join("lean", ".lake", "AxiomCheck.lean")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("import IndiaCode\nopen IndiaCode." + mod + "\n" +
                          "".join(f"#print axioms {n}\n" for n in names))
    out = subprocess.run(["lake", "env", "lean", os.path.abspath(path)], cwd="lean",
                         capture_output=True, text=True)
    standard = {"propext", "Quot.sound", "Classical.choice"}
    none = out.stdout.count("does not depend on any axioms")
    used = re.findall(r"depends on axioms: \[([^\]]*)\]", out.stdout)
    bad = [u for u in used if not set(x.strip() for x in u.split(",")) <= standard]
    print(f"theorems {len(names)}, no axioms {none}, only standard axioms {len(used) - len(bad)}, other axioms {len(bad)}")
    if out.returncode != 0 or none + len(used) != len(names) or bad:
        print(out.stdout[-2000:], out.stderr[-2000:])
        sys.exit(1)


if __name__ == "__main__":
    main()
