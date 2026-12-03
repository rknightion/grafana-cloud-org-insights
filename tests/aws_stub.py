"""A boto3-shaped fake for the collector's one AWS boundary.

The collector talks to S3, SSM and CloudWatch Logs only through `collector.awsio`, so a test replaces
the boto3 *client factory* - the third-party edge - and leaves the real error mapping, pagination and
size caps under test. Responses and failures use botocore's own `ClientError` shape, so a code such as
`NoSuchKey`, `PreconditionFailed`, `AccessDenied` or `SlowDown` exercises the same branch a live
service would.

Nothing here reaches the network or needs credentials.
"""

from __future__ import annotations

import io
from typing import Any

from botocore.exceptions import ClientError

DEFAULT_BUCKET = "synthetic-bucket"


def client_error(
    code: str,
    operation: str = "GetObject",
    status: int = 400,
    message: str = "synthetic provider prose",
) -> ClientError:
    """A provider error. The message is deliberately private-looking: nothing may leak it."""
    return ClientError(
        {
            "Error": {"Code": code, "Message": message},
            "ResponseMetadata": {"HTTPStatusCode": status},
        },
        operation,
    )


def _directive_error(directive: Any, operation: str) -> BaseException:
    if isinstance(directive, BaseException):
        return directive
    code = str(directive)
    status = {
        "AccessDenied": 403,
        "NoSuchKey": 404,
        "NotFound": 404,
        "404": 404,
        "PreconditionFailed": 412,
        "ConditionalRequestConflict": 409,
        "SlowDown": 503,
        "ExpiredToken": 400,
    }.get(code, 400)
    return client_error(code, operation, status)


