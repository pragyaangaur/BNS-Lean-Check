#!/bin/sh
# Rebuild the BNS pilot from the saved source page. Fetching the page is a separate, manual step (see README.md).
set -e
cd "$(dirname "$0")"
python3 -I scripts/parse_bns.py sources/bns_indiankanoon_149679501.html data/bns.json
python3 -I scripts/extract_rules.py data/bns.json data/bns_rules.json
python3 -I scripts/gen_lean.py data/bns.json Bns
python3 -I scripts/gen_rules.py data/bns.json data/bns_rules.json Bns
python3 -I scripts/scan_structure.py data/bns.json Bns > /dev/null
python3 -I scripts/gen_structure.py data/bns.json Bns
python3 -I scripts/gen_defs.py data/bns.json Bns
python3 -I scripts/write_text.py data/bns.json data/bns_text
(cd lean && lake build)
python3 -I scripts/check_axioms.py Bns
# Compare with the official Gazette copy when it has been saved (see README.md).
if [ -f sources/GazetteBNS2023.pdf ]; then
  pdftotext sources/GazetteBNS2023.pdf sources/GazetteBNS2023.txt
  python3 -I scripts/compare_gazette.py data/bns.json sources/GazetteBNS2023.txt data/bns_gazette_diff.json
fi
# Compare with the consolidated India Code copy when it has been saved.
if [ -f sources/BNS_indiacode_2025-10-06.pdf ]; then
  pdftotext sources/BNS_indiacode_2025-10-06.pdf sources/BNS_indiacode_2025-10-06.txt
  python3 -I scripts/compare_gazette.py data/bns.json sources/BNS_indiacode_2025-10-06.txt data/bns_indiacode_diff.json
fi
# The reports are kept outside the repository. When they are present, check every quotation
# in them against its source and rebuild them.
if [ -d docs ]; then
  python3 -I scripts/verify_quotes.py docs/BNS-2023-Drafting-Defects-Report.tex
  python3 -I scripts/verify_quotes.py docs/BNS-2023-Drafting-Defects-Summary.tex
  if command -v latexmk > /dev/null; then
    for doc in BNS-2023-Drafting-Defects-Report BNS-2023-Drafting-Defects-Summary; do
      (cd docs && latexmk -pdf -interaction=nonstopmode -halt-on-error $doc.tex > /dev/null && latexmk -c $doc.tex > /dev/null)
    done
  fi
fi
