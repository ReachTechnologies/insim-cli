"""Command options -> API payloads, human output and confirmations (API mocked)."""
import json
from types import SimpleNamespace

import pytest

from cli_anything.insim.core import contacts as contacts_mod
from cli_anything.insim.utils import output as output_mod

DESTRUCTIVE = [
    (("contacts", "delete", "c1"), "/api/v2/contacts/delete"),
    (("lists", "delete", "l1"), "/api/v2/lists/delete"),
    (("campaigns", "cancel", "k1"), "/api/v2/campaigns/cancel"),
    (("campaigns", "start", "k1"), "/api/v2/campaigns/start"),
    (("templates", "delete", "t1"), "/api/v2/templates/delete"),
    (("qualifications", "options-delete", "o1"), "/api/v2/qualifications/options/delete"),
    (("templates", "send", "t1", "--to", "+331"), "/api/v2/templates/send"),
]


# ── Confirmations ────────────────────────────────────────────────────

@pytest.mark.parametrize("args, endpoint", DESTRUCTIVE)
def test_destructive_fails_fast_without_tty(api, run, args, endpoint):
    res = run("--json", *args)
    assert res.exit_code == 1
    assert json.loads(res.stdout)["error_code"] == "CONFIRMATION_REQUIRED"
    assert api.calls == []


@pytest.mark.parametrize("flag", ["--confirm", "--yes", "-y"])
@pytest.mark.parametrize("args, endpoint", DESTRUCTIVE)
def test_destructive_runs_with_flag(api, run, args, endpoint, flag):
    res = run(*args, flag)
    assert res.exit_code == 0, res.output
    assert api.endpoint == endpoint


def test_destructive_prompts_on_a_tty(api, run, monkeypatch):
    monkeypatch.setattr(output_mod, "sys", SimpleNamespace(stdin=SimpleNamespace(isatty=lambda: True)))
    assert run("lists", "delete", "l1", input="n\n").exit_code == 1
    assert api.calls == []
    assert run("lists", "delete", "l1", input="y\n").exit_code == 0
    assert api.last == {"list_id": "l1"}


# ── Account / webhooks ───────────────────────────────────────────────

def test_webhooks_set_sends_only_given_fields(api, run):
    res = run("account", "webhooks-set", "--sms", "https://h/sms", "--dlr", "")
    assert res.exit_code == 0, res.output
    assert api.last == {"webhooks": {"incoming_sms": "https://h/sms", "delivery_status": ""}}


def test_webhooks_set_without_option_is_refused(api, run):
    assert run("account", "webhooks-set").exit_code == 2
    assert api.calls == []


def test_webhooks_get(api, run):
    api.reply({"success": True, "webhooks": {"incoming_sms": "https://h/sms"}})
    res = run("account", "webhooks-get")
    assert api.last == {"action": "get"}
    assert "https://h/sms" in res.output and "(disabled)" in res.output


def test_account_info_reads_documented_keys(api, run):
    api.reply({"success": True, "account": {"login": "me", "product": "premium", "sms_credits": 1200}})
    res = run("account", "info")
    assert "premium" in res.output and "1200" in res.output


# ── Contacts ─────────────────────────────────────────────────────────

def test_contacts_add_sends_only_given_fields(api, run):
    res = run("contacts", "add", "+33600000000", "--firstname", "Jean")
    assert res.exit_code == 0, res.output
    assert api.endpoint == "/api/v2/addcontacts"
    assert api.last == {"contacts": [{"phone_number": "+33600000000", "firstname": "Jean"}]}


