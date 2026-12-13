"""Calls commands: list, qualify, click-to-call."""
import click
from cli_anything.insim.core.api import InsimAPIError
from cli_anything.insim.core.auth import require_auth
from cli_anything.insim.utils.output import output, print_error, print_next_cursor, print_table


@click.group()
def calls():
    """Calls: list, qualify, click-to-call."""
    pass


@calls.command("list")
@click.option(
    "--type",
    "call_type",
    type=click.Choice(["all", "incoming", "outgoing", "missed", "blocked", "voicemail"]),
    default="all",
    help="Filter by call type.",
)
@click.option("--phone", default="", help="Filter by phone number.")
@click.option("--qualified/--unqualified", default=None, help="Only qualified, or only unqualified, calls.")
@click.option("--from", "date_from", default="", help="Start date (ISO 8601, e.g. 2026-01-15).")
@click.option("--to", "date_to", default="", help="End date (ISO 8601).")
@click.option("--limit", default=10, type=int, help="Max results (max 100).")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def calls_list(call_type, phone, qualified, date_from, date_to, limit, cursor):
    """List calls with optional filters."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        data = {"type": call_type, "limit": limit}
        if phone:
            data["phone_number"] = phone
        if qualified is not None:
            data["qualified"] = qualified
        if date_from:
            data["date_from"] = date_from
        if date_to:
            data["date_to"] = date_to
        if cursor:
            data["cursor"] = cursor
        result = api.post("/api/v2/calls", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            items = result.get("calls", [])
            rows = [
                [
                    c.get("id", ""),
                    c.get("type", ""),
                    c.get("phone_number", ""),
                    c.get("duration", ""),
                    c.get("call_time", ""),
                ]
                for c in items
            ]
            print_table(["ID", "Type", "Phone", "Duration", "Time"], rows)
            print_next_cursor(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@calls.command("qualify")
@click.argument("id")
@click.option("--option", "option_id", required=True, help="Qualification option ID.")
@click.option("--notes", default="", help="Additional notes.")
def calls_qualify(id, option_id, notes):
    """Qualify a call with an option and optional notes."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/calls/qualify", {
            "call_id": id,
            "option_id": option_id,
            "notes": notes,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("Call qualified.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@calls.command("clictocall")
@click.argument("phone")
def calls_clictocall(phone):
    """Initiate a click-to-call to a phone number."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/clictocall", {"phone_number": phone})
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style(f"Calling {phone}...", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)
