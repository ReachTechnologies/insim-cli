"""Campaign stats, call campaigns and the changed lists/detail output (API mocked)."""
import json

import pytest

CALL_CAMPAIGN = {"id": "cc1", "name": "Leads", "list_id": "l1", "list_name": "Dec", "min_call_duration": 30,
                 "members": 12, "description": "renewal"}


def test_campaigns_stats_payload_and_output(api, run):
    api.reply({"success": True, "campaign": {"name": "Promo"},
               "stats": {"total": 3, "sent": 0, "delivered": 3, "delivery_rate": 100, "unique_clicks": 1,
                         "replies": 1, "reply_rate": 33.33},
               "has_more": True, "cursor": "NEXT",
               "recipients": [{"phone_number": "+331", "firstname": "Jane", "lastname": "Doe",
                               "delivery_status": "delivered", "click_count": 2, "replied": True,
                               "reply_text": "Yes, interested", "stopped": False}]})
    res = run("campaigns", "stats", "k1", "--filter", "clicked_no_reply", "--limit", "5", "--cursor", "C")
    assert res.exit_code == 0, res.output
    assert api.endpoint == "/api/v2/campaigns/stats"
    assert api.last == {"campaign_id": "k1", "filter": "clicked_no_reply", "limit": 5, "cursor": "C"}
    for text in ("Promo", "Recipients: 3", "Delivered: 3 (100%)", "Awaiting receipt: 0", "Jane Doe",
                 "Yes, interested", "--cursor NEXT"):
        assert text in res.output


def test_campaigns_stats_rejects_unknown_filter(api, run):
    assert run("campaigns", "stats", "k1", "--filter", "bogus").exit_code == 2
    assert api.calls == []


def test_campaigns_stats_license_error_json(api, run):
    api.reply({"success": False, "error_code": "LICENSE_REQUIRED", "error": "Premium", "feature": "campaign_stats",
               "upgrade_url": "https://up", "upgrade_hint": "Upgrade"}, status=403)
    res = run("--json", "campaigns", "stats", "k1")
    assert res.exit_code == 1
    assert json.loads(res.stdout)["feature"] == "campaign_stats"


def test_call_campaigns_list(api, run):
    api.reply({"success": True, "call_campaigns": [CALL_CAMPAIGN], "has_more": False, "cursor": None})
    res = run("call-campaigns", "list", "--cursor", "C")
    assert api.last == {"limit": 10, "cursor": "C"}
    assert "cc1" in res.output and "Dec" in res.output


def test_call_campaigns_create(api, run):
    api.reply({"success": True, "call_campaign": CALL_CAMPAIGN}, status=201)
    res = run("call-campaigns", "create", "--name", "Leads", "--list", "l1", "--min-duration", "30")
    assert res.exit_code == 0, res.output
    assert api.endpoint == "/api/v2/call_campaigns/create"
    assert api.last == {"name": "Leads", "list_id": "l1", "min_call_duration": 30}
    assert "cc1" in res.output


def test_call_campaigns_create_rejects_negative_duration(api, run):
    assert run("call-campaigns", "create", "--name", "N", "--list", "l1", "--min-duration", "-1").exit_code == 2
    assert api.calls == []


def test_call_campaigns_detail(api, run):
    api.reply({"success": True, "call_campaign": CALL_CAMPAIGN, "has_more": True, "cursor": "NEXT",
               "members": [{"phone_number": "+331", "firstname": "Jane", "called": True, "sms_received": True}]})
    res = run("call-campaigns", "detail", "cc1", "--limit", "5")
    assert api.last == {"campaign_id": "cc1", "limit": 5}
    assert "+331" in res.output and "yes" in res.output and "--cursor NEXT" in res.output


def test_call_campaigns_update_is_partial(api, run):
    api.reply({"success": True, "call_campaign": CALL_CAMPAIGN})
    assert run("call-campaigns", "update", "cc1", "--desc", "", "--min-duration", "0").exit_code == 0
    assert api.last == {"campaign_id": "cc1", "description": "", "min_call_duration": 0}


