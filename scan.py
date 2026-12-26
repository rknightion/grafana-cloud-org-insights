#!/usr/bin/env -S uv run --locked python
"""the organisation estate insight scan.

    ./scan.py --tier t1 --dry-run                       # inventory, identities and Fleet; no writes
    ./scan.py --tier t2 --dry-run --limit 5             # bounded local diagnostic
    ./scan.py --tier t2 --dry-run --stack <slug>        # one-stack local diagnostic

Module-default cadence: T1 hourly, T2 daily, T3 six-hourly, T4 daily.
Deployment overrides may differ; --tier selects work, not a schedule.

Reads use the org-realm CAP in GCINSIGHT_READ_TOKEN and per-stack Grafana reader
service-account tokens from SSM. Scans read Grafana Cloud control-plane and signal
APIs and each stack's Grafana source APIs (including usage insights and inventory).
T4 gathers its comparison inputs from S3, not Grafana source APIs.
GCINSIGHT_WRITE_TOKEN is the stack-realm CAP for native Mimir/Loki publication;
it falls back to GCINSIGHT_READ_TOKEN locally. Deployment sets both CAPs.
GCINSIGHT_GRAFANA_TOKEN is a separate build-time dashboard/alert publishing token,
not a scan credential. Dry-run prevents publication, not source or S3 reads.

Production/manual publishing runs happen only through deployed ECS task definitions;
see RUNBOOK.md and SPEC.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.request  # noqa: F401 - Retain the transport patch seam used by the offline CLI tests.
from collections.abc import Callable, Iterable, Mapping
from functools import cache, partial
from typing import Any, NoReturn, TypedDict, cast

from collector import (
    awsio,
    config,
    credentials,
    outcome_events,
    ratecard,
    runtime_identity,
    stack_groups,
)
from collector.coverage import FAILURE_ABORT_RATIO, Coverage
from collector.emit import (
    ai_history,
    carry,
    diff,
    gapstate,
    guard,
    hydrate,
    loki,
    mimir,
)
from collector.emit import (
    lock as scanlock,
)
from collector.emit import (
    s3 as s3emit,
)
from collector.httpclient import ReadOnlyClient
from collector.pillars import ai as ai_pillar
from collector.pillars import compose
from collector.pillars import findings as findings_mod
from collector.pillars import label_risk as label_risk_pillar
from collector.provision import PRODUCT_READS_ENV, parse_product_reads
from collector.resolver import InstanceResolver
from collector.sources import adaptive_logs as adaptive_logs_src
from collector.sources import adaptive_traces as adaptive_traces_src
from collector.sources import ai_billing as ai_billing_src
from collector.sources import alert_routing as alert_routing_src
from collector.sources import assistant as assistant_src
from collector.sources import capability_adoption as capability_adoption_src
from collector.sources import cloud_accounts as cloud_accounts_src
from collector.sources import dataplane, gcom, plugin_catalog, stack_catalog, usage_insights
from collector.sources import faro_apps as faro_apps_src
from collector.sources import fleet as fleet_src
from collector.sources import irm_alert_groups as irm_alert_groups_src
from collector.sources import irm_integrations as irm_integrations_src
from collector.sources import label_inventory as label_inventory_src
from collector.sources import label_risk as label_risk_src
from collector.sources import library_panels as library_panels_src
from collector.sources import loki_config as loki_config_src
from collector.sources import loki_volume as loki_volume_src
from collector.sources import ml_jobs as ml_jobs_src
from collector.sources import pdc_networks as pdc_networks_src
from collector.sources import playlists as playlists_src
from collector.sources import public_dashboards as public_dashboards_src
from collector.sources import reports as reports_src
from collector.sources import rule_inventory as rule_inventory_src
from collector.sources import serviceaccounts as sa_src
from collector.sources import signal_inventory as signal_inventory_src
from collector.sources import slo as slo_src
from collector.sources import synthetic as synthetic_src

TIERS = ("t1", "t2", "t3", "t4")
RATECARD_KEY = "config/ratecard.csv"
# The card is a small CSV. A bound keeps a misconfigured key from pulling an arbitrarily large
# object into a Fargate task's memory.
MAX_RATECARD_BYTES = 8 * 1024 * 1024
STACK_GROUPS_KEY = "config/stack-groups.csv"
MAX_STACK_GROUPS_BYTES = 1024 * 1024
# D-LBL12: only label_inventory health uses this floor; shared coverage stays at 0.10 failures.
LABEL_INVENTORY_FLOOR = 0.80
# Concrete exception names on the public gcom/data-plane accounting paths, plus a residual
# bucket. Transport/callback Exception subclasses remain open; this is a metric projection,
# not an exhaustive runtime exception taxonomy. Capacity in the budget does not enforce it.
SCAN_FAILURE_REASONS = (
    "RuntimeError",
    "KeyError",
    "ValueError",
    "MethodNotAllowed",
    "JSONDecodeError",
    "DeadlineExceeded",
    "other",
)
LOG_LEVELS = frozenset({"info", "warn", "error"})
SUMMARY_KEYS = (
    "tier",
    "generated_at",
    "org_id",
    "scan_healthy",
    "sources_healthy",
    "stacks_total",
    "stacks_scannable",
    "stacks_scanned",
    "stacks_failed",
    "stacks_skipped",
    "coverage_ratio",
    "requests",
    "retries",
    "series_emitted",
    "duration_seconds",
    "mimir_push_failed",
    "loki_push_failed",
)


def project_metric_domains(
    metrics: Iterable[tuple[str, dict[str, str], float]],
) -> list[tuple[str, dict[str, str], float]]:
    """Bound the open Assistant/failure labels before carry storage and remote_write.

    Handles legacy carry batches as well as newly gathered/hydrated data. Sum collisions
    AFTER projection: two novel names must not become duplicate differently counted series.
    Leave other metric families untouched so their duplicate/shape guards stay effective.
    """
    out: list[tuple[str, dict[str, str], float]] = []
    projected: dict[tuple[str, tuple[tuple[str, str], ...]], float] = {}
    for name, labels, value in metrics:
        if name == "gcinsight_ai_estate_messages":
            labels = {
                **labels,
                "category": assistant_src.metric_category(labels["category"]),
                "surface": assistant_src.metric_surface(labels["surface"]),
            }
        elif name == "gcinsight_scan_stacks_failed":
            reason = labels["reason"]
            labels = {**labels, "reason": reason if reason in SCAN_FAILURE_REASONS else "other"}
        else:
            out.append((name, labels, value))
            continue
        key = (name, tuple(sorted(labels.items())))
        projected[key] = projected.get(key, 0.0) + value
    out.extend((name, dict(labels), value) for (name, labels), value in sorted(projected.items()))
    return out


class ScanCoverage(Coverage):
    """Keep raw failure diagnostics/accounting, but bound metrics before composition's guard."""

    def as_metrics(self) -> list[tuple[str, dict[str, str], float]]:
        return project_metric_domains(super().as_metrics())


class RateCardReadFailed(RuntimeError):
    """The optional card was not absent; its configured object could not be read."""


def console_log(level: str, message: str, **fields: Any) -> None:
    """Write one structured record to the ECS console stream."""
    if level not in LOG_LEVELS:
        raise ValueError(f"invalid console log level {level!r}")
    print(
        json.dumps(
            {"level": level, "message": message, **fields}, separators=(",", ":"), default=str
        ),
        file=sys.stderr,
    )


class StructuredArgumentParser(argparse.ArgumentParser):
    """Keep malformed ECS invocations inside the one-record console-log contract."""

    def error(self, message: str) -> NoReturn:
        console_log("error", f"argument error: {message}")
        raise SystemExit(2)


def scan_completion_level(meta: dict[str, Any]) -> str:
    """Classify a completed scan without treating T4's intentional 0/0 coverage as partial."""
    if meta.get("scan_healthy") is False:
        return "error"
    scannable = int(meta.get("stacks_scannable") or 0)
    if scannable and float(meta.get("coverage_ratio") or 0) < 1.0:
        return "warn"
    return "info"


def scan_completion_record(meta: dict[str, Any]) -> dict[str, Any]:
    record = {"event": "scan_complete", "level": scan_completion_level(meta)}
    record.update({key: meta.get(key) for key in SUMMARY_KEYS})
    return record


def _verified_ecs_runtime() -> bool:
    return runtime_identity.verified_ecs_runtime()


def load_ratecard(*, bucket: str = s3emit.BUCKET) -> ratecard.RateCard | None:
    """Load the deployment's optional card, distinguishing absence from an unreadable object."""
    uri = f"s3://{bucket}/{RATECARD_KEY}"
    try:
        fetched = awsio.get_object(
            bucket, RATECARD_KEY, region=s3emit.REGION, max_bytes=MAX_RATECARD_BYTES
        )
    except awsio.NotFound:
        return None
    except awsio.AwsError as exc:
        raise RateCardReadFailed(f"{uri}: could not read the configured rate card: {exc}") from exc
    try:
        return ratecard.loads(fetched.body.decode())
    except ratecard.InvalidRateCard as exc:
        raise ratecard.InvalidRateCard(f"{uri}: {exc}") from exc


def load_stack_groups(*, bucket: str = s3emit.BUCKET) -> dict[str, str]:
    """Read the optional grouping policy from the deployment bucket, not from scan state."""
    try:
        fetched = awsio.get_object(
            bucket, STACK_GROUPS_KEY, region=s3emit.REGION, max_bytes=MAX_STACK_GROUPS_BYTES
        )
    except awsio.NotFound:
        return {}
    except awsio.AwsError as exc:
        raise stack_groups.InvalidStackGroups(f"could not read the object: {exc}") from exc
    return stack_groups.loads(fetched.body)


def envelope(
    cfg: config.Config,
    coverage: Coverage,
    data: dict[str, Any],
    extra: dict[str, Any] | None = None,
    *,
    inventory_evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    scan = {
        "meta": {
            "generated_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "tier": cfg.tier,
            "org_id": cfg.org_id,
            **coverage.as_meta(),
            **(extra or {}),
        },
        "data": data,
    }
    # Inventory is never hydrated. T2 has no inventory payload, so its runner explicitly transports
    # the same fresh observation used for composition. Plain legacy lists supply no exact evidence.
    if inventory_evidence is None:
        inventory_evidence = getattr(data.get("stacks"), "evidence", None)
    scan["meta"]["evidence"] = s3emit.envelope_evidence(scan["meta"], data, inventory_evidence)
    return scan


def public_metadata(meta: dict[str, Any]) -> dict[str, Any]:
    """Copy old public fields; additive evidence belongs only in private S3 artifacts.

    Neither the owner envelope nor accepted hydrated evidence is mutated: views and scans retain
    their original metadata. Only the two new optional evidence locations are removed.
    """
    safe = {key: value for key, value in meta.items() if key != "evidence"}
    if isinstance(safe.get("inputs"), dict):
        safe["inputs"] = {
            name: (
                {key: value for key, value in entry.items() if key != "evidence"}
                if isinstance(entry, dict)
                else entry
            )
            for name, entry in safe["inputs"].items()
        }
    return safe


def source_report[Key, Record](
    expected: int,
    data: Mapping[Key, Record],
    *,
    available: Callable[[Record], object],
    errors: list[str] | None = None,
) -> dict[str, Any]:
    """Coverage for one independently-failing source inside a tier.

    T2 is not one read: gcom detail can cover the whole estate while every stack-local source is
    unavailable.  Keeping those populations separate avoids corrupting `Coverage` while still making
    a source-wide failure part of the scan's health and exit status.
    """
    measured = min(expected, sum(1 for record in data.values() if available(record)))
    missing = max(0, expected - measured)
    ratio = (measured / expected) if expected else 1.0
    return {
        "expected": expected,
        "available": measured,
        "unavailable": missing,
        "coverage_ratio": round(ratio, 4),
        "healthy": not expected or (missing / expected) <= FAILURE_ABORT_RATIO,
        "error_count": len(errors or []),
        "error_samples": list(errors or [])[:10],
    }


def publication_inputs(
    gathered: dict[str, dict[str, Any]],
    sources: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, str]]]:
    """Split independently gathered inputs at the publication floor.

    A non-empty mapping proves only that *something* answered. It does not make an estate input safe:
    one success and 268 refusals would otherwise be composed, saved as the owner's latest input, and
    hydrated by T1 as a fresh estate total. Inputs below the source-health floor are therefore omitted
    both from composition and from the scan envelope. Their current failure remains explicit in
    provenance and `meta.sources`, while the previous good S3 views are left untouched.
    """
    accepted: dict[str, dict[str, Any]] = {}
    unavailable: dict[str, dict[str, str]] = {}
    for name, payload in gathered.items():
        report = sources.get(name)
        if report and report.get("state") == "disabled":
            # Keep the persisted input key, but never its payload or composition eligibility.
            accepted[name] = {}
            unavailable[name] = {"state": "disabled", "reason": "disabled by configuration"}
            continue
        if report is None or report.get("healthy"):
            accepted[name] = payload
            continue
        measured = int(report.get("available") or 0)
        expected = int(report.get("expected") or 0)
        state = "partial" if measured else "unavailable"
        unavailable[name] = {
            "state": state,
            "reason": (
                f"{state}: {measured} of {expected} {report.get('unit') or 'stacks'} available "
                f"({float(report.get('coverage_ratio') or 0):.1%}), below the publication floor"
            ),
        }
    return accepted, unavailable