class StubClient:
    """One object serves the s3, ssm and logs service names the collector asks for."""

    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], dict[str, Any]] = {}
        self.gets: dict[tuple[str, str], list[Any]] = {}
        self.heads: dict[tuple[str, str], list[Any]] = {}
        self.puts: dict[tuple[str, str], list[Any]] = {}
        self.pages: list[Any] = []
        self.parameters: list[dict[str, Any]] = []
        self.ssm_pages: list[Any] | None = None
        self.failures: dict[str, list[BaseException]] = {}
        self.calls: list[dict[str, Any]] = []
        self.requests: list[dict[str, Any]] = []
        self.list_page_size: int | None = None
        self.ssm_page_size = 10
        self._etag = 0

    # -- configuration -------------------------------------------------------------------------

    def seed(
        self, key: str, body: bytes | str, *, etag: str | None = None, bucket: str = DEFAULT_BUCKET
    ) -> None:
        data = body.encode() if isinstance(body, str) else body
        self.objects[(bucket, key)] = {"raw": data, "etag": etag or self.next_etag()}

    def object_body(self, key: str, bucket: str = DEFAULT_BUCKET) -> bytes:
        return self.objects[(bucket, key)]["raw"]

    def next_etag(self) -> str:
        self._etag += 1
        return f'"etag{self._etag}"'

    def fail(self, method: str, error: BaseException) -> None:
        self.failures.setdefault(method, []).append(error)

    def _raise_planned(self, method: str) -> None:
        queued = self.failures.get(method)
        if queued:
            raise queued.pop(0)

    def _take(self, table: dict, bucket: str, key: str) -> Any | None:
        queued = table.get((bucket, key))
        return queued.pop(0) if queued else None

    def _record(self, operation: str, **kwargs: Any) -> None:
        self.calls.append(
            {
                "operation": operation,
                **{k: v for k, v in kwargs.items() if v is not None and k != "Body"},
            }
        )

    # -- S3 ------------------------------------------------------------------------------------

    def get_object(self, *, Bucket: str, Key: str, IfMatch: str | None = None, **_kw: Any):
        self._record("GetObject", Bucket=Bucket, Key=Key, IfMatch=IfMatch)
        self._raise_planned("get_object")
        directive = self._take(self.gets, Bucket, Key)
        if directive is not None and directive != "present":
            raise _directive_error(directive, "GetObject")
        held = self.objects.get((Bucket, Key))
        if held is None:
            raise client_error("NoSuchKey", "GetObject", 404)
        if IfMatch is not None and IfMatch != held["etag"]:
            raise client_error("PreconditionFailed", "GetObject", 412)
        return {
            "Body": io.BytesIO(held["raw"]),
            "ETag": held["etag"],
            "ContentLength": len(held["raw"]),
        }

    def head_object(self, *, Bucket: str, Key: str, **_kw: Any):
        self._record("HeadObject", Bucket=Bucket, Key=Key)
        self._raise_planned("head_object")
        directive = self._take(self.heads, Bucket, Key)
        if directive is not None and directive != "present":
            raise _directive_error(directive, "HeadObject")
        held = self.objects.get((Bucket, Key))
        if held is None:
            raise client_error("404", "HeadObject", 404)
        return {"ETag": held["etag"], "ContentLength": len(held["raw"])}

    def put_object(
        self,
        *,
        Bucket: str,
        Key: str,
        Body: Any,
        ContentType: str | None = None,
        IfNoneMatch: str | None = None,
        IfMatch: str | None = None,
        ServerSideEncryption: str | None = None,
        **_kw: Any,
    ):
        self._record(
            "PutObject",
            Bucket=Bucket,
            Key=Key,
            ContentType=ContentType,
            IfNoneMatch=IfNoneMatch,
            IfMatch=IfMatch,
            ServerSideEncryption=ServerSideEncryption,
        )
        self._raise_planned("put_object")
        data = Body.read() if hasattr(Body, "read") else Body
        if isinstance(data, str):
            data = data.encode()
        directive = self._take(self.puts, Bucket, Key)
        if isinstance(directive, dict):
            replacement = directive["replace"]
            self.seed(
                Key,
                replacement["raw"],
                etag=replacement.get("etag", self.next_etag()),
                bucket=Bucket,
            )
            raise client_error("PreconditionFailed", "PutObject", 412)
        if directive is not None:
            raise _directive_error(directive, "PutObject")
        held = self.objects.get((Bucket, Key))
        if IfNoneMatch == "*" and held is not None:
            raise client_error("PreconditionFailed", "PutObject", 412)
        if IfMatch is not None and (held is None or held["etag"] != IfMatch):
            raise client_error("PreconditionFailed", "PutObject", 412)
        etag = self.next_etag()
        self.objects[(Bucket, Key)] = {"raw": data, "etag": etag}
        return {"ETag": etag}

    def delete_object(self, *, Bucket: str, Key: str, IfMatch: str | None = None, **_kw: Any):
        self._record("DeleteObject", Bucket=Bucket, Key=Key, IfMatch=IfMatch)
        self._raise_planned("delete_object")
        held = self.objects.get((Bucket, Key))
        if IfMatch is not None and (held is None or held["etag"] != IfMatch):
            raise client_error("PreconditionFailed", "DeleteObject", 412)
        self.objects.pop((Bucket, Key), None)
        return {}

    def list_objects_v2(
        self, *, Bucket: str, Prefix: str, ContinuationToken: str | None = None, **_kw: Any
    ):
        self._record(
            "ListObjectsV2", Bucket=Bucket, Prefix=Prefix, ContinuationToken=ContinuationToken
        )
        self._raise_planned("list_objects_v2")
        keys = sorted(
            key for (bucket, key) in self.objects if bucket == Bucket and key.startswith(Prefix)
        )
        start = int(ContinuationToken or 0)
        size = self.list_page_size or len(keys) or 1
        page = keys[start : start + size]
        truncated = start + size < len(keys)
        result: dict[str, Any] = {
            "Contents": [{"Key": key} for key in page],
            "IsTruncated": truncated,
        }
        if truncated:
            result["NextContinuationToken"] = str(start + size)
        return result

    # -- SSM -----------------------------------------------------------------------------------

    def get_parameters_by_path(
        self,
        *,
        Path: str,
        Recursive: bool = True,
        WithDecryption: bool = True,
        NextToken: str | None = None,
        **_kw: Any,
    ):
        self._record(
            "GetParametersByPath",
            Path=Path,
            Recursive=Recursive,
            WithDecryption=WithDecryption,
            NextToken=NextToken,
        )
        self._raise_planned("get_parameters_by_path")
        if self.ssm_pages is not None:
            page = self.ssm_pages.pop(0)
            if isinstance(page, BaseException):
                raise page
            return page
        start = int(NextToken or 0)
        selected = self.parameters[start : start + self.ssm_page_size]
        result: dict[str, Any] = {"Parameters": selected}
        if start + self.ssm_page_size < len(self.parameters):
            result["NextToken"] = str(start + self.ssm_page_size)
        return result

    def put_parameter(
        self,
        *,
        Name: str,
        Value: str,
        Type: str = "SecureString",
        Overwrite: bool = False,
        **_kw: Any,
    ):
        self._record("PutParameter", Name=Name, Type=Type, Overwrite=Overwrite)
        self._raise_planned("put_parameter")
        return {"Version": 1}

    def delete_parameter(self, *, Name: str, **_kw: Any):
        self._record("DeleteParameter", Name=Name)
        self._raise_planned("delete_parameter")
        return {}

    # -- CloudWatch Logs -----------------------------------------------------------------------

    def filter_log_events(
        self,
        *,
        logGroupName: str,
        startTime: int,
        endTime: int,
        filterPattern: str,
        limit: int,
        nextToken: str | None = None,
        **_kw: Any,
    ):
        request = {
            "logGroupName": logGroupName,
            "startTime": startTime,
            "endTime": endTime,
            "filterPattern": filterPattern,
            "limit": limit,
        }
        if nextToken is not None:
            request["nextToken"] = nextToken
        self.requests.append(request)
        self._record("FilterLogEvents", **request)
        self._raise_planned("filter_log_events")
        if not self.pages:
            return {"events": []}
        page = self.pages.pop(0)
        if isinstance(page, BaseException):
            raise page
        return page


def install(monkeypatch, client: StubClient) -> StubClient:
    """Point `collector.awsio` at a fake boto3 client, bypassing the client cache."""
    from collector import awsio

    monkeypatch.setattr(awsio, "_CLIENTS", {})
    monkeypatch.setattr(awsio, "_make_client", lambda service, region, *, single_attempt: client)
    return client
