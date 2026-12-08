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
python3 -I scripts/write_text.py data/bns.json data/bns_text
(cd lean && lake build)
# Compare with the official Gazette copy when it has been saved (see README.md).
if [ -f sources/GazetteBNS2023.pdf ]; then
  pdftotext sources/GazetteBNS2023.pdf sources/GazetteBNS2023.txt
  python3 -I scripts/compare_gazette.py data/bns.json sources/GazetteBNS2023.txt data/bns_gazette_diff.json
fi
