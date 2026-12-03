"""The stored AI history boundary rejects identity detail and never revives a failed read."""

import copy
import datetime as dt
import json

import pytest
from botocore.exceptions import EndpointConnectionError

from collector.emit import ai_history
from tests import aws_stub

NOW = dt.datetime(2026, 10, 14, 12, tzinfo=dt.timezone.utc)
STACKS = [{"id": 1, "slug": "synthetic-one"}]


def observation(**changes):
    result = {
        "available": True,
        "source": "billing_observation",
        "query_time": NOW.isoformat(),
        "captured_month": "2026-10",
        "period_status": "observed_mtd",
        "personal_allowance": 40_000_000,
        "system_allowance": 500_000_000,
        "org": {
            "users": 1,
            "service_users": 0,
            "user_tokens": 50_000_000,
            "service_tokens": 0,
            "user_excess": 10_000_000,
            "users_over_allowance": 1,
            "system_excess": 0,
            "billed_overage": None,
        },
        "stacks": {
            "1": {
                "users": 1,
                "service_users": 0,
                "user_tokens": 50_000_000,
                "service_tokens": 0,
                "user_excess": 10_000_000,
                "billed_overage": None,
            }
        },
    }
    result.update(changes)
    return result


class S3:
    """Seed a history object and the failure a test needs, through the shared AWS stub."""

    def __init__(self, monkeypatch, state=None, *, etag='"abc123"', failure=None):
        self.fake = aws_stub.StubClient()
        if state is not None:
            self.fake.seed(ai_history.KEY, json.dumps(state), etag=etag)
        if failure is not None:
            self.fake.fail(*failure)
        aws_stub.install(monkeypatch, self.fake)

    @property
    def calls(self):
        return self.fake.calls

    def operation(self, name):
        return [call for call in self.calls if call["operation"] == name]


def test_sources_are_separate_and_departed_stack_rows_are_removed():
    previous = observation(source="bi_one_time", query_time="2026-10-13T12:00:00+00:00")
    previous["stacks"]["2"] = copy.deepcopy(previous["stacks"]["1"])
    rows = ai_history.merge([previous], observation(), STACKS, now=NOW)
    assert len(rows) == 2
    assert {row["source"] for row in rows} == {"billing_observation", "bi_one_time"}
    assert all(set(row["stacks"]) == {"1"} for row in rows)
    assert all(row["org"]["user_tokens"] == 50_000_000 for row in rows)


def test_duplicate_source_month_and_unknown_identity_fields_fail_closed():
    with pytest.raises(ai_history.HistoryError, match="invalid_history"):
        ai_history.merge([observation(), observation()], observation(), STACKS, now=NOW)
    bad = observation()
    bad["org"]["email"] = "private@example.invalid"
    with pytest.raises(ai_history.HistoryError, match="invalid_snapshot") as error:
        ai_history.merge([], bad, STACKS, now=NOW)
    assert "private" not in str(error.value)
    with pytest.raises(ai_history.HistoryError):
        ai_history.merge([], observation(captured_month="2026-09"), STACKS, now=NOW)


def test_rollover_cannot_update_accepted_history_or_write_s3(monkeypatch):
    old = observation()
    rollover = observation(
        query_time="2026-11-01T00:30:00Z",
        captured_month="2026-11",
        period_status="rollover_unverified",
    )
    store = S3(monkeypatch, {"schema_version": 1, "history": [old]})
    rows = ai_history.update(
        rollover,
        STACKS,
        bucket="synthetic-bucket",
        now=dt.datetime(2026, 11, 1, 1, tzinfo=dt.timezone.utc),
    )
    assert rows == [old]
    assert store.operation("PutObject") == []


def test_read_failure_is_not_empty_and_cas_failure_preserves_previous(monkeypatch):
    store = S3(
        monkeypatch,
        failure=("head_object", aws_stub.client_error("AccessDenied", "HeadObject", 403)),
    )
    with pytest.raises(ai_history.HistoryError, match="read_failed"):
        ai_history.update(observation(), STACKS, bucket="synthetic-bucket", now=NOW)
    assert len(store.calls) == 1
    store = S3(monkeypatch, {"schema_version": 1, "history": []})
    store.fake.fail("put_object", aws_stub.client_error("AccessDenied", "PutObject", 403))
    with pytest.raises(ai_history.HistoryError, match="write_failed") as error:
        ai_history.update(observation(), STACKS, bucket="synthetic-bucket", now=NOW)
    assert "synthetic provider prose" not in str(error.value)
    assert store.operation("PutObject")[0]["IfMatch"] == '"abc123"'
    assert json.loads(store.fake.object_body(ai_history.KEY))["history"] == []


def test_new_state_is_conditional_and_dry_run_has_no_put(monkeypatch):
    store = S3(monkeypatch)
    assert ai_history.update(observation(), STACKS, bucket="synthetic-bucket", now=NOW) == [
        observation()
    ]
    put = store.operation("PutObject")[0]
    assert put["IfNoneMatch"] == "*"
    assert put["ServerSideEncryption"] == "AES256"
    store = S3(monkeypatch)
    ai_history.update(observation(), STACKS, bucket="synthetic-bucket", now=NOW, dry_run=True)
    assert store.operation("PutObject") == []


def test_future_nonfinite_oversize_and_missing_estate_refuse(monkeypatch):
    bad = observation()
    bad["org"]["user_excess"] = float("nan")
    huge = observation()
    huge["org"]["user_tokens"] = 10**1000
    for candidate in (
        bad,
        huge,
        observation(source=[]),
        observation(query_time="2026-10-14T12:06:00Z"),
    ):
        with pytest.raises(ai_history.HistoryError):
            ai_history.merge([], candidate, STACKS, now=NOW)
    with pytest.raises(ai_history.HistoryError, match="empty_inventory"):
        ai_history.merge([], observation(), [], now=NOW)
    S3(monkeypatch, {"schema_version": 1, "history": [observation() for _ in range(27)]})
    with pytest.raises(ai_history.HistoryError):
        ai_history.load(bucket="synthetic-bucket", now=NOW)


def test_history_retains_only_thirteen_months_without_summing_observations():
    previous = []
    for year, month in [(2025, month) for month in range(9, 13)] + [
        (2026, month) for month in range(1, 10)
    ]:
        previous.append(
            observation(
                query_time=f"{year}-{month:02d}-14T12:00:00Z", captured_month=f"{year}-{month:02d}"
            )
        )
    rows = ai_history.merge(previous, observation(), STACKS, now=NOW)
    assert len(rows) == 13
    assert rows[0]["captured_month"] == "2025-10"
    assert rows[-1]["org"]["user_tokens"] == 50_000_000
    bad = observation()
    bad["stacks"] = {str(i): copy.deepcopy(bad["stacks"]["1"]) for i in range(1, 20_001)}
    with pytest.raises(ai_history.HistoryError):
        ai_history.merge([], bad, STACKS, now=NOW)


def test_timeout_and_malformed_read_are_generic_and_never_put(monkeypatch):
    store = S3(monkeypatch)
    store.fake.fail(
        "head_object", EndpointConnectionError(endpoint_url="https://synthetic.invalid")
    )
    with pytest.raises(ai_history.HistoryError, match="read_failed"):
        ai_history.load(bucket="synthetic-bucket", now=NOW)
    S3(monkeypatch, {"schema_version": 1, "history": [], "email": "private@example.invalid"})
    with pytest.raises(ai_history.HistoryError, match="invalid_history"):
        ai_history.load(bucket="synthetic-bucket", now=NOW)
