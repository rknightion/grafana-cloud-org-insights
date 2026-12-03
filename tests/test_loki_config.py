"""Contracts for the read-only Loki retention source."""

from __future__ import annotations

import json
import unittest

from collector.sources import loki_config


class Response:
    def __init__(self, status: int, payload: object) -> None:
        self.status = status
        self.body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def json(self) -> object:
        return json.loads(self.body)


class Client:
    def __init__(self, responses: list[Response]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, dict[str, object]]] = []

    def get(self, url: str, **kwargs: object) -> Response:
        self.calls.append((url, kwargs))
        return self.responses.pop(0)


STACK = {
    "slug": "alpha",
    "url": "https://alpha.example",
    "hlInstanceUrl": "https://logs.example",
    "hlInstanceId": "101",
}


class LokiConfigSourceTest(unittest.TestCase):
    def test_reads_the_live_plain_text_yaml_limits_contract(self):
        client = Client(
            [
                Response(
                    200,
                    b"""discover_service_name: []
retention_period: 744h
retention_stream:
  - period: 31d
    priority: 4
    selector: '{service="api"}'
""",
                ),
                Response(200, {"items": []}),
            ]
        )

        limits = loki_config.probe_stack(client, STACK, "cap-token", "reader-token")["limits"]

        self.assertTrue(limits["available"])
        self.assertEqual(
            limits["retention_stream"],
            [
                {
                    "period": "31d",
                    "priority": 4,
                    "selector": '{service="api"}',
                }
            ],
        )
        self.assertEqual(limits["retention_period"], "744h")

    def test_live_yaml_without_stream_overrides_is_still_a_readable_limit(self):
        client = Client(
            [
                Response(200, b"discover_service_name: []\nretention_period: 744h\n"),
                Response(200, {"items": []}),
            ]
        )

        limits = loki_config.probe_stack(client, STACK, "cap", "reader")["limits"]

        self.assertTrue(limits["available"])
        self.assertNotIn("retention_stream", limits)
        self.assertEqual(limits["retention_period"], "744h")

    def test_witnessed_staff_body_shape_yields_the_tenant_default_and_no_stream_list(self):
        # Reduced from the 2026-11-05 staff witness: lookback `0s`, default `31d`, no
        # retention_stream key at all when a tenant has no stream rules.
        client = Client(
            [
                Response(
                    200,
                    b"max_query_lookback: 0s\nmax_query_series: 500\n"
                    b"retention_period: 31d\nvolume_enabled: true\n",
                ),
                Response(200, {"items": []}),
            ]
        )
        limits = loki_config.probe_stack(client, STACK, "cap", "reader")["limits"]
        self.assertEqual(limits["retention_period"], "31d")
        self.assertNotIn("retention_stream", limits)

    def test_duplicate_tenant_default_is_an_invalid_response(self):
        for body in (
            b"retention_period: 31d\nretention_period: 90d\n",
            b"retention_period:\nretention_period: 31d\n",
        ):
            with self.subTest(body=body):
                client = Client([Response(200, body), Response(200, {"items": []})])
                limits = loki_config.probe_stack(client, STACK, "cap", "reader")["limits"]
                self.assertFalse(limits["available"])
                self.assertEqual(limits["state"], loki_config.INVALID_RESPONSE)

    def test_malformed_limits_text_is_not_promoted_to_an_empty_read(self):
        client = Client(
            [
                Response(200, b"this is neither JSON nor a YAML mapping\n"),
                Response(200, {"items": []}),
            ]
        )

        limits = loki_config.probe_stack(client, STACK, "cap", "reader")["limits"]

        self.assertFalse(limits["available"])
        self.assertEqual(limits["state"], loki_config.INVALID_RESPONSE)
        self.assertNotIn("retention_stream", limits)

        client = Client(
            [
                Response(200, b"discover_service_name: [\nretention_period: 744h\n"),
                Response(200, {"items": []}),
            ]
        )
        limits = loki_config.probe_stack(client, STACK, "cap", "reader")["limits"]
        self.assertFalse(limits["available"])
        self.assertEqual(limits["state"], loki_config.INVALID_RESPONSE)

    def test_reads_effective_limits_with_loki_basic_auth_and_change_requests_with_reader(self):
        client = Client(
            [
                Response(
                    200,
                    {
                        "retention_stream": [
                            {"period": "31d", "priority": 4, "selector": '{service="api"}'},
                        ]
                    },
                ),
                Response(200, {"items": []}),
            ]
        )

        out = loki_config.probe_stack(client, STACK, "cap-token", "reader-token")

        self.assertTrue(out["limits"]["available"])
        self.assertEqual(
            out["limits"]["retention_stream"],
            [
                {
                    "period": "31d",
                    "priority": 4,
                    "selector": '{service="api"}',
                }
            ],
        )
        self.assertTrue(out["change_requests"]["available"])
        self.assertEqual(out["change_requests"]["items"], [])
        limits_url, limits_kwargs = client.calls[0]
        self.assertEqual(limits_url, "https://logs.example/config/tenant/v1/limits")
        self.assertEqual(limits_kwargs["basic"], ("101", "cap-token"))
        requests_url, requests_kwargs = client.calls[1]
        self.assertEqual(
            requests_url,
            (
                "https://alpha.example/api/plugins/grafana-dbcfg-app/resources/v1/"
                "lokiconfigretentions"
            ),
        )
        self.assertEqual(requests_kwargs["bearer"], "reader-token")

    def test_change_request_parser_preserves_every_non_shared_spec_field(self):
        client = Client(
            [
                Response(200, {}),
                Response(
                    200,
                    {
                        "items": [
                            {
                                "spec": {
                                    "author": "operator",
                                    "message": "retain longer",
                                    "request_timestamp": "2026-01-01T00:00:00Z",
                                    "limit": {"period": "31d"},
                                    "future_extension": ["keep", "verbatim"],
                                },
                                "status": {
                                    "status": "pending",
                                    "processed_timestamp": None,
                                    "pr_info": {"number": 42},
                                },
                            }
                        ]
                    },
                ),
            ]
        )

        request = loki_config.probe_stack(client, STACK, "cap", "reader")["change_requests"][
            "items"
        ][0]

        self.assertEqual(request["author"], "operator")
        self.assertEqual(request["message"], "retain longer")
        self.assertEqual(request["request_timestamp"], "2026-01-01T00:00:00Z")
        self.assertEqual(request["limit"], {"period": "31d"})
        self.assertEqual(
            request["opaque"],
            {
                "limit": {"period": "31d"},
                "future_extension": ["keep", "verbatim"],
            },
        )
        self.assertEqual(request["status"], "pending")
        self.assertEqual(request["pr_number"], 42)

    def test_non_200_limits_is_unreadable_and_does_not_turn_into_zero_streams(self):
        client = Client([Response(503, {}), Response(200, {"items": []})])

        out = loki_config.probe_stack(client, STACK, "cap", "reader")

        self.assertFalse(out["limits"]["available"])
        self.assertEqual(out["limits"]["state"], loki_config.HTTP_ERROR)
        self.assertNotIn("retention_stream", out["limits"])
        self.assertTrue(out["change_requests"]["available"], "the two reads are independent")

    def test_non_200_request_route_is_unreadable_and_has_no_items_to_publish(self):
        client = Client([Response(200, {"retention_stream": []}), Response(403, {})])

        out = loki_config.probe_stack(client, STACK, "cap", "reader")

        self.assertTrue(out["limits"]["available"])
        self.assertFalse(out["change_requests"]["available"])
        self.assertEqual(out["change_requests"]["state"], loki_config.FORBIDDEN)
        self.assertNotIn("items", out["change_requests"])

    def test_missing_reader_token_only_withholds_change_requests(self):
        client = Client([Response(200, {"retention_stream": []})])

        out = loki_config.probe_stack(client, STACK, "cap", "")

        self.assertTrue(out["limits"]["available"])
        self.assertFalse(out["change_requests"]["available"])
        self.assertEqual(out["change_requests"]["state"], loki_config.NO_CREDENTIAL)
        self.assertEqual(len(client.calls), 1)