def test_contacts_import_batches(api, run, write_file, monkeypatch):
    monkeypatch.setattr(contacts_mod, "IMPORT_BATCH_SIZE", 2)
    path = write_file("c.csv", "Phone,FirstName,lastname,extra\n+331,A,X,z\n+332,B,,z\n+333,C,Z,z\n")
    api.reply({"success": True, "saved": 2, "failed": 0, "rejected": []}).reply({"success": True, "saved": 1})
    res = run("--json", "contacts", "import", path)
    assert res.exit_code == 0, res.output
    assert [c["json"]["contacts"] for c in api.calls] == [
        [{"firstname": "A", "lastname": "X", "phone_number": "+331"}, {"firstname": "B", "phone_number": "+332"}],
        [{"firstname": "C", "lastname": "Z", "phone_number": "+333"}],
    ]
    assert json.loads(res.stdout)["saved"] == 3


def test_contacts_import_rejects_rows_without_phone(api, run, write_file):
    path = write_file("c.csv", "phone_number,firstname\n+331,A\n,B\n")
    res = run("contacts", "import", path)
    assert res.exit_code == 1
    assert "line(s): 3" in res.stderr
    assert api.calls == []


def test_contacts_list_cursor_and_next_page_hint(api, run):
    api.reply({"success": True, "contacts": [{"id": "c1", "lastname": "L"}], "has_more": True, "cursor": "NEXT"})
    res = run("contacts", "list", "--cursor", "PREV")
    assert api.last == {"limit": 10, "cursor": "PREV"}
    assert "c1" in res.output and "--cursor NEXT" in res.output


def test_contacts_tags_require_a_tag(api, run):
    assert run("contacts", "tags-add", "c1").exit_code == 2
    assert api.calls == []


# ── SMS ──────────────────────────────────────────────────────────────

def test_sms_send_defaults_do_not_set_date_or_priority(api, run):
    res = run("sms", "send", "+331", "Hi")
    assert res.exit_code == 0, res.output
    assert api.last == {"messages": [{"phone_number": "+331", "message": "Hi"}]}


def test_sms_send_options(api, run):
    run("sms", "send", "+331", "Hi [link]", "--url", "https://u", "--at", "2026-06-05 10:00",
        "--priority", "2", "--id-sms-api", "ref-1")
    assert api.last["messages"][0] == {"phone_number": "+331", "message": "Hi [link]", "url": "https://u",
                                       "date_to_send": "2026-06-05 10:00:00", "priority": 2, "id_sms_api": "ref-1"}


def test_sms_send_rejects_bad_date(api, run):
    assert run("sms", "send", "+331", "Hi", "--at", "tomorrow").exit_code == 2
    assert api.calls == []


def test_sms_send_batch(api, run, write_file):
    msgs = [{"phone_number": "+331", "message": "A"}, {"phone_number": "+332", "message": "B", "id_sms_api": "r"}]
    assert run("sms", "send-batch", write_file("m.json", msgs), "--confirm").exit_code == 0
    assert api.last == {"messages": msgs}


@pytest.mark.parametrize("content", ["not json", [], [{"phone_number": "+331"}], {"a": 1}])
def test_sms_send_batch_rejects_bad_input(api, run, write_file, content):
    assert run("sms", "send-batch", write_file("m.json", content)).exit_code == 1
    assert api.calls == []


def test_sms_list_filters(api, run):
    run("sms", "list", "--status", "sms_receive", "--cursor", "C")
    assert api.last == {"direction": "all", "limit": 5, "status": "sms_receive", "cursor": "C"}


def test_sms_conversation_cursor(api, run):
    run("sms", "conversation", "+331", "--cursor", "C")
    assert api.last == {"phone_number": "+331", "limit": 20, "cursor": "C"}


# ── Calls / qualifications ───────────────────────────────────────────

def test_calls_list_filters(api, run):
    res = run("calls", "list", "--type", "voicemail", "--unqualified", "--from", "2026-01-01",
              "--to", "2026-01-31", "--cursor", "C")
    assert res.exit_code == 0, res.output
    assert api.last == {"type": "voicemail", "limit": 10, "qualified": False, "date_from": "2026-01-01",
                        "date_to": "2026-01-31", "cursor": "C"}


