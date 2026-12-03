"""The collector's only boto3 boundary.

Every S3, SSM and CloudWatch Logs call in the runtime goes through this module, so `import boto3`
appears exactly once in the tree and the rest of the code sees typed outcomes rather than provider
prose. The image installs boto3 with hash verification from `uv.lock`; there is no AWS CLI.

## Why a boundary at all

The previous shape shelled out to `aws` and classified failures by matching stderr text. That is
brittle in a way that only shows up live: a CLI version bump reshapes an error string and a missing
object silently becomes an unreadable one. Here the classification comes from botocore's own
`ClientError` code and HTTP status, and callers keep their domain distinction:

- `NotFound` - the object or parameter is genuinely absent (`NoSuchKey`, `ParameterNotFound`,
  HeadObject's `404`).
- `PreconditionFailed` - a conditional put or delete lost its race (`412`, `409`).
- `AccessDenied` - the identity may not do this, including credential failures.
- `Unavailable` - transport, endpoint, throttle and everything unrecognised. Never absence.

`ResponseTooLarge` and `DeadlineExceeded` are `Unavailable` subclasses so an existing
`except AwsError` still fails closed, while the bounded reader and the observer can tell a cap from a
server error. Exception messages carry the operation, code and status only: never a request body,
an SSM value or a token.

## Timeouts and retries

Clients use a 5s connect timeout and a 20s read timeout. Ordinary calls retry three times; the
outcome observer passes `single_attempt=True` because it owns a wall-clock deadline and must not
spend it inside the SDK's retry loop. `deadline` is a `time.monotonic()` instant: checked before a
call and between body chunks. It fences caller waits; it cannot interrupt a socket read already
blocked inside botocore, which the read timeout bounds instead.

Credentials come from boto3's default chain (the ECS task role in a deployment). Nothing here reads
or logs a credential.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError

CONNECT_TIMEOUT_SECONDS = 5
READ_TIMEOUT_SECONDS = 20
MAX_TOTAL_ATTEMPTS = 3
DEFAULT_MAX_BYTES = 64 * 1024 * 1024
_CHUNK_BYTES = 65536

_NOT_FOUND_CODES = frozenset({"NoSuchKey", "NotFound", "ParameterNotFound", "404"})
_PRECONDITION_CODES = frozenset({"PreconditionFailed", "ConditionalRequestConflict", "412", "409"})
_ACCESS_DENIED_CODES = frozenset(
    {
        "AccessDenied",
        "AccessDeniedException",
        "Forbidden",
        "403",
        "ExpiredToken",
        "ExpiredTokenException",
        "InvalidClientTokenId",
        "UnrecognizedClientException",
        "SignatureDoesNotMatch",
        "InvalidAccessKeyId",
        "AuthFailure",
        "InvalidSignatureException",
        "KMSAccessDenied",
        "KMSAccessDeniedException",
    }
)


class AwsError(RuntimeError):
    """A provider call failed. The message is closed: operation, code and status only."""

    def __init__(
        self, operation: str, *, code: str | None = None, status: int | None = None
    ) -> None:
        self.operation = operation
        self.code = code
        self.status = status
        detail = code or "transport error"
        if status is not None:
            detail = f"{detail}, HTTP {status}"
        super().__init__(f"aws {operation} failed ({detail})")


class NotFound(AwsError):
    """The object or parameter does not exist. The only class that means absence."""


class PreconditionFailed(AwsError):
    """A conditional create, replace or delete lost its race."""


class AccessDenied(AwsError):
    """The identity is not permitted, or its credentials are unusable."""


class Unavailable(AwsError):
    """Transport, throttle, endpoint or an unrecognised provider error."""


class ResponseTooLarge(Unavailable):
    """The bounded reader stopped before a body grew past its cap."""


class DeadlineExceeded(Unavailable):
    """The caller's wall-clock deadline passed before or during the call."""


@dataclass(frozen=True)
class Fetched:
    body: bytes
    etag: str | None = None
    content_length: int | None = None


_CLIENTS: dict[tuple[str, str, bool], Any] = {}
_CLIENTS_LOCK = threading.Lock()


def _make_client(service: str, region: str, *, single_attempt: bool) -> Any:
    # `total_max_attempts` includes the initial request; `max_attempts` would add that many
    # retries on top of it. The observer needs exactly one attempt.
    retries = {
        "mode": "standard",
        "total_max_attempts": 1 if single_attempt else MAX_TOTAL_ATTEMPTS,
    }
    return boto3.session.Session().client(
        service,
        region_name=region,
        config=Config(
            connect_timeout=CONNECT_TIMEOUT_SECONDS,
            read_timeout=READ_TIMEOUT_SECONDS,
            retries=retries,
        ),
    )


def _client(service: str, region: str, *, single_attempt: bool = False) -> Any:
    key = (service, region, single_attempt)
    with _CLIENTS_LOCK:
        client = _CLIENTS.get(key)
        if client is None:
            client = _CLIENTS[key] = _make_client(service, region, single_attempt=single_attempt)
        return client