class StreamPresenceProbeTest(unittest.TestCase):
    """One bounded `/series` GET per configured retention selector; only a count leaves the source."""

    SELECTOR = '{kind="auditing"}'

    def probe(self, response, selectors=(SELECTOR,)):
        client = Client(
            [
                Response(200, "retention_period: 744h\n".encode()),
                Response(200, {"items": []}),
                response,
            ]
        )
        record = loki_config.probe_stack(
            client, STACK, "cap-token", "reader-token", selectors, now=1_800_000_000
        )
        return client, record

    def test_counts_distinct_streams_with_loki_basic_auth_over_the_window(self):
        client, record = self.probe(
            Response(
                200,
                {
                    "status": "success",
                    "data": [
                        {"kind": "auditing", "service_name": "grafana-audit-log"},
                        {"kind": "auditing", "service_name": "grafana-audit-log", "host": "a"},
                        {"service_name": "grafana-audit-log", "kind": "auditing"},
                    ],
                },
            )
        )
        self.assertEqual(
            record["stream_presence"][self.SELECTOR],
            {
                "available": True,
                "slug": "alpha",
                "state": "ok",
                "streams": 2,
                "window_seconds": 7 * 86400,
            },
        )
        url, kwargs = client.calls[2]
        self.assertEqual(url, "https://logs.example/loki/api/v1/series")
        self.assertEqual(kwargs["basic"], ("101", "cap-token"))
        self.assertEqual(
            kwargs["params"],
            {
                "match[]": self.SELECTOR,
                "start": (1_800_000_000 - 7 * 86400) * 1_000_000_000,
                "end": 1_800_000_000 * 1_000_000_000,
            },
        )
        self.assertEqual(kwargs["headers"]["X-Loki-Disable-Pipeline-Wrappers"], "true")
        self.assertNotIn("grafana-audit-log", json.dumps(record))

    def test_an_empty_series_list_is_a_measured_absence(self):
        _client, record = self.probe(Response(200, {"status": "success", "data": []}))
        self.assertEqual(record["stream_presence"][self.SELECTOR]["streams"], 0)

    def test_anything_but_a_bounded_exact_200_success_is_unavailable(self):
        for response in (
            Response(206, {"status": "success", "data": []}),
            Response(401, {}),
            Response(200, {"status": "error", "data": []}),
            Response(200, {"status": "success", "data": {}}),
            Response(200, {"status": "success", "data": [{}]}),
            Response(200, {"status": "success", "data": [{"kind": 1}]}),
            Response(200, b"not json"),
            Response(200, b" " * (loki_config.MAX_SERIES_BYTES + 1)),
        ):
            with self.subTest(status=response.status, body=response.body[:40]):
                _client, record = self.probe(response)
                probe = record["stream_presence"][self.SELECTOR]
                self.assertFalse(probe["available"])
                self.assertNotIn("streams", probe)

    def test_no_configured_selector_makes_no_series_call(self):
        client = Client(
            [Response(200, "retention_period: 744h\n".encode()), Response(200, {"items": []})]
        )
        record = loki_config.probe_stack(client, STACK, "cap-token", "reader-token")
        self.assertNotIn("stream_presence", record)
        self.assertEqual(len(client.calls), 2)

    def test_missing_loki_endpoint_or_cap_is_unavailable_without_a_call(self):
        for stack, cap in (({**STACK, "hlInstanceUrl": ""}, "cap-token"), (STACK, "")):
            with self.subTest(cap=cap):
                client = Client([Response(200, {"items": []})] * 3)
                record = loki_config.probe_stack(
                    client, stack, cap, "reader-token", (self.SELECTOR,), now=1_800_000_000
                )
                self.assertFalse(record["stream_presence"][self.SELECTOR]["available"])
                self.assertFalse(any("/series" in url for url, _ in client.calls))


if __name__ == "__main__":
    unittest.main()