def test_qualifications_list_filters(api, run):
    run("qualifications", "list", "--option", "o1", "--from", "2026-01-01", "--cursor", "C")
    assert api.last == {"limit": 10, "option_id": "o1", "date_from": "2026-01-01", "cursor": "C"}


def test_qualification_options_show_id(api, run):
    api.reply({"success": True, "options": [{"id": "opt-42", "label": "Interested"}]})
    assert "opt-42" in run("qualifications", "options").output


# ── Lists ────────────────────────────────────────────────────────────

def test_lists_update_only_sends_given_fields(api, run):
    assert run("lists", "update", "l1", "--desc", "New").exit_code == 0
    assert api.last == {"list_id": "l1", "description": "New"}


@pytest.mark.parametrize("args", [(), ("--name", " ")])
def test_lists_update_refuses_nothing_or_empty_name(api, run, args):
    assert run("lists", "update", "l1", *args).exit_code == 2
    assert api.calls == []


def test_lists_list_shows_documented_keys(api, run):
    api.reply({"success": True, "lists": [{"id": "l1", "name": "N", "contact_count": 42, "created_at": "2026"}]})
    out = run("lists", "list").output
    assert "l1" in out and "42" in out


def test_lists_detail_cursor(api, run):
    run("lists", "detail", "l1", "--cursor", "C")
    assert api.last == {"list_id": "l1", "limit": 10, "cursor": "C"}


def test_lists_add_contacts_requires_ids(api, run):
    assert run("lists", "add-contacts", "l1").exit_code == 2


# ── Campaigns / templates / stats ────────────────────────────────────

def test_campaigns_create_url_and_default_priority(api, run):
    api.reply({"success": True, "campaign": {"id": "k1", "recipients": 3}})
    res = run("campaigns", "create", "--name", "N", "--message", "M [link]", "--url", "https://u",
              "--phones", "+331, +332")
    assert res.exit_code == 0, res.output
    assert api.last == {"name": "N", "message": "M [link]", "url": "https://u", "phone_numbers": ["+331", "+332"]}
    assert "k1" in res.output


def test_campaigns_list_cursor_and_columns(api, run):
    api.reply({"success": True, "campaigns": [{"id": "k1", "name": "N", "status": "0", "recipients": 7}]})
    res = run("campaigns", "list", "--cursor", "C")
    assert api.last == {"limit": 10, "cursor": "C"}
    assert "k1" in res.output and "7" in res.output


def test_templates_send_several_recipients(api, run, write_file):
    path = write_file("r.json", [{"phone_number": "+333", "variables": {"firstname": "C"}}])
    res = run("templates", "send", "t1", "--yes", "--to", "+331", "--to", "+332", "--vars", '{"x": "1"}',
              "--recipients", path)
    assert res.exit_code == 0, res.output
    assert api.last == {"template_id": "t1", "recipients": [
        {"phone_number": "+331", "variables": {"x": "1"}},
        {"phone_number": "+332", "variables": {"x": "1"}},
        {"phone_number": "+333", "variables": {"firstname": "C"}},
    ]}


def test_templates_send_needs_a_recipient(api, run):
    assert run("templates", "send", "t1").exit_code == 2


def test_templates_list_shows_id(api, run):
    api.reply({"success": True, "templates": [{"id": "t-9", "name": "N", "message": "M"}]})
    assert "t-9" in run("templates", "list").output


def test_stats_overview_omits_empty_dates(api, run):
    run("stats", "overview")
    assert api.last == {}


def test_stats_clicks_cursor(api, run):
    run("stats", "clicks", "--cursor", "C")
    assert api.last == {"limit": 10, "cursor": "C"}


# ── Every command: human output and API errors ───────────────────────