def _translate(exc: BaseException, operation: str) -> AwsError:
    if isinstance(exc, ClientError):
        response = exc.response or {}
        error = response.get("Error") or {}
        code = str(error.get("Code") or "") or None
        status = (response.get("ResponseMetadata") or {}).get("HTTPStatusCode")
        if code in _NOT_FOUND_CODES:
            return NotFound(operation, code=code, status=status)
        if code in _PRECONDITION_CODES:
            return PreconditionFailed(operation, code=code, status=status)
        if code in _ACCESS_DENIED_CODES:
            return AccessDenied(operation, code=code, status=status)
        return Unavailable(operation, code=code, status=status)
    if isinstance(exc, (NoCredentialsError,)):
        return AccessDenied(operation, code="NoCredentials")
    return Unavailable(operation)


def _invoke(operation: str, method: Any, request: dict[str, Any]) -> Any:
    try:
        return method(**request)
    except (ClientError, BotoCoreError, NoCredentialsError) as exc:
        raise _translate(exc, operation) from None


def _run_bounded(operation: str, work: Any, deadline: float | None) -> Any:
    """Run `work`, fencing the caller's wait at `deadline`.

    botocore has no interrupt for a call already blocked on a socket. A short-lived daemon thread
    lets the caller stop waiting at its deadline; the read timeout (20 s) bounds the abandoned
    worker. The old CLI edge killed and reaped its process, so this is the closest equivalent
    without a subprocess.
    """
    if deadline is None:
        return work()
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise DeadlineExceeded(operation, code="Deadline")
    outcome: dict[str, Any] = {}

    def run() -> None:
        try:
            outcome["value"] = work()
        except BaseException as exc:  # noqa: BLE001 - re-raised on the caller's thread
            outcome["error"] = exc

    worker = threading.Thread(target=run, name=f"awsio-{operation}", daemon=True)
    worker.start()
    worker.join(remaining)
    if worker.is_alive():
        raise DeadlineExceeded(operation, code="Deadline")
    if "error" in outcome:
        raise outcome["error"]
    return outcome["value"]


def _check_deadline(operation: str, deadline: float | None) -> None:
    if deadline is not None and time.monotonic() >= deadline:
        raise DeadlineExceeded(operation, code="Deadline")


def _read_body(body: Any, operation: str, max_bytes: int | None, deadline: float | None) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        _check_deadline(operation, deadline)
        try:
            chunk = body.read(_CHUNK_BYTES)
        except (BotoCoreError, OSError) as exc:
            raise _translate(exc, operation) from None
        if not chunk:
            return b"".join(chunks)
        total += len(chunk)
        if max_bytes is not None and total > max_bytes:
            raise ResponseTooLarge(operation, code="ResponseTooLarge")
        chunks.append(chunk)


def get_object(
    bucket: str,
    key: str,
    *,
    region: str,
    max_bytes: int | None = DEFAULT_MAX_BYTES,
    deadline: float | None = None,
    if_match: str | None = None,
    single_attempt: bool = False,
) -> Fetched:
    """Read one object into memory, refusing a body larger than `max_bytes`."""
    _check_deadline("GetObject", deadline)
    client = _client("s3", region, single_attempt=single_attempt)
    request: dict[str, Any] = {"Bucket": bucket, "Key": key}
    if if_match is not None:
        request["IfMatch"] = if_match

    def work() -> Fetched:
        response = _invoke("GetObject", client.get_object, request)
        body = _read_body(response["Body"], "GetObject", max_bytes, deadline)
        return Fetched(
            body=body, etag=response.get("ETag"), content_length=response.get("ContentLength")
        )

    return _run_bounded("GetObject", work, deadline)


def put_object(
    bucket: str,
    key: str,
    body: bytes | Path,
    *,
    region: str,
    content_type: str | None = None,
    if_none_match: str | None = None,
    if_match: str | None = None,
    server_side_encryption: str | None = None,
    deadline: float | None = None,
    single_attempt: bool = False,
) -> str | None:
    """Write one object. `if_none_match="*"` creates, `if_match` replaces conditionally."""
    _check_deadline("PutObject", deadline)
    client = _client("s3", region, single_attempt=single_attempt)
    request: dict[str, Any] = {"Bucket": bucket, "Key": key}
    if content_type is not None:
        request["ContentType"] = content_type
    if if_none_match is not None:
        request["IfNoneMatch"] = if_none_match
    if if_match is not None:
        request["IfMatch"] = if_match
    if server_side_encryption is not None:
        request["ServerSideEncryption"] = server_side_encryption

    def work() -> Any:
        if isinstance(body, Path):
            with body.open("rb") as handle:
                return _invoke("PutObject", client.put_object, {**request, "Body": handle})
        return _invoke("PutObject", client.put_object, {**request, "Body": body})

    response = _run_bounded("PutObject", work, deadline)
    return response.get("ETag")


