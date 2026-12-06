# India Code Lean

This project checks Indian central Acts for logical defects by compiling their structure and cross-references into Lean 4, so the kernel confirms that every reference resolves. It follows a US Code and CFR pipeline that a Reddit post described in late 2026 and adapts it to Indian sources.

The first Act is the Bharatiya Nyaya Sanhita, 2023, and the whole of it is in Lean: every section with the exact text of every provision, and 435 punishment clauses as typed rules. The kernel decides 1,581 statements about it. All 240 internal reference targets resolve. Three defects were found and checked against a government copy. Sections 212, 240 and 249 list "sub-sections (2), (3) and (4) of section 309" where the punishment provisions are (4), (5) and (6). Section 351(4) adds to "the punishment provided for the offence under sub-section (1)" when (1) has no punishment. Section 320 sets a six-month minimum that a fine alone can avoid. See `docs/bns-findings.md` for the details and `docs/feasibility.md` for the sources and the scope.

## Layout

`scripts/parse_bns.py` reads the Akoma Ntoso style HTML into `data/bns.json`, with the provision tree of every section and every cross-reference. `scripts/extract_rules.py` turns each punishment clause into a typed rule in `data/bns_rules.json`. `scripts/gen_lean.py` writes one Lean constant per section, with the full text, and one theorem per reference target. `scripts/gen_rules.py` writes the rules and the checks on them. All Lean output goes to `lean/IndiaCode/Bns/`. `lean/IndiaCode/Basic.lean` defines what it means for a reference to resolve.

## Rebuild

The source pages are not in git. Save the Indian Kanoon page for the BNS (doc 149679501) as `sources/bns_indiankanoon_149679501.html`, then run `./run_pilot.sh`. It needs Python 3 and Lean 4 v4.35.0 through elan, and it does not need Mathlib. The SHA-256 of the copy used on 6 December 2026 is `23a6cd3538a6f0877905b2924d6f6408d52a9117e1440c156244acf216a89de6`.
