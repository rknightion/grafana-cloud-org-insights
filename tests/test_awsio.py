"""The collector's boto3 boundary: typed failures, bounds and the one-importer rule.

These tests replace the boto3 client factory with a botocore-shaped fake, so the real translation,
pagination and size caps run offline. No AWS account, credentials or network.
"""

from __future__ import annotations

import io
import pathlib
import re
import time

import pytest
from botocore.exceptions import EndpointConnectionError, NoCredentialsError

from collector import awsio
from tests import aws_stub

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGION = "eu-west-1"


@pytest.mark.parametrize(
    "code, status, expected",
    [
        ("NoSuchKey", 404, awsio.NotFound),
        ("404", 404, awsio.NotFound),
        ("ParameterNotFound", 400, awsio.NotFound),
        ("PreconditionFailed", 412, awsio.PreconditionFailed),
        ("ConditionalRequestConflict", 409, awsio.PreconditionFailed),
        ("AccessDenied", 403, awsio.AccessDenied),
        ("ExpiredToken", 400, awsio.AccessDenied),
        ("SlowDown", 503, awsio.Unavailable),
        ("InternalError", 500, awsio.Unavailable),
        ("SomethingNew", 400, awsio.Unavailable),
    ],
)
def test_provider_codes_map_to_one_typed_failure(monkeypatch, code, status, expected):
    client = aws_stub.StubClient()
    client.fail("get_object", aws_stub.client_error(code, "GetObject", status))
    aws_stub.install(monkeypatch, client)
    with pytest.raises(expected) as caught:
        awsio.get_object("synthetic-bucket", "key", region=REGION)
    # Provider prose is not carried into logs or caller messages.
    assert "synthetic provider prose" not in str(caught.value)
    assert "key" not in str(caught.value)


def test_missing_credentials_are_an_access_failure_not_absence(monkeypatch):
    client = aws_stub.StubClient()
    client.fail("get_object", NoCredentialsError())
    aws_stub.install(monkeypatch, client)
    with pytest.raises(awsio.AccessDenied):
        awsio.get_object("synthetic-bucket", "key", region=REGION)


def test_transport_failure_is_unavailable(monkeypatch):
    client = aws_stub.StubClient()
    client.fail("get_object", EndpointConnectionError(endpoint_url="https://synthetic.invalid"))
    aws_stub.install(monkeypatch, client)
    with pytest.raises(awsio.Unavailable):
        awsio.get_object("synthetic-bucket", "key", region=REGION)


def test_a_body_over_the_cap_is_refused(monkeypatch):
    client = aws_stub.StubClient()
    client.seed("key", b"x" * 11)
    aws_stub.install(monkeypatch, client)
    with pytest.raises(awsio.ResponseTooLarge):
        awsio.get_object("synthetic-bucket", "key", region=REGION, max_bytes=10)
    assert client.calls[0]["operation"] == "GetObject"


def test_an_expired_deadline_refuses_before_the_provider_is_called(monkeypatch):
    client = aws_stub.StubClient()
    client.seed("key", b"body")
    aws_stub.install(monkeypatch, client)
    with pytest.raises(awsio.DeadlineExceeded):
        awsio.get_object("synthetic-bucket", "key", region=REGION, deadline=time.monotonic() - 1)
    assert client.calls == []


def test_a_slow_provider_is_fenced_by_the_caller_deadline(monkeypatch):
    """The old CLI edge killed its process at the deadline; a synchronous SDK call needs a fence."""
    client = aws_stub.StubClient()

    def slow(**_kwargs):
        time.sleep(0.2)
        return {"Body": io.BytesIO(b"late"), "ETag": '"late"', "ContentLength": 4}

    client.get_object = slow
    aws_stub.install(monkeypatch, client)
    started = time.monotonic()
    with pytest.raises(awsio.DeadlineExceeded):
        awsio.get_object("synthetic-bucket", "key", region=REGION, deadline=started + 0.02)
    assert time.monotonic() - started < 0.15


def test_single_attempt_clients_use_total_attempts_not_retries():
    """`max_attempts` counts retries after the initial request; the observer needs one attempt."""
    single = awsio._make_client("s3", REGION, single_attempt=True)
    normal = awsio._make_client("s3", REGION, single_attempt=False)
    assert single.meta.config.retries["total_max_attempts"] == 1
    assert normal.meta.config.retries["total_max_attempts"] == awsio.MAX_TOTAL_ATTEMPTS