def delete_object(
    bucket: str,
    key: str,
    *,
    region: str,
    if_match: str | None = None,
    deadline: float | None = None,
    single_attempt: bool = False,
) -> bool:
    """Delete one object. Returns False when `if_match` no longer holds."""
    _check_deadline("DeleteObject", deadline)
    client = _client("s3", region, single_attempt=single_attempt)
    request: dict[str, Any] = {"Bucket": bucket, "Key": key}
    if if_match is not None:
        request["IfMatch"] = if_match
    try:
        _run_bounded(
            "DeleteObject", lambda: _invoke("DeleteObject", client.delete_object, request), deadline
        )
    except PreconditionFailed:
        return False
    return True


def head_object(
    bucket: str,
    key: str,
    *,
    region: str,
    deadline: float | None = None,
    single_attempt: bool = False,
) -> Mapping[str, Any] | None:
    """Object metadata, or None when the object is absent. Other failures raise."""
    _check_deadline("HeadObject", deadline)
    client = _client("s3", region, single_attempt=single_attempt)
    request = {"Bucket": bucket, "Key": key}
    try:
        return _run_bounded(
            "HeadObject", lambda: _invoke("HeadObject", client.head_object, request), deadline
        )
    except NotFound:
        return None


def list_prefix(
    bucket: str,
    prefix: str,
    *,
    region: str,
    deadline: float | None = None,
    single_attempt: bool = False,
) -> list[str]:
    """Every key under `prefix`, with its full prefix, across all pages."""
    client = _client("s3", region, single_attempt=single_attempt)
    keys: list[str] = []
    token: str | None = None
    while True:
        _check_deadline("ListObjectsV2", deadline)
        request: dict[str, Any] = {"Bucket": bucket, "Prefix": prefix}
        if token is not None:
            request["ContinuationToken"] = token
        page = _run_bounded(
            "ListObjectsV2",
            lambda request=request: _invoke("ListObjectsV2", client.list_objects_v2, request),
            deadline,
        )
        for item in page.get("Contents") or []:
            keys.append(str(item["Key"]))
        if not page.get("IsTruncated"):
            return keys
        token = page.get("NextContinuationToken")
        if not token:
            return keys


def get_parameters_by_path(
    path: str,
    *,
    region: str,
    recursive: bool = True,
    with_decryption: bool = True,
    deadline: float | None = None,
    single_attempt: bool = False,
) -> list[Mapping[str, Any]]:
    """Every SSM parameter under `path`, decrypted, across all pages."""
    client = _client("ssm", region, single_attempt=single_attempt)
    parameters: list[Mapping[str, Any]] = []
    token: str | None = None
    while True:
        _check_deadline("GetParametersByPath", deadline)
        request: dict[str, Any] = {
            "Path": path,
            "Recursive": recursive,
            "WithDecryption": with_decryption,
        }
        if token is not None:
            request["NextToken"] = token
        page = _run_bounded(
            "GetParametersByPath",
            lambda request=request: _invoke(
                "GetParametersByPath", client.get_parameters_by_path, request
            ),
            deadline,
        )
        parameters.extend(page.get("Parameters") or [])
        token = page.get("NextToken")
        if not token:
            return parameters


def put_parameter(
    name: str,
    value: str,
    *,
    region: str,
    parameter_type: str = "SecureString",
    overwrite: bool = False,
    deadline: float | None = None,
    single_attempt: bool = False,
) -> None:
    """Write one SSM parameter. Never logs the value."""
    _check_deadline("PutParameter", deadline)
    client = _client("ssm", region, single_attempt=single_attempt)
    _run_bounded(
        "PutParameter",
        lambda: _invoke(
            "PutParameter",
            client.put_parameter,
            {"Name": name, "Value": value, "Type": parameter_type, "Overwrite": overwrite},
        ),
        deadline,
    )


def delete_parameter(
    name: str, *, region: str, deadline: float | None = None, single_attempt: bool = False
) -> bool:
    """Delete one SSM parameter. Returns False when it was already absent."""
    _check_deadline("DeleteParameter", deadline)
    client = _client("ssm", region, single_attempt=single_attempt)
    try:
        _run_bounded(
            "DeleteParameter",
            lambda: _invoke("DeleteParameter", client.delete_parameter, {"Name": name}),
            deadline,
        )
    except NotFound:
        return False
    return True


def filter_log_events(
    log_group: str,
    *,
    region: str,
    start_ms: int,
    end_ms: int,
    filter_pattern: str,
    limit: int,
    next_token: str | None = None,
    deadline: float | None = None,
    single_attempt: bool = True,
) -> Mapping[str, Any]:
    """One page of CloudWatch Logs events. Pagination and caps belong to the caller."""
    _check_deadline("FilterLogEvents", deadline)
    client = _client("logs", region, single_attempt=single_attempt)
    request: dict[str, Any] = {
        "logGroupName": log_group,
        "startTime": start_ms,
        "endTime": end_ms,
        "filterPattern": filter_pattern,
        "limit": limit,
    }
    if next_token is not None:
        request["nextToken"] = next_token
    return _run_bounded(
        "FilterLogEvents",
        lambda: _invoke("FilterLogEvents", client.filter_log_events, request),
        deadline,
    )
