"""Test fixtures. Every test runs against a fake API: no network, no real credentials."""
import json
import socket

import pytest
import requests
from click.testing import CliRunner

from cli_anything.insim.core import auth as auth_mod
from cli_anything.insim.insim_cli import cli


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """Block real sockets, use dummy env credentials and a temp credentials file."""
    def no_network(*args, **kwargs):
        raise RuntimeError("Tests must not open network connections")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setenv("INSIM_LOGIN", "test-login")
    monkeypatch.setenv("INSIM_ACCESS_KEY", "test-key")
    monkeypatch.delenv("INSIM_BASE_URL", raising=False)
    monkeypatch.setattr(auth_mod, "CREDENTIALS_DIR", tmp_path / ".insim")
    monkeypatch.setattr(auth_mod, "CREDENTIALS_FILE", tmp_path / ".insim" / "credentials.json")


class FakeResponse:
    def __init__(self, body, status=200, headers=None):
        self.body = body
        self.status_code = status
        self.headers = headers or {}

    def json(self):
        if isinstance(self.body, str):
            raise ValueError("not JSON")
        return self.body


class FakeAPI:
    """Replaces requests.Session.post; records each call and replays queued responses."""

    def __init__(self):
        self.calls = []
        self.responses = []

    def reply(self, body=None, status=200, headers=None):
        self.responses.append(FakeResponse({"success": True} if body is None else body, status, headers))
        return self

    def __call__(self, session, url, **kwargs):
        self.calls.append({"url": url, "json": kwargs.get("json"), "kwargs": kwargs, "headers": dict(session.headers)})
        response = self.responses.pop(0) if self.responses else FakeResponse({"success": True})
        if isinstance(response, Exception):
            raise response
        return response

    @property
    def last(self):
        """Payload of the last call, without the auth fields."""
        payload = dict(self.calls[-1]["json"])
        payload.pop("login")
        payload.pop("accessKey")
        return payload

    @property
    def endpoint(self):
        return self.calls[-1]["url"].split("insim.app", 1)[1]


@pytest.fixture
def api(monkeypatch):
    fake = FakeAPI()
    monkeypatch.setattr(requests.Session, "post", lambda session, url, **kwargs: fake(session, url, **kwargs))
    return fake


@pytest.fixture
def run():
    """Invoke the CLI like a shell would (stdin is not a TTY)."""
    runner = CliRunner()

    def invoke(*args, input=None):
        return runner.invoke(cli, list(args), obj={}, input=input)

    return invoke


@pytest.fixture
def write_file(tmp_path):
    def write(name, content):
        path = tmp_path / name
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        return str(path)

    return write