EVERY_COMMAND = [
    ("whoami",), ("account", "info"), ("account", "webhooks-get"), ("account", "webhooks-set", "--sms", "https://h"),
    ("contacts", "list"), ("contacts", "search", "jean"), ("contacts", "find-phone", "+331"),
    ("contacts", "detail", "c1"), ("contacts", "switch-pro", "c1", "--pro"), ("contacts", "delete", "c1", "-y"),
    ("contacts", "tags-add", "c1", "vip"), ("contacts", "tags-remove", "c1", "vip"), ("contacts", "custom-fields"),
    ("contacts", "add", "+331"),
    ("sms", "list"), ("sms", "detail", "s1"), ("sms", "conversation", "+331"), ("sms", "send", "+331", "Hi"),
    ("sms", "delivery-status", "s1", "s2"),
    ("calls", "list"), ("calls", "qualify", "k1", "--option", "o1"), ("calls", "clictocall", "+331"),
    ("qualifications", "list"), ("qualifications", "options"), ("qualifications", "options-create", "L"),
    ("qualifications", "options-update", "o1", "L"), ("qualifications", "options-delete", "o1", "-y"),
    ("qualifications", "stats"),
    ("lists", "list"), ("lists", "create", "N"), ("lists", "detail", "l1"), ("lists", "update", "l1", "--name", "N"),
    ("lists", "delete", "l1", "-y"), ("lists", "add-contacts", "l1", "c1"), ("lists", "remove-contacts", "l1", "c1"),
    ("lists", "add-all", "l1"),
    ("campaigns", "list"), ("campaigns", "create", "--name", "N", "--message", "M"), ("campaigns", "detail", "k1"),
    ("campaigns", "cancel", "k1", "-y"), ("campaigns", "start", "k1", "-y"),
    ("templates", "list"), ("templates", "create", "--name", "N", "--message", "M"),
    ("templates", "update", "t1", "--name", "N"), ("templates", "delete", "t1", "-y"),
    ("templates", "send", "t1", "--to", "+331", "-y"),
    ("stats", "overview"), ("stats", "clicks"),
]


@pytest.mark.parametrize("args", EVERY_COMMAND)
def test_every_command_human_success(api, run, args):
    res = run(*args)
    assert res.exit_code == 0, res.output
    assert len(api.calls) == 1


@pytest.mark.parametrize("args", EVERY_COMMAND)
def test_every_command_json_error(api, run, args):
    api.reply({"success": False, "error": "Boom", "error_code": "INTERNAL_ERROR"}, status=500)
    res = run("--json", *args)
    assert res.exit_code == 1
    assert json.loads(res.stdout) == {"success": False, "error": "Boom", "error_code": "INTERNAL_ERROR"}


def test_license_error_human_output(api, run):
    api.reply({"success": False, "error": "Premium only", "error_code": "LICENSE_REQUIRED",
               "upgrade_url": "https://up", "upgrade_hint": "Open the app", "feature": "sms_api"}, status=403)
    res = run("sms", "send", "+331", "Hi")
    assert res.exit_code == 1
    assert "Premium Required" in res.stderr and "Open the app" in res.stderr and "sms_api" in res.stderr



# ── Review fixes ─────────────────────────────────────────────────────

def test_sms_send_batch_needs_confirmation(api, run, write_file):
    res = run("--json", "sms", "send-batch", write_file("m.json", [{"phone_number": "+331", "message": "A"}]))
    assert res.exit_code == 1 and json.loads(res.stdout)["error_code"] == "CONFIRMATION_REQUIRED"
    assert api.calls == []


def test_single_sends_stay_immediate(api, run):
    assert run("sms", "send", "+331", "Hi").exit_code == 0
    assert run("calls", "clictocall", "+331").exit_code == 0
    assert len(api.calls) == 2


def test_contacts_import_rejects_extra_columns(api, run, write_file):
    res = run("contacts", "import", write_file("c.csv", "phone,firstname\n+331,A\n+332,B,oops\n"))
    assert res.exit_code == 1
    assert "CSV line 3 has extra columns" in res.stderr
    assert res.exception is None or isinstance(res.exception, SystemExit)
    assert api.calls == []
