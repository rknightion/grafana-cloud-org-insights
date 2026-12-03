"""Default-off bounded T2 labelling input, private S3 hydration only (schema v1).

Mimir uses cardinality/label_names then capped, prioritized label_values reads:
head counts, per-label series populations and numeric per-metric sizes. Values
and metric names are transient; no 24h values are mixed into that head window.
Cross-signal value-set comparisons remain missing, not clean zeros.
The other three signals use existing 24h names/values reads. Their undocumented
server completeness remains partial/truncated even below the local caps or empty.
Loki additionally reads the witnessed 24h service_name-selected /series GET. Stream
sizes can prove a positive L1 violation, never a whole-tenant pass or empty signal.
Register distinct/stream counts from this read are paired selected lower bounds,
not a ratio: L3 still lacks a whole-label population and cannot be evaluated. No
index totals, ratio policy or overrides activate. Loki reserves one existing
value-read slot for tenant limits: explicit OTLP index-label risks are positive
lower bounds only, and undisclosed Drilldown prerequisites stay missing. Tempo reserves one
existing value-read slot for C4 intrinsic name counts and the already-verified
shape consumer. Counts are at_least even below the witnessed limit; unverified
span-cardinality policy and override rules remain excluded from scoring.

The isolated source gets <=900s and <=one quarter of the tier's remaining time,
immediately after label_risk and before gcom detail in run_t2. Exhaustion produces
partial/deadline, including stacks not yet visited. Request bodies/values are
transient; errors are fixed enums. label_risk's behavior is not changed.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Literal, TypedDict, overload

from collector import label_rules, pii
from collector.httpclient import DeadlineExceeded, ReadOnlyClient, Response
from collector.sources import label_risk, loki_config
from collector.sources.loki_read import LOKI_READ_HEADERS

SIGNALS = label_risk.SIGNALS
MAX_SECONDS = 900.0
LOKI_SERIES_SELECTOR = '{service_name=~".+"}'
LOKI_SERIES_BYTES = 1024 * 1024  # Frozen C2 24h witness; never enlarge the existing transport cap.
STATIC_NAMES = frozenset(
    {
        "host",
        "hostname",
        "cluster",
        "namespace",
        "node",
        "k8s_cluster_name",
        "k8s_namespace_name",
        "k8s_node_name",
        "k8s.cluster.name",
        "k8s.namespace.name",
        "k8s.node.name",
    }
)
_NAME_PRIORITY = re.compile(
    r"(?:user|session|request|trace|span|uuid|guid|ip|email|timestamp|url|path|pod|instance)[._-]?(?:id|name)?",
    re.IGNORECASE,
)
_SHAPES = {
    "uuid": re.compile(r"^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$", re.IGNORECASE),
    "hex_id": re.compile(r"^[0-9a-f]{16,64}$", re.IGNORECASE),
    "epoch": re.compile(r"^(?:1[0-9]{9}|[12][0-9]{12}|[12][0-9]{15}|[12][0-9]{18})$"),
    "url_with_id": re.compile(
        r"^https?://[^\s]+/(?:[^\s/]+/)*[^\s/]*(?:[0-9]{6,}|[0-9a-f]{8}-[0-9a-f-]{27,})[^\s]*$",
        re.IGNORECASE,
    ),
}


@dataclass(frozen=True)
class Bounds:
    keys: int = 64
    values: int = 256
    names: int = 500
    rows: int = 256
    response_bytes: int = 2 * 1024 * 1024

    def __post_init__(self) -> None:
        limits = {
            "keys": 256,
            "values": 256,
            "names": 500,
            "rows": 256,
            "response_bytes": 2 * 1024 * 1024,
        }
        if any(
            type(getattr(self, k)) is not int or not 1 <= getattr(self, k) <= v
            for k, v in limits.items()
        ):
            raise ValueError("invalid label inventory bounds")


def bounded_transport(cap: int) -> Callable:
    """Keep exact status and a cap+1-byte overflow witness through the GET client.

    Its retry helper wraps transport exceptions, so throwing the cap exception at
    that edge would lose the overflow enum. Return bounded transient bytes instead;
    _read checks exact 200 first, then discards an overflowing body before parsing.
    Error bodies are never read and redirects never forward credentials.
    """
    opener = urllib.request.build_opener(label_risk._NoRedirect())

    def send(req: urllib.request.Request, timeout: float) -> Response:
        stop = time.monotonic() + timeout
        try:
            fh = opener.open(req, timeout=timeout)
        except urllib.error.HTTPError as exc:
            exc.close()
            return Response(exc.code, b"", "", {})
        with fh:
            if fh.status != 200:
                return Response(fh.status, b"", "", {})
            # HTTPMessage.get() returns only the first field. Any duplicate,
            # even an identical value, is ambiguous framing: reject before reads.
            get_all = getattr(fh.headers, "get_all", None)
            if callable(get_all):
                lengths = get_all("Content-Length") or []
                if len(lengths) > 1:
                    raise ValueError("invalid_response_framing")
                declared = lengths[0] if lengths else None
            else:
                # Headerless/mapping process-edge responses remain supported.
                declared = fh.headers.get("Content-Length")
            if declared is not None:
                if (
                    not isinstance(declared, str)
                    or not declared.strip().isascii()
                    or not declared.strip().isdecimal()
                    or fh.headers.get("Transfer-Encoding")
                ):
                    raise ValueError("invalid_response_framing")
                declared = int(declared.strip())
            body = bytearray()
            while len(body) <= cap:
                if time.monotonic() >= stop:
                    raise TimeoutError("deadline")
                chunk = fh.read1(min(65536, cap + 1 - len(body)))
                if not chunk:
                    break
                body.extend(chunk)
            # read1() with an amount can silently EOF before Content-Length.
            # A cap+1 read is deliberately incomplete and remains an overflow
            # witness; anything admitted for parsing must match its framing.
            if len(body) <= cap and declared is not None and len(body) != declared:
                raise ValueError("incomplete_response_body")
            return Response(fh.status, bytes(body), "", {})

    return send


def _input(state="complete", reason="none", *, truncated=False, overflow=False, samples=None):
    return {
        "state": state,
        "reason": reason,
        "names_truncated": int(truncated),
        "values_overflow": int(overflow),
        "samples": samples or [],
    }


def _sample(value: int, semantics="exact", *, kind="dynamic", population=None):
    return {
        "value": value,
        "semantics": semantics,
        "population": population,
        "population_semantics": "exact",
        "label_kind": kind,
    }


def _reason(exc: Exception) -> str:
    if isinstance(exc, (DeadlineExceeded, TimeoutError)):
        return "deadline"
    if isinstance(exc, ValueError) and exc.args == ("response_byte_cap",):
        return "overflow"
    return "missing_input"


def _name_class(name: str) -> str:
    if len(name.encode("utf-8")) > 512:
        return "oversize"
    if pii.key_classes(name) or pii.value_classes("", name):
        return "pii"
    return "ordinary"


def _row(scope: str, name: str, count: int | None = None, semantics="exact") -> dict:
    kind = _name_class(name)
    return {
        "name": name if kind == "ordinary" else None,
        "name_class": kind,
        "name_count": 1,
        "scope": scope,
        "distinct_count": count if kind == "ordinary" else None,
        "count_semantics": semantics,
        "shape_counts": {},
        "series_count": None,
        "stream_count": None,
    }


def _strings(raw: Any) -> list[str]:
    if not isinstance(raw, list) or any(not isinstance(v, str) or not v for v in raw):
        raise ValueError("invalid_response")
    # Also reject lone surrogate code points, before names reach minimization or URL encoding.
    for value in raw:
        value.encode("utf-8")
    return sorted(set(raw))


class MimirValues(TypedDict):
    count: int
    population: int
    values: list[dict[str, Any]]
    partial: bool


@overload
def _read(
    client: ReadOnlyClient,
    stack: Mapping[str, Any],
    cap: str,
    signal: Literal["metrics"],
    start: int,
    end: int,
    bounds: Bounds,
    transport: Callable,
    key: tuple[str, str],
) -> tuple[MimirValues, bool]: ...


@overload
def _read(
    client: ReadOnlyClient,
    stack: Mapping[str, Any],
    cap: str,
    signal: str,
    start: int,
    end: int,
    bounds: Bounds,
    transport: Callable,
    key: None = None,
) -> tuple[list[tuple[str, str, int | None]], bool]: ...


@overload
def _read(
    client: ReadOnlyClient,
    stack: Mapping[str, Any],
    cap: str,
    signal: Literal["logs", "traces", "profiles"],
    start: int,
    end: int,
    bounds: Bounds,
    transport: Callable,
    key: tuple[str, str],
) -> tuple[list[str], bool]: ...


@overload
def _read(
    client: ReadOnlyClient,
    stack: Mapping[str, Any],
    cap: str,
    signal: str,
    start: int,
    end: int,
    bounds: Bounds,
    transport: Callable,
    key: tuple[str, str] | None = None,
) -> tuple[list | MimirValues, bool]: ...


def _read(
    client: ReadOnlyClient,
    stack: Mapping[str, Any],
    cap: str,
    signal: str,
    start: int,
    end: int,
    bounds: Bounds,
    transport: Callable,
    key: tuple[str, str] | None = None,
) -> tuple[list | MimirValues, bool]:
    if client.remaining() <= 0:
        raise TimeoutError("deadline")
    host, tenant, prefix = SIGNALS[signal]
    raw_base = stack.get(host)
    base = raw_base if isinstance(raw_base, str) else ""
    parts = urllib.parse.urlsplit(base)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username
        or parts.password
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
        or not stack.get(tenant)
    ):
        raise ValueError("missing_endpoint")
    if signal == "profiles":
        body = {"start": start * 1000, "end": end * 1000}
        if key is not None:
            body["name"] = key[1]
        response = label_risk.profile_read(
            stack,
            cap,
            "/querier.v1.QuerierService/" + ("LabelNames" if key is None else "LabelValues"),
            body,
            timeout=min(10.0, client.remaining()),
            transport=transport,
        )
    else:
        params: dict[str, object] = {"start": start, "end": end}
        if signal == "metrics":
            params = {
                "limit": bounds.names if key is None else bounds.values,
                "count_method": "inmemory",
            }
            route = "/cardinality/label_names" if key is None else "/cardinality/label_values"
            if key is not None:
                params["label_names[]"] = key[1]
        elif signal == "logs":
            params = {"start": start * 1_000_000_000, "end": end * 1_000_000_000}
            route = (
                "/labels"
                if key is None
                else "/label/" + urllib.parse.quote(key[1], safe="") + "/values"
            )
        else:
            if key == ("intrinsic", "name"):
                # C4's intrinsic alias is name, NOT the guessed intrinsic.name.
                route = "/tag/name/values"
                params.update(limit=500, maxStaleValues=0)
            else:
                route = (
                    "/tags"
                    if key is None
                    else "/tag/" + urllib.parse.quote(".".join(key), safe="") + "/values"
                )
        response = client.get(
            base.rstrip("/") + prefix + route,
            params=params,
            headers={
                "Accept": "application/json; allow-utf8-labelnames=true",
                **(LOKI_READ_HEADERS if signal == "logs" else {}),
            },
            basic=(str(stack[tenant]), cap),
        )
    if response.status != 200:
        raise ValueError("http_error")
    if len(response.body) > bounds.response_bytes:
        raise ValueError("response_byte_cap")
    doc = response.json()
    if not isinstance(doc, dict):
        raise ValueError("invalid_response")  # noqa: TRY004 - The source classifies this exact ValueError as invalid_response.
    partial = bool(doc.get("warnings"))
    if signal == "metrics":
        if key is not None:
            return _mimir_values(doc, key[1], bounds.values), partial
        raw = doc.get("cardinality")
        total = doc.get("label_names_count")
        values_total = doc.get("label_values_count_total")
        if (
            not isinstance(raw, list)
            or not label_rules._count(total)
            or not label_rules._count(values_total)
        ):
            raise ValueError("invalid_response")
        rows = []
        for item in raw:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("label_name"), str)
                or not item["label_name"]
                or not label_rules._count(item.get("label_values_count"))
            ):
                raise ValueError("invalid_response")
            item["label_name"].encode("utf-8")
            rows.append(("label", item["label_name"], item["label_values_count"]))
        if (
            len({r[1] for r in rows}) != len(rows)
            or total < len(rows)
            or values_total < sum(r[2] for r in rows)
            or (not total and (rows or values_total))
        ):
            raise ValueError("invalid_response")
        return rows, partial or total != len(rows) or len(rows) >= bounds.names
    if signal == "traces":
        if key is None:
            raw = doc.get("scopes")
            if not isinstance(raw, list):
                raise ValueError("invalid_response")
            names = []
            for scope in raw:
                if not isinstance(scope, dict) or not isinstance(scope.get("name"), str):
                    raise ValueError("invalid_response")  # noqa: TRY004 - The source classifies this exact ValueError as invalid_response.
                tags = _strings(scope.get("tags"))
                if scope["name"] == "intrinsic":
                    continue
                if scope["name"] not in {"resource", "span"}:
                    partial = True
                    continue
                names.extend((scope["name"], name, None) for name in tags)
            return sorted(set(names)), True  # No complete enumeration witness.
        raw = doc.get("tagValues")
        if not isinstance(raw, list) or any(
            not isinstance(v, dict) or not isinstance(v.get("value"), str) for v in raw
        ):
            raise ValueError("invalid_response")
        if key == ("intrinsic", "name") and any(v.get("type") != "string" for v in raw):
            raise ValueError("invalid_response")
        # Empty label VALUES are valid; unlike names they need not be nonempty.
        values = [v["value"] for v in raw]
    elif signal == "profiles":
        if doc and "names" not in doc:
            raise ValueError("invalid_response")
        values = doc.get("names", [])
    else:
        # Loki labels and label-values omit `data` for a tenant with no data. Only the exact
        # body {"status": "success"} (this one key and value) is that complete-empty result.
        if doc == {"status": "success"}:
            values = []
        elif doc.get("status") != "success" or "data" not in doc:
            raise ValueError("invalid_response")
        else:
            values = [] if doc["data"] is None else doc["data"]
    if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
        raise ValueError("invalid_response")
    for value in values:
        value.encode("utf-8")
    if key is None:
        return [("label", name, None) for name in _strings(values)], True
    return sorted(set(values)), True  # At least observed values, never a complete inventory.


def _mimir_values(doc: dict, name: str, limit: int) -> MimirValues:
    """C1 head-only shape; reconcile before reducing. Never persist this document."""
    labels, total = doc.get("labels"), doc.get("series_count_total")
    if (
        not label_rules._count(total)
        or not isinstance(labels, list)
        or len(labels) != 1
        or not isinstance(labels[0], dict)
        or labels[0].get("label_name") != name
    ):
        raise ValueError("invalid_response")
    label = labels[0]
    count, population, values = (
        label.get("label_values_count"),
        label.get("series_count"),
        label.get("cardinality"),
    )
    if (
        not label_rules._count(count)
        or not label_rules._count(population)
        or population > total
        or not isinstance(values, list)
        or len(values) > limit
        or count < len(values)
    ):
        raise ValueError("invalid_response")
    seen, series = set(), 0
    for value in values:
        if (
            not isinstance(value, dict)
            or not isinstance(value.get("label_value"), str)
            or not label_rules._count(value.get("series_count"))
        ):
            raise ValueError("invalid_response")
        raw = value["label_value"]
        raw.encode("utf-8")
        if raw in seen:
            raise ValueError("invalid_response")
        seen.add(raw)
        series += value["series_count"]
    if (
        series > population
        or (count == len(values) and series != population)
        or (not count and population)
        or (count and not values)
    ):
        raise ValueError("invalid_response")
    return {
        "count": count,
        "population": population,
        "values": values,
        "partial": count != len(values) or len(values) >= limit,
    }


def _shape_counts(name, values):
    shapes, offending = {}, 0
    for value in values:
        if pii.value_classes(name, value):
            continue
        classes = [kind for kind, pattern in _SHAPES.items() if pattern.fullmatch(value)]
        if len(value.encode("utf-8")) > 256:
            classes.append("long_value")
        offending += bool(classes)
        for kind in classes:
            shapes[kind] = shapes.get(kind, 0) + 1
    return shapes, offending


def _metric_inputs(client, stack, cap, start, end, bounds, transport, kept, payload, static_names):
    """Reduce at most keys head reads; no value or metric-name string survives."""
    inputs = payload["inputs"]
    truncated = payload["state"] == "partial"
    inputs["shape_count"] = _input("unavailable", "missing_input")
    inputs["metric_series"] = _input("unavailable", "missing_input")
    distinct, shape_count, successful = [], 0, 0
    shape_partial, overflow, failure = truncated, False, None
    for index, ((scope, name, count), row) in enumerate(zip(kept, payload["register"])):
        population = None
        if index < bounds.keys and row["name_class"] != "oversize":
            try:
                measurement, warned = _read(
                    client, stack, cap, "metrics", start, end, bounds, transport, (scope, name)
                )
            except Exception as exc:  # noqa: BLE001 - Classify a failed label-value read without publishing exception text.
                failure = "deadline" if client.remaining() <= 0 else _reason(exc)
                overflow |= failure == "overflow"
                shape_partial = True
                payload.update(state="partial", reason="overflow" if overflow else failure)
                if name == "__name__":
                    inputs["metric_series"] = _input(
                        "partial" if failure in {"deadline", "overflow"} else "unavailable",
                        failure,
                        truncated=truncated and failure in {"deadline", "overflow"},
                        overflow=failure == "overflow",
                    )
            else:
                successful += name != "__name__"
                count, population = measurement["count"], measurement["population"]
                partial = warned or measurement["partial"]
                shape_partial |= partial
                if partial and failure is None:
                    payload.update(state="partial", reason="truncated")
                values = measurement["values"]
                if name == "__name__":
                    inputs["metric_series"] = _input(
                        "partial" if partial or truncated else "complete",
                        "truncated" if partial or truncated else "none",
                        truncated=truncated,
                        samples=[
                            _sample(v["series_count"], "at_least" if partial else "exact")
                            for v in values
                        ],
                    )
                else:
                    shapes, offending = _shape_counts(name, (v["label_value"] for v in values))
                    shape_count += offending
                    if row["name_class"] == "ordinary":
                        row["shape_counts"] = shapes
                if row["name_class"] == "ordinary":
                    row.update(distinct_count=count, series_count=population)
        else:
            shape_partial = True
            if failure is None:
                payload.update(state="partial", reason="truncated")
        distinct.append(
            _sample(
                count, population=population, kind="static" if name in static_names else "dynamic"
            )
        )
    inputs["distinct_values"]["samples"] = distinct
    if successful or overflow:
        partial = shape_partial or failure is not None
        inputs["shape_count"] = _input(
            "partial" if partial else "complete",
            "overflow" if overflow else (failure or ("truncated" if partial else "none")),
            truncated=truncated,
            overflow=overflow,
            samples=[_sample(shape_count, "at_least" if partial else "exact")],
        )
    elif failure:
        inputs["shape_count"] = _input(
            "partial" if failure in {"deadline", "overflow"} else "unavailable",
            failure,
            overflow=overflow,
        )
    if failure or payload["state"] == "partial":
        inputs["distinct_values"].update(
            state="partial",
            reason="overflow" if overflow else (failure or "truncated"),
            values_overflow=int(overflow),
        )


def _loki_inputs(client, stack, cap, start, end, bounds, payload):
    """C2 selected 24h label sets, never a whole-tenant census or ratio denominator.

    Only observed stream sizes enter L1 (top sizes retain positive violations).
    Per-name counts share the same selected population, deduplicated by full label
    set. Both register counts are at_least; they must not be divided into a ratio.
    L3's population stays null: index stats are approximate, not per-label counts,
    and an exact selected count cannot establish the whole-label size floor. Raw
    values/label sets remain transient. An enumeration byte cap is not a values
    overflow finding and cannot manufacture a labels-per-stream violation.
    """
    try:
        if client.remaining() <= 0:
            raise TimeoutError("deadline")
        host, tenant, prefix = SIGNALS["logs"]
        raw_base = stack.get(host)
        base = raw_base if isinstance(raw_base, str) else ""
        parts = urllib.parse.urlsplit(base)
        if (
            parts.scheme != "https"
            or not parts.hostname
            or parts.username
            or parts.password
            or parts.path not in ("", "/")
            or parts.query
            or parts.fragment
            or not stack.get(tenant)
        ):
            raise ValueError("missing_endpoint")
        response = client.get(
            base.rstrip("/") + prefix + "/series",
            params={
                "match[]": LOKI_SERIES_SELECTOR,
                "start": start * 1_000_000_000,
                "end": end * 1_000_000_000,
            },
            headers={"Accept": "application/json; allow-utf8-labelnames=true", **LOKI_READ_HEADERS},
            basic=(str(stack[tenant]), cap),
        )
        if response.status != 200:
            raise ValueError("http_error")
        if len(response.body) > min(bounds.response_bytes, LOKI_SERIES_BYTES):
            raise ValueError("response_byte_cap")
        doc = response.json()
        if (
            not isinstance(doc, dict)
            or doc.get("status") != "success"
            or not isinstance(doc.get("data"), list)
        ):
            raise ValueError("invalid_response")
        streams = set()
        for stream in doc["data"]:
            if not isinstance(stream, dict) or not stream:
                raise ValueError("invalid_response")
            for name, value in stream.items():
                if not isinstance(name, str) or not name or not isinstance(value, str):
                    raise ValueError("invalid_response")
                name.encode("utf-8")
                value.encode("utf-8")
            streams.add(tuple(sorted(stream.items())))
    except Exception as exc:  # noqa: BLE001 - Keep stream-read failure classified and preserve peer coverage.
        reason = "deadline" if client.remaining() <= 0 else _reason(exc)
        reason = "truncated" if reason == "overflow" else reason
        payload["inputs"]["labels_per_stream"] = _input(
            "partial" if reason in {"deadline", "truncated"} else "unavailable", reason
        )
        payload["state"] = "partial"
        if payload["reason"] not in {"deadline", "overflow", "missing_input"}:
            payload["reason"] = reason
        return
    # Selection alone means partial, regardless of server warnings, caps or empty.
    payload["inputs"]["labels_per_stream"] = _input(
        "partial",
        "truncated",
        truncated=True,
        samples=[
            _sample(size, "at_least")
            for size in sorted((len(s) for s in streams), reverse=True)[: label_rules.MAX_SAMPLES]
        ],
    )
    if streams:
        payload["data"] = "present"
    payload["state"] = "partial"
    if payload["reason"] not in {"deadline", "overflow", "missing_input"}:
        payload["reason"] = "truncated"
    # Do not fabricate rows for unobserved names or overwrite them with zero.
    selected = {
        r["name"]: r for r in payload["register"][: bounds.keys] if r["name_class"] == "ordinary"
    }
    values = {name: set() for name in selected}
    populations = {name: 0 for name in selected}
    for stream in streams:
        for name, value in stream:
            if name in selected:
                populations[name] += 1
                if len(values[name]) < bounds.values:
                    values[name].add(value)
    for name, row in selected.items():
        if populations[name]:
            row.update(
                distinct_count=len(values[name]),
                stream_count=populations[name],
                count_semantics="at_least",
            )


def _loki_config_inputs(client, stack, cap, bounds, payload):
    """D-LOKI23: explicit first-match promotions only, never an effective-set census.

    Regex rules are never executed: a preceding regex makes a target unknown.
    Defaults are unknown even when the explicit list looks safe. Only the two
    published discouraged names enter a numeric lower bound; no names/config
    persist. The three-field grant cannot establish all four L9 prerequisites.
    """
    inputs = payload["inputs"]
    inputs["otlp_churn_labels"] = _input("unavailable", "missing_input")
    inputs["drilldown_missing"] = _input("unavailable", "missing_input")
    try:
        if client.remaining() <= 0:
            raise TimeoutError("deadline")
        raw_base = stack.get("hlInstanceUrl")
        base = raw_base if isinstance(raw_base, str) else ""
        parts = urllib.parse.urlsplit(base)
        if (
            parts.scheme != "https"
            or not parts.hostname
            or parts.username
            or parts.password
            or parts.path not in ("", "/")
            or parts.query
            or parts.fragment
            or not stack.get("hlInstanceId")
        ):
            raise ValueError("missing_endpoint")
        response = client.get(
            base.rstrip("/") + "/" + loki_config.LIMITS_PATH,
            basic=(str(stack["hlInstanceId"]), cap),
            headers=LOKI_READ_HEADERS,
        )
        if client.remaining() <= 0:
            raise TimeoutError("deadline")
        if response.status != 200:
            raise ValueError("http_error")
        if len(response.body) > bounds.response_bytes:
            raise ValueError("response_byte_cap")
        fields = loki_config.labelling_limits(response)
    except Exception as exc:  # noqa: BLE001 - Keep config-read failure classified and separate from values overflow.
        reason = "deadline" if client.remaining() <= 0 else _reason(exc)
        # Configuration overflow is missing coverage, not a values-overflow finding.
        reason = "missing_input" if reason == "overflow" else reason
        for key in ("otlp_churn_labels", "drilldown_missing"):
            inputs[key] = _input("partial" if reason == "deadline" else "unavailable", reason)
        return
    resource = fields.get("otlp_config", {}).get("resource_attributes", {})
    configs = resource.get("attributes_config", [])
    risks = 0
    for name in ("k8s.pod.name", "service.instance.id"):
        for config in configs:
            if "regex" in config:
                break  # Cannot prove whether a Go regex matches; no guessed precedence.
            if name in config.get("attributes", []):
                risks += config["action"] == "index_label"
                break  # Published first-match semantics, including explicit demotions.
    if risks:
        inputs["otlp_churn_labels"] = _input(
            "partial", "truncated", samples=[_sample(risks, "at_least")]
        )
    # volume_enabled/allow_structured_metadata are deliberately not parsed. L9 is
    # evaluated as missing_input, not parked, even when both discovery fields exist.


def _tempo_inputs(client, stack, cap, start, end, bounds, transport, payload):
    """C4 intrinsic values, one reserved read; no raw span name or new shape policy.

    The virtual intrinsic is not a measured attribute and cannot prove identity or
    a no-data signal. Only positive values establish data=present. Even zero and
    below-limit counts stay partial. Existing T_shape receives one disjoint count
    added to its attribute aggregate; T3 remains unverified/excluded. No overrides.
    """
    inputs = payload["inputs"]
    shape = inputs.get("shape_count", _input("unavailable", "missing_input"))
    try:
        values, _ = _read(
            client, stack, cap, "traces", start, end, bounds, transport, ("intrinsic", "name")
        )
    except Exception as exc:  # noqa: BLE001 - Preserve earlier evidence and report the failed intrinsic read by class only.
        reason = "deadline" if client.remaining() <= 0 else _reason(exc)
        inputs["span_names"] = _input(
            "partial" if reason in {"deadline", "overflow"} else "unavailable",
            reason,
            overflow=reason == "overflow",
        )
        overflow = shape["values_overflow"] or reason == "overflow"
        # Preserve earlier positive attribute samples; a missing read cannot pass.
        inputs["shape_count"] = {
            **shape,
            "state": "partial",
            "reason": "overflow" if overflow else reason,
            "values_overflow": int(overflow),
        }
        payload.update(state="partial", reason="overflow" if overflow else reason)
        return
    sampled = values[: bounds.values]
    shapes, offending = _shape_counts("name", sampled)
    inputs["span_names"] = _input(
        "partial", "truncated", samples=[_sample(len(sampled), "at_least")]
    )
    overflow = shape["values_overflow"]
    reason = (
        "overflow"
        if overflow
        else (shape["reason"] if shape["reason"] in {"deadline", "missing_input"} else "truncated")
    )
    count = sum(s["value"] for s in shape["samples"]) + offending
    inputs["shape_count"] = _input(
        "partial",
        reason,
        truncated=bool(shape["names_truncated"]),
        overflow=bool(overflow),
        samples=[_sample(count, "at_least")],
    )
    row = _row("intrinsic", "name", len(sampled), "at_least")
    row["shape_counts"] = shapes
    if len(payload["register"]) >= min(bounds.names, bounds.rows):
        payload["register"].pop()
        payload["register_truncated"] = 1
    payload["register"].append(row)
    if values:
        payload["data"] = "present"
    payload["state"] = "partial"
    if payload["reason"] not in {"overflow", "deadline", "missing_input"}:
        payload["reason"] = "truncated"


def _priority(row: tuple) -> tuple:
    scope, name, count = row
    return (
        name != "__name__",
        not bool(pii.key_classes(name) or _NAME_PRIORITY.search(name)),
        -(count if count is not None else 0),
        scope,
        name,
    )


def _signal(client, stack, cap, signal, start, end, bounds, transport, static_names):
    payload = {
        "data": "unknown",
        "state": "unavailable",
        "reason": "missing_input",
        "window": "head" if signal == "metrics" else "24h",
        "register": [],
        "register_truncated": 0,
        "inputs": {},
    }
    try:
        names, names_partial = _read(client, stack, cap, signal, start, end, bounds, transport)
    except Exception as exc:  # noqa: BLE001 - A names read failure becomes unavailable or partial, never an empty inventory.
        reason = "deadline" if client.remaining() <= 0 else _reason(exc)
        # A names byte-cap is not a values-read finding. No absence can pass it.
        payload.update(
            state="partial" if reason in {"deadline", "overflow"} else "unavailable",
            reason="truncated" if reason == "overflow" else reason,
        )
        return payload
    names = sorted(names, key=_priority)
    truncated = names_partial or len(names) > min(bounds.names, bounds.rows)
    kept = names[: min(bounds.names, bounds.rows)]
    payload.update(
        data="present" if names else ("unknown" if truncated else "empty"),
        state="partial" if truncated else "complete",
        reason="truncated" if truncated else "none",
        register_truncated=int(len(names) > len(kept)),
    )
    if not names:
        if signal == "logs":
            _loki_inputs(client, stack, cap, start, end, bounds, payload)
            _loki_config_inputs(client, stack, cap, bounds, payload)
        elif signal == "traces":
            _tempo_inputs(client, stack, cap, start, end, bounds, transport, payload)
        return payload
    inputs = payload["inputs"]
    state, reason = ("partial", "truncated") if truncated else ("complete", "none")
    identities = {
        "metrics": {("label", "service_name"), ("label", "job")},
        "logs": {("label", "service_name")},
        "traces": {("resource", "service.name")},
        "profiles": {("label", "service_name")},
    }
    inputs["missing_identity"] = _input(
        state,
        reason,
        truncated=truncated,
        samples=[_sample(int(not any((s, n) in identities[signal] for s, n, _ in kept)))],
    )
    if signal in {"metrics", "logs", "profiles"}:
        inputs["distinct_values"] = _input(state, reason, truncated=truncated)
    if signal != "metrics":
        inputs["shape_count"] = _input("unavailable", "missing_input")
    shape_count = successful_reads = 0
    shape_partial = truncated
    shape_overflow = False
    failure = None
    for index, (scope, name, count) in enumerate(kept):
        row = _row(scope, name, count)
        payload["register"].append(row)
        semantics = "exact"
        # C4 and D-LOKI23 each reserve an existing value-read slot, not extra fanout.
        value_keys = bounds.keys - int(signal in {"logs", "traces"})
        if signal != "metrics" and index < value_keys and row["name_class"] != "oversize":
            try:
                values, values_partial = _read(
                    client, stack, cap, signal, start, end, bounds, transport, (scope, name)
                )
            except Exception as exc:  # noqa: BLE001 - Classify a value-read failure without exposing label values or names.
                failure = "deadline" if client.remaining() <= 0 else _reason(exc)
                shape_overflow |= failure == "overflow"
                payload.update(state="partial", reason=failure)
                continue
            successful_reads += 1
            sampled = values[: bounds.values]
            semantics = "at_least" if values_partial or len(values) > bounds.values else "exact"
            count = len(sampled)
            shape_partial |= semantics == "at_least"
            shapes = {}
            for value in sampled:
                # PII never enters shape counts; arbitrarily long values are transient long_value only.
                if pii.value_classes(name, value):
                    continue
                classes = [kind for kind, pattern in _SHAPES.items() if pattern.fullmatch(value)]
                if len(value.encode("utf-8")) > 256:
                    classes.append("long_value")
                shape_count += bool(
                    classes
                )  # Each offending sampled value counted once, not per class.
                for kind in classes:
                    shapes[kind] = shapes.get(kind, 0) + 1
            if row["name_class"] == "ordinary":
                row.update(distinct_count=count, count_semantics=semantics, shape_counts=shapes)
        elif signal != "metrics":
            shape_partial = True
        if "distinct_values" in inputs and count is not None:
            inputs["distinct_values"]["samples"].append(
                _sample(count, semantics, kind="static" if name in static_names else "dynamic")
            )
    if signal != "metrics":
        shape = inputs["shape_count"]
        if successful_reads or shape_overflow:
            shape.update(
                _input(
                    "partial" if shape_partial or failure else "complete",
                    "overflow"
                    if shape_overflow
                    else (failure or ("truncated" if shape_partial else "none")),
                    truncated=truncated,
                    overflow=shape_overflow,
                    samples=[
                        _sample(shape_count, "at_least" if shape_partial or failure else "exact")
                    ],
                )
            )
        elif failure:
            shape.update(
                _input(
                    "partial" if failure in {"deadline", "overflow"} else "unavailable",
                    failure,
                    overflow=shape_overflow,
                )
            )
        distinct = inputs.get("distinct_values")
        if distinct is not None and failure:
            distinct.update(
                state="partial",
                reason="overflow" if shape_overflow else failure,
                values_overflow=int(shape_overflow),
            )
    if signal == "metrics":
        _metric_inputs(
            client, stack, cap, start, end, bounds, transport, kept, payload, static_names
        )
    elif signal == "logs":
        _loki_inputs(client, stack, cap, start, end, bounds, payload)
        _loki_config_inputs(client, stack, cap, bounds, payload)
    elif signal == "traces":
        _tempo_inputs(client, stack, cap, start, end, bounds, transport, payload)
    # Coalesce suppressed names by class/scope; their measurements remain null/empty.
    rows, suppressed = [], {}
    for row in payload["register"]:
        if row["name_class"] == "ordinary":
            rows.append(row)
        else:
            key = (row["name_class"], row["scope"])
            if key in suppressed:
                suppressed[key]["name_count"] += 1
            else:
                suppressed[key] = row
    payload["register"] = rows + list(suppressed.values())
    # JSON escaping can inflate even <=512-byte names. Drop whole rows, never trim a name;
    # numeric input samples remain actual observations but register truncation blocks every pass.
    while (
        len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        > label_rules.MAX_SIGNAL_BYTES
    ):
        payload["register"].pop()
        payload.update(state="partial", register_truncated=1)
        if payload["reason"] not in {"overflow", "deadline", "missing_input"}:
            payload["reason"] = "truncated"
        for inp in inputs.values():
            if inp["state"] != "unavailable":
                inp.update(state="partial", names_truncated=1)
                if inp["reason"] not in {"overflow", "deadline", "missing_input"}:
                    inp["reason"] = "truncated"
    return payload


def probe_stack(
    client: ReadOnlyClient,
    stack: Mapping[str, Any],
    cap: str,
    *,
    now: dt.datetime | None = None,
    bounds: Bounds = Bounds(),
    rpc_transport: Callable | None = None,
    static_names=STATIC_NAMES,
) -> dict:
    end = int((now or dt.datetime.now(dt.timezone.utc)).timestamp())
    transport = rpc_transport or bounded_transport(bounds.response_bytes)
    envelope = {
        "schema_version": 1,
        "signals": {
            signal: _signal(
                client, stack, cap, signal, end - 86400, end, bounds, transport, static_names
            )
            for signal in SIGNALS
        },
    }
    return label_rules.validate_inventory(envelope)


def probe_all(
    client: ReadOnlyClient,
    stacks: list[dict[str, Any]],
    cap: str,
    *,
    enabled=False,
    concurrency=4,
    bounds: Bounds = Bounds(),
    max_seconds=MAX_SECONDS,
    static_names=STATIC_NAMES,
) -> dict:
    """Iterate only the runner's fresh inventory; disabled means no transport or client construction."""
    if not enabled:
        return {}
    if (
        type(max_seconds) not in (int, float)
        or not math.isfinite(max_seconds)
        or not 0 < max_seconds <= MAX_SECONDS
    ):
        raise ValueError("invalid label inventory deadline")
    budget = min(max_seconds, client.remaining() / 4)
    transport = bounded_transport(bounds.response_bytes)
    counter_lock = threading.Lock()
    requests = 0
    statuses = {}

    def send(req: urllib.request.Request, timeout: float) -> Response:
        nonlocal requests
        if bounded.remaining() <= 0:
            raise TimeoutError("deadline")
        with counter_lock:
            requests += 1
        response = transport(req, min(timeout, bounded.remaining()))
        with counter_lock:
            statuses[response.status] = statuses.get(response.status, 0) + 1
        return response

    bounded = ReadOnlyClient(max_attempts=1, timeout=10.0, deadline=budget, transport=send)
    selected = [s for s in stacks if str(s.get("status", "")).lower() != "paused"]
    with ThreadPoolExecutor(max_workers=max(1, min(concurrency, 8))) as pool:
        rows = pool.map(
            lambda s: probe_stack(
                bounded, s, cap, bounds=bounds, rpc_transport=send, static_names=static_names
            ),
            selected,
        )
        result = {str(s["slug"]): row for s, row in zip(selected, rows)}
    client.attempts.requests += requests
    for status, count in statuses.items():
        client.attempts.by_status[status] = client.attempts.by_status.get(status, 0) + count
    return result


def composition_inputs(inputs: dict) -> dict:
    """Pass private inputs to composition; diagnostic and publication fences remain separate."""
    return dict(inputs)


def diagnostic_scan(scan: dict) -> dict:
    """No names/counts from private input or the future register in diagnostic --out.

    Filter known view maps too, without mutating S3 data. Numeric findings need no
    FindingSpec; no generic finding event is generated by this source.
    """
    safe = {
        **scan,
        "data": {k: v for k, v in scan.get("data", {}).items() if k != "label_inventory"},
    }
    for field in ("views", "_emit"):
        value = safe.get(field)
        if not isinstance(value, dict):
            continue
        if field == "views":
            safe[field] = {k: v for k, v in value.items() if k != "labelling_label_register"}
        else:
            safe[field] = {
                **value,
                "views": {
                    k: v
                    for k, v in value.get("views", {}).items()
                    if k != "labelling_label_register"
                },
            }
    safe["data"].pop("labelling_label_register", None)
    return safe
