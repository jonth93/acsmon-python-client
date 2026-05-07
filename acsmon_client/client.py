"""ACS Monitor — Python API client.

Thin wrapper around `requests`. Compatible with Python 3.9+.

Example:
    from acsmon_client import AcsMonitorClient

    api = AcsMonitorClient("https://monitoring.example.com")
    api.login("api@example.com", "secret")
    for device in api.devices():
        print(device["name"], device["status"])
"""

from __future__ import annotations

from typing import Any, Iterable, Optional

import requests


class AcsMonApiError(RuntimeError):
    """Non-2xx response from the API."""

    def __init__(self, message: str, status: int, body: Any | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.body = body


class AcsMonitorClient:
    def __init__(
        self,
        base_url: str,
        token: Optional[str] = None,
        *,
        timeout_seconds: float = 30.0,
        verify_tls: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/api/v1"
        self.token = token
        self.timeout = timeout_seconds
        self._session = requests.Session()
        self._session.verify = verify_tls
        self._session.headers.update({"Accept": "application/json"})

    # ── Auth ──────────────────────────────────────────────────────────

    def login(self, email: str, password: str) -> str:
        body = self._request("POST", "/auth/login", json={"email": email, "password": password})
        token = body.get("token")
        if not token:
            raise AcsMonApiError("Login response missing token", status=200, body=body)
        self.token = token
        return token

    def logout(self) -> None:
        self._request("POST", "/auth/logout")
        self.token = None

    # ── Devices ───────────────────────────────────────────────────────

    def devices(self, **query: Any) -> Iterable[dict]:
        yield from self._paginated("/devices", **query)

    def device(self, device_id: int) -> dict:
        return self._request("GET", f"/devices/{device_id}")

    def poll_device(self, device_id: int) -> dict:
        return self._request("POST", f"/devices/{device_id}/poll")

    def device_metrics(self, device_id: int, **query: Any) -> dict:
        return self._request("GET", f"/devices/{device_id}/metrics", params=query)

    def device_alerts(self, device_id: int, **query: Any) -> dict:
        return self._request("GET", f"/devices/{device_id}/alerts", params=query)

    # ── Monitors ──────────────────────────────────────────────────────

    def monitors(self, **query: Any) -> Iterable[dict]:
        yield from self._paginated("/monitors", **query)

    def monitor(self, monitor_id: int) -> dict:
        return self._request("GET", f"/monitors/{monitor_id}")

    def create_monitor(self, payload: dict) -> dict:
        return self._request("POST", "/monitors", json=payload)

    def check_monitor(self, monitor_id: int) -> dict:
        return self._request("POST", f"/monitors/{monitor_id}/check")

    def monitor_results(self, monitor_id: int, **query: Any) -> dict:
        return self._request("GET", f"/monitors/{monitor_id}/results", params=query)

    def monitor_uptime(self, monitor_id: int, **query: Any) -> dict:
        return self._request("GET", f"/monitors/{monitor_id}/uptime", params=query)

    # ── Alerts ────────────────────────────────────────────────────────

    def alert_events(self, **query: Any) -> Iterable[dict]:
        yield from self._paginated("/alert-events", **query)

    def acknowledge_alert_event(self, event_id: int, note: Optional[str] = None) -> dict:
        return self._request("POST", f"/alert-events/{event_id}/acknowledge",
                             json={"note": note} if note else {})

    def resolve_alert_event(self, event_id: int, note: Optional[str] = None) -> dict:
        return self._request("POST", f"/alert-events/{event_id}/resolve",
                             json={"note": note} if note else {})

    # ── System ────────────────────────────────────────────────────────

    def system_health(self) -> dict:
        return self._request("GET", "/system/health")

    # ── Internals ─────────────────────────────────────────────────────

    def _paginated(self, path: str, **query: Any) -> Iterable[dict]:
        page = int(query.pop("page", 1))
        while True:
            payload = self._request("GET", path, params={**query, "page": page})
            rows = payload.get("data", payload) if isinstance(payload, dict) else payload
            if not isinstance(rows, list):
                return
            for row in rows:
                yield row
            if not (isinstance(payload, dict) and payload.get("next_page_url")):
                return
            page += 1

    def _request(self, method: str, path: str, *, json: dict | None = None, params: dict | None = None) -> Any:
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        try:
            response = self._session.request(
                method,
                self.base_url + path,
                json=json,
                params=params,
                headers=headers,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise AcsMonApiError(f"{method} {path} network error: {exc}", status=0) from exc

        try:
            decoded = response.json() if response.text else None
        except ValueError:
            decoded = None

        if not response.ok:
            message = (decoded or {}).get("message") if isinstance(decoded, dict) else response.text
            raise AcsMonApiError(
                f"{method} {path} → HTTP {response.status_code}: {message or response.reason}",
                status=response.status_code,
                body=decoded,
            )

        return decoded if decoded is not None else {}
