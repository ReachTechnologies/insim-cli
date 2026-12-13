"""Contacts commands: add, import, search, list, tag, delete."""
import csv

import click
from cli_anything.insim.core.api import InsimAPIError
from cli_anything.insim.core.auth import require_auth
from cli_anything.insim.utils.output import (
    confirm_option,
    output,
    print_contact,
    print_error,
    print_next_cursor,
    print_rejected,
    print_table,
    require_confirmation,
)

CONTACT_FIELDS = ("firstname", "lastname", "phone_number", "email", "address", "company")
# shortcut: fixed batch size, no documented server limit; tune if the API publishes one.
IMPORT_BATCH_SIZE = 500


@click.group()
def contacts():
    """Manage contacts: add/update, import, search, list, tag, delete."""
    pass


@contacts.command("list")
@click.option("--search", default="", help="Filter contacts by text.")
@click.option("--limit", default=10, type=int, help="Max results to return.")
@click.option("--cursor", default="", help="Pagination cursor.")
@click.option("--sort", default="", type=click.Choice(["", "date_add", "lastname", "firstname"]), help="Sort field.")
@click.option("--order", default="", type=click.Choice(["", "asc", "desc"]), help="Sort order.")
def contacts_list(search, limit, cursor, sort, order):
    """List contacts with optional filtering and pagination."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        data = {"limit": limit}
        if search:
            data["search"] = search
        if cursor:
            data["cursor"] = cursor
        if sort:
            data["sort"] = sort
        if order:
            data["order"] = order
        result = api.post("/api/v2/contacts", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            items = result.get("contacts", [])
            rows = [
                [
                    c.get("id", ""),
                    c.get("lastname", ""),
                    c.get("firstname", ""),
                    c.get("phone_number", ""),
                    c.get("email", ""),
                ]
                for c in items
            ]
            print_table(["ID", "Lastname", "Firstname", "Phone", "Email"], rows)
            print_next_cursor(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("search")
@click.argument("name")
@click.option(
    "--mode",
    type=click.Choice(["smart", "exact", "starts_with"]),
    default="smart",
    help="Search mode.",
)
@click.option("--fuzzy/--no-fuzzy", default=True, help="Enable fuzzy matching.")
@click.option("--limit", default=5, type=int, help="Max results.")
def contacts_search(name, mode, fuzzy, limit):
    """Search contacts by name."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/contacts/search", {
            "name": name,
            "mode": mode,
            "fuzzy": fuzzy,
            "limit": limit,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            items = result.get("contacts", [])
            if not items:
                click.echo("No contacts found.")
                return
            for c in items:
                print_contact(c)
                click.echo()
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("find-phone")
@click.argument("phone")
def contacts_find_phone(phone):
    """Find contacts by phone number."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/find_contact", {"phone_number": phone})
        if json_mode:
            output(result, json_mode=True)
        else:
            items = result.get("contacts", [])
            if not items:
                click.echo("No contacts found.")
                return
            for c in items:
                print_contact(c)
                click.echo()
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("detail")
@click.argument("id")
def contacts_detail(id):
    """Show detailed info for a contact."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/contacts/detail", {"id_contact": id})
        output(result, json_mode=json_mode)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("switch-pro")