def gather_assistant(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Per-stack Assistant reads (PLAN 17E). T2 only  -  it is T2's second gatherer.

    Runs against `<slug>.grafana.net`, one host per tenant, so it never touches gcom's 6 req/s cap.
    Measured on the full estate 2026-08-20: 2,153 requests, every one HTTP 200, zero retries, 54s.

    **Deliberately does NOT write to the tier's `Coverage`.** T2's coverage means "did we get this
    stack's gcom detail", and `gcom.fetch_all_stack_detail` has already recorded ok/failure for the same
    slugs against the same object  -  a second source recording against it would push `scanned + skipped`
    past `total` and make `coverage_ratio` mean two things at once. A stack awaiting its credential is a
    PROVISIONING state, and it has its own gauge, its own view and its own alert.
    """
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        # NOT "the whole estate is missing its credential". That would fire the coverage alert on 273
        # stacks and publish an estate of zeros, from what is really one IAM or network failure.
        console_log(
            "error",
            f"assistant: credential store unreadable  -  {exc}. Skipping the Assistant sweep; the "
            f"views it feeds are WITHHELD rather than published empty.",
        )
        return {}, [f"credential store: {exc}"]
    console_log("info", f"assistant: {len(creds)} stored credential(s) for {len(stacks)} stacks")
    data = assistant_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    reasons: dict[str, int] = {}
    for record in data.values():
        if not record.get("available"):
            reasons[record["reason"]] = reasons.get(record["reason"], 0) + 1
    console_log(
        "warn" if reasons or errors else "info",
        f"assistant: {len([r for r in data.values() if r.get('available')])} of {len(data)} stacks "
        f"returned data" + (f", not available: {reasons}" if reasons else ""),
    )
    return data, errors


def gather_adaptive_logs(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """T2's fourth gatherer: Adaptive Logs recommendations (PLAN 18.16).

    One GET per stack against that stack's OWN app-plugin proxy, so 269 requests hit 269 different hosts
    and gcom's 6 req/s cap does not apply. Measured on the full estate: 269 of 269 available, zero
    failures, 185s.

    Same `Coverage` abstention as `gather_assistant`, and for the same reason - T2's coverage already
    means "did gcom give us this stack's detail", and a second writer would make `coverage_ratio` mean
    two things at once.
    """
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        console_log(
            "error",
            f"adaptive_logs: credential store unreadable  -  {exc}. Skipping the sweep; the views it "
            f"feeds are WITHHELD rather than published empty.",
        )
        return {}, [f"credential store: {exc}"]
    data = adaptive_logs_src.probe_all(
        client,
        stacks,
        creds,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    ok = [r for r in data.values() if r.get("available")]
    reasons: dict[str, int] = {}
    for record in data.values():
        if not record.get("available"):
            reasons[record["reason"]] = reasons.get(record["reason"], 0) + 1
    console_log(
        "warn" if reasons or errors else "info",
        f"adaptive_logs: {len(ok)} of {len(data)} stacks returned data, "
        f"{len([r for r in ok if r.get('recommendations')])} carry recommendations"
        + (f", not available: {reasons}" if reasons else ""),
    )
    return data, errors


def gather_adaptive_traces(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """T2 count-only plugin inventory; no raw fields or exception text in scan/log output."""
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["adaptive_traces: credential store unavailable"]
    return adaptive_traces_src.probe_all(client, stacks, creds), []


def gather_public_dashboards(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """T2's fifth gatherer: public-dashboard ENUMERATION (PLAN 18.17).

    One GET per stack against that stack's own API. Measured on the full estate: 269 stacks in 94s,
    zero failures, 34 public dashboards found across 15 stacks against the organisation policy of zero.

    **The endpoint answers 200 with a permission-filtered list rather than 403**, so an unreadable stack
    must never be folded in as a compliant zero. `pillars/risk.py` adds up only the stacks whose state
    is `ok` and publishes the denominator beside the count.
    """
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        console_log(
            "error",
            f"public_dashboards: credential store unreadable  -  {exc}. Skipping the enumeration; "
            f"Pillar E reports it as NOT MEASURED rather than as zero.",
        )
        return {}, [f"credential store: {exc}"]
    data = public_dashboards_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    ok = [r for r in data.values() if r.get("available")]
    found = sum(r.get("total") or 0 for r in ok)
    console_log(
        "warn" if errors or len(ok) < len(data) else "info",
        f"public_dashboards: {len(ok)} of {len(data)} stacks read, {found} public dashboard(s) "
        f"across {len([r for r in ok if r.get('total')])} stack(s)",
    )
    return data, errors


def gather_alert_routing(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """T2 stack-local alert-rule to contact-point routing inventory.

    Two read-only GETs per readable stack. A source-wide credential-store failure withholds the views
    and fails T2 source health; it is never converted into an estate of inherited or missing routes.
    """
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        console_log(
            "error",
            f"alert routing: credential store unreadable  -  {exc}. Skipping the sweep; the routing "
            f"views are WITHHELD rather than published empty.",
        )
        return {}, [f"credential store: {exc}"]
    data = alert_routing_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    ok = [record for record in data.values() if record.get("available")]
    console_log(
        "warn" if errors or len(ok) < len(data) else "info",
        f"alert routing: {len(ok)}/{len(data)} stacks readable, "
        f"{sum(r.get('rules_total') or 0 for r in ok)} rules, "
        f"{sum(r.get('rules_active_missing_receiver') or 0 for r in ok)} active missing receivers",
    )
    return data, errors


def gather_fleet(
    cfg: config.Config, stacks: list[dict[str, Any]]
) -> tuple[dict[str, Any], list[str]]:
    """T1's second gatherer: Fleet Management collectors and pipelines (PLAN 18.15).

    Hourly rather than 6-hourly because a collector fleet changes by the minute. It runs against
    per-stack Fleet Management hosts, so it shares no rate limit with gcom, and each stack costs exactly
    two Connect-RPC `List*` calls.

    **Deliberately does NOT write to the tier's `Coverage`.** T1's coverage means "did we get the
    inventory", which is one call for the whole estate. A per-stack source recording against the same
    object would make `coverage_ratio` mean two things at once. A stack with no Fleet Management URL is
    not a failure; it is a stack not using Fleet Management.
    """
    errors: list[str] = []
    data = fleet_src.probe_all(
        stacks,
        cfg.cap,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    live = [d for d in data.values() if d.get("available")]
    collectors = sum(d.get("collectors") or 0 for d in live)
    active = sum(d.get("collectors_active") or 0 for d in live)
    unparsed = sum(d.get("matchers_unparsed") or 0 for d in live)
    console_log(
        "warn" if errors or unparsed else "info",
        f"fleet: {len(live)}/{len(data)} stacks answered, {collectors} registrations "
        f"({active} active, {collectors - active} inactive), {unparsed} unparsed matcher(s)",
    )
    return data, errors


def gather_service_accounts(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """T2's service-account input, kept separate from `stack_detail` (PLAN 18.13).

    Service accounts come from a different host, credential and RBAC action than gcom detail.  Merging
    the result into `stack_detail` let a fresh identity sweep mask a failed service-account sweep during
    hydration.  The scan envelope therefore preserves the source's native per-stack result separately.

    Same coverage rule as the Assistant sweep: this does NOT write to the tier's `Coverage`. T2's
    coverage means "did we get this stack's gcom detail", and a second source recording against the
    same slugs would push `scanned + skipped` past `total`.
    """
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        # One IAM or network failure is not "the estate has no service accounts". Leave every record at
        # `not_gathered` so Pillar E says so, rather than publishing an inventory of zero.
        console_log(
            "error",
            f"service accounts: credential store unreadable  -  {exc}. Leaving the inventory "
            f"ungathered; Pillar E reports it as not measured rather than as empty.",
        )
        return {}, [f"credential store: {exc}"]
    data = sa_src.probe_all(
        client, stacks, creds, on_error=lambda slug, msg: errors.append(f"{slug}: {msg}")
    )
    ok = sum(1 for r in data.values() if r["state"] == sa_src.OK)
    total = sum(len(r["accounts"]) for r in data.values())
    console_log(
        "warn" if errors or ok < len(data) else "info",
        f"service accounts: {ok}/{len(data)} stacks readable, {total} accounts",
    )
    return data, errors


def gather_insights(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Per-stack usage-insights reads (Pillar J). T2 only  -  T2's third gatherer.

    Queries each stack's own `grafanacloud-usage-insights` datasource through that stack's datasource
    proxy, with that stack's read-only credential. One host per tenant, so gcom's 6 req/s ceiling does
    not apply. Every query is a LogQL metric expression, so the response is a handful of numbers however
    much a stack ingests.

    **Does NOT write to the tier's `Coverage`**, for the same reason the Assistant sweep does not: T2's
    coverage means "did we get this stack's gcom detail", and a second source recording against the same
    object would push `scanned + skipped` past `total`. Insight coverage is its own view.
    """
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        # One IAM or network failure, not an estate with no credentials. Publishing the latter would
        # blank every Pillar J panel and read as "nobody looks at any dashboard".
        console_log(
            "error",
            f"insights: credential store unreadable  -  {exc}. Skipping the usage-insights sweep; the "
            f"views it feeds are WITHHELD rather than published empty.",
        )
        return {}, [f"credential store: {exc}"]
    console_log("info", f"insights: {len(creds)} stored credential(s) for {len(stacks)} stacks")
    data = usage_insights.probe_all(
        stacks,
        creds,
        concurrency=cfg.concurrency,
        client=client,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    reasons: dict[str, int] = {}
    for record in data.values():
        if not record.get("available"):
            reasons[record["reason"]] = reasons.get(record["reason"], 0) + 1
    console_log(
        "warn" if reasons or errors else "info",
        f"insights: {len([r for r in data.values() if r.get('available')])} of {len(data)} stacks "
        f"returned data" + (f", not available: {reasons}" if reasons else ""),
    )
    return data, errors


def slo_reads_enabled() -> bool:
    """The provisioner's existing default-off policy defines SLO read eligibility."""
    return "slo" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_slo_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Daily count-only SLO definition inventory using the existing approved reader."""
    if not slo_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["slo_inventory: credential_store_unavailable"]
    data = slo_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    measured = sum(bool(record.get("available")) for record in data.values())
    console_log("warn" if errors else "info", f"SLO inventory: {measured}/{len(data)} stacks read")
    return data, errors


def synthetic_reads_enabled() -> bool:
    return "synthetic-monitoring-query" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def synthetic_source_report(
    expected: int, data: dict[str, Any], errors: list[str]
) -> dict[str, Any]:
    """Known absent optional datasource is not a failed read; unknown discovery still is.

    Records remain unavailable and are never turned into zero count rows. Only this source's
    eligible population changes; every other source keeps its existing publication floor.
    """
    absent = min(expected, sum(record.get("reason") == "no_datasource" for record in data.values()))
    return {
        **source_report(
            expected - absent, data, available=lambda r: bool(r.get("available")), errors=errors
        ),
        "not_applicable": absent,
    }


def gather_synthetic_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off count-only lists. Legacy product policy performs no HTTP or store read."""
    if not synthetic_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["synthetic_inventory: credential_store_unavailable"]
    data = synthetic_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    measured = sum(bool(record.get("available")) for record in data.values())
    console_log(
        "warn" if errors else "info", f"Synthetic inventory: {measured}/{len(data)} stacks read"
    )
    return data, errors


def reports_reads_enabled() -> bool:
    return "reports" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_reports_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off configured reports; not execution or delivery activity."""
    if not reports_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["reports_inventory: credential_store_unavailable"]
    data = reports_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def library_panels_reads_enabled() -> bool:
    return "library-panels" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_library_panels_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off counts after same-token folder-wide coverage; private models stay transient."""
    if not library_panels_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["library_panels_inventory: credential_store_unavailable"]
    data = library_panels_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def playlists_reads_enabled() -> bool:
    return "playlists" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_playlists_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off configured playlist count only; no item or playlist content is retained."""
    if not playlists_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["playlists_inventory: credential_store_unavailable"]
    data = playlists_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def pdc_networks_reads_enabled() -> bool:
    return "pdc-networks" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_pdc_networks(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    inventory: list[dict[str, Any]] | None = None,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off daily attributed private-network policy count only."""
    if not pdc_networks_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["pdc_networks: credential_store_unavailable"]
    data = pdc_networks_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        inventory=inventory,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def cloud_accounts_reads_enabled() -> bool:
    return "cloud-accounts" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_cloud_accounts(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off daily configured AWS account count only."""
    if not cloud_accounts_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["cloud_accounts: credential_store_unavailable"]
    data = cloud_accounts_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def ml_jobs_reads_enabled() -> bool:
    return "ml-jobs" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_ml_jobs(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off daily configured forecast job count only."""
    if not ml_jobs_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["ml_jobs: credential_store_unavailable"]
    data = ml_jobs_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def faro_apps_reads_enabled() -> bool:
    return "faro-apps" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_faro_apps(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off daily count-only app inventory."""
    if not faro_apps_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["faro_apps: credential_store_unavailable"]
    data = faro_apps_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def irm_integrations_reads_enabled() -> bool:
    return "irm-integrations" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_irm_integrations(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off daily configured integration count; no activity data leaves the source."""
    if not irm_integrations_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["irm_integrations: credential_store_unavailable"]
    data = irm_integrations_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def irm_alert_groups_reads_enabled() -> bool:
    return "irm-alert-groups" in parse_product_reads(os.environ.get(PRODUCT_READS_ENV))


def gather_irm_alert_groups(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Default-off API-default-window IRM alert-group count only."""
    if not irm_alert_groups_reads_enabled():
        return {}, []
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["irm_alert_groups: credential_store_unavailable"]
    data = irm_alert_groups_src.probe_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    return data, errors


def disabled_inputs(cfg: config.Config) -> dict[str, dict[str, str]]:
    """Current deployment policy wins over carried payloads on every tier.

    Use the gatherers' eligibility predicates: never infer disabled from an empty
    payload, a zero population or a failed credential read.
    """
    enabled = {
        "slo_inventory": slo_reads_enabled(),
        "synthetic_inventory": synthetic_reads_enabled(),
        "irm_integrations": irm_integrations_reads_enabled(),
        "irm_alert_groups": irm_alert_groups_reads_enabled(),
        "faro_apps": faro_apps_reads_enabled(),
        "ml_jobs": ml_jobs_reads_enabled(),
        "cloud_accounts": cloud_accounts_reads_enabled(),
        "pdc_networks": pdc_networks_reads_enabled(),
        "reports_inventory": reports_reads_enabled(),
        "playlists_inventory": playlists_reads_enabled(),
        "library_panels_inventory": library_panels_reads_enabled(),
        "label_inventory": getattr(cfg, "label_inventory_enabled", False),
        "loki_volume": getattr(cfg, "loki_volume_enabled", False),
        "rule_inventory": getattr(cfg, "rule_inventory_enabled", False),
        "ai_billing": getattr(cfg, "ai_billing_enabled", False),
    }
    return {
        name: {"state": "disabled", "reason": "disabled by configuration"}
        for name, selected in enabled.items()
        if not selected
    }


# T2 owner inputs whose failure withholds only their own input, views and history. Every other
# owner failure still refuses all writes. D-LBL12 for labelling; the aggregate AI billing preview
# is an optional org-level estimate that must not stop the rest of the estate publishing.
T2_NON_BLOCKING_INPUTS = frozenset({"label_inventory", "ai_billing"})


def blocking_source_failures(tier: str, failures: list[str]) -> list[str]:
    """Owner failures that refuse every write for this tier."""
    return [name for name in failures if not (tier == "t2" and name in T2_NON_BLOCKING_INPUTS)]


def label_inventory_source_report(
    stacks: list[dict[str, Any]],
    payload: dict,
    errors: list[str] | None = None,
) -> dict:
    """Coverage in stack-signal units, left-joined to fresh scannable inventory only.

    Bounded partial reads are not complete inventories. Error counts describe classified
    unavailable stack-signal observations, NOT hidden internal exceptions. No register,
    names, values or exception text reaches the source health record.
    """
    live = [s for s in stacks if str(s.get("status", "")).lower() != "paused"]
    by_signal = {}
    for signal in label_inventory_src.SIGNALS:
        rows = {
            str(s["slug"]): (payload.get(str(s["slug"]), {}).get("signals", {}).get(signal) or {})
            for s in live
        }
        report = source_report(
            len(live),
            rows,
            available=lambda r: (
                r.get("state") in {"complete", "partial"}
                and r.get("reason") not in {"deadline", "missing_input"}
            ),
        )
        report["partial"] = sum(r.get("state") == "partial" for r in rows.values())
        reasons: dict[str, int] = {}
        for row in rows.values():
            if row.get("state") in {"complete", "partial"} and row.get("reason") not in {
                "deadline",
                "missing_input",
            }:
                continue
            # Closed classes only, even if a missing/malformed record contains arbitrary text.
            reason = row.get("reason")
            if reason not in ("missing_input", "route_parked", "truncated", "deadline", "overflow"):
                reason = "missing_input"
            reasons[reason] = reasons.get(reason, 0) + 1
        report["unavailable_reasons"] = reasons
        # Round the complement so exact 16/20 is not rejected by binary 1 - 0.80 rounding.
        report["healthy"] = not live or (
            report["unavailable"] / len(live) <= round(1 - LABEL_INVENTORY_FLOOR, 10)
        )
        by_signal[signal] = report
    expected = len(live) * len(by_signal)
    available = sum(r["available"] for r in by_signal.values())
    safe_classes = {
        f"{signal}: {reason}"
        for signal in label_inventory_src.SIGNALS
        for reason in ("missing_input", "route_parked", "truncated", "deadline", "overflow")
    }
    safe_errors = [error if error in safe_classes else "missing_input" for error in (errors or [])]
    report = source_report(
        expected, {str(n): True for n in range(available)}, available=bool, errors=safe_errors
    )
    report["healthy"] = not expected or (
        report["unavailable"] / expected <= round(1 - LABEL_INVENTORY_FLOOR, 10)
    )
    state = "available" if available == expected else ("partial" if available else "unavailable")
    return {
        **report,
        "unit": "stack-signals",
        "signals": by_signal,
        "state": state,
        "error_count_unit": "classified unavailable stack-signal observations",
    }


def gather_label_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[str]]:
    """Scan-owned observations; the source does not expose its internal exception count.

    A zero error_count proves no unavailable signal observations, not zero exceptions.
    Only fixed signal/reason classes leave this wrapper in logs or error lists.
    """
    enabled = getattr(cfg, "label_inventory_enabled", False)
    data = label_inventory_src.probe_all(
        client,
        stacks,
        cfg.cap,
        enabled=enabled,
        concurrency=cfg.concurrency,
        max_seconds=getattr(cfg, "label_inventory_budget_seconds", 900.0),
        static_names=getattr(cfg, "label_inventory_static_names", label_inventory_src.STATIC_NAMES),
    )
    if not enabled:
        return data, []
    report = label_inventory_source_report(stacks, data)
    errors: list[str] = []
    for signal, observed in report["signals"].items():
        reasons = observed["unavailable_reasons"]
        for reason, count in sorted(reasons.items()):
            errors.extend([f"{signal}: {reason}"] * count)
        console_log(
            "warn" if reasons else "info",
            "label inventory: signal availability",
            signal=signal,
            available=observed["available"],
            expected=observed["expected"],
            unavailable_reasons=reasons,
        )
    return data, errors


def gather_loki_volume(client, cfg, stacks):
    """D-VOL20: only a private bounded producer input; no names in diagnostics."""
    if not getattr(cfg, "loki_volume_enabled", False):
        return {}, []
    live = [s for s in stacks if str(s.get("status", "")).lower() != "paused"]
    return (
        loki_volume_src.probe_all(client, live, cfg.cap, enabled=True, concurrency=cfg.concurrency),
        [],
    )


def gather_rule_inventory(client, cfg, stacks):
    """D-RULE20: exact GET routes, count-only records; independently unknown peers."""
    if not getattr(cfg, "rule_inventory_enabled", False):
        return {}, []
    live = [s for s in stacks if str(s.get("status", "")).lower() != "paused"]
    return (
        rule_inventory_src.probe_all(
            client, live, cfg.cap, enabled=True, concurrency=cfg.concurrency
        ),
        [],
    )


_RULE_ROUTE_FIELDS = {
    "mimir_rules": ("mimir", ("rule_groups", "alerting_rules", "recording_rules")),
    "mimir_alerts": ("mimir", ("firing", "pending")),
    "loki_rules": ("loki", ("rule_groups", "alerting_rules", "recording_rules")),
    "alertmanager_alerts": ("alertmanager", ("active", "suppressed", "unprocessed")),
    "alertmanager_silences": (
        "alertmanager",
        ("silences_active", "silences_pending", "silences_expired"),
    ),
}


def producer_source_report(name, stacks, payload, *, enabled):
    """Left-join health to fresh stack/routes; 10% shared floor, never D-LBL12.

    Only classified counts leave this seam. An empty fresh estate is unknown,
    never a healthy zero-estate input. Every rule subroute independently clears
    the floor; successful peers retain their counts in an admitted payload.
    """
    if not enabled:
        return {
            **source_report(0, {}, available=bool),
            "state": "disabled",
            "reason": "not_selected",
        }
    live = [s for s in stacks if str(s.get("status", "")).lower() != "paused"]
    records = (payload or {}).get("stacks", {})
    if name == "loki_volume":
        joined = {str(s["slug"]): records.get(str(s["slug"])) or {} for s in live}
        report = source_report(len(live), joined, available=lambda r: r.get("state") == "complete")
    else:
        reports = {}
        for route, (family, fields) in _RULE_ROUTE_FIELDS.items():
            joined = {
                str(s["slug"]): (records.get(str(s["slug"])) or {}).get(family) or {} for s in live
            }
            reports[route] = source_report(
                len(live),
                joined,
                available=lambda r, fields=fields: all(
                    type(r.get(field)) is int and r[field] >= 0 for field in fields
                ),
            )
        available = sum(r["available"] for r in reports.values())
        report = source_report(
            len(live) * len(reports), {i: True for i in range(available)}, available=bool
        )
        report.update(
            routes=reports, unit="stack-routes", healthy=all(r["healthy"] for r in reports.values())
        )
    report["healthy"] = bool(live) and report["healthy"]
    report["state"] = (
        "available"
        if live and report["available"] == report["expected"]
        else "partial"
        if report["available"]
        else "unavailable"
    )
    if not live:
        report["reason"] = "unknown_estate"
    return report


def producer_diagnostic_scan(scan):
    """Private service values never enter --out, including future view attachments."""
    safe = {
        **scan,
        "data": {
            k: v
            for k, v in scan.get("data", {}).items()
            if k not in {"loki_volume", "loki_volume_top_services"}
        },
    }
    for field in ("views", "_emit"):
        value = safe.get(field)
        if not isinstance(value, dict):
            continue
        if field == "views":
            safe[field] = {k: v for k, v in value.items() if k != "loki_volume_top_services"}
        else:
            safe[field] = {
                **value,
                "views": {
                    k: v
                    for k, v in value.get("views", {}).items()
                    if k != "loki_volume_top_services"
                },
            }
    return safe


def gather_signal_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[str]]:
    """Daily atomic label inventory across all four signal databases using the org CAP."""
    errors: list[str] = []
    data = signal_inventory_src.probe_all(
        client,
        stacks,
        cfg.cap,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    available = [record for record in data.values() if record.get("available")]
    reasons: dict[str, int] = {}
    for record in data.values():
        if not record.get("available"):
            reason = str(record.get("reason") or "unknown")
            reasons[reason] = reasons.get(reason, 0) + 1
    console_log(
        "warn" if errors or len(available) < len(data) else "info",
        f"signal inventory: {len(available)}/{len(data)} stacks measured"
        + (f", not available: {reasons}" if reasons else ""),
    )
    return data, errors


def gather_ai_billing(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks,
    *,
    load_credentials: credentials.Loader | None = None,
):
    """Aggregate upstream; no identity-bearing billing result enters the collector."""
    if not getattr(cfg, "ai_billing_enabled", False):
        return {}, []
    if not cfg.write_stack:
        return {"available": False, "reason": "write_stack_missing"}, ["write_stack_missing"]
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable:
        return {}, ["credential_store_unavailable"]
    record = ai_billing_src.probe(
        client,
        stacks,
        creds,
        write_stack=cfg.write_stack,
        personal_allowance=getattr(cfg, "ai_personal_allowance", 40_000_000),
        system_allowance=getattr(cfg, "ai_system_allowance", 500_000_000),
    )
    errors = [] if record.get("available") else [record.get("reason", "unavailable")]
    console_log(
        "error" if errors else "info",
        "AI billing: unavailable" if errors else "AI billing: aggregate input available",
    )
    return record, errors


def gather_capability_adoption(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """One bounded org-usage read through the write stack's narrowly scoped reader."""
    if not cfg.write_stack:
        reason = capability_adoption_src.WRITE_STACK_MISSING
        return {"available": False, "reason": reason}, [reason]
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        console_log(
            "error",
            f"capability adoption: credential store unreadable - {exc}. The opportunity views are "
            f"WITHHELD rather than published as an estate of zero.",
        )
        return {}, [f"credential store: {exc}"]
    record = capability_adoption_src.probe(
        client,
        stacks,
        creds,
        write_stack=cfg.write_stack,
    )
    errors = (
        []
        if record.get("available")
        else [f"{record.get('reason')}: {record.get('detail', '')}".strip()]
    )
    console_log(
        "info" if record.get("available") else "error",
        "capability adoption: org usage input available"
        if record.get("available")
        else f"capability adoption: unavailable - {errors[0]}",
    )
    return record, errors


def gather_loki_config(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Daily effective Loki limits and independent self-serve retention requests."""
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        # The org CAP can still read effective limits. Preserve that evidence in the in-memory record;
        # source health below prevents this failed owner run from replacing the last good T2 envelope.
        creds = {}
        errors.append(f"credential store: {exc}")
    data = loki_config_src.probe_all(
        client,
        stacks,
        cfg.cap,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
        # Each configured retention selector is probed for matching streams, so a stack below policy
        # with no such stream is reported apart from one actually losing those logs early.
        presence_selectors=tuple(
            policy["selector"] for policy in getattr(cfg, "expected_retention_policy", ())
        ),
    )
    limits = sum(bool((record.get("limits") or {}).get("available")) for record in data.values())
    requests = sum(
        bool((record.get("change_requests") or {}).get("available")) for record in data.values()
    )
    console_log(
        "warn" if errors or limits < len(data) or requests < len(data) else "info",
        f"Loki retention: effective limits readable on {limits}/{len(data)} stacks; "
        f"change requests readable on {requests}/{len(data)} stacks",
    )
    presence = [
        probe
        for record in data.values()
        for probe in (record.get("stream_presence") or {}).values()
    ]
    if presence:
        readable = sum(bool(probe.get("available")) for probe in presence)
        console_log(
            "warn" if readable < len(presence) else "info",
            f"Loki retention: policy stream presence readable for {readable}/{len(presence)} "
            "stack-selectors",
        )
    return data, errors


def gather_dashboard_inventory(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Complete dashboard catalogue joined to the independently measured 31-day opening set."""
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        return {}, [f"credential store: {exc}"]
    catalog = stack_catalog.probe_dashboards_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        include_detail=cfg.dashboard_detail_enabled,
        on_error=lambda slug, msg: errors.append(f"{slug}: dashboard inventory: {msg}"),
    )
    activity = usage_insights.probe_dashboard_activity_all(
        stacks,
        creds,
        concurrency=cfg.concurrency,
        client=client,
        on_error=lambda slug, msg: errors.append(f"{slug}: dashboard activity: {msg}"),
    )
    merged: dict[str, Any] = {}
    for stack in stacks:
        slug = str(stack.get("slug") or "")
        if not slug or stack.get("status") == "paused":
            continue
        inventory = catalog.get(slug) or {}
        observed = activity.get(slug) or {}
        if not inventory.get("available"):
            merged[slug] = inventory or {
                "slug": slug,
                "available": False,
                "reason": "not_measured",
                "detail": "dashboard catalogue returned no record",
            }
            continue
        merged[slug] = {
            "slug": slug,
            "available": True,
            "window": usage_insights.ACTIVITY_WINDOW,
            "dashboards": inventory.get("dashboards") or [],
            "detail_enabled": bool(inventory.get("detail_enabled")),
            "detail_available": inventory.get("detail_available") is not False,
            "detail_reason": inventory.get("detail_reason", ""),
            "activity_available": bool(observed.get("available")),
            "activity_reason": ""
            if observed.get("available")
            else observed.get("reason", "not_measured"),
            "activity_detail": "" if observed.get("available") else observed.get("detail", ""),
            "opened": observed.get("opened") or [],
        }
    known = sum(
        len(record.get("dashboards") or []) for record in merged.values() if record.get("available")
    )
    measured = sum(1 for record in merged.values() if record.get("activity_available"))
    console_log(
        "warn" if errors or measured < len(merged) else "info",
        f"dashboard inventory: {known} dashboards; 31-day activity measured on "
        f"{measured}/{len(merged)} stacks",
    )
    return merged, errors


def gather_datasource_query_cost(
    client: ReadOnlyClient,
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    *,
    load_credentials: credentials.Loader | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Bounded per-stack query cost joined to the read-only datasource catalogue."""
    errors: list[str] = []
    try:
        creds = (load_credentials or credentials.load_all)()
    except credentials.StoreUnavailable as exc:
        return {}, [f"credential store: {exc}"]
    catalog = stack_catalog.probe_datasources_all(
        client,
        stacks,
        creds,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: datasource inventory: {msg}"),
    )
    costs = usage_insights.probe_datasource_cost_all(
        stacks,
        creds,
        concurrency=cfg.concurrency,
        client=client,
        on_error=lambda slug, msg: errors.append(f"{slug}: datasource query cost: {msg}"),
    )
    merged: dict[str, Any] = {}
    for stack in stacks:
        slug = str(stack.get("slug") or "")
        if not slug or stack.get("status") == "paused":
            continue
        measured = costs.get(slug) or {}
        inventory = catalog.get(slug) or {}
        if not measured.get("available"):
            merged[slug] = measured or {
                "slug": slug,
                "available": False,
                "reason": "not_measured",
                "detail": "query-cost source returned no record",
            }
            continue
        # A cost-bearing UID without its datasource name is not the approved product. A catalogue
        # failure must therefore make this stack UNKNOWN, not publish an opaque identifier as though
        # it were an actionable measured finding. A UID missing from an otherwise successful catalogue
        # is retained below because it can legitimately name a datasource deleted after the query event.
        if not inventory.get("available"):
            inventory_reason = str(inventory.get("reason") or "datasource_inventory_unavailable")
            inventory_detail = str(
                inventory.get("detail") or "datasource inventory returned no record"
            )
            merged[slug] = {
                "slug": slug,
                "available": False,
                "reason": inventory_reason,
                "detail": f"datasource inventory: {inventory_detail}",
            }
            continue
        merged[slug] = {
            "slug": slug,
            "available": True,
            "window": usage_insights.WINDOW,
            "costs": measured.get("costs") or [],
            "inventory_available": bool(inventory.get("available")),
            "inventory_reason": ""
            if inventory.get("available")
            else inventory.get("reason", "not_measured"),
            "inventory_detail": "" if inventory.get("available") else inventory.get("detail", ""),
            "datasources": inventory.get("datasources") or [],
        }
    retained = sum(
        len(record.get("costs") or []) for record in merged.values() if record.get("available")
    )
    available = sum(1 for record in merged.values() if record.get("available"))
    console_log(
        "warn" if errors or available < len(merged) else "info",
        f"datasource query cost: {retained} bounded rows across {available}/{len(merged)} stacks",
    )
    return merged, errors


def assistant_gaps(
    cfg: config.Config,
    stacks: list[dict[str, Any]],
    assistant: dict[str, Any] | None,
    *,
    gathered: bool,
) -> dict[str, str]:
    """First-seen stamps for the credential gaps, so the coverage alert can watch an AGE (PLAN 17D).

    `gathered` is the whole point. Only the tier that actually MEASURED the estate may stamp a new gap or
    clear a healed one; a tier working from a hydrated payload up to three days old would resurrect a gap
    the provisioner has already fixed, and the alert would never clear.
    """
    if not assistant:
        return {}
    if not gathered:
        return gapstate.load(bucket=s3emit.BUCKET)
    missing = ai_pillar.missing_slugs(stacks, assistant, cfg.opt_out)
    state = gapstate.update(missing, bucket=s3emit.BUCKET, dry_run=cfg.dry_run)
    if missing:
        console_log(
            "warn",
            f"assistant: {len(missing)} stack(s) awaiting a credential: "
            f"{', '.join(missing[:8])}{' …' if len(missing) > 8 else ''}",
        )
    return state


def _fetch_inventory(client: ReadOnlyClient, cfg: config.Config):
    """Observe the owned fresh read without changing its return or exception contract."""
    recorder = outcome_events.current()
    started = recorder.now() if recorder else None
    try:
        stacks = gcom.fetch_inventory(client, cfg)
    except Exception:
        if recorder:
            recorder.inventory(
                "failed",
                reason="read_failed",
                read_started_at=started,
                read_completed_at=recorder.now(),
            )
        raise
    if recorder:
        recorder.inventory(
            "success" if stacks else "failed",
            reason="none" if stacks else "empty",
            count=len(stacks) if stacks else None,
            read_started_at=started,
            read_completed_at=recorder.now(),
        )
    return stacks


def run_t1(client: ReadOnlyClient, cfg: config.Config) -> dict[str, Any]:
    stacks = _fetch_inventory(client, cfg)
    bucket = s3emit.BUCKET
    read_s3 = bool(bucket) or not cfg.dry_run
    groups = load_stack_groups(bucket=bucket) if stacks and read_s3 else {}
    inventory_evidence = getattr(stacks, "evidence", None)
    coverage = Coverage(tier=cfg.tier, total=len(stacks))
    for s in stacks:
        if s.get("status") == "paused":
            coverage.record_skipped(str(s["slug"]), "paused")
        else:
            coverage.record_ok(str(s["slug"]))

    resolver = InstanceResolver(stacks)
    collisions = resolver.cross_stack_collisions()
    policies = gcom.fetch_access_policies(client, cfg, stacks)
    org_members: dict[str, Any] = {}
    org_member_errors: list[str] = []
    try:
        org_members = gcom.fetch_org_members(client, cfg)
    except Exception as exc:  # noqa: BLE001 - source health carries the bounded reason
        reason = f"{type(exc).__name__}: {exc}"
        org_member_errors.append(reason)
        console_log(
            "error",
            f"org members: unavailable  -  {reason}. Membership metrics and view are WITHHELD.",
        )
    fleet_data, fleet_errors = gather_fleet(cfg, stacks)

    # Fleet is an independently failing per-stack source, not part of the one-shot inventory read.
    # Its honest population is active stacks that advertise a Fleet endpoint: a stack with no endpoint
    # is not a failed Fleet read. One responding endpoint out of hundreds must not become a tiny but
    # confidently-current estate total, so apply the same publication floor as T2's stack-local inputs.
    fleet_expected = sum(
        1
        for stack in stacks
        if stack.get("status") != "paused" and stack.get("agentManagementInstanceUrl")
    )
    sources = {
        "org_members": {
            **source_report(
                1,
                {"org": org_members} if org_members else {},
                available=lambda record: record.get("state") == "ok",
                errors=org_member_errors,
            ),
            "unit": "org response",
        },
        "fleet": source_report(
            fleet_expected,
            fleet_data,
            available=lambda record: bool(record.get("available")),
            errors=fleet_errors,
        ),
    }
    source_failures = sorted(name for name, report in sources.items() if not report["healthy"])
    publishable, unavailable_inputs = publication_inputs(
        {"org_members": org_members, "fleet": fleet_data},
        sources,
    )

    # Hydrate T2's per-stack detail and T3's data plane from their latest scans, so the hourly tier
    # publishes a COMPLETE view set rather than flattening nine views it cannot compute (PLAN 16.1).
    # Leaving them as None here was not a safe default: the pillars' honest `None` was overwritten onto
    # the bucket on top of T3's real figures every hour.
    hydrate_inputs = (
        hydrate.hydrate if read_s3 else partial(hydrate.hydrate, loader=lambda _tier, _bucket: None)
    )
    inputs, prov = hydrate_inputs(
        cfg.tier,
        {"access_policies": policies, **publishable},
        unavailable={**unavailable_inputs, **disabled_inputs(cfg)},
        enabled=set(hydrate.INPUT_OWNER) - disabled_inputs(cfg).keys(),
        bucket=bucket,
    )
    rate_card = load_ratecard(bucket=bucket) if read_s3 else None
    metrics, views, view_coverage = compose.build_all(
        stacks,
        coverage,
        gap_first_seen=assistant_gaps(cfg, stacks, inputs.get("assistant"), gathered=False),
        ratecard=rate_card,
        stack_groups=groups,
        score_weights=getattr(cfg, "coverage_score_weights", None),
        expected_retention_policy=getattr(cfg, "expected_retention_policy", ()),
        fleet_default_scrape_interval_seconds=getattr(
            cfg, "fleet_default_scrape_interval_seconds", 60.0
        ),
        label_inventory_tunables=getattr(cfg, "label_inventory_tunables", None),
        **label_inventory_src.composition_inputs(inputs),
    )
    scan_inputs = prov

    # Republish the weekly T3 series so they resolve between T3 runs (PLAN 5.3). Without this every
    # Pillar B/D/F panel is empty for 99.95% of the week.
    carried: list[tuple[str, dict[str, str], float]] = []
    report: dict[str, Any] = {"available": False, "carried": 0, "age_seconds": None}
    try:
        state = carry.load_state("t3", bucket=bucket) if read_s3 else {}
    except carry.StateUnavailable as exc:
        console_log("warn", f"carry-forward: no t3 state ({exc})  -  run `./scan.py --tier t3`")
    else:
        # The live slug set is the authority on what exists (golden rule: the estate is
        # discovered, never configured). Without it a decommissioned stack's T3 series would be
        # re-stamped as current for up to MAX_CARRY_AGE.
        # Compare publication identities before deduplication. A legacy unprojected
        # Assistant series can be the same observation freshly hydrated as other/other;
        # projecting only the combined output would add that observation twice.
        metrics = project_metric_domains(metrics)
        # Validate freshness without inspecting the payload: rejected legacy state may have
        # malformed labels. Reuse carry's policy and one clock instant for both passes.
        carry_now = dt.datetime.now(dt.UTC)
        carried, report = carry.carry_forward(
            metrics, {**state, "metrics": []} if state else state, now=carry_now
        )
        if report["available"] and not report["too_old"]:
            projected_state = {**state, "metrics": project_metric_domains(state.get("metrics", []))}
            carried, report = carry.carry_forward(
                metrics,
                projected_state,
                now=carry_now,
                live_stacks={str(s["slug"]) for s in stacks},
            )
        # These additive Adaptive estate metrics are deliberately absent from live composition
        # unless all required reads are complete. Carry must not undo that coverage decision by
        # re-stamping an older complete estate over today's partial live inventory.
        adaptive_totals = {
            "gcinsight_cost_adaptive_rules_applied_total",
            "gcinsight_cost_stacks_without_adaptive",
            "gcinsight_value_savings_identified_series",
            "gcinsight_value_savings_unused_series",
            "gcinsight_value_savings_identified_currency",
            "gcinsight_value_savings_unused_currency",
        }
        live_names = {name for name, _, _ in metrics}
        carried = [
            series
            for series in carried
            if series[0] not in adaptive_totals or series[0] in live_names
        ]
        report["carried"] = len(carried)
        if report["too_old"]:
            console_log(
                "warn",
                f"carry-forward: t3 state is {report['age_seconds']}s old  -  REFUSING to republish. "
                f"Panels go empty, which is the honest signal.",
            )
        else:
            console_log(
                "info",
                f"carry-forward: +{report['carried']} series from t3 "
                f"({report['age_seconds']}s old, {report['skipped_live']} already live)",
            )
    metrics = metrics + carried + carry.report_metrics(report, cfg.tier)

    scan = envelope(
        cfg,
        coverage,
        # `fleet` too. An input a tier OWNS but does not persist is invisible to every other tier -
        # `hydrate` reads inputs out of `scans/<tier>/latest.json`, and the symptom is not an error but
        # panels carrying at most one sample in the dashboards' default window.
        {"stacks": stacks, "access_policies": policies, **publishable},
        inventory_evidence=inventory_evidence,
        extra={
            "cross_stack_id_collisions": len(collisions),
            "requests": client.attempts.requests,
            "retries": client.attempts.retries,
            "series_emitted": len(metrics),
            "error_samples": (org_member_errors + fleet_errors)[:10],
            "sources": sources,
            "source_failures": source_failures,
            "sources_healthy": not source_failures,
            "scan_healthy": not coverage.should_abort and not source_failures,
        },
    )
    scan["meta"]["inputs"] = scan_inputs
    scan["_emit"] = {"metrics": metrics, "views": views, "view_coverage": view_coverage}
    return scan


def run_t2(client: ReadOnlyClient, cfg: config.Config) -> dict[str, Any]:
    stacks = _fetch_inventory(client, cfg)
    groups = load_stack_groups(bucket=s3emit.BUCKET) if stacks else {}
    inventory_evidence = getattr(stacks, "evidence", None)
    slugs = [str(s["slug"]) for s in stacks]
    if cfg.stack:
        slugs = [s for s in slugs if s == cfg.stack] or [cfg.stack]
    elif cfg.limit:
        slugs = slugs[: cfg.limit]

    selected = [s for s in stacks if str(s["slug"]) in set(slugs)]
    coverage = ScanCoverage(tier=cfg.tier, total=len(selected))
    # Reserve the bounded privacy sample before slower daily gatherers can consume the tier deadline.
    # The source spends at most a quarter of remaining time (and at most 15 minutes), leaving the
    # existing daily inputs their budget. Exhausted/partial reads are explicit, never a clean audit.
    label_risk = label_risk_src.probe_all(client, selected, cfg.cap, concurrency=cfg.concurrency)
    # Default-off source-only stage: <=900s and <=a quarter of remaining time, after label_risk
    # and BEFORE gcom detail and every other daily gatherer. Exhaustion is partial/deadline.
    label_inventory_enabled = getattr(cfg, "label_inventory_enabled", False)
    label_inventory, label_inventory_errors = gather_label_inventory(client, cfg, selected)
    loki_volume, _ = gather_loki_volume(client, cfg, selected)
    rule_inventory, _ = gather_rule_inventory(client, cfg, selected)
    errors: list[str] = list(label_inventory_errors)
    detail = gcom.fetch_all_stack_detail(
        client, cfg, selected, coverage, on_error=lambda slug, msg: errors.append(f"{slug}: {msg}")
    )
    # One anonymous catalogue gather from fresh inventory, not detail/payload keys. Attach only to
    # successful live records; catalogue failure must never manufacture a healthy detail record.
    catalogue = plugin_catalog.fetch_catalogue(client, stacks)
    for stack in selected:
        slug = str(stack["slug"])
        if slug in detail:
            counts = stack.get("datasourceCnts")
            detail[slug]["plugin_catalogue"] = (
                {name: catalogue[name] for name in counts if name in catalogue}
                if isinstance(counts, dict)
                else {}
            )
    # Share one lazy snapshot across this run only. A failed sweep raises without populating
    # the cache, so the next eligible source can retry after the current source reports its gap.
    load_credentials = cache(credentials.load_all)
    service_accounts, service_account_errors = gather_service_accounts(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += service_account_errors
    assistant, assistant_errors = gather_assistant(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += assistant_errors
    insights_data, insights_errors = gather_insights(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += insights_errors
    dashboard_inventory, dashboard_inventory_errors = gather_dashboard_inventory(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += dashboard_inventory_errors
    datasource_query_cost, datasource_query_cost_errors = gather_datasource_query_cost(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += datasource_query_cost_errors
    adaptive_logs, adaptive_logs_errors = gather_adaptive_logs(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += adaptive_logs_errors
    adaptive_traces, adaptive_traces_errors = gather_adaptive_traces(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += adaptive_traces_errors
    pubdash, pubdash_errors = gather_public_dashboards(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += pubdash_errors
    alert_routing, alert_routing_errors = gather_alert_routing(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += alert_routing_errors
    slo_inventory, slo_inventory_errors = gather_slo_inventory(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += slo_inventory_errors
    synthetic_inventory, synthetic_inventory_errors = gather_synthetic_inventory(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += synthetic_inventory_errors
    irm_integrations, irm_integrations_errors = gather_irm_integrations(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += irm_integrations_errors
    irm_alert_groups, irm_alert_groups_errors = gather_irm_alert_groups(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += irm_alert_groups_errors
    ml_jobs, ml_jobs_errors = gather_ml_jobs(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += ml_jobs_errors
    pdc_networks, pdc_networks_errors = gather_pdc_networks(
        client, cfg, selected, inventory=stacks, load_credentials=load_credentials
    )
    errors += pdc_networks_errors
    reports_inventory, reports_inventory_errors = gather_reports_inventory(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += reports_inventory_errors
    playlists_inventory, playlists_inventory_errors = gather_playlists_inventory(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += playlists_inventory_errors
    library_panels_inventory, library_panels_inventory_errors = gather_library_panels_inventory(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += library_panels_inventory_errors
    cloud_accounts, cloud_accounts_errors = gather_cloud_accounts(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += cloud_accounts_errors
    faro_apps, faro_apps_errors = gather_faro_apps(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += faro_apps_errors
    signal_inventory, signal_inventory_errors = gather_signal_inventory(client, cfg, selected)
    errors += signal_inventory_errors
    capability_adoption, capability_adoption_errors = gather_capability_adoption(
        # The datasource exists on the write stack even when a diagnostic --stack/--limit selects a
        # different target. The source still discovers that host from the full live inventory; compose
        # then left-joins the result only to the selected diagnostic population.
        client,
        cfg,
        stacks,
        load_credentials=load_credentials,
    )
    errors += capability_adoption_errors
    ai_billing, ai_billing_errors = gather_ai_billing(
        client, cfg, stacks, load_credentials=load_credentials
    )
    errors += ai_billing_errors
    loki_config, loki_config_errors = gather_loki_config(
        client, cfg, selected, load_credentials=load_credentials
    )
    errors += loki_config_errors

    # Decide publication eligibility BEFORE hydration or composition. A non-empty per-stack mapping is
    # not an available estate input: 1 success plus 268 failures is partial, not a tiny but valid total.
    expected = coverage.scannable
    gathered_inputs = {
        "stack_detail": detail,
        "service_accounts": service_accounts,
        "assistant": assistant,
        "insights": insights_data,
        "dashboard_inventory": dashboard_inventory,
        "datasource_query_cost": datasource_query_cost,
        "adaptive_logs": adaptive_logs,
        "adaptive_traces": adaptive_traces,
        "public_dashboards": pubdash,
        "alert_routing": alert_routing,
        "slo_inventory": slo_inventory,
        "synthetic_inventory": synthetic_inventory,
        "irm_integrations": irm_integrations,
        "irm_alert_groups": irm_alert_groups,
        "faro_apps": faro_apps,
        "ml_jobs": ml_jobs,
        "pdc_networks": pdc_networks,
        "reports_inventory": reports_inventory,
        "playlists_inventory": playlists_inventory,
        "library_panels_inventory": library_panels_inventory,
        "cloud_accounts": cloud_accounts,
        "signal_inventory": signal_inventory,
        "capability_adoption": capability_adoption,
        "ai_billing": ai_billing,
        "loki_config": loki_config,
        "label_risk": label_risk,
        "label_inventory": label_inventory,
        "loki_volume": loki_volume,
        "rule_inventory": rule_inventory,
    }
    sources = {
        "loki_volume": producer_source_report(
            "loki_volume", selected, loki_volume, enabled=getattr(cfg, "loki_volume_enabled", False)
        ),
        "rule_inventory": producer_source_report(
            "rule_inventory",
            selected,
            rule_inventory,
            enabled=getattr(cfg, "rule_inventory_enabled", False),
        ),
        "label_inventory": (
            label_inventory_source_report(selected, label_inventory, label_inventory_errors)
            if label_inventory_enabled
            else {**source_report(0, {}, available=bool), "reason": "not_selected"}
        ),
        "label_risk": source_report(
            expected, label_risk, available=lambda r: bool(r.get("available"))
        ),
        "stack_detail": source_report(expected, detail, available=lambda _r: True),
        "service_accounts": source_report(
            expected,
            service_accounts,
            available=lambda r: r.get("state") == sa_src.OK,
            errors=service_account_errors,
        ),
        "assistant": source_report(
            expected,
            assistant,
            available=lambda r: bool(r.get("available")),
            errors=assistant_errors,
        ),
        "insights": source_report(
            expected,
            insights_data,
            available=lambda r: bool(r.get("available")),
            errors=insights_errors,
        ),
        # Dashboard inventory availability is the publication floor. Activity gaps remain as explicit
        # UNKNOWN rows rather than causing known dashboard identities to disappear.
        "dashboard_inventory": source_report(
            expected,
            dashboard_inventory,
            available=lambda r: bool(r.get("available")),
            errors=dashboard_inventory_errors,
        ),
        # Cost measurement is required; datasource-name resolution may fail independently and then
        # retains the UID with an explicit unresolved name rather than dropping the cost row.
        "datasource_query_cost": source_report(
            expected,
            datasource_query_cost,
            available=lambda r: bool(r.get("available")),
            errors=datasource_query_cost_errors,
        ),
        "adaptive_logs": source_report(
            expected,
            adaptive_logs,
            available=lambda r: bool(r.get("available")),
            errors=adaptive_logs_errors,
        ),
        "adaptive_traces": source_report(
            expected,
            adaptive_traces,
            available=lambda r: bool(r.get("available")),
            errors=adaptive_traces_errors,
        ),
        "public_dashboards": source_report(
            expected,
            pubdash,
            available=lambda r: bool(r.get("available")),
            errors=pubdash_errors,
        ),
        "alert_routing": source_report(
            expected,
            alert_routing,
            available=lambda r: bool(r.get("available")),
            errors=alert_routing_errors,
        ),
        "reports_inventory": source_report(
            expected if reports_reads_enabled() else 0,
            reports_inventory,
            available=lambda r: bool(r.get("available")),
            errors=reports_inventory_errors,
        ),
        "library_panels_inventory": {
            **source_report(
                expected if library_panels_reads_enabled() else 0,
                library_panels_inventory,
                available=lambda r: r.get("available") is True,
                errors=library_panels_inventory_errors,
            ),
            **({"reason": "not_selected"} if not library_panels_reads_enabled() else {}),
        },
        "playlists_inventory": source_report(
            expected if playlists_reads_enabled() else 0,
            playlists_inventory,
            available=lambda r: bool(r.get("available")),
            errors=playlists_inventory_errors,
        ),
        "pdc_networks": source_report(
            expected if pdc_networks_reads_enabled() else 0,
            pdc_networks,
            available=lambda r: bool(r.get("available")),
            errors=pdc_networks_errors,
        ),
        "cloud_accounts": source_report(
            expected if cloud_accounts_reads_enabled() else 0,
            cloud_accounts,
            available=lambda r: bool(r.get("available")),
            errors=cloud_accounts_errors,
        ),
        "ml_jobs": source_report(
            expected if ml_jobs_reads_enabled() else 0,
            ml_jobs,
            available=lambda r: bool(r.get("available")),
            errors=ml_jobs_errors,
        ),
        "faro_apps": source_report(
            expected if faro_apps_reads_enabled() else 0,
            faro_apps,
            available=lambda r: bool(r.get("available")),
            errors=faro_apps_errors,
        ),
        "irm_integrations": source_report(
            expected if irm_integrations_reads_enabled() else 0,
            irm_integrations,
            available=lambda r: bool(r.get("available")),
            errors=irm_integrations_errors,
        ),
        "irm_alert_groups": source_report(
            expected if irm_alert_groups_reads_enabled() else 0,
            irm_alert_groups,
            available=lambda r: bool(r.get("available")),
            errors=irm_alert_groups_errors,
        ),
        "slo_inventory": source_report(
            expected if slo_reads_enabled() else 0,
            slo_inventory,
            available=lambda r: bool(r.get("available")),
            errors=slo_inventory_errors,
        ),
        "synthetic_inventory": {
            **synthetic_source_report(
                expected if synthetic_reads_enabled() else 0,
                synthetic_inventory,
                synthetic_inventory_errors,
            ),
            **({"reason": "not_selected"} if not synthetic_reads_enabled() else {}),
        },
        "signal_inventory": source_report(
            expected,
            signal_inventory,
            available=lambda r: bool(r.get("available")),
            errors=signal_inventory_errors,
        ),
        "ai_billing": {
            **source_report(
                1 if getattr(cfg, "ai_billing_enabled", False) else 0,
                {"org": ai_billing},
                available=lambda r: bool(r.get("available")),
                errors=ai_billing_errors,
            ),
            "unit": "org AI aggregate response",
        },
        "capability_adoption": {
            **source_report(
                1,
                {"org": capability_adoption},
                available=lambda r: bool(r.get("available")),
                errors=capability_adoption_errors,
            ),
            "unit": "org usage response",
        },
        # One compound input, two independent read domains. Both must clear the owner publication
        # floor; inside the payload, an individual failure withholds only that domain's row.
        "loki_config_limits": source_report(
            expected,
            loki_config,
            available=lambda r: bool((r.get("limits") or {}).get("available")),
            errors=loki_config_errors,
        ),
        "loki_config_change_requests": source_report(
            expected,
            loki_config,
            available=lambda r: bool((r.get("change_requests") or {}).get("available")),
            errors=loki_config_errors,
        ),
    }
    for name in disabled_inputs(cfg):
        sources[name].update(state="disabled", reason="not_selected")
    source_failures = sorted(name for name, report in sources.items() if not report["healthy"])
    publication_failures = blocking_source_failures(cfg.tier, source_failures)
    # History is not an own-input rescue. Write only after every ordinary publication guard.
    history_admitted = (
        bool(stacks)
        and bool(selected)
        and not publication_failures
        and not coverage.should_abort
        and not (cfg.limit or cfg.stack)
        and ai_billing.get("available") is True
        and bool(s3emit.BUCKET)
    )
    if history_admitted:
        try:
            ai_billing["history"] = ai_history.update(
                ai_billing, stacks, bucket=s3emit.BUCKET, dry_run=cfg.dry_run
            )
        except ai_history.HistoryError:
            # Closed reason only, withhold latest input/views and preserve the prior state.
            sources["ai_billing"] = {
                **source_report(1, {}, available=lambda r: False, errors=["history_unavailable"]),
                "unit": "org AI aggregate response",
            }
            gathered_inputs["ai_billing"] = {}
            ai_billing_errors.append("history_unavailable")
            errors.append("AI billing history unavailable")
            source_failures = sorted(
                name for name, report in sources.items() if not report["healthy"]
            )
            publication_failures = blocking_source_failures(cfg.tier, source_failures)
    publishable_inputs, unavailable_inputs = publication_inputs(gathered_inputs, sources)

    # Pillar C's user recency, Pillar E's service-account and plugin-drift halves, all of Pillar I, and
    # all of Pillar J.
    inputs, prov = hydrate.hydrate(
        cfg.tier,
        publishable_inputs,
        unavailable={**unavailable_inputs, **disabled_inputs(cfg)},
        enabled=set(hydrate.INPUT_OWNER) - disabled_inputs(cfg).keys(),
        bucket=s3emit.BUCKET,
    )
    rate_card = load_ratecard(bucket=s3emit.BUCKET)
    metrics, views, view_coverage = compose.build_all(
        selected,
        coverage,
        gap_first_seen=assistant_gaps(
            cfg,
            selected,
            inputs.get("assistant"),
            # This is an S3 side-write BEFORE run()'s final publication guards. Apply primary
            # coverage and non-dry-run subset refusal here too, not only source-health refusal.
            # D-LBL12 still allows a healthy full-estate Assistant update despite label failure;
            # limited dry-runs retain their read/merge computation without writing state.
            gathered=(
                bool(stacks)
                and bool(selected)
                and not publication_failures
                and not coverage.should_abort
                and (cfg.dry_run or not (cfg.limit or cfg.stack))
                and "assistant" in publishable_inputs
            ),
        ),
        ratecard=rate_card,
        stack_groups=groups,
        score_weights=getattr(cfg, "coverage_score_weights", None),
        expected_retention_policy=getattr(cfg, "expected_retention_policy", ()),
        fleet_default_scrape_interval_seconds=getattr(
            cfg, "fleet_default_scrape_interval_seconds", 60.0
        ),
        label_inventory_tunables=getattr(cfg, "label_inventory_tunables", None),
        **label_inventory_src.composition_inputs(inputs),
    )
    scan_inputs = prov

    scan = envelope(
        cfg,
        coverage,
        # `insights` too. Without it in the envelope the sweep runs, composes, and is then invisible to
        # every other tier: `hydrate` reads inputs out of `scans/<tier>/latest.json`, so an input that is
        # gathered but not persisted cannot be hydrated and every Pillar J panel would carry at most one
        # sample in the dashboards' default window.
        publishable_inputs,
        inventory_evidence=inventory_evidence,
        extra={
            "requests": client.attempts.requests,
            "retries": client.attempts.retries,
            "error_samples": errors[:10],
            "series_emitted": len(metrics),
            "sources": sources,
            "source_failures": source_failures,
            "sources_healthy": not source_failures,
            "scan_healthy": not coverage.should_abort and not source_failures,
        },
    )
    scan["meta"]["inputs"] = scan_inputs
    scan["_emit"] = {"metrics": metrics, "views": views, "view_coverage": view_coverage}
    return scan


def run_t3(client: ReadOnlyClient, cfg: config.Config) -> dict[str, Any]:
    """Six-hourly: cardinality, Adaptive Metrics recommendations, Fleet Management inventory."""
    stacks = _fetch_inventory(client, cfg)
    groups = load_stack_groups(bucket=s3emit.BUCKET) if stacks else {}
    inventory_evidence = getattr(stacks, "evidence", None)
    if cfg.stack:
        stacks = [s for s in stacks if str(s["slug"]) == cfg.stack]
    elif cfg.limit:
        stacks = stacks[: cfg.limit]

    coverage = ScanCoverage(tier=cfg.tier, total=len(stacks))
    errors: list[str] = []
    data = dataplane.probe_all(
        client,
        cfg.cap,
        stacks,
        coverage,
        concurrency=cfg.concurrency,
        on_error=lambda slug, msg: errors.append(f"{slug}: {msg}"),
    )
    # The richest tier: Pillars B, D and F only become real here, and Pillar E gains Fleet Management.
    inputs, prov = hydrate.hydrate(
        cfg.tier,
        {"dataplane": data},
        unavailable=disabled_inputs(cfg),
        enabled=set(hydrate.INPUT_OWNER) - disabled_inputs(cfg).keys(),
        bucket=s3emit.BUCKET,
    )
    rate_card = load_ratecard(bucket=s3emit.BUCKET)
    metrics, views, view_coverage = compose.build_all(
        stacks,
        coverage,
        gap_first_seen=assistant_gaps(cfg, stacks, inputs.get("assistant"), gathered=False),
        ratecard=rate_card,
        stack_groups=groups,
        score_weights=getattr(cfg, "coverage_score_weights", None),
        expected_retention_policy=getattr(cfg, "expected_retention_policy", ()),
        fleet_default_scrape_interval_seconds=getattr(
            cfg, "fleet_default_scrape_interval_seconds", 60.0
        ),
        label_inventory_tunables=getattr(cfg, "label_inventory_tunables", None),
        **label_inventory_src.composition_inputs(inputs),
    )
    scan_inputs = prov

    scan = envelope(
        # `stacks` too, so the Loki detail events can pair inventory with the cardinality and Adaptive
        # findings  -  which is the whole point of the T3 sweep.
        cfg,
        coverage,
        {"dataplane": data, "stacks": stacks},
        inventory_evidence=inventory_evidence,
        extra={
            "requests": client.attempts.requests,
            "retries": client.attempts.retries,
            "by_status": client.attempts.by_status,
            "error_samples": errors[:10],
            "series_emitted": len(metrics),
        },
    )
    scan["meta"]["inputs"] = scan_inputs
    scan["_emit"] = {"metrics": metrics, "views": views, "view_coverage": view_coverage}
    return scan


def run_t4(client: ReadOnlyClient, cfg: config.Config) -> dict[str, Any]:
    """Estate diff over every window in `diff.WINDOWS`. Reads prior scans from S3, no API calls.

    Compares the latest scan against the one nearest each window's target, NOT the two most recent
    (PLAN 5.6). Since 2026-08-19 T4 runs daily and publishes BOTH a week-over-week and a day-over-day
    diff (PLAN 13.2), each to its own view key.

    **Each window succeeds or fails independently.** A young deployment, or one where T3 has been down,
    can legitimately support one window and not the other  -  the daily diff needs a 12-hour baseline and
    refuses anything past 3 days, while the weekly needs a full day and allows up to 21. Failing one must
    not suppress the other, and neither is an error.
    """
    coverage = Coverage(tier=cfg.tier, total=0)
    views: dict[str, list[dict[str, Any]]] = {}
    payload: dict[str, Any] = {}
    for window in diff.WINDOWS:
        # Prefer t3  -  it carries the data plane, so the diff can cover Adaptive and cardinality too.
        # With T3 on a 6-hour cadence this now usually succeeds, where a weekly T3 often fell through
        # to t1 and left the four data-plane rows reading "not measured in both scans".
        for source_tier in ("t3", "t1"):
            try:
                scans = diff.list_scans(source_tier, bucket=s3emit.BUCKET)
                latest, baseline = diff.select_baseline(scans, window=window)
                report = diff.diff(
                    diff.load_scan(latest[0], bucket=s3emit.BUCKET),
                    diff.load_scan(baseline[0], bucket=s3emit.BUCKET),
                    latest[1],
                    baseline[1],
                    window=window,
                )
            except diff.NoBaseline as exc:
                console_log("info", f"t4: no {window.name} baseline in {source_tier} ({exc})")
                continue
            payload[window.name] = {"source_tier": source_tier, **report}
            views[window.view] = diff.as_view(report)
            console_log(
                "info" if report["on_target"] else "warn",
                f"t4: {window.name} {source_tier} diff over {report['interval_days']} days "
                f"({'on target' if report['on_target'] else 'OFF TARGET  -  interval is stated in the view'})",
            )
            break

    if not payload:
        console_log("info", "t4: no window could be diffed  -  not an error on a young deployment")

    scan = envelope(cfg, coverage, {"diff": payload})
    # T4 does not compose optional inputs, but still reports explicit disabled policy.
    scan["meta"]["inputs"] = {
        name: {
            **detail,
            "available": False,
            "source": "own",
            "tier": cfg.tier,
            "age_seconds": None,
            "stale": False,
            "schema_version": hydrate.INPUT_SCHEMA_VERSION[name],
        }
        for name, detail in disabled_inputs(cfg).items()
    }
    if views:
        scan["_emit"] = {"metrics": [], "views": views, "view_coverage": {}}
    return scan


class ScanEmit(TypedDict):
    metrics: compose.Metrics
    views: compose.Views
    view_coverage: dict[str, dict[str, Any]]


def run(client: ReadOnlyClient, cfg: config.Config, args: argparse.Namespace) -> int:
    """Everything that touches the estate or publishes. Called with the tier's lock already held."""
    if not cfg.dry_run and getattr(args, "out", None):
        console_log(
            "error",
            "error: --out is diagnostic and requires --dry-run; production stores the full "
            "envelope in S3 and emits only a bounded completion record to stdout.",
        )
        return 2
    if not cfg.dry_run and not _verified_ecs_runtime():
        console_log(
            "error",
            "error: refusing to publish outside a verified deployed ECS task definition; "
            "local runs must use --dry-run.",
        )
        return 2
    runners = {"t1": run_t1, "t2": run_t2, "t3": run_t3, "t4": run_t4}
    if cfg.tier not in runners:
        console_log("error", f"error: tier {cfg.tier} not implemented yet")
        return 2

    recorder = None
    if (
        os.environ.get("GCINSIGHT_OUTCOME_OBSERVER_ENABLED", "0") == "1"
        and not cfg.dry_run
        and not getattr(cfg, "limit", None)
        and not getattr(cfg, "stack", None)
    ):
        recorder = outcome_events.Recorder.start(
            cfg.tier,
            cfg.deadline_seconds,
            source_revision=os.environ.get("GCINSIGHT_SOURCE_REVISION"),
        )
    with outcome_events.recording(recorder):
        if recorder and cfg.tier == "t4":
            recorder.inventory("unknown", reason="not_observed")
        try:
            result = _run_admitted(client, cfg, args)
        except BaseException:
            if recorder:
                recorder.finish(exception=True)
            raise
        if recorder:
            recorder.finish(result)
        return result


def _run_admitted(client: ReadOnlyClient, cfg: config.Config, args: argparse.Namespace) -> int:
    runners = {"t1": run_t1, "t2": run_t2, "t3": run_t3, "t4": run_t4}
    started = dt.datetime.now(dt.UTC)
    try:
        scan = runners[cfg.tier](client, cfg)
    except ratecard.InvalidRateCard as exc:
        console_log("error", f"error: invalid rate card  -  {exc}")
        return 2
    except RateCardReadFailed as exc:
        console_log("error", f"error: rate card could not be read  -  {exc}")
        return 2
    except stack_groups.InvalidStackGroups as exc:
        console_log("error", f"error: {STACK_GROUPS_KEY}: {exc}")
        return 2
    finished = dt.datetime.now(dt.UTC)
    coverage_ratio = scan["meta"]["coverage_ratio"]
    source_failures = scan["meta"].get("source_failures") or []
    publication_failures = blocking_source_failures(cfg.tier, source_failures)
    failed_stacks = int(scan["meta"].get("stacks_failed") or 0)
    scannable_stacks = int(scan["meta"].get("stacks_scannable") or 0)
    primary_unhealthy = bool(
        scannable_stacks and (failed_stacks / scannable_stacks) > FAILURE_ABORT_RATIO
    )
    # T2 reports source health while gathering because it has several independently degradable
    # stack-local sources. Persist the same common contract on every tier: acceptance tooling should
    # never have to infer health from a missing field on T1/T3/T4.
    scan["meta"].setdefault("sources_healthy", not source_failures)
    scan["meta"].setdefault("scan_healthy", not primary_unhealthy and not source_failures)
    unknown_estate = cfg.tier in {"t1", "t2", "t3"} and scan["meta"].get("stacks_total") == 0
    if unknown_estate:
        console_log(
            "error", "REFUSING all S3, Mimir and Loki writes: empty fresh estate is unknown"
        )
        return 1
    if primary_unhealthy or publication_failures:
        # Stop before EVERY publication seam for blocking inputs. D-LBL12 label_inventory
        # remains unhealthy in meta/provenance, but only its input and views are withheld.
        # Advancing the completion timestamp or latest scan after a blocking independently gathered
        # owner input fell below its floor would make the failed run look
        # fresh, and saving the partial payload would let T1 hydrate it as the new estate truth. The
        # last-good views and owner envelope therefore remain untouched; the non-zero ECS task and its
        # CloudWatch error are the failure evidence, while the existing staleness alert watches the
        # completion timestamp that deliberately did not advance.
        reasons: list[str] = []
        if primary_unhealthy:
            reasons.append(
                f"primary stack coverage {failed_stacks} failures across {scannable_stacks} "
                f"scannable stacks ({coverage_ratio:.1%} covered)"
            )
        if publication_failures:
            reasons.append("unhealthy owner inputs: " + ", ".join(publication_failures))
        console_log(
            "error",
            "error: scan coverage is below the publication floor; "
            "REFUSING all S3, Mimir and Loki writes: " + "; ".join(reasons),
        )
        for name in source_failures:
            report = (scan["meta"].get("sources") or {}).get(name) or {}
            console_log(
                "error",
                f"  {name}: {report.get('available', 0)} of {report.get('expected', 0)} available "
                f"({float(report.get('coverage_ratio') or 0):.1%}); "
                f"errors={report.get('error_count', 0)} "
                f"samples={report.get('error_samples') or []}",
            )
        if cfg.dry_run:
            print(
                json.dumps(scan_completion_record(scan["meta"]), separators=(",", ":"), default=str)
            )
            console_log("info", "dry-run: no S3, Mimir or Loki writes")
        return 1

    # UNCONDITIONAL, and that is the point of PLAN 1.8. A tier that produced no views and no metrics has
    # still RUN, and must still record that it ran  -  `run_t4` legitimately produces nothing when there is
    # no baseline to diff (scans less than a day apart, or a freshly deployed platform), and without this
    # it emitted no completion timestamp at all. Its staleness rule then sat on NoData for ever, which is
    # indistinguishable from the tier being dead. A switch that cannot tell "ran, nothing to do" from
    # "never ran" is not a switch.
    # _emit is built in-process by the tier runners, not read from a stored scan.
    emit = cast(
        ScanEmit, scan.pop("_emit", None) or {"metrics": [], "views": {}, "view_coverage": {}}
    )
    emit.setdefault("view_coverage", {})

    # A partial run composes every estate rollup over a SUBSET. Refuse before every publication seam:
    # carry state, views, Mimir, Loki and the latest scan envelope must all remain at their last-good
    # full-estate value. Dry-runs are diagnostic and write nothing, so they remain permitted.
    if (cfg.limit or cfg.stack) and not cfg.dry_run:
        console_log(
            "error",
            f"REFUSING all S3, Mimir and Loki writes: this run is limited to "
            f"{cfg.stack or str(cfg.limit) + ' stacks'}, so every estate rollup would be computed "
            f"over a subset. Re-run without --limit/--stack to publish, or add --dry-run for a "
            f"diagnostic run.",
        )
        return 2

    # The real publication boundary also fences legacy/unprojected carry or runner output.
    # Do this before the carry-state write, not only immediately before Mimir publication.
    emit["metrics"] = project_metric_domains(emit["metrics"])

    # Persist the accepted T3 batch so T1 can republish it hourly (PLAN 5.3). This MUST live after the
    # common publication-floor decision above. Saving inside `run_t3` let a rejected partial scan replace
    # the carry state before `run()` returned 1; the next healthy T1 then republished the poisoned batch
    # every hour even though the rejection log claimed every write was refused. Keep the state payload at
    # the pre-health-metric shape used historically; scan completion/duration belong to their live tier.
    if cfg.tier == "t3" and not cfg.dry_run:
        # Series that rest on an unsatisfied label_inventory must not be carried by a later tier
        # either: apply the same filter the publication seam uses before they enter the state.
        saved, _ = hydrate.filter_metrics(
            emit["metrics"], hydrate.Provenance(scan["meta"].get("inputs") or {})
        )
        console_log("info", f"  {carry.save_state(saved, 't3', bucket=s3emit.BUCKET)}")

    # PLAN 1.8  -  the dead-man's switch. Alerting is on the AGE of this timestamp, never on exit code:
    # a tier that cannot pull its image or reach Secrets Manager exits nothing at all, so there is no
    # code to alert on. Emitted by every tier, and it is what the dashboards' freshness banner reads.
    emit["metrics"] = list(emit["metrics"]) + [
        (
            "gcinsight_scan_completed_timestamp_seconds",
            {"tier": cfg.tier},
            float(int(finished.timestamp())),
        ),
        (
            "gcinsight_scan_duration_seconds",
            {"tier": cfg.tier},
            round((finished - started).total_seconds(), 2),
        ),
    ]
    scan["meta"]["duration_seconds"] = round((finished - started).total_seconds(), 2)
    # Findings: the actionable half, derived from the views the pillars already produced. Must happen
    # BEFORE the guard and the Mimir push  -  appending after either means the counts are neither
    # cardinality-checked nor written, and the only symptom is a metric that is quietly always absent.
    # The COUNTS go to Mimir as a bounded gauge so the trend outlives log retention; the DETAIL goes
    # to Loki, because the fields that make a finding actionable are the ones banned from a label.
    # D-VOL20 permits service values only in the private input and S3 view, never finding events.
    finding_views = {
        name: rows for name, rows in emit["views"].items() if name != "loki_volume_top_services"
    }
    derived, finding_totals = findings_mod.derive(finding_views, emit["view_coverage"])
    if finding_totals:
        emit["metrics"] = list(emit["metrics"]) + findings_mod.metrics(finding_totals)
    console_log("info", findings_mod.summarise(derived, finding_totals))

    # Input provenance -> metrics, and views whose inputs are unsatisfied are WITHHELD rather than
    # published as zeros (PLAN 16.1). Withholding leaves the last good copy on the bucket with its own
    # older timestamp: visibly stale beats silently wrong.
    prov = hydrate.Provenance(scan["meta"].get("inputs") or {})
    if prov:
        emit["metrics"] = list(emit["metrics"]) + hydrate.report_metrics(prov, cfg.tier)
        emit["views"], withheld = hydrate.filter_views(emit["views"], prov)
        emit["metrics"], dropped = hydrate.filter_metrics(emit["metrics"], prov)
        if dropped:
            console_log(
                "warn", f"  ABSENT {dropped} maturity-dependent series: label_inventory unsatisfied"
            )
        console_log("warn" if withheld else "info", hydrate.summarise(prov, withheld))
        for name, why in sorted(withheld.items()):
            console_log("warn", f"  WITHHELD {name}: {why}")

    emit["metrics"] = project_metric_domains(emit["metrics"])
    n = guard.check_all(emit["metrics"])
    # The runners' provisional count predates completion, findings and provenance metrics, and T4 has
    # no runner-owned metrics at all. Publish the final guarded count as the common contract.
    scan["meta"]["series_emitted"] = n
    console_log("info", f"label guard: {n} series pass")

    for uri in s3emit.write_views(
        emit["views"], scan["meta"], dry_run=cfg.dry_run, view_coverage=emit["view_coverage"]
    ):
        console_log("info", f"  {uri}")

    # Native remote_write to the target stack. Never the OTLP gateway (SPEC §5.3).
    # The WRITE credential, not the scanning one (PLAN 0.3). Scoped to obs-hub's stack realm.
    write_target = cfg.write_stack or "(no write stack)"
    writer = mimir.RemoteWriter(
        cfg.mimir_url, cfg.mimir_tenant, cfg.write_token, dry_run=cfg.dry_run
    )
    try:
        written = writer.push(emit["metrics"])
        console_log(
            "info",
            f"mimir: {written} samples → {write_target} "
            f"({'DRY-RUN' if cfg.dry_run else writer.url})",
        )
    except (mimir.RemoteWriteFailed, mimir.InvalidSeries) as exc:
        # A failed push must not look like a successful scan, but the S3 views are already
        # written and remain valid, so this degrades rather than discarding the run.
        console_log("error", f"mimir: PUSH FAILED  -  {exc}")
        scan["meta"]["mimir_push_failed"] = str(exc)
        scan["meta"]["scan_healthy"] = False

    # Loki carries the detail the cardinality guard bans from a metric label  -  label NAMES,
    # version strings, datasource ids, SA names. `stack` rides in the line body, never a stream.
    events = [loki.summary_event(cfg.tier, public_metadata(scan["meta"]))]
    if derived:
        events += loki.finding_events(cfg.tier, derived)
    stacks_for_events = scan["data"].get("stacks") or []
    if stacks_for_events:
        events += loki.stack_detail_events(
            cfg.tier, stacks_for_events, scan["data"].get("dataplane")
        )
    # T2 carries no `stacks`; its payload is the identity detail, which is the densest concentration
    # of label-banned fields in the platform (logins, SA names, plugin versions).
    if scan["data"].get("stack_detail"):
        events += loki.stack_identity_events(cfg.tier, scan["data"]["stack_detail"])
    # Retention requests carry operator identity and arbitrary customer-authored text. The final,
    # post-hydration view is the source so an unsatisfied input cannot leak a stale or partial event.
    # Every identity stays in the line body under one fixed stream; none becomes a Loki label.
    retention_changes = emit["views"].get("risk_retention_change_requests") or []
    if retention_changes:
        events += loki.retention_change_events(cfg.tier, retention_changes)
    lokiw = loki.LokiWriter(cfg.loki_url, cfg.loki_tenant, cfg.write_token, dry_run=cfg.dry_run)
    try:
        lines = lokiw.push(events)
        console_log(
            "info",
            f"loki: {lines} lines → {write_target} ({'DRY-RUN' if cfg.dry_run else lokiw.url})",
        )
    except (loki.LokiPushFailed, loki.UnboundedStream) as exc:
        console_log("error", f"loki: PUSH FAILED  -  {exc}")
        scan["meta"]["loki_push_failed"] = str(exc)
        scan["meta"]["scan_healthy"] = False
    for uri in s3emit.write_scan(scan, dry_run=cfg.dry_run):
        console_log("info", f"  {uri}")

    if args.out:
        diagnostic = {**scan, "meta": public_metadata(scan["meta"])}
        payload = json.dumps(
            producer_diagnostic_scan(
                label_inventory_src.diagnostic_scan(label_risk_pillar.diagnostic_scan(diagnostic))
            ),
            indent=2,
            default=str,
        )
        with open(args.out, "w") as fh:
            fh.write(payload)
        console_log("info", f"wrote {args.out} ({len(payload):,} bytes)")
    elif cfg.dry_run:
        # Don't spew the whole estate to a terminal on a dry run; the summary is the useful part.
        print(json.dumps(scan_completion_record(scan["meta"]), separators=(",", ":"), default=str))
    else:
        # CloudWatch Logs forwards stdout through Firehose. The complete scan can be many megabytes;
        # printing it here turned one successful T3 into 40,056 Loki lines / 7.6 MB and exhausted the
        # write stack's ingestion rate. S3 already holds the canonical envelope. Keep stdout as one
        # bounded, non-PII completion record so startup failures and tracebacks remain useful in Loki.
        print(json.dumps(scan_completion_record(scan["meta"]), separators=(",", ":"), default=str))

    if cfg.dry_run:
        console_log("info", "dry-run: no S3, Mimir or Loki writes")

    # >10% of stacks failing means the scan is too thin to publish (SPEC §5.2).
    if scannable_stacks and coverage_ratio < 1.0:
        console_log(
            "warn",
            f"warning: coverage {coverage_ratio:.1%}  -  "
            f"{scan['meta']['stacks_failed']} of {scan['meta']['stacks_total']} stacks failed",
        )
    failed = scan["meta"]["stacks_failed"]
    total = scan["meta"]["stacks_total"]
    if total and (failed / total) > 0.10:
        return 1
    # A scan that gathered everything and then could not publish it is not a success. Distinct exit
    # code so alerting can tell "the estate is unreachable" from "we cannot write to obs-hub".
    if scan["meta"].get("mimir_push_failed") or scan["meta"].get("loki_push_failed"):
        return 3
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = StructuredArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        "--tier",
        required=True,
        choices=TIERS,
        help="tier to run (module defaults: T1 hourly, T2 daily, T3 six-hourly, T4 daily)",
    )
    ap.add_argument("--dry-run", action="store_true", help="write nothing to S3, Mimir or Loki")
    ap.add_argument("--limit", type=int, help="only scan the first N stacks")
    ap.add_argument("--stack", help="only scan this stack slug")
    ap.add_argument("--concurrency", type=int, help="per-host concurrency for the data plane")
    ap.add_argument(
        "--deadline-seconds",
        type=float,
        help="override the tier's default deadline. ECS has no max-runtime setting, so this is the "
        "only thing bounding a run; it must stay shorter than the tier's schedule interval.",
    )
    ap.add_argument(
        "--out", help="write the dry-run scan envelope to this path (requires --dry-run)"
    )
    ap.add_argument(
        "--ignore-lock",
        action="store_true",
        help="run even if another scan of this tier holds the lock (debugging only  -  two concurrent "
        "scans share the per-credential gcom rate-limit quota and race on latest.json)",
    )
    args = ap.parse_args(argv)

    if args.out and not args.dry_run:
        console_log(
            "error",
            "error: --out requires --dry-run; production publishes the full envelope to S3.",
        )
        return 2

    try:
        cfg = config.load(
            tier=args.tier,
            dry_run=args.dry_run,
            limit=args.limit,
            stack=args.stack,
            concurrency=args.concurrency,
            deadline_seconds=args.deadline_seconds,
        )
    except config.IncompleteConfig as exc:
        console_log("error", f"error: {exc}")
        return 2

    if not args.dry_run and not _verified_ecs_runtime():
        console_log(
            "error",
            "error: refusing to publish from a local process; production and manual publishing "
            "must use a deployed ECS task definition. Use --dry-run for local diagnostics.",
        )
        return 2

    client = ReadOnlyClient(
        host_concurrency=cfg.concurrency,
        host_concurrency_overrides=config.HOST_CONCURRENCY,
        host_rate_limits=config.HOST_RATE_LIMITS,
        deadline=cfg.deadline_seconds,
    )

    # PLAN 1.7  -  one scan of a tier at a time. Acquired here rather than inside a runner so that
    # nothing which reads the estate or writes to S3 can run twice concurrently.
    lock = scanlock.ScanLock(
        tier=cfg.tier,
        ttl_seconds=scanlock.ttl_for(cfg.deadline_seconds),
        backend=scanlock.S3Backend(s3emit.BUCKET, s3emit.REGION),
        # `dry_run` on the lock means "take no lock and be blocked by none". Two different reasons reach
        # it: a dry run writes nothing so it can neither collide nor be collided with, and --ignore-lock
        # is the deliberate debugging override.
        dry_run=cfg.dry_run or args.ignore_lock,
    )
    try:
        lock.acquire()
    except scanlock.LockHeld as exc:
        # Not a crash and not a coverage problem: the previous run of this tier is still going. Its own
        # dead-man's-switch age is what escalates if this keeps happening, so this exits quietly with a
        # code of its own rather than paging.
        console_log("info", f"lock: {exc}")
        return 4
    except scanlock.LockBackendFailed as exc:
        # An S3 or IAM problem, NOT "someone else is running". Conflating the two would let a broken
        # bucket policy look like a busy schedule forever.
        console_log("error", f"lock: backend failure  -  {exc}")
        return 2
    if lock.broke_stale_lock:
        console_log(
            "warn",
            f"lock: broke a stale {cfg.tier} lock  -  the previous run was killed without releasing it "
            f"(OOM, spot reclaim or StopTask). Check the previous task's exit reason.",
        )
    try:
        return run(client, cfg, args)
    finally:
        lock.release()


def entrypoint() -> int:
    """Emit one structured failure record before Python renders an unexpected traceback."""
    try:
        return main()
    except Exception as exc:
        console_log(
            "error",
            f"unexpected top-level exception: {type(exc).__name__}: {exc}",
        )
        raise


if __name__ == "__main__":
    raise SystemExit(entrypoint())
