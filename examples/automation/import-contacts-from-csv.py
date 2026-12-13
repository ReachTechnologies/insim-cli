#!/usr/bin/env python3
"""Import contacts from a CSV file into inSIM, then tag them and add them to a list.

CSV format expected (header row required):
    firstname,lastname,phone,email,tags
    Marie,Dupont,+33600000001,marie@example.com,vip;client
    Jean,Martin,+33600000002,jean@example.com,prospect

Usage:
    python import-contacts-from-csv.py contacts.csv
    python import-contacts-from-csv.py contacts.csv --list "Imported April"

The import itself is one command (`insim contacts import contacts.csv`, which
creates or updates contacts by phone number). This script adds the tags and
the list, which need each contact's ID, looked up by phone number.

Prerequisites:
    pip install insim-cli
    insim login your@email.com
"""

import csv
import json
import subprocess
import sys
from pathlib import Path


def run_insim(args: list[str], partial_ok: bool = False) -> dict:
    """Run an insim CLI command; return its JSON output, or exit on error."""
    result = subprocess.run(["insim", "--json"] + args, capture_output=True, text=True)
    body = json.loads(result.stdout) if result.stdout.strip() else {}
    if result.returncode != 0 and not (partial_ok and body.get("saved")):
        print(f"Error running insim {' '.join(args[:2])}: {body.get('error') or result.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    return body


def find_contact_id(phone: str) -> str:
    contacts = run_insim(["contacts", "find-phone", phone]).get("contacts", [])
    return contacts[0].get("id", "") if contacts else ""


def import_csv(csv_path: str, list_name: str | None = None) -> None:
    path = Path(csv_path)
    if not path.exists():
        print(f"File not found: {csv_path}")
        sys.exit(1)

    # Some rows may be rejected (invalid number): keep going with the saved ones.
    result = run_insim(["contacts", "import", str(path)], partial_ok=True)
    print(f"{result.get('saved', 0)} contact(s) saved from {csv_path}, {result.get('failed', 0)} rejected")
    for r in result.get("rejected", []):
        print(f"  rejected {r['phone_number']}: {', '.join(r['errors'])}")

    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    list_id = None
    if list_name:
        list_id = run_insim(["lists", "create", list_name]).get("list", {}).get("id")
        print(f"Created list '{list_name}' ({list_id})")

    contact_ids = []
    for row in rows:
        phone = (row.get("phone") or row.get("phone_number") or "").strip()
        tags = [t.strip() for t in (row.get("tags") or "").split(";") if t.strip()]
        if not (tags or list_id):
            continue
        contact_id = find_contact_id(phone)
        if not contact_id:
            print(f"  {phone}: no contact ID returned, skipped for tags/list")
            continue
        contact_ids.append(contact_id)
        if tags:
            run_insim(["contacts", "tags-add", contact_id] + tags)

    if list_id and contact_ids:
        run_insim(["lists", "add-contacts", list_id] + contact_ids)
        print(f"Added {len(contact_ids)} contact(s) to list '{list_name}'")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python import-contacts-from-csv.py <file.csv> [--list 'List Name']")
        sys.exit(1)

    target_list = None
    if "--list" in sys.argv:
        idx = sys.argv.index("--list")
        if idx + 1 < len(sys.argv):
            target_list = sys.argv[idx + 1]

    import_csv(sys.argv[1], target_list)
