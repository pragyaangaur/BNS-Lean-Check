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
(cd lean && lake build)
