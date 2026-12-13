#!/usr/bin/env bash
# Browse your call log — filter by type, phone number, or date.
#
# Usage: ./list-calls.sh
# Prerequisites: pip install insim-cli && insim login

# List recent calls
insim calls list --limit 10

# Filter by type: incoming, outgoing, missed, blocked, voicemail
insim calls list --type missed --limit 10
insim calls list --type outgoing --limit 5

# Filter by phone number
insim calls list --phone "+33600000000" --limit 10

# Filter by date, and by qualification
insim calls list --from 2026-06-01 --to 2026-06-30 --limit 20
insim calls list --unqualified --limit 10

# JSON output for parsing; pass the returned cursor to get the next page
insim --json calls list --limit 5
# insim --json calls list --limit 5 --cursor CURSOR_FROM_PREVIOUS_PAGE