@click.argument("id")
@click.option("--pro/--perso", required=True, help="Set contact as PRO or PERSO.")
def contacts_switch_pro(id, pro):
    """Toggle a contact between PRO and PERSO."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/contacts/switch_pro", {
            "id_contact": id,
            "pro": pro,
        })
        output(result, json_mode=json_mode)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("delete")
@click.argument("id")
@confirm_option
def contacts_delete(id, confirm):
    """Delete a contact by ID."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    require_confirmation(confirm, "Delete contact?")
    try:
        api = require_auth()
        result = api.post("/api/v2/contacts/delete", {"id_contact": id})
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("Contact deleted.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("tags-add")
@click.argument("id")
@click.argument("tags", nargs=-1, required=True)
def contacts_tags_add(id, tags):
    """Add tags to a contact."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/contacts/tags", {
            "id_contact": id,
            "add": list(tags),
            "remove": [],
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(f"Added {len(tags)} tag(s).", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("tags-remove")
@click.argument("id")
@click.argument("tags", nargs=-1, required=True)
def contacts_tags_remove(id, tags):
    """Remove tags from a contact."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/contacts/tags", {
            "id_contact": id,
            "add": [],
            "remove": list(tags),
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(f"Removed {len(tags)} tag(s).", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("custom-fields")
def contacts_custom_fields():
    """List all custom fields defined for contacts."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/contacts/custom_fields")
        output(result, json_mode=json_mode)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@contacts.command("add")
@click.argument("phone")
@click.option("--firstname", default=None, help="First name.")
@click.option("--lastname", default=None, help="Last name.")
@click.option("--email", default=None, help="Email address.")
@click.option("--address", default=None, help="Postal address.")
@click.option("--company", default=None, help="Company.")
def contacts_add(phone, **fields):
    """Create a contact, or update the one with this phone number.

    On update, options you omit keep their value and "" clears a field.
    Use the international format (+33...): a local number (06...) does not
    match the existing contact, whose omitted fields are then emptied.
    """
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    contact = {"phone_number": phone, **{k: v for k, v in fields.items() if v is not None}}
    try:
        api = require_auth()
        result = api.post("/api/v2/addcontacts", {"contacts": [contact]})
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(f"Contact {phone} saved.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


def _read_contacts_csv(file) -> list[dict]:
    """Read contacts from a CSV with a header row; 'phone' is accepted for phone_number."""
    contacts_out, missing = [], []
    reader = csv.DictReader(file)
    for row in reader:
        line_no = reader.line_num
        if None in row:  # DictReader puts the cells beyond the header under the key None
            print_error("VALIDATION_ERROR", f"CSV line {line_no} has extra columns. Nothing was imported.")
            raise SystemExit(1)
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        if "phone" in row and not row.get("phone_number"):
            row["phone_number"] = row["phone"]
        contact = {k: row[k] for k in CONTACT_FIELDS if row.get(k)}
        if "phone_number" not in contact:
            missing.append(line_no)
        contacts_out.append(contact)
    if missing:
        print_error("VALIDATION_ERROR", f"No phone number on CSV line(s): {', '.join(map(str, missing))}. Nothing was imported.", "phone_number")
        raise SystemExit(1)
    if not contacts_out:
        print_error("VALIDATION_ERROR", "The CSV file has no data rows.")
        raise SystemExit(1)
    return contacts_out


@contacts.command("import")
@click.argument("file", type=click.File("r", encoding="utf-8-sig"))
def contacts_import(file):
    """Import contacts from a CSV file (create or update by phone number).

    Header row required. Columns: phone_number (or phone), firstname,
    lastname, email, address, company. Use international numbers (+33...).
    Empty cells leave the stored value unchanged. Use - to read from stdin.
    Exits 1 if any contact is rejected.
    """
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    rows = _read_contacts_csv(file)
    saved, rejected, results = 0, [], []
    try:
        api = require_auth()
        for start in range(0, len(rows), IMPORT_BATCH_SIZE):
            batch = rows[start:start + IMPORT_BATCH_SIZE]
            try:
                result = api.post("/api/v2/addcontacts", {"contacts": batch})
            except InsimAPIError as e:
                if "rejected" not in e.extra:
                    raise
                result = e.extra  # 422: nothing in this batch was saved; keep going with the next one
            saved += result.get("saved", result.get("contacts_count", 0))
            rejected += result.get("rejected", [])
            results.append(result.get("result"))
    except InsimAPIError as e:
        # Earlier batches are already saved; say how far we got.
        print_error(e.error_code, f"{e} ({saved} contact(s) saved before the error)", e.field, e.extra)
        raise SystemExit(1)
    if json_mode:
        output({"success": not rejected, "saved": saved, "failed": len(rejected), "rejected": rejected,
                "results": results}, json_mode=True)
    else:
        click.echo(click.style(f"{saved} saved, {len(rejected)} rejected.", fg="red" if rejected else "green"))
        print_rejected(rejected)
    if rejected:
        raise SystemExit(1)
