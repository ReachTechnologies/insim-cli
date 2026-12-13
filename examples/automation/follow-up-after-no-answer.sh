#!/usr/bin/env bash
# Automatically text back the people whose calls you missed.
#
# Workflow:
#   1. Fetch today's missed calls (incoming calls you did not answer)
#   2. Send one follow-up SMS per number
#
# WARNING: this sends real SMS without asking. Run it by hand first.
#
# Usage: ./follow-up-after-no-answer.sh
# Prerequisites: INSIM_LOGIN and INSIM_ACCESS_KEY env vars set

set -euo pipefail

MESSAGE="Hi, sorry I missed your call. When would be a good time to call you back?"

echo "Fetching today's missed calls..."
PHONES=$(insim --json calls list --type missed --from "$(date '+%Y-%m-%d')" --limit 10 \
  | python3 -c "
import sys, json
data = json.load(sys.stdin)
calls = data.get('calls', [])
seen = set()
for c in calls:
    phone = c.get('phone_number', '')
    if phone and phone not in seen:
        seen.add(phone)
        print(phone)
")

if [ -z "$PHONES" ]; then
  echo "No missed calls found. Nothing to follow up."
  exit 0
fi

echo "Sending follow-up SMS..."
while IFS= read -r phone; do
  echo "  -> $phone"
  insim sms send "$phone" "$MESSAGE"
done <<< "$PHONES"

echo "Done. Follow-up SMS sent."