@pytest.mark.parametrize("args", [(), ("--name", " ")])
def test_call_campaigns_update_refuses_nothing_or_empty_name(api, run, args):
    assert run("call-campaigns", "update", "cc1", *args).exit_code == 2
    assert api.calls == []


def test_call_campaigns_delete_needs_confirmation(api, run):
    res = run("--json", "call-campaigns", "delete", "cc1")
    assert json.loads(res.stdout)["error_code"] == "CONFIRMATION_REQUIRED"
    assert api.calls == []
    assert run("call-campaigns", "delete", "cc1", "--yes").exit_code == 0
    assert api.last == {"campaign_id": "cc1"}


def test_call_campaigns_stats(api, run):
    api.reply({"success": True, "call_campaign": CALL_CAMPAIGN,
               "stats": {"members": 12, "called": 5, "called_rate": 41.67, "untouched": 6}})
    res = run("call-campaigns", "stats", "cc1")
    assert api.endpoint == "/api/v2/call_campaigns/stats"
    assert "Called: 5 (41.67%)" in res.output and "Untouched: 6" in res.output


@pytest.mark.parametrize("args", [("list",), ("create", "--name", "N", "--list", "l1"), ("detail", "cc1"),
                                  ("update", "cc1", "--name", "N"), ("delete", "cc1", "-y"), ("stats", "cc1")])
def test_call_campaigns_json_errors(api, run, args):
    api.reply({"success": False, "error": "Gone", "error_code": "NOT_FOUND", "field": "call_campaign"}, status=404)
    res = run("--json", "call-campaigns", *args)
    assert res.exit_code == 1
    assert json.loads(res.stdout)["error_code"] == "NOT_FOUND"


def test_lists_detail_shows_paged_members(api, run):
    api.reply({"success": True, "list": {"id": "l1", "name": "Dec", "contact_count": 609},
               "contacts": [{"id": "c1", "lastname": "Doe", "firstname": "Jane", "phone_number": "+331"}],
               "has_more": True, "cursor": "NEXT"})
    res = run("lists", "detail", "l1")
    assert "609 contact(s)" in res.output and "c1" in res.output and "--cursor NEXT" in res.output


def test_find_phone_shows_contact_id(api, run):
    api.reply({"success": True, "contacts": [{"id": "c42", "firstname": "Jane", "phone_number": "+331"}]})
    assert "ID: c42" in run("contacts", "find-phone", "+331").output


# ── Fixes from the staging run ───────────────────────────────────────

def test_list_membership_messages_use_server_counts(api, run):
    api.reply({"success": True, "added": 1, "skipped": 2})
    assert "Added 1 contact(s) to list, 2 skipped." in run("lists", "add-contacts", "l1", "c1", "c2", "c3").output
    api.reply({"success": True, "added": 0, "skipped": 614, "total": 614})
    assert "Added 0 contact(s), 614 already in the list (total 614)." in run("lists", "add-all", "l1").output
    api.reply({"success": True, "removed": 0})
    assert "Removed 0 contact(s)" in run("lists", "remove-contacts", "l1", "c9").output


def test_created_messages_show_ids(api, run):
    api.reply({"success": True, "template": {"id": "t-1"}})
    assert "ID t-1" in run("templates", "create", "--name", "N", "--message", "M").output
    api.reply({"success": True, "option": {"id": "o-1"}})
    assert "ID o-1" in run("qualifications", "options-create", "L").output


def test_contacts_add_does_not_echo_backend_payload(api, run):
    api.reply({"success": True, "contacts_count": 1,
               "result": {"data": {"contact": [{"firstname": "Last", "lastname": "First"}]}}})
    out = run("contacts", "add", "+331", "--firstname", "First", "--lastname", "Last").output
    assert out.strip() == "Contact +331 saved."


