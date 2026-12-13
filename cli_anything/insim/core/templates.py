"""Message templates: create, send."""
import json as json_lib

import click
from cli_anything.insim.core.api import InsimAPIError
from cli_anything.insim.core.auth import require_auth
from cli_anything.insim.utils.output import (
    confirm_option,
    load_json_list,
    output,
    print_error,
    print_table,
    require_confirmation,
)


@click.group()
def templates():
    """Message templates: create, send."""
    pass


@templates.command("list")
def templates_list():
    """List all message templates."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/templates")
        if json_mode:
            output(result, json_mode=True)
        else:
            items = result.get("templates", [])
            rows = [
                [t.get("id", ""), t.get("name", ""), t.get("message", "")[:60]]
                for t in items
            ]
            print_table(["ID", "Name", "Message"], rows)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@templates.command("create")
@click.option("--name", required=True, help="Template name.")
@click.option("--message", required=True, help="Template message body.")
def templates_create(name, message):
    """Create a new message template."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/templates/create", {
            "name": name,
            "message": message,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(f"Template '{name}' created (ID {result.get('template', {}).get('id', '?')}).", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@templates.command("update")
@click.argument("id")
@click.option("--name", default="", help="New template name.")
@click.option("--message", default="", help="New template message body.")
def templates_update(id, name, message):
    """Update a message template."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        data = {"template_id": id}
        if name:
            data["name"] = name
        if message:
            data["message"] = message
        result = api.post("/api/v2/templates/update", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("Template updated.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@templates.command("delete")
@click.argument("id")
@confirm_option
def templates_delete(id, confirm):
    """Delete a message template."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    require_confirmation(confirm, "Delete this template?")
    try:
        api = require_auth()
        result = api.post("/api/v2/templates/delete", {
            "template_id": id,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("Template deleted.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@templates.command("send")
@click.argument("id")
@click.option("--to", "phones", multiple=True, help="Recipient phone number (repeat for several).")
@click.option("--vars", "variables", default="", help="Variables as a JSON object, applied to every --to recipient.")
@click.option("--recipients", "recipients_file", type=click.File("r"), default=None,
              help='JSON file (- for stdin): [{"phone_number": "...", "variables": {...}}, ...].')
@confirm_option
def templates_send(id, phones, variables, recipients_file, confirm):
    """Send a template to one or more recipients."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    if not phones and recipients_file is None:
        raise click.UsageError("Give --to PHONE (repeatable) or --recipients FILE.")
    try:
        parsed_vars = json_lib.loads(variables) if variables else {}
    except json_lib.JSONDecodeError:
        print_error("INVALID_JSON", "The --vars value must be valid JSON.")
        raise SystemExit(1)
    recipients = [{"phone_number": p, "variables": parsed_vars} for p in phones]
    if recipients_file is not None:
        recipients += load_json_list(recipients_file, "Recipients")
    require_confirmation(confirm, f"Send this template to {len(recipients)} recipient(s)?")
    try:
        api = require_auth()
        result = api.post("/api/v2/templates/send", {
            "template_id": id,
            "recipients": recipients,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            count = result.get("sent_count", len(recipients))
            click.echo(click.style(f"Template submitted for {count} recipient(s).", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)
