"""Account info and configuration."""
import click
from cli_anything.insim.core.api import InsimAPIError
from cli_anything.insim.core.auth import require_auth
from cli_anything.insim.utils.output import output, print_error


@click.group()
def account():
    """Account info and configuration."""
    pass


@account.command("info")
def account_info():
    """Show account information: login, plan, credits, options."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/account")
        if json_mode:
            output(result, json_mode=True)
        else:
            acct = result.get("account", {})
            click.echo(click.style("Account Information", bold=True))
            click.echo(f"  {click.style('Login', fg='cyan')}: {acct.get('login', '')}")
            click.echo(f"  {click.style('Plan', fg='cyan')}: {acct.get('product', '')}")
            click.echo(f"  {click.style('SMS credits', fg='cyan')}: {acct.get('sms_credits', '')}")
            click.echo(f"  {click.style('Expiry date', fg='cyan')}: {acct.get('expiry_date') or '-'}")
            click.echo(f"  {click.style('Devices connected', fg='cyan')}: {acct.get('devices_connected', 0)}")
            options = acct.get("options", {})
            if options:
                click.echo(f"  {click.style('Options', fg='cyan')}:")
                for key, val in options.items():
                    click.echo(f"    {key}: {val}")
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


WEBHOOK_OPTIONS = {
    "sms": "incoming_sms",
    "dlr": "delivery_status",
    "clicks": "link_clicks",
    "calls": "call_events",
    "qualif": "call_qualifications",
}


def _print_webhooks(webhooks: dict) -> None:
    for key in WEBHOOK_OPTIONS.values():
        click.echo(f"  {click.style(key, fg='cyan')}: {webhooks.get(key) or '(disabled)'}")


@account.command("webhooks-get")
def account_webhooks_get():
    """Show the current webhook URLs."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    try:
        api = require_auth()
        result = api.post("/api/v2/account/webhooks", {"action": "get"})
        if json_mode:
            output(result, json_mode=True)
        else:
            _print_webhooks(result.get("webhooks", {}))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)


@account.command("webhooks-set")
@click.option("--sms", default=None, help="Incoming SMS webhook URL.")
@click.option("--dlr", default=None, help="Delivery status webhook URL.")
@click.option("--clicks", default=None, help="Link clicks webhook URL.")
@click.option("--calls", default=None, help="Call events webhook URL.")
@click.option("--qualif", default=None, help="Call qualifications webhook URL.")
def account_webhooks_set(**urls):
    """Set webhook URLs. Only the options given are changed; pass "" to disable one."""
    ctx = click.get_current_context()
    json_mode = ctx.obj.get("json", False) if ctx.obj else False
    webhooks = {WEBHOOK_OPTIONS[opt]: url for opt, url in urls.items() if url is not None}
    if not webhooks:
        raise click.UsageError("Give at least one of --sms, --dlr, --clicks, --calls, --qualif.")
    try:
        api = require_auth()
        result = api.post("/api/v2/account/webhooks", {"webhooks": webhooks})
        if json_mode:
            output(result, json_mode=True)
        else:
            click.echo(click.style("Webhooks updated.", fg="green"))
            _print_webhooks(result.get("webhooks", {}))
    except InsimAPIError as e:
        print_error(e.error_code, str(e), e.field, e.extra)
        raise SystemExit(1)
