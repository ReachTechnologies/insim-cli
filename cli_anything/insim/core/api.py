"""HTTP client for inSIM API v2."""
from urllib.parse import urlparse

import requests

from cli_anything.insim import __version__

TIMEOUT_SECONDS = 60
LOCAL_HOSTS = ("localhost", "127.0.0.1")


class InsimAPIError(Exception):
    """Error returned by the inSIM API."""
    def __init__(self, message: str, error_code: str = "", status: int = 0, field: str = "", extra: dict | None = None):
        self.error_code = error_code
        self.status = status
        self.field = field
        self.extra = extra or {}
        super().__init__(message)


class InsimAPI:
    """Client for inSIM API v2."""

    def __init__(self, base_url: str, login: str, access_key: str):
        url = urlparse(base_url)
        if not (url.scheme == "https" or (url.scheme == "http" and url.hostname in LOCAL_HOSTS)):
            # The access key travels in every request body: never send it in clear over the network.
            raise InsimAPIError(f"Base URL must use https:// (http:// only for localhost): {base_url}",
                                error_code="INVALID_BASE_URL")
        self.base_url = base_url.rstrip("/")
        self.login = login
        self.access_key = access_key
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "User-Agent": f"insim-cli/{__version__}",
        })

    def post(self, endpoint: str, data: dict | None = None) -> dict:
        """POST to an API v2 endpoint with automatic auth injection."""
        payload = {
            "login": self.login,
            "accessKey": self.access_key,
        }
        if data:
            payload.update(data)

        url = f"{self.base_url}{endpoint}"

        try:
            resp = self.session.post(url, json=payload, timeout=TIMEOUT_SECONDS)
        except requests.exceptions.SSLError as e:
            raise InsimAPIError(
                f"TLS certificate verification failed for {self.base_url}: {e}. "
                "For a self-signed dev server, point REQUESTS_CA_BUNDLE at its CA file.",
                error_code="TLS_ERROR",
            )
        except requests.ConnectionError:
            raise InsimAPIError(f"Cannot connect to {self.base_url}. Is the server running?", error_code="NETWORK_ERROR")
        except requests.Timeout:
            raise InsimAPIError(f"Request timed out after {TIMEOUT_SECONDS} seconds.", error_code="TIMEOUT")

        try:
            body = resp.json()
        except ValueError:
            raise InsimAPIError(f"Invalid response from server (HTTP {resp.status_code})", error_code="INVALID_RESPONSE", status=resp.status_code)

        if not isinstance(body, dict) or not body.get("success", False):
            body = body if isinstance(body, dict) else {}
            extra = {}
            if body.get("error_code") == "LICENSE_REQUIRED":
                extra = {
                    k: body[k] for k in ("subscription_type", "upgrade_url", "upgrade_hint", "feature") if k in body
                }
            # addcontacts: per-contact outcome when nothing could be saved.
            extra.update({k: body[k] for k in ("saved", "failed", "rejected") if k in body})
            if resp.headers.get("Retry-After"):
                extra["retry_after"] = resp.headers["Retry-After"]
            raise InsimAPIError(
                message=body.get("error", "Unknown error"),
                error_code=body.get("error_code", "UNKNOWN"),
                status=resp.status_code,
                field=body.get("field", ""),
                extra=extra,
            )

        return body
