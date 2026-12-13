"""Call campaigns: follow up the members of a contact list by phone."""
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


def _call(endpoint: str, data: dict, show) -> None:
    """POST, then print JSON or hand the result to `show` for human output."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        result = require_auth().post(endpoint, data)
        if json_mode:
            output(result, json_mode=True)
        else:
            show(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


def _paged(data: dict, limit: int, cursor: str) -> dict:
    return {**data, "limit": limit, **({"cursor": cursor} if cursor else {})}


def _print_campaign(c: dict) -> None:
    click.echo(click.style(f"{c.get('name', '')}  (ID {c.get('id', '')})", bold=True))
    click.echo(f"  List: {c.get('list_name', '')} ({c.get('list_id', '')}), {c.get('members', 0)} member(s)")
    click.echo(f"  Min call duration: {c.get('min_call_duration', 0)} s")
    if c.get("description"):
        click.echo(f"  Description: {c['description']}")


def _yes(flag) -> str:
    # null = hidden by the API without the campaign_stats licence
    return "premium" if flag is None else "yes" if flag else "-"


@click.group("call-campaigns")
def call_campaigns():
    """Call campaigns: follow up a contact list by phone."""
    pass


@call_campaigns.command("list")
@click.option("--limit", default=10, type=int, help="Max results to return (max 100).")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def call_campaigns_list(limit, cursor):
    """List call campaigns, newest first."""
    def show(result):
        rows = [[c.get("id", ""), c.get("name", ""), c.get("list_name", ""), str(c.get("members", 0)),
                 c.get("created_at", "")] for c in result.get("call_campaigns", [])]
        print_table(["ID", "Name", "List", "Members", "Created"], rows)
        print_next_cursor(result)
    _call("/api/v2/call_campaigns", _paged({}, limit, cursor), show)


@call_campaigns.command("create")
@click.option("--name", required=True, help="Campaign name (unique).")
@click.option("--list", "list_id", required=True, help="ID of the contact list to call.")
@click.option("--desc", default="", help="Description.")
@click.option("--min-duration", type=click.IntRange(min=0), default=None,
              help="A call counts only if it lasts more than this many seconds (server default 0).")
def call_campaigns_create(name, list_id, desc, min_duration):
    """Create a call campaign on a contact list."""
    data = {"name": name, "list_id": list_id}
    if desc:
        data["description"] = desc
    if min_duration is not None:
        data["min_call_duration"] = min_duration

    def show(result):
        click.echo(click.style("Call campaign created.", fg="green"))
        _print_campaign(result.get("call_campaign", {}))
    _call("/api/v2/call_campaigns/create", data, show)


@call_campaigns.command("detail")
@click.argument("id")
@click.option("--limit", default=10, type=int, help="Max members to show (max 100).")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def call_campaigns_detail(id, limit, cursor):
    """Show a call campaign and the call/SMS state of its members."""
    def show(result):
        _print_campaign(result.get("call_campaign", {}))
        rows = [[m.get("phone_number", ""), f"{m.get('firstname', '')} {m.get('lastname', '')}".strip(),
                 _yes(m.get("called")), _yes(m.get("called_back")), _yes(m.get("sms_sent")),
                 _yes(m.get("sms_received"))] for m in result.get("members", [])]
        print_table(["Phone", "Name", "Called", "Called back", "SMS sent", "SMS received"], rows)
        premium = result.get("premium_required")
        if premium:
            hint = premium.get("upgrade_hint") or premium.get("upgrade_url") or ""
            click.echo(click.style(f"  Call/SMS flags need a premium plan (campaign stats). {hint}".rstrip(),
                                   fg="yellow"))
        print_next_cursor(result)
    _call("/api/v2/call_campaigns/detail", _paged({"campaign_id": id}, limit, cursor), show)


@call_campaigns.command("update")
@click.argument("id")
@click.option("--name", default=None, help="New name.")
@click.option("--desc", default=None, help='New description ("" clears it).')
@click.option("--list", "list_id", default=None, help="New contact list ID.")
@click.option("--min-duration", type=click.IntRange(min=0), default=None, help="New minimum call duration (s).")
def call_campaigns_update(id, name, desc, list_id, min_duration):
    """Update a call campaign. Only the options given are changed."""
    changes = {"name": name, "description": desc, "list_id": list_id, "min_call_duration": min_duration}
    data = {k: v for k, v in changes.items() if v is not None}
    if not data:
        raise click.UsageError("Give at least one of --name, --desc, --list, --min-duration.")
    if name is not None and not name.strip():
        raise click.BadParameter("the name cannot be empty.", param_hint="--name")

    def show(result):
        click.echo(click.style("Call campaign updated.", fg="green"))
        _print_campaign(result.get("call_campaign", {}))
    _call("/api/v2/call_campaigns/update", {"campaign_id": id, **data}, show)


@call_campaigns.command("delete")
@click.argument("id")
@confirm_option
def call_campaigns_delete(id, confirm):
    """Delete a call campaign."""
    require_confirmation(confirm, "Delete this call campaign?")
    _call("/api/v2/call_campaigns/delete", {"campaign_id": id},
          lambda result: click.echo(click.style("Call campaign deleted.", fg="green")))


@call_campaigns.command("stats")
@click.argument("id")
def call_campaigns_stats(id):
    """Show how many members were called, called back or texted."""
    def show(result):
        _print_campaign(result.get("call_campaign", {}))
        s = result.get("stats", {})
        click.echo(f"  Called: {s.get('called', 0)} ({s.get('called_rate', 0)}%)  "
                   f"Called back: {s.get('called_back', 0)} ({s.get('called_back_rate', 0)}%)")
        click.echo(f"  SMS sent: {s.get('sms_sent', 0)}  SMS received: {s.get('sms_received', 0)} "
                   f"({s.get('sms_received_rate', 0)}%)  Untouched: {s.get('untouched', 0)}")
    _call("/api/v2/call_campaigns/stats", {"campaign_id": id}, show)
