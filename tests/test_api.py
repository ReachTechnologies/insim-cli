"""HTTP client, credentials, version and global CLI behaviour."""
import json
import os
import re
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from cli_anything.insim import __version__
from cli_anything.insim.core import auth as auth_mod
from cli_anything.insim.core.api import InsimAPI, InsimAPIError


def client():
    return InsimAPI("https://www.insim.app", "test-login", "test-key")


def test_tls_verification_is_not_disabled(api):
    client().post("/api/v2/account")
    assert api.calls[0]["kwargs"].get("verify", True) is True
    assert api.calls[0]["json"] == {"login": "test-login", "accessKey": "test-key"}


def test_user_agent_uses_package_version(api):
    client().post("/api/v2/account")
    assert api.calls[0]["headers"]["User-Agent"] == f"insim-cli/{__version__}"


def test_version_strings_are_consistent(run):
    setup_py = (Path(__file__).parent.parent / "setup.py").read_text()
    assert re.search(r'version="([^"]+)"', setup_py).group(1) == __version__
    assert run("--version").output.strip().endswith(__version__)


@pytest.mark.parametrize("exc, code, text", [
    (requests.exceptions.SSLError("bad cert"), "TLS_ERROR", "certificate"),
    (requests.ConnectionError("down"), "NETWORK_ERROR", "Cannot connect"),
    (requests.Timeout("slow"), "TIMEOUT", "60 seconds"),
])
def test_transport_errors(api, exc, code, text):
    api.responses.append(exc)
    with pytest.raises(InsimAPIError) as err:
        client().post("/api/v2/account")
    assert err.value.error_code == code
    assert text in str(err.value)


def test_non_json_response(api):
    api.reply("<html>", status=502)
    with pytest.raises(InsimAPIError) as err:
        client().post("/api/v2/account")
    assert err.value.error_code == "INVALID_RESPONSE"
    assert err.value.status == 502


def test_license_and_rate_limit_details_are_kept(api):
    api.reply({"success": False, "error": "Premium", "error_code": "LICENSE_REQUIRED",
               "upgrade_url": "https://x", "upgrade_hint": "Upgrade in the app", "feature": "sms_api"},
              status=403, headers={"Retry-After": "30"})
    with pytest.raises(InsimAPIError) as err:
        client().post("/api/v2/sendsms")
    assert err.value.extra == {"upgrade_url": "https://x", "upgrade_hint": "Upgrade in the app",
                               "feature": "sms_api", "retry_after": "30"}


def test_credentials_file_is_owner_only(monkeypatch):
    monkeypatch.delenv("INSIM_LOGIN")
    auth_mod.save_credentials("me", "secret", "https://www.insim.app")
    assert stat.S_IMODE(os.stat(auth_mod.CREDENTIALS_FILE).st_mode) == 0o600
    assert auth_mod.load_credentials()["login"] == "me"


def test_env_credentials_win_over_file():
    auth_mod.save_credentials("file-login", "file-key")
    assert auth_mod.load_credentials() == {"login": "test-login", "accessKey": "test-key"}


def test_env_base_url_wins_over_stored_url(monkeypatch):
    monkeypatch.delenv("INSIM_LOGIN")
    auth_mod.save_credentials("me", "secret", "https://old.example")
    monkeypatch.setenv("INSIM_BASE_URL", "https://new.example")
    assert auth_mod.require_auth().base_url == "https://new.example"


def test_errors_are_json_in_json_mode(api, run):
    api.reply({"success": False, "error": "Not found", "error_code": "NOT_FOUND", "field": "id_contact"}, status=404)
    res = run("--json", "contacts", "detail", "abc")
    assert res.exit_code == 1
    assert json.loads(res.stdout) == {"success": False, "error": "Not found", "error_code": "NOT_FOUND",
                                      "field": "id_contact"}


def test_errors_are_text_without_json(api, run):
    api.reply({"success": False, "error": "Not found", "error_code": "NOT_FOUND"}, status=404)
    res = run("contacts", "detail", "abc")
    assert res.exit_code == 1
    assert res.stdout == ""
    assert "Error [NOT_FOUND]: Not found" in res.stderr


def test_not_logged_in_is_json_in_json_mode(monkeypatch, run):
    monkeypatch.delenv("INSIM_LOGIN")
    res = run("--json", "whoami")
    assert res.exit_code == 1
    assert json.loads(res.stdout)["error_code"] == "NOT_AUTHENTICATED"


def test_logout_json(run):
    res = run("--json", "logout")
    assert json.loads(res.stdout) == {"success": True, "credentials_removed": False}


def test_login_hides_the_key(api, run, monkeypatch):
    monkeypatch.delenv("INSIM_LOGIN")
    res = run("login", "me@example.com", input="typed-secret\n")
    assert res.exit_code == 0
    assert "typed-secret" not in res.output
    assert api.calls[0]["json"]["accessKey"] == "typed-secret"


def test_repl_help_does_not_crash(monkeypatch, run):
    lines = iter(["help", "exit"])
    fake_session = SimpleNamespace(prompt=lambda *a, **k: next(lines))
    import prompt_toolkit
    monkeypatch.setattr(prompt_toolkit, "PromptSession", lambda **k: fake_session)
    res = run()
    assert res.exit_code == 0, res.output
    assert "Commands:" in res.output
    assert "Bye!" in res.output


@pytest.mark.parametrize("url", ["http://www.insim.app", "ftp://www.insim.app", "www.insim.app"])
def test_base_url_must_be_https(url):
    with pytest.raises(InsimAPIError) as err:
        InsimAPI(url, "l", "k")
    assert err.value.error_code == "INVALID_BASE_URL"


@pytest.mark.parametrize("url", ["https://prep.insim.app", "http://localhost:3008", "http://127.0.0.1"])
def test_base_url_allowed(url):
    assert InsimAPI(url, "l", "k").base_url == url


def test_http_base_url_is_refused_before_any_call(api, run, monkeypatch):
    monkeypatch.setenv("INSIM_BASE_URL", "http://prep.insim.app")
    res = run("--json", "contacts", "list")
    assert res.exit_code == 1 and json.loads(res.stdout)["error_code"] == "INVALID_BASE_URL"
    assert api.calls == []


@pytest.mark.parametrize("content", [{"login": "me"}, {"accessKey": "k"}, {}, ["not", "a", "dict"]])
def test_incomplete_credentials_file_is_not_authenticated(monkeypatch, run, content):
    monkeypatch.delenv("INSIM_LOGIN")
    auth_mod.CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
    auth_mod.CREDENTIALS_FILE.write_text(json.dumps(content))
    res = run("--json", "whoami")
    assert res.exit_code == 1
    assert json.loads(res.stdout)["error_code"] == "NOT_AUTHENTICATED"
