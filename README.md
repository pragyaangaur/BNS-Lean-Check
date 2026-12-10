# BNS Lean Check

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24983275.svg)](https://doi.org/10.5281/zenodo.24983275)

Project page with an interactive walk through the main error: https://pragyaangaur.dev/BNS-Lean-Check/

A formal model of the Bharatiya Nyaya Sanhita, 2023 (Act No. 45 of 2023), India's criminal code, in the Lean 4 proof assistant, and a machine-checked review of its text for drafting defects.

The Sanhita replaced the Indian Penal Code, 1860 on 1 July 2024. Most of its sections carry over provisions of the Code under new numbers, and renumbering on that scale makes it easy for a cross-reference to point to the wrong provision. This repository turns the whole Act into objects a computer can check: every section with the exact text of each provision, every cross-reference, every defined term and every punishment clause. The Lean kernel then decides statements about them, such as "every provision cited in this list states a punishment".

## Results

| Measure | Value |
| --- | --- |
| Sections | 358 |
| Provisions, with exact text | 1,421 |
| Punishment clauses as structured rules | 433 |
| Defined terms in the definitions graph | 94 |
| Statements decided by the Lean kernel | 2,278 |
| Agreement with the Gazette of India text | 99.54 per cent of words in order, the rest page layout |
| Agreement with the India Code text | 99.94 per cent of words in order, the rest page layout |

No proof uses `sorry`, `native_decide` or any axiom beyond Lean's three standard ones (`propext`, `Quot.sound`, `Classical.choice`). `scripts/check_axioms.py` confirms this for every theorem on every run. Of the 2,278 theorems, 1,237 use no axiom at all.

Every cross-reference resolves, every aggravated offence allows at least the punishment of its base offence, and all numbering runs in sequence. The checks and a full reading of the text found nine drafting defects. Each was confirmed against the Gazette and compared with the provision of the Indian Penal Code it replaced.

**Cross-references to the wrong provision**

1. The Explanations to sections 212, 240 and 249 list offences committed outside India and cite "sub-sections (2), (3) and (4) of section 309". Sub-sections (2) and (3) only define robbery. The Indian Penal Code's list named the punishments for robbery, attempted robbery and hurt caused in robbery, which are now sub-sections (4), (5) and (6). On a literal reading, attempted robbery and hurt in robbery drop out of all three sections.
2. Section 351(4) adds two years "in addition to the punishment provided for the offence under sub-section (1)". Sub-section (1) only defines criminal intimidation, and the punishments are in sub-sections (2) and (3).

**Gaps and ambiguities that a court would probably resolve**

3. Section 111 defines "organised crime syndicate" and "continuing unlawful activity" by means of each other. The circle comes from the Maharashtra Control of Organised Crime Act, 1999.
4. The grades of punishment in sections 249 and 259 do not literally cover offences punishable with more than ten years that carry neither death nor imprisonment for life. Five provisions are such offences, and section 99 entered the gap in 2023.
5. Section 310(3) sets a term of rigorous imprisonment of "not less than ten years" with no maximum.
6. Section 320 sets a minimum term of six months beside an alternative of fine alone. This is unique in the Act and may be intended.

**Grammatical and verbal slips**

7. Section 167 has a stray "or".
8. The proviso to section 303(2) has no grammatical subject and repeats "shall".
9. Section 106(2) reads "of a term" where the rest of the Act reads "for a term", and "rash and negligent" where section 106(1) reads "rash or negligent".

Findings 1 to 6 come from the machine checks, and findings 7 to 9 come from reading the text. The formal report on these findings, with the analysis, likely judicial reading and suggested amendment for each, is published on Zenodo as Gaur, P. (2026), *Drafting Defects in the Bharatiya Nyaya Sanhita, 2023*, https://doi.org/10.5281/zenodo.24983275. It is kept outside this repository.

## How it works

1. `scripts/parse_bns.py` parses the Act into sections, sub-sections, clauses, sub-clauses, provisos, Explanations, Exceptions and Illustrations, and finds every cross-reference. Three errors in the source HTML are corrected to the Gazette wording through `data/bns_patches.json`.
2. `scripts/extract_rules.py` turns each punishment clause into a rule: death, life, kind of imprisonment, minimum and maximum term, fine and its limits, and whether the clause borrows its punishment from another provision. Every period of time and sum of money in a clause must equal one of the recorded limits.
3. `scripts/gen_lean.py`, `gen_rules.py`, `gen_structure.py` and `gen_defs.py` write the Lean model and one theorem per check. A check that fails is stated as false, so the kernel confirms the failures as well as the passes.
4. `lake build` has the Lean kernel decide every theorem.
5. `scripts/check_axioms.py` lists the axioms behind every theorem and fails on any non-standard one.
6. `scripts/compare_gazette.py` compares the working text word by word with the Gazette and with India Code.

The checks are these.

| Check | What it states | Theorems |
| --- | --- | ---: |
| Cross-references | The target of every internal reference exists, and every Chapter referred to exists. | 260 |
| Borrowed punishments | A provision that takes or adds to the punishment of another points to one that states a punishment. | 35 |
| Aggravation by reference | A provision that builds on another offence allows at least the base punishment. | 10 |
| Aggravation by wording | For 61 pairs such as murder and culpable homicide, the heavier form allows at least the base punishment. | 61 |
| Terms | A stated minimum does not exceed the maximum, and a term with a minimum has an upper limit. | 866 |
| Fines | A minimum fine does not exceed the maximum fine. | 433 |
| Binding minimum | A minimum term is not undercut by an alternative of fine alone. | 433 |
| Grades | The rules that fit none of the grades in sections 249 and 259. | 1 |
| Definitions | The graph of which defined term uses which has exactly the cycles listed. | 2 |
| Numbering | Labels run in sequence, and the sections run from 1 to 358. | 177 |

For example, Finding 2 is this theorem:

```lean
/-- s.351.4 takes its punishment from s.351.1. No rule exists there. -/
theorem ptr35 : (rules.any (fun r => r.section_ == "351" && r.path.take 1 == ["1"])) = false := by decide
```

## Layout

| Path | Contents |
| --- | --- |
| `lean/IndiaCode/Basic.lean` | Definitions of sections, provisions, rules and the checks. |
| `lean/IndiaCode/Bns/Sections.lean` | One constant per section, with the exact text of every provision. |
| `lean/IndiaCode/Bns/Refs.lean` | One theorem per cross-reference target. |
| `lean/IndiaCode/Bns/Rules.lean` | The 433 punishment rules, each next to its text. |
| `lean/IndiaCode/Bns/Checks.lean` | The checks on rules, borrowed punishments, aggravation and grades. |
| `lean/IndiaCode/Bns/Structure.lean` | The numbering checks. |
| `lean/IndiaCode/Bns/Definitions.lean` | The definitions graph and its cycles. |
| `scripts/` | The pipeline described above, and `verify_quotes.py`, which checks the quotations in a report against their sources. |
| `data/bns.json` | The parsed Act with its provision tree and references. |
| `data/bns_rules.json`, `data/bns_rule_flags.json` | The rules and the checks they fail. |
| `data/bns_definitions.json` | The defined terms and the uses between them. |
| `data/bns_gazette_diff.json`, `data/bns_indiacode_diff.json` | Every place where the working text and an official copy differ in word order. |
| `data/bns_text/` | The working text of the Act, one file per Chapter, for reading. |

## Rebuilding

The source documents are not kept in the repository. Save them under `sources/` as follows.

| File | Source | SHA-256 |
| --- | --- | --- |
| `bns_indiankanoon_149679501.html` | Indian Kanoon, document 149679501 | `23a6cd3538a6f0877905b2924d6f6408d52a9117e1440c156244acf216a89de6` |
| `GazetteBNS2023.pdf` | Gazette of India, Extraordinary, Part II, Section 1, No. 53, 25 December 2023, from https://www.ncrb.mha.gov.in/uploads/SankalanPortal/DownloadPDF/GazetteBNS2023.pdf | `67c92f7869420685e6cdc29b1bdde19fff91312b10241b3ed3e1163c5399600b` |
| `BNS_indiacode_2025-10-06.pdf` | India Code, the Sanhita as on 6 October 2025 | `d4449e9995b21fd52627811d08f9d21feda6a3678b7e5355b651242d152167f5` |

Then run `./run_pilot.sh`. It needs Python 3, `pdftotext` from poppler, and Lean 4 v4.35.0 through elan. It does not need Mathlib. The Indian Kanoon page is required, and the two official copies are used for the text comparison when they are present.

## Limitations

The structure is parsed automatically and the rules are extracted by script. The text is verified against two official copies, and every provision behind a finding was checked by hand, but a parsing error elsewhere could hide a defect. Thirty-nine punishment clauses state their punishment by reference to another, such as "one-fourth part of the longest term", and are kept as text. The lists of word-related aggravation pairs and of defined terms outside section 2 were made by reading the Act and may be incomplete. The checks test relations between provisions. They say nothing about policy or constitutional validity, and nothing here is legal advice.

## Licence

The code is under the MIT licence. The text of the Sanhita is reproduced under section 52(1)(q) of the Copyright Act, 1957, which permits the reproduction of any Act of a Legislature.
