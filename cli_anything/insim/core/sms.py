"""SMS commands: send, list, read conversations."""
import click
from cli_anything.insim.core.api import InsimAPIError
from cli_anything.insim.core.auth import require_auth
from cli_anything.insim.utils.output import (
    confirm_option,
    load_json_list,
    output,
    print_error,
    print_next_cursor,
    print_sms,
    require_confirmation,
    truncate,
)

SEND_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


@click.group()
def sms():
    """SMS: send, list, read conversations."""
    pass


@sms.command("list")
@click.option(
    "--direction",
    type=click.Choice(["all", "inbound", "outbound"]),
    default="all",
    help="Filter by direction.",
)
@click.option("--phone", default="", help="Filter by phone number.")
@click.option("--from", "date_from", default="", help="Start date (YYYY-MM-DD).")
@click.option("--to", "date_to", default="", help="End date (YYYY-MM-DD).")
@click.option("--status", default="", help="Filter by status (e.g. 0 = pending, sms_receive = delivered).")
@click.option("--limit", default=5, type=int, help="Max results (max 100).")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def sms_list(direction, phone, date_from, date_to, status, limit, cursor):
    """List SMS messages with optional filters."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        data = {"direction": direction, "limit": limit}
        if phone:
            data["phone_number"] = phone
        if date_from:
            data["date_from"] = date_from
        if date_to:
            data["date_to"] = date_to
        if status:
            data["status"] = status
        if cursor:
            data["cursor"] = cursor
        result = api.post("/api/v2/sms", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            messages = result.get("messages", [])
            if not messages:
                click.echo("No messages found.")
                return
            for m in messages:
                print_sms(m)
            print_next_cursor(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@sms.command("detail")
@click.argument("id")
def sms_detail(id):
    """Show details for a specific SMS."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/sms/detail", {"sms_id": id})
        output(result, json_mode=json_mode)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@sms.command("conversation")
@click.argument("phone")
@click.option("--limit", default=20, type=int, help="Max messages to return.")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def sms_conversation(phone, limit, cursor):
    """Show the SMS conversation with a phone number."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        data = {"phone_number": phone, "limit": limit}
        if cursor:
            data["cursor"] = cursor
        result = api.post("/api/v2/sms/conversation", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            messages = result.get("messages", [])
            if not messages:
                click.echo("No messages in conversation.")
                return
            for m in messages:
                print_sms(m)
            print_next_cursor(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


def _send(messages: list) -> None:
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/sendsms", {"messages": messages})
        if json_mode:
            output(result, json_mode=True)
        else:
            count = result.get("sent_count", len(messages))
            click.echo(click.style(f"{count} message(s) submitted for sending.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@sms.command("send")
@click.argument("phone")
@click.argument("message")
@click.option("--url", default="", help="Tracked URL, inserted where the message contains [link].")
@click.option("--at", "send_at", type=click.DateTime([SEND_DATE_FORMAT, "%Y-%m-%d %H:%M"]), default=None,
              help='Schedule the send ("YYYY-MM-DD HH:MM[:SS]"). Sends now if omitted.')
@click.option("--priority", type=int, default=None, help="Priority (server default 1).")
@click.option("--id-sms-api", default="", help="Your correlation ID, echoed back in webhooks.")
def sms_send(phone, message, url, send_at, priority, id_sms_api):
    """Send an SMS to a phone number."""
    msg = {"phone_number": phone, "message": message}
    if url:
        msg["url"] = url
    if send_at:
        msg["date_to_send"] = send_at.strftime(SEND_DATE_FORMAT)
    if priority is not None:
        msg["priority"] = priority
    if id_sms_api:
        msg["id_sms_api"] = id_sms_api
    _send([msg])


@sms.command("send-batch")
@click.argument("file", type=click.File("r"))
@confirm_option
def sms_send_batch(file, confirm):
    """Send several SMS in one call from a JSON file (- for stdin).

    The file is a JSON array of message objects with the API fields:
    phone_number and message (required), url, priority,
    date_to_send ("YYYY-MM-DD HH:MM:SS"), id_sms_api.
    """
    messages = load_json_list(file, "Messages")
    bad = [i for i, m in enumerate(messages) if not m.get("phone_number") or not m.get("message")]
    if bad:
        print_error("VALIDATION_ERROR", f"Messages at index {bad} need both phone_number and message. Nothing was sent.")
        raise SystemExit(1)
    require_confirmation(confirm, f"Send {len(messages)} SMS?")
    _send(messages)


@sms.command("delivery-status")
@click.argument("sms_ids", nargs=-1, required=True)
def sms_delivery_status(sms_ids):
    """Check delivery status for one or more SMS by ID.

    Example: insim sms delivery-status ID1 ID2 ID3
    """
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        ids = list(sms_ids)
        data = {"sms_id": ids[0]} if len(ids) == 1 else {"sms_ids": ids}
        result = api.post("/api/v2/sms/delivery_status", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            for s in result.get("statuses", []):
                status = s.get("delivery_status", "unknown")
                colors = {"delivered": "green", "sent": "yellow", "pending": "cyan", "failed": "red", "blocked": "red", "not_found": "white"}
                color = colors.get(status, "white")
                icons = {"delivered": ">>", "sent": ">", "pending": "~", "failed": "X", "blocked": "!", "not_found": "?"}
                click.echo(f"  {click.style(icons.get(status, '?'), fg=color)} {s.get('phone_number', '')}  {click.style(status.upper(), fg=color, bold=True)}  {s.get('description', '')}")
                preview = s.get("message_preview", "")
                if preview:
                    click.echo(f"    {truncate(preview, 60)}")
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)
