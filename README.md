# BNS Lean Check

This repository contains a formal model of the Bharatiya Nyaya Sanhita, 2023 (Act No. 45 of 2023) in the Lean 4 proof assistant, and the results of checking that model for drafting defects.

The model holds every section of the Sanhita with the exact text of each of its 1,421 provisions, every internal cross-reference, 94 defined terms and 433 punishment clauses recorded as structured rules. The Lean kernel decides 2,278 statements about the Act. These cover cross-reference targets, punishments taken from other provisions, minimum and maximum terms, fines, aggravated offences, circular definitions and numbering. No proof uses `sorry`, `native_decide` or any axiom beyond Lean's three standard ones, and `scripts/check_axioms.py` confirms this for every theorem. The working text agrees with the Gazette of India copy and with the India Code copy word for word, apart from differences of page layout that were reviewed by hand.

The findings are set out in two documents in `docs/`, each built from its LaTeX source:

- [*Drafting Defects in the Bharatiya Nyaya Sanhita, 2023: A Machine-Checked Review of the Enacted Text in the Lean 4 Proof Assistant*](docs/BNS-2023-Drafting-Defects-Report.pdf), the full report. For each finding it gives the text, the provision of the Indian Penal Code it replaced, an analysis, the likely reading by a court, the practical significance, a suggested amendment and the evidence in Lean.
- [*Summary of Findings*](docs/BNS-2023-Drafting-Defects-Summary.pdf), a two-page overview.

They record nine defects:

1. The Explanations to sections 212, 240 and 249 cite sub-sections (2), (3) and (4) of section 309, where sub-sections (4), (5) and (6) correspond to the provisions of the Indian Penal Code that they replaced.
2. Section 351(4) adds to "the punishment provided for the offence under sub-section (1)", but sub-section (1) provides no punishment.
3. Section 111 defines "organised crime syndicate" and "continuing unlawful activity" by means of each other.
4. The grades of punishment in sections 249 and 259 do not literally cover offences punishable with more than ten years that carry neither death nor imprisonment for life.
5. Section 310(3) sets a minimum term of rigorous imprisonment with no maximum.
6. Section 320 sets a minimum term that a fine alone can avoid.
7. Section 167 contains a stray "or".
8. The proviso to section 303(2) has no grammatical subject.
9. Section 106(2) reads "of a term" and "rash and negligent", where the rest of the Act reads "for a term" and section 106(1) reads "rash or negligent".

Every quotation in both documents is checked against its official source by `scripts/verify_quotes.py`.

## Layout

| Path | Contents |
| --- | --- |
| `scripts/parse_bns.py` | Parses the source HTML into `data/bns.json`, with the provision tree and the cross-references of every section. Applies the corrections in `data/bns_patches.json`. |
| `scripts/extract_rules.py` | Turns each punishment clause into a structured rule in `data/bns_rules.json`. |
| `scripts/gen_lean.py` | Writes one Lean constant per section and one theorem per cross-reference target. |
| `scripts/gen_rules.py` | Writes the rules and the checks on them, and lists failed checks in `data/bns_rule_flags.json`. |
| `scripts/scan_structure.py`, `scripts/gen_structure.py` | Write the numbering checks. |
| `scripts/gen_defs.py` | Builds the graph of defined terms and states its cycles in `Definitions.lean`. |
| `scripts/check_axioms.py` | Lists the axioms behind every theorem and fails on any non-standard one. |
| `scripts/compare_gazette.py` | Compares the working text with an official copy and writes `data/bns_gazette_diff.json` and `data/bns_indiacode_diff.json`. |
| `scripts/verify_quotes.py` | Checks every quotation in a report against its source. |
| `lean/IndiaCode/Basic.lean` | Definitions of sections, provisions, rules and the checks. |
| `lean/IndiaCode/Bns/` | The generated model and theorems. |
| `data/bns_text/` | The working text of the Act, one file per chapter, for reading. |
| `docs/` | The full report and the summary, their LaTeX sources and the shared style file `bnsreport.sty`. |

## Rebuilding

The source documents are not kept in the repository. Save them as follows:

- the Indian Kanoon page for the Sanhita (document 149679501) as `sources/bns_indiankanoon_149679501.html`, SHA-256 `23a6cd3538a6f0877905b2924d6f6408d52a9117e1440c156244acf216a89de6`;
- the Gazette of India copy of the Act from `https://www.ncrb.mha.gov.in/uploads/SankalanPortal/DownloadPDF/GazetteBNS2023.pdf` as `sources/GazetteBNS2023.pdf`, SHA-256 `67c92f7869420685e6cdc29b1bdde19fff91312b10241b3ed3e1163c5399600b`;
- the India Code copy of the Sanhita as `sources/BNS_indiacode_2025-10-06.pdf`, SHA-256 `d4449e9995b21fd52627811d08f9d21feda6a3678b7e5355b651242d152167f5`;
- the India Code copy of the Indian Penal Code (`A1860-45.pdf`) as `sources/IPC_A1860-45_indiacode.pdf`, SHA-256 `fa8878e0208e0942e51bcf7e437efa7b6d25baecb04f4cd83da30df44c977f85`;
- the India Code record of section 2 of the Maharashtra Control of Organised Crime Act, 1999, from `https://indiacode.gov.in/server/api/core/items/a72ec125-e30b-4534-82e1-37c48a98870d`, as `sources/MCOCA_1999_s2_indiacode.json`, SHA-256 `14f2be44d453097d5c02325f0c62298dec794f3633ea933af58825c89448202b`.

Then run `./run_pilot.sh`. It needs Python 3, `pdftotext` from poppler, and Lean 4 v4.35.0 through elan. It does not need Mathlib. The quotation check needs the last three files, and the two documents are rebuilt when `latexmk` is installed.
