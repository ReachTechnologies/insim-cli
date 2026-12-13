#!/usr/bin/env bash
# After an SMS campaign: put the people who clicked but did not reply in a new list,
# ready for a call campaign or a second SMS.
#
# Usage: ./campaign-follow-up.sh CAMPAIGN_ID
# Prerequisites: pip install insim-cli && insim login (campaign stats need a premium account)
# Reads only the first 100 rows; pass --cursor to `campaigns stats` for more.

set -euo pipefail
CAMPAIGN_ID="$1"

insim campaigns stats "$CAMPAIGN_ID" --limit 5

CONTACT_IDS=$(insim --json campaigns stats "$CAMPAIGN_ID" --filter clicked_no_reply --limit 100 \
  | python3 -c "
import sys, json
for r in json.load(sys.stdin).get('recipients', []):
    if r.get('contact_id') and not r.get('stopped'):
        print(r['contact_id'])
")

if [ -z "$CONTACT_IDS" ]; then
  echo "Nobody clicked without replying."
  exit 0
fi

LIST_ID=$(insim --json lists create "Clicked, no reply - $CAMPAIGN_ID" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['list']['id'])")
# shellcheck disable=SC2086
insim lists add-contacts "$LIST_ID" $CONTACT_IDS

# Follow them up by phone and track who was reached
insim call-campaigns create --name "Call clickers - $CAMPAIGN_ID" --list "$LIST_ID" --min-duration 30
