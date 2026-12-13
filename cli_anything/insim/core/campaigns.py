"""SMS campaigns: create, launch, track."""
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
    truncate,
)


@click.group()
def campaigns():
    """SMS campaigns: create, launch, track."""
    pass


@campaigns.command("list")
@click.option("--limit", default=10, type=int, help="Max results to return (max 100).")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def campaigns_list(limit, cursor):
    """List SMS campaigns."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        data = {"limit": limit}
        if cursor:
            data["cursor"] = cursor
        result = api.post("/api/v2/campaigns", data)
        if json_mode:
            output(result, json_mode=True)
        else:
            items = result.get("campaigns", [])
            rows = [
                [
                    c.get("id", ""),
                    c.get("name", ""),
                    c.get("status", ""),
                    str(c.get("recipients", 0)),
                    c.get("created_at", ""),
                ]
                for c in items
            ]
            print_table(["ID", "Name", "Status", "Recipients", "Created"], rows)
            print_next_cursor(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@campaigns.command("create")
@click.option("--name", required=True, help="Campaign name.")
@click.option("--message", required=True, help="SMS message body (use [link] with --url).")
@click.option("--url", default="", help="Tracked URL, inserted where the message contains [link].")
@click.option("--list", "list_id", default="", help="Target list ID.")
@click.option("--contacts", default="", help="Comma-separated contact IDs.")
@click.option("--phones", default="", help="Comma-separated phone numbers.")
@click.option("--priority", default=None, type=int, help="Campaign priority (server default 1).")
def campaigns_create(name, message, url, list_id, contacts, phones, priority):
    """Create a new SMS campaign."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        payload = {"name": name, "message": message}
        if url:
            payload["url"] = url
        if priority is not None:
            payload["priority"] = priority
        if list_id:
            payload["list_id"] = list_id
        if contacts:
            payload["contact_ids"] = [c.strip() for c in contacts.split(",") if c.strip()]
        if phones:
            payload["phone_numbers"] = [p.strip() for p in phones.split(",") if p.strip()]
        result = api.post("/api/v2/campaigns/create", payload)
        if json_mode:
            output(result, json_mode=True)
        else:
            campaign = result.get("campaign", {})
            click.echo(click.style(
                f"Campaign '{name}' created (ID {campaign.get('id', '?')}, {campaign.get('recipients', 0)} recipient(s)).",
                fg="green",
            ))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@campaigns.command("detail")
@click.argument("id")
def campaigns_detail(id):
    """Show campaign details."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/campaigns/detail", {
            "campaign_id": id,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            output(result, json_mode=False)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@campaigns.command("cancel")
@click.argument("id")
@confirm_option
def campaigns_cancel(id, confirm):
    """Cancel a campaign."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    require_confirmation(confirm, "Cancel this campaign?")
    try:
        api = require_auth()
        result = api.post("/api/v2/campaigns/cancel", {
            "campaign_id": id,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("Campaign cancelled.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@campaigns.command("start")
@click.argument("id")
@confirm_option
def campaigns_start(id, confirm):
    """Launch a campaign. This will send SMS messages."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    require_confirmation(confirm, "Launch campaign? This will send SMS.")
    try:
        api = require_auth()
        result = api.post("/api/v2/campaigns/start", {
            "campaign_id": id,
        })
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("Campaign launched.", fg="green"))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


STATS_FILTERS = ["all", "delivered", "not_delivered", "clicked", "no_click", "replied", "no_reply", "clicked_no_reply"]


@campaigns.command("stats")
@click.argument("id")
@click.option("--filter", "row_filter", type=click.Choice(STATS_FILTERS), default="all",
              help="Which recipients to list (stats always cover the whole campaign).")
@click.option("--limit", default=20, type=int, help="Max recipients to show (max 100).")
@click.option("--cursor", default="", help="Pagination cursor from the previous page.")
def campaigns_stats(id, row_filter, limit, cursor):
    """Show campaign results: delivery, clicks, replies, per recipient."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    data = {"campaign_id": id, "filter": row_filter, "limit": limit}
    if cursor:
        data["cursor"] = cursor
    try:
        api = require_auth()
        result = api.post("/api/v2/campaigns/stats", data)
        if json_mode:
            output(result, json_mode=True)
            return
        s = result.get("stats", {})
        click.echo(click.style(result.get("campaign", {}).get("name", ""), bold=True))
        # The four counts partition the recipients; "sent" means still waiting for a receipt.
        click.echo(f"  Recipients: {s.get('total', 0)}  Delivered: {s.get('delivered', 0)} ({s.get('delivery_rate', 0)}%)"
                   f"  Awaiting receipt: {s.get('sent', 0)}  Failed: {s.get('failed', 0)}"
                   f"  Not sent yet: {s.get('pending', 0)}")
        click.echo(f"  Clicks: {s.get('unique_clicks', 0)} unique ({s.get('unique_click_rate', 0)}%), "
                   f"{s.get('total_clicks', 0)} total  Replies: {s.get('replies', 0)} ({s.get('reply_rate', 0)}%)  "
                   f"Stopped: {s.get('stopped', 0)}")
        rows = [
            [r.get("phone_number", ""), f"{r.get('firstname', '')} {r.get('lastname', '')}".strip(),
             r.get("delivery_status", ""), str(r.get("click_count", 0)),
             truncate(r.get("reply_text") or "", 40) if r.get("replied") else "-", "STOP" if r.get("stopped") else ""]
            for r in result.get("recipients", [])
        ]
        print_table(["Phone", "Name", "Delivery", "Clicks", "Reply", ""], rows)
        print_next_cursor(result)
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)
