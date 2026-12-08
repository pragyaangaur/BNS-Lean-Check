# BNS Lean Check

This repository contains a formal model of the Bharatiya Nyaya Sanhita, 2023 (Act No. 45 of 2023) in the Lean 4 proof assistant, and the results of checking that model for drafting defects.

The model holds every section of the Sanhita with the exact text of every provision, every internal cross-reference, and 433 punishment clauses recorded as structured rules. The Lean kernel decides 2,180 statements about the Act. These cover cross-reference targets, punishments taken from other provisions, minimum and maximum terms, fines, aggravated offences and numbering. The working text agrees with the official Gazette of India copy word for word, apart from differences of page layout that were reviewed by hand.

The findings are in [`docs/bns-findings.md`](docs/bns-findings.md). In summary:

1. The Explanations to sections 212, 240 and 249 cite sub-sections (2), (3) and (4) of section 309, where sub-sections (4), (5) and (6) correspond to the provisions of the Indian Penal Code that they replaced.
2. Section 351(4) adds to "the punishment provided for the offence under sub-section (1)", but sub-section (1) provides no punishment.
3. The grades of punishment in sections 249 and 259 do not cover offences punishable with more than ten years that carry neither death nor imprisonment for life.
4. Further findings on sections 310(3), 320, 167, 303(2) and 106 are recorded in the document.

## Layout

| Path | Contents |
| --- | --- |
| `scripts/parse_bns.py` | Parses the source HTML into `data/bns.json`, with the provision tree and the cross-references of every section. Applies the corrections in `data/bns_patches.json`. |
| `scripts/extract_rules.py` | Turns each punishment clause into a structured rule in `data/bns_rules.json`. |
| `scripts/gen_lean.py` | Writes one Lean constant per section and one theorem per cross-reference target. |
| `scripts/gen_rules.py` | Writes the rules and the checks on them, and lists failed checks in `data/bns_rule_flags.json`. |
| `scripts/scan_structure.py`, `scripts/gen_structure.py` | Write the numbering checks. |
| `scripts/compare_gazette.py` | Compares the working text with the Gazette and writes `data/bns_gazette_diff.json`. |
| `lean/IndiaCode/Basic.lean` | Definitions of sections, provisions, rules and the checks. |
| `lean/IndiaCode/Bns/` | The generated model and theorems. |
| `data/bns_text/` | The working text of the Act, one file per chapter, for reading. |
| `docs/feasibility.md` | A note on sources and on extending the method to other Indian Acts. |

## Rebuilding

The source documents are not kept in the repository. Save them as follows:

- the Indian Kanoon page for the Sanhita (document 149679501) as `sources/bns_indiankanoon_149679501.html`, SHA-256 `23a6cd3538a6f0877905b2924d6f6408d52a9117e1440c156244acf216a89de6`;
- the Gazette of India copy of the Act from `https://www.ncrb.mha.gov.in/uploads/SankalanPortal/DownloadPDF/GazetteBNS2023.pdf` as `sources/GazetteBNS2023.pdf`, SHA-256 `67c92f7869420685e6cdc29b1bdde19fff91312b10241b3ed3e1163c5399600b`.

Then run `./run_pilot.sh`. It needs Python 3, `pdftotext` from poppler, and Lean 4 v4.35.0 through elan. It does not need Mathlib.
