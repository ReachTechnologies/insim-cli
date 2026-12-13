"""Contact lists: create, manage members."""
import click
from cli_anything.insim.core.api import InsimAPIError
from cli_anything.insim.core.auth import require_auth
from cli_anything.insim.utils.output import (
    confirm_option,
    output,
    print_error,
    print_next_cursor,
    print_table,
    require_confirmation,
)


@click.group()
def lists():
    """Contact lists: create, manage members."""
    pass


@lists.command("list")
def lists_list():
    """List all contact lists."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/lists")
        if json_mode:
            output(result, json_mode=True)
        else:
            items = result.get("lists", [])
            rows = [
                [
                    li.get("id", ""),
                    li.get("name", ""),
                    str(li.get("contact_count", 0)),
                    li.get("created_at", ""),
                ]
                for li in items
            ]
            print_table(["ID", "Name", "Contacts", "Created"], rows)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@lists.command("create")
@click.argument("name")
@click.option("--desc", default="", help="List description.")
def lists_create(name, desc):
    """Create a new contact list."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/lists/create", {
            "name": name,
            "description": desc,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(f"List '{name}' created (ID {result.get('list', {}).get('id', '?')}).", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@lists.command("detail")
@click.argument("id")
@click.option("--limit", default=10, type=int, help="Max contacts to show (max 100).")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def lists_detail(id, limit, cursor):
    """Show list details and members."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        data = {"list_id": id, "limit": limit}
        if cursor:
            data["cursor"] = cursor
        result = api.post("/api/v2/lists/detail", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            li = result.get("list", {})
            click.echo(click.style(f"{li.get('name', '')}  (ID {li.get('id', id)})", bold=True))
            click.echo(f"  {li.get('contact_count', 0)} contact(s)")
            rows = [[c.get("id", ""), c.get("lastname", ""), c.get("firstname", ""), c.get("phone_number", "")]
                    for c in result.get("contacts", [])]
            print_table(["ID", "Lastname", "Firstname", "Phone"], rows)
            print_next_cursor(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@lists.command("update")
@click.argument("id")
@click.option("--name", default=None, help="New list name.")
@click.option("--desc", default=None, help='New list description ("" clears it).')
def lists_update(id, name, desc):
    """Update a contact list. Only the options given are changed."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    if name is None and desc is None:
        raise click.UsageError("Give --name and/or --desc.")
    if name is not None and not name.strip():
        raise click.BadParameter("the list name cannot be empty.", param_hint="--name")
    data = {"list_id": id}
    if name is not None:
        data["name"] = name
    if desc is not None:
        data["description"] = desc
    try:
        api = require_auth()
        result = api.post("/api/v2/lists/update", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("List updated.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@lists.command("delete")
@click.argument("id")
@confirm_option
def lists_delete(id, confirm):
    """Delete a contact list."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    require_confirmation(confirm, "Delete this list?")
    try:
        api = require_auth()
        result = api.post("/api/v2/lists/delete", {
            "list_id": id,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("List deleted.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@lists.command("add-contacts")
@click.argument("id")
@click.argument("contacts", nargs=-1, required=True)
def lists_add_contacts(id, contacts):
    """Add contacts to a list by ID."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/lists/contacts/add", {
            "list_id": id,
            "contact_ids": list(contacts),
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(
                f"Added {result.get('added', len(contacts))} contact(s) to list, {result.get('skipped', 0)} skipped.",
                fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@lists.command("remove-contacts")
@click.argument("id")
@click.argument("contacts", nargs=-1, required=True)
def lists_remove_contacts(id, contacts):
    """Remove contacts from a list by ID."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/lists/contacts/remove", {
            "list_id": id,
            "contact_ids": list(contacts),
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(f"Removed {result.get('removed', len(contacts))} contact(s) from list.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@lists.command("add-all")
@click.argument("id")
def lists_add_all(id):
    """Add all contacts to a list."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/lists/contacts/addall", {
            "list_id": id,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(
                f"Added {result.get('added', 0)} contact(s), {result.get('skipped', 0)} already in the list "
                f"(total {result.get('total', 0)}).", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)
