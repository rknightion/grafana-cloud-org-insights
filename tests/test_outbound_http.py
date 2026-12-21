"""Credentialed requests stay on their HTTPS origin and read bounded responses.

Real urllib processing runs; only the two network edges are replaced.
"""

from __future__ import annotations

import io
import urllib.error
import urllib.request
from email.message import Message
from urllib.response import addinfourl

import pytest

from bin import alerts, dashboards, probe_regions
from bin import provision as cli
from collector.emit import loki, mimir
from collector.httpclient import ReadOnlyClient
from collector.sources import usage_insights

ORIGIN = "https://origin.example.test"
ELSEWHERE = ("http://elsewhere.example.test/landing", "https://elsewhere.example.test/landing")
OVERSIZE = 64 * 1024 * 1024 + 1


@pytest.fixture
def network(monkeypatch):
    seen: list[str] = []
    reply = {"status": 200, "location": None, "body": b"{}"}

    def edge(_handler, req):
        seen.append(req.full_url)
        headers = Message()
        status, body = reply["status"], reply["body"]
        if not req.full_url.startswith(ORIGIN):
            status, body = 200, b"{}"
        elif reply["location"]:
            headers["Location"] = reply["location"]
        response = addinfourl(io.BytesIO(body), headers, req.full_url, status)
        response.msg = "test response"
        return response

    monkeypatch.setattr(urllib.request.HTTPSHandler, "https_open", edge)
    monkeypatch.setattr(urllib.request.HTTPHandler, "http_open", edge)
    monkeypatch.setattr(urllib.request, "_opener", None)
    monkeypatch.setattr(cli, "GCOM", ORIGIN)
    return seen, reply


def _query(base):
    return usage_insights._query(
        base,
        "synthetic-token",
        'sum(count_over_time({instance_id="123", instance_type="grafana"}[5m]))',
        expected_instance_id="123",
        timeout=5.0,
    )


CALLS = {
    "collector": lambda: ReadOnlyClient(max_attempts=1).get(f"{ORIGIN}/api/x", bearer="t").status,
    "gcom": lambda: cli.Gcom("synthetic-token", dry_run=False).get("/api/x")[0],
    "stack": lambda: cli.Stack(ORIGIN, "synthetic-token", dry_run=False).get("/api/x")[0],
    "usage_insights": lambda: _query(ORIGIN),
}


@pytest.mark.parametrize("location", ELSEWHERE)
@pytest.mark.parametrize("name", CALLS)
def test_redirect_is_reported_not_followed(network, name, location):
    seen, reply = network
    reply.update(status=302, location=location)
    if name == "usage_insights":
        with pytest.raises(urllib.error.HTTPError) as caught:
            CALLS[name]()
        assert caught.value.code == 302
    else:
        assert CALLS[name]() == 302
    assert len(seen) == 1 and seen[0].startswith(ORIGIN), seen


@pytest.mark.parametrize("name", ["collector", "usage_insights"])
def test_oversized_response_is_refused(network, name):
    _seen, reply = network
    reply["body"] = b" " * (OVERSIZE - 2) + b"{}"
    with pytest.raises((RuntimeError, ValueError), match="too large"):
        CALLS[name]()


@pytest.mark.parametrize("kind", ["gcom", "stack"])
def test_provisioner_refuses_oversized_response(network, kind):
    _seen, reply = network
    reply["body"] = b" " * (OVERSIZE - 2) + b"{}"
    client = (
        cli.Gcom("synthetic-token", dry_run=False)
        if kind == "gcom"
        else cli.Stack(ORIGIN, "synthetic-token", dry_run=False)
    )
    status, detail = client.get("/api/x")
    assert status == 0 and "too large" in detail


@pytest.mark.parametrize(
    "call",
    [
        lambda: ReadOnlyClient(max_attempts=1).get("http://origin.example.test/x", bearer="t"),
        lambda: _query("http://origin.example.test"),
    ],
)
def test_plain_http_is_refused_before_sending(network, call):
    seen, _reply = network
    with pytest.raises((RuntimeError, ValueError), match="HTTPS"):
        call()
    assert seen == []


PUBLISHERS = {
    "mimir": (
        lambda: mimir.RemoteWriter(f"{ORIGIN}/api/prom/push", "1", "synthetic-token").push(
            [("gcinsight_stack_info", {"stack": "alpha"}, 1.0)]
        ),
        mimir.RemoteWriteFailed,
    ),
    "loki": (
        lambda: loki.LokiWriter(f"{ORIGIN}/loki/api/v1/push", "1", "synthetic-token").push(
            [({}, {"value": 1})]
        ),
        loki.LokiPushFailed,
    ),
}

SCRIPTS = {
    "alerts": lambda: alerts._api("POST", "/api/x", "synthetic-token", {})[0],
    "dashboards": lambda: dashboards._api("POST", "/api/x", "synthetic-token", {})[0],
    "probe_regions": lambda: probe_regions.call("POST", f"{ORIGIN}/api/x", "synthetic-token", {})[
        0
    ],
}


@pytest.mark.parametrize("name", PUBLISHERS)
def test_publisher_treats_a_redirect_as_a_failed_push(network, name):
    seen, reply = network
    reply.update(status=302, location=ELSEWHERE[1])
    push, failure = PUBLISHERS[name]
    with pytest.raises(failure, match="HTTP 302"):
        push()
    assert len(seen) == 1 and seen[0].startswith(ORIGIN), seen


@pytest.mark.parametrize("name", SCRIPTS)
def test_script_reports_a_redirect_without_following(network, monkeypatch, name):
    seen, reply = network
    reply.update(status=302, location=ELSEWHERE[1])
    monkeypatch.setattr(alerts, "BASE", ORIGIN)
    monkeypatch.setattr(dashboards, "BASE", ORIGIN)
    assert SCRIPTS[name]() == 302
    assert len(seen) == 1 and seen[0].startswith(ORIGIN), seen