def test_object_round_trip_uses_real_conditional_arguments(monkeypatch):
    client = aws_stub.StubClient()
    aws_stub.install(monkeypatch, client)
    etag = awsio.put_object(
        "synthetic-bucket",
        "key",
        b"body",
        region=REGION,
        content_type="application/json",
        if_none_match="*",
    )
    assert etag is not None
    assert client.calls[0] == {
        "operation": "PutObject",
        "Bucket": "synthetic-bucket",
        "Key": "key",
        "ContentType": "application/json",
        "IfNoneMatch": "*",
    }

    fetched = awsio.get_object("synthetic-bucket", "key", region=REGION, if_match=etag)
    assert fetched.body == b"body"
    assert fetched.etag == etag
    assert fetched.content_length == 4

    head = awsio.head_object("synthetic-bucket", "key", region=REGION)
    assert head["ETag"] == etag
    assert awsio.head_object("synthetic-bucket", "absent", region=REGION) is None


def test_delete_reports_a_lost_race_rather_than_raising(monkeypatch):
    client = aws_stub.StubClient()
    client.seed("key", b"body", etag='"ours"')
    aws_stub.install(monkeypatch, client)
    assert (
        awsio.delete_object("synthetic-bucket", "key", region=REGION, if_match='"other"') is False
    )
    assert awsio.delete_object("synthetic-bucket", "key", region=REGION, if_match='"ours"') is True


def test_list_prefix_returns_full_keys_across_pages(monkeypatch):
    client = aws_stub.StubClient()
    client.list_page_size = 2
    for name in ("scans/t1/a.json", "scans/t1/b.json", "scans/t1/c.json", "other/x.json"):
        client.seed(name, b"{}")
    aws_stub.install(monkeypatch, client)
    assert awsio.list_prefix("synthetic-bucket", "scans/t1/", region=REGION) == [
        "scans/t1/a.json",
        "scans/t1/b.json",
        "scans/t1/c.json",
    ]


def test_ssm_read_is_paginated_and_decrypted(monkeypatch):
    client = aws_stub.StubClient()
    client.ssm_page_size = 10
    client.parameters = [
        {"Name": f"/gcinsight/stack-token/{index}", "Value": "{}"} for index in range(25)
    ]
    aws_stub.install(monkeypatch, client)
    values = awsio.get_parameters_by_path(
        "/gcinsight/stack-token", region=REGION, recursive=True, with_decryption=True
    )
    assert len(values) == 25
    assert [call["operation"] for call in client.calls] == ["GetParametersByPath"] * 3
    assert all(call["WithDecryption"] is True for call in client.calls)


def test_ssm_write_and_delete_never_expose_the_value(monkeypatch):
    client = aws_stub.StubClient()
    aws_stub.install(monkeypatch, client)
    awsio.put_parameter(
        "/gcinsight/stack-token/a",
        '{"token": "private"}',
        region=REGION,
        parameter_type="SecureString",
        overwrite=True,
    )
    assert awsio.delete_parameter("/gcinsight/stack-token/a", region=REGION) is True
    assert [call["operation"] for call in client.calls] == ["PutParameter", "DeleteParameter"]
    assert "private" not in repr(client.calls)


def test_an_unknown_code_is_unavailable_not_a_missing_object(monkeypatch):
    """An unknown code is never silently treated as absence."""
    client = aws_stub.StubClient()
    client.fail("get_object", aws_stub.client_error("SomeNewCode", "GetObject", 400))
    aws_stub.install(monkeypatch, client)
    with pytest.raises(awsio.Unavailable):
        awsio.get_object("synthetic-bucket", "key", region=REGION)


def test_only_awsio_imports_boto3():
    offenders = []
    paths = [
        *sorted((ROOT / "collector").rglob("*.py")),
        ROOT / "scan.py",
        *sorted((ROOT / "bin").glob("*.py")),
    ]
    for path in paths:
        if path.name == "awsio.py":
            continue
        text = path.read_text()
        if re.search(r"^\s*(?:import|from)\s+(?:boto3|botocore)\b", text, re.MULTILINE):
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []


def test_no_runtime_module_starts_an_aws_argv():
    """The image no longer contains the AWS CLI, so no runtime path may build an `aws ...` argv."""
    paths = [
        *sorted((ROOT / "collector").rglob("*.py")),
        ROOT / "scan.py",
        ROOT / "bin" / "provision.py",
    ]
    offenders = [
        str(path.relative_to(ROOT))
        for path in paths
        if re.search(r"""\[\s*["']aws["']""", path.read_text())
    ]
    assert offenders == []
