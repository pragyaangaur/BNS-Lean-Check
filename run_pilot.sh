#!/bin/sh
# Rebuild the BNS pilot from the saved source page. Fetching the page is a separate, manual step (see README.md).
set -e
cd "$(dirname "$0")"
python3 -I scripts/parse_bns.py sources/bns_indiankanoon_149679501.html data/bns.json
python3 -I scripts/gen_lean.py data/bns.json Bns
(cd lean && lake build)