def test_contacts_add_keeps_omitted_and_clears_empty(api, run):
    assert run("contacts", "add", "+331", "--email", "", "--company", "ACME").exit_code == 0
    assert api.last == {"contacts": [{"phone_number": "+331", "email": "", "company": "ACME"}]}


def test_contacts_import_accepts_company(api, run, write_file):
    run("contacts", "import", write_file("c.csv", "phone,company\n+331,ACME\n"))
    assert api.last == {"contacts": [{"phone_number": "+331", "company": "ACME"}]}


# ── addcontacts per-contact outcome ──────────────────────────────────

REJECTED = [{"phone_number": "0600", "errors": ["#001"]}]


def test_import_partial_failure_reports_and_exits_1(api, run, write_file):
    api.reply({"success": True, "contacts_count": 2, "saved": 1, "failed": 1, "rejected": REJECTED})
    res = run("contacts", "import", write_file("c.csv", "phone\n+331\n0600\n"))
    assert res.exit_code == 1
    assert "1 saved, 1 rejected." in res.output and "Rejected 0600: invalid number" in res.stderr


def test_import_continues_after_a_batch_with_nothing_saved(api, run, write_file, monkeypatch):
    from cli_anything.insim.core import contacts as contacts_mod
    monkeypatch.setattr(contacts_mod, "IMPORT_BATCH_SIZE", 1)
    api.reply({"success": False, "error_code": "VALIDATION_ERROR", "error": "No contact saved", "field": "contacts",
               "saved": 0, "failed": 1, "rejected": REJECTED}, status=422)
    api.reply({"success": True, "saved": 1, "failed": 0, "rejected": []})
    res = run("--json", "contacts", "import", write_file("c.csv", "phone\n0600\n+331\n"))
    assert res.exit_code == 1 and len(api.calls) == 2
    body = json.loads(res.stdout)
    assert (body["success"], body["saved"], body["failed"], body["rejected"]) == (False, 1, 1, REJECTED)


def test_import_all_saved_exits_0(api, run, write_file):
    api.reply({"success": True, "saved": 1, "failed": 0, "rejected": []})
    res = run("contacts", "import", write_file("c.csv", "phone\n+331\n"))
    assert res.exit_code == 0 and "1 saved, 0 rejected." in res.output


def test_add_rejected_contact(api, run):
    api.reply({"success": False, "error_code": "VALIDATION_ERROR", "error": "No contact saved", "field": "contacts",
               "saved": 0, "failed": 1, "rejected": REJECTED}, status=422)
    res = run("contacts", "add", "0600")
    assert res.exit_code == 1 and "Rejected 0600: invalid number" in res.stderr
    api.reply({"success": False, "error_code": "VALIDATION_ERROR", "error": "No contact saved", "field": "contacts",
               "saved": 0, "failed": 1, "rejected": REJECTED}, status=422)
    assert json.loads(run("--json", "contacts", "add", "0600").stdout)["rejected"] == REJECTED


def test_call_campaigns_detail_without_licence(api, run):
    body = {"success": True, "call_campaign": CALL_CAMPAIGN, "has_more": False, "cursor": None,
            "members": [{"phone_number": "+331", "firstname": "Jane", "called": None, "called_back": None,
                         "sms_sent": None, "sms_received": None}],
            "premium_required": {"error_code": "LICENSE_REQUIRED", "feature": "campaign_stats",
                                 "upgrade_hint": "Go to insim.app > Menu > Get Premium"}}
    api.reply(body)
    res = run("call-campaigns", "detail", "cc1")
    assert res.exit_code == 0
    row = next(line for line in res.output.splitlines() if "+331" in line)
    assert row.split()[-4:] == ["premium"] * 4
    assert "need a premium plan" in res.output and "Get Premium" in res.output
    api.reply(body)
    assert json.loads(run("--json", "call-campaigns", "detail", "cc1").stdout) == body
