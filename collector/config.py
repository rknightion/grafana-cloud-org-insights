"""Runtime configuration.

The org-realm read CAP (GCINSIGHT_READ_TOKEN) and stack-realm write CAP
(GCINSIGHT_WRITE_TOKEN) come from the environment locally and AWS Secrets Manager injection in
deployment, never from a path inside this repo (SPEC §3). Per-stack Grafana source API reader tokens
are read from SSM; GCINSIGHT_GRAFANA_TOKEN is reserved for build-time dashboard/alert publishing. `../.env` is a convenience store for interactive work;
reading it automatically would put a `set:cloud-admin` token on the collector's happy path.
"""

from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass, field

from collector import identity, label_rules, observability_score
from collector.sources import scrape_intervals
from collector.sources.label_inventory import STATIC_NAMES

GCOM = "https://grafana.com/api"

# Per-host concurrency. gcom is ONE shared control plane for all 271 stacks, so it gets a low cap;
# the data plane is 271 separate tenants and tolerates more (SPEC §5.2).
HOST_CONCURRENCY = {"grafana.com": 4}
HOST_CONCURRENCY_DEFAULT = 12

# Proactive pacing for gcom. Measured 2026-08-17: an unpaced 813-call sweep drew 77 HTTP 429s and
# covered 71.6% of the estate; gcom answers 429 with `Retry-After: 8-10`. Requests per second.
HOST_RATE_LIMITS = {"grafana.com": 6.0}

# --- Write target ---------------------------------------------------------------------------------
# There are deliberately NO DEFAULTS for values that identify a deployment. A default org id, stack
# slug or tenant silently sends a correct-looking scan to somebody else's tenant.
REQUIRED_ENV: tuple[tuple[str, str], ...] = (
    ("GCINSIGHT_ORG_ID", "Grafana Cloud organisation id to scan (gcom /orgs/<id>)"),
    ("GCINSIGHT_WRITE_STACK", "slug of the single stack results are published to"),
    ("GCINSIGHT_MIMIR_URL", "Mimir remote_write base URL, no path suffix"),
    ("GCINSIGHT_MIMIR_TENANT", "Mimir tenant id - the write stack's hmInstancePromId"),
    ("GCINSIGHT_LOKI_URL", "Loki push base URL, no path suffix"),
    ("GCINSIGHT_LOKI_TENANT", "Loki tenant id - the write stack's hlInstanceId"),
)


class IncompleteConfig(RuntimeError):
    """Base for every value `load()` refuses to guess."""


class MissingCredential(IncompleteConfig):
    """No usable read credential was supplied."""


class MissingConfig(IncompleteConfig):
    """A required deployment identifier was not supplied."""


def _require(name: str, purpose: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise MissingConfig(f"{name} is not set ({purpose})")
    return value


# --- Credential split (PLAN 0.3) -------------------------------------------------------------------
# TWO policies, not one, because a single credential that can both scan 271 stacks and write to one is
# strictly more dangerous than the pair:
#
#   gcinsight-reader  org realm, region `us`, 9 read-only scopes.
#   gcinsight-writer  STACK realm of the write stack alone, `metrics:write` + `logs:write`.
#
# The writer physically cannot touch the other 270 stacks  -  the realm forbids it, not a scope check.
# `GCINSIGHT_WRITE_TOKEN` falls back to `GCINSIGHT_READ_TOKEN` so an interactive run with one credential still
# works, but deployment must set both.
READER_SCOPES = (
    "stacks:read",  # GET /instances
    "stack-users:read",  # GET /instances/<slug>/users
    "stack-plugins:read",  # GET /instances/<slug>/plugins
    "org-members:read",  # GET /orgs/<id>/members
    "accesspolicies:read",  # GET /v1/accesspolicies
    # Per-stack signal databases. ONE org CAP reaches all four in every region; the basic-auth user is
    # the per-signal instance id from `dataplane.AUTH_FIELD`, never the stack id.
    "metrics:read",  # Mimir: the cardinality API AND the whole query API
    "logs:read",  # Loki: /loki/api/v1/labels and label/<name>/values
    "traces:read",  # Tempo: /tempo/api/v2/search/tags and tag/<t>/values
    "profiles:read",  # Pyroscope: querier.v1.QuerierService/LabelValues
    # Rule and alert inventory. Read the note below before using either.
    "rules:read",  # {prom}/api/prom/api/v1/{rules,alerts}, Loki ruler
    "alerts:read",  # {amInstanceUrl}/alertmanager/api/v2/*, user amInstanceId
    # Adaptive Metrics.
    "adaptive-metrics-rules:read",  # /aggregations/rules
    "adaptive-metrics-recommendations:read",  # /aggregations/recommendations
    "adaptive-metrics-config:read",  # /aggregations/recommendations/config
    # adaptive-metrics-exemptions:read is DELIBERATELY ABSENT. Over forty candidate paths 404 across two
    # stacks, including one carrying 316 applied rules, auto_apply enabled and a live segment, so it is
    # not a route that appears once there is data. See CAPABILITIES.md; the exemption data itself is
    # most likely `keep_labels` on the config route, which adaptive-metrics-config:read already reaches.
    "fleet-management:read",  # Connect-RPC List*  -  a read scope covers the POST verb
)

# `alerts:read` and `rules:read` are the two scopes here that reach beyond inventory, and neither is
# free.
#
# `{amInstanceUrl}/alertmanager/api/v2/status` returns the stack's RAW Alertmanager configuration in
# `config.original`, `http_config` included. On a stack whose contact points live in Alertmanager rather
# than in Grafana, that YAML can carry webhook URLs and tokens. D-RULE20 never calls status/config:
# only the exact alert and silence GET routes are approved, with count-only parsing. The broader
# credential reach is not permission to collect configuration.
#
# `{prom}/api/prom/api/v1/alerts` returns firing instances carrying their full customer label sets.
# Those are unbounded and identity-bearing: count them, never carry them into a metric label.

WRITER_SCOPES = ("metrics:write", "logs:write")

# There is no org-CAP `stack-service-accounts:read` scope  -  only `:write`, which is deliberately absent
# from the collector. The live SA/token inventory instead comes from each stack's basic-role-None reader
# through `collector.sources.serviceaccounts`; do not mistake the missing org scope for a current product
# blind spot or add the write scope to this deployment credential.

# Stacks the organisation has asked us not to provision a reader on. The ONE thing about the estate that is genuine
# policy rather than discoverable, so it is the one thing a config store may hold (CLAUDE.md golden rule).
# Shared with `bin/provision.py` under the same variable name on purpose: two lists would drift, and the
# consequence of drift is the coverage alert firing for ever on a stack we were asked to leave alone.
OPT_OUT_ENV = "GCINSIGHT_OPT_OUT"
DASHBOARD_DETAIL_ENV = "GCINSIGHT_DASHBOARD_DETAIL_ENABLED"
LABEL_INVENTORY_ENV = "GCINSIGHT_LABEL_INVENTORY_ENABLED"
LOKI_VOLUME_ENV = "GCINSIGHT_LOKI_VOLUME_ENABLED"
RULE_INVENTORY_ENV = "GCINSIGHT_RULE_INVENTORY_ENABLED"
OUTCOME_OBSERVER_ENV = "GCINSIGHT_OUTCOME_OBSERVER_ENABLED"
AI_BILLING_ENV = "GCINSIGHT_AI_BILLING_ENABLED"
RETENTION_POLICY_ENV = "GCINSIGHT_EXPECTED_RETENTION_POLICY"
# The organisation's expected scrape cadence. A Fleet Management pipeline scraping faster than this raises
# DPM and is published as a finding (GCI-0046). Policy, not inventory, so it is a tunable.
FLEET_SCRAPE_INTERVAL_ENV = "GCINSIGHT_FLEET_DEFAULT_SCRAPE_INTERVAL"
FLEET_SCRAPE_INTERVAL_DEFAULT_SECONDS = 60.0
_RETENTION_PERIOD = re.compile(r"^\d+(?:\.\d+)?[dh]$")


def ai_allowance(raw: str, name: str) -> int:
    """Whole tokens only; refuse unsafe floating point, negatives and unbounded policy."""
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,15})", raw.strip()):
        raise MissingConfig(f"{name} must be a nonnegative whole token count")
    value = int(raw)
    if value > 2**53 - 1:
        raise MissingConfig(f"{name} exceeds the exact numeric bound")
    return value


def _optional_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    value = raw.strip().casefold()
    if value in {"1", "true"}:
        return True
    if value in {"0", "false"}:
        return False
    raise MissingConfig(f"{name} must be one of 1, 0, true or false")


def label_inventory_tunables(raw: str) -> dict:
    """Validate policy against the accepted catalogue, never change published limits."""
    name = "GCINSIGHT_LABEL_INVENTORY_TUNABLES"
    try:
        value = json.loads(raw or "{}")
        catalogue = label_rules.CATALOGUE
        settings = label_rules._tunables(value, catalogue)
        for rule in catalogue.rules:
            override = settings["thresholds"].get(rule["id"])
            if override is None:
                continue
            if set(override) != set(rule["thresholds"]):
                raise ValueError("incomplete bands")
            if any(
                band["provenance"] == "published"
                for band in label_rules.threshold_provenance(rule["id"], catalogue).values()
            ):
                raise ValueError("published limit")
            bands = [override[b] for b in ("warn", "high", "critical") if b in override]
            if any(b <= 0 for b in bands) or bands != sorted(set(bands)):
                raise ValueError("invalid bands")
        return dict(settings)
    except ValueError, TypeError:
        raise MissingConfig(
            f"{name} must match catalogue policy bands and coverage >=0.8"
        ) from None


def label_inventory_static_names(raw: str) -> tuple[str, ...]:
    try:
        value = json.loads(raw) if raw else sorted(STATIC_NAMES)
        if (
            not isinstance(value, list)
            or len(value) > 64
            or any(
                not isinstance(n, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.:-]{0,127}", n)
                for n in value
            )
            or len(set(value)) != len(value)
        ):
            raise ValueError()
        return tuple(value)
    except ValueError, TypeError:
        raise MissingConfig(
            "GCINSIGHT_LABEL_INVENTORY_STATIC_NAMES must be <=64 unique label names"
        ) from None


def label_inventory_budget(raw: str) -> float:
    try:
        seconds = float(raw or "900")
        if not math.isfinite(seconds) or not 0 < seconds <= 900:
            raise ValueError()
        return seconds
    except ValueError:
        raise MissingConfig(
            "GCINSIGHT_LABEL_INVENTORY_BUDGET_SECONDS must be finite, >0 and <=900"
        ) from None


def _retention_policy(name: str = RETENTION_POLICY_ENV) -> tuple[dict[str, str], ...]:
    """Parse deployment policy without embedding an organisation's selectors in source."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        return ()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise MissingConfig(f"{name} must be a JSON list ({exc})") from exc
    if not isinstance(value, list):
        raise MissingConfig(f"{name} must be a JSON list")
    policy: list[dict[str, str]] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise MissingConfig(f"{name}[{index}] must be an object")
        selector = item.get("selector")
        minimum = item.get("minimum_period")
        if not isinstance(selector, str) or not selector.strip():
            raise MissingConfig(f"{name}[{index}].selector must be a non-empty string")
        if not isinstance(minimum, str) or not minimum.strip():
            raise MissingConfig(f"{name}[{index}].minimum_period must be a non-empty string")
        if not _RETENTION_PERIOD.fullmatch(minimum.strip()):
            raise MissingConfig(f"{name}[{index}].minimum_period must use hours or days")
        policy.append({"selector": selector.strip(), "minimum_period": minimum.strip()})
    return tuple(policy)


def _fleet_scrape_interval(name: str = FLEET_SCRAPE_INTERVAL_ENV) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return FLEET_SCRAPE_INTERVAL_DEFAULT_SECONDS
    seconds = scrape_intervals.parse_duration(raw)
    if seconds is None:
        raise MissingConfig(f"{name} must be a positive duration such as 60s or 1m (got {raw!r})")
    return seconds


@dataclass(frozen=True)
class Config:
    cap: str
    write_token: str
    org_id: str
    tier: str
    dry_run: bool
    limit: int | None
    stack: str | None
    concurrency: int
    deadline_seconds: float
    write_stack: str
    mimir_url: str
    mimir_tenant: str
    loki_url: str
    loki_tenant: str
    opt_out: tuple[str, ...] = ()
    coverage_score_weights: dict[str, float] | None = None
    dashboard_detail_enabled: bool = False
    label_inventory_enabled: bool = False
    loki_volume_enabled: bool = False
    rule_inventory_enabled: bool = False
    outcome_observer_enabled: bool = False
    ai_billing_enabled: bool = False
    ai_personal_allowance: int = 40_000_000
    ai_system_allowance: int = 500_000_000
    label_inventory_tunables: dict = field(default_factory=lambda: label_inventory_tunables(""))
    label_inventory_static_names: tuple[str, ...] = tuple(sorted(STATIC_NAMES))
    label_inventory_budget_seconds: float = 900.0
    expected_retention_policy: tuple[dict[str, str], ...] = ()
    fleet_default_scrape_interval_seconds: float = FLEET_SCRAPE_INTERVAL_DEFAULT_SECONDS

    @property
    def redacted(self) -> dict[str, object]:
        return {
            "org_id": self.org_id,
            "tier": self.tier,
            "dry_run": self.dry_run,
            "limit": self.limit,
            "stack": self.stack,
            "concurrency": self.concurrency,
            "deadline_seconds": self.deadline_seconds,
            "write_stack": self.write_stack,
            "mimir_url": self.mimir_url,
            "mimir_tenant": self.mimir_tenant,
            "loki_url": self.loki_url,
            "loki_tenant": self.loki_tenant,
            "cap": f"…{self.cap[-6:]}" if self.cap else None,
            "write_token": f"…{self.write_token[-6:]}" if self.write_token else None,
            "credentials_split": self.write_token != self.cap,
            "opt_out": list(self.opt_out),
            "coverage_score_weights": self.coverage_score_weights,
            "dashboard_detail_enabled": self.dashboard_detail_enabled,
            "label_inventory_enabled": self.label_inventory_enabled,
            "loki_volume_enabled": self.loki_volume_enabled,
            "rule_inventory_enabled": self.rule_inventory_enabled,
            "outcome_observer_enabled": self.outcome_observer_enabled,
            "ai_billing_enabled": self.ai_billing_enabled,
            "ai_personal_allowance": self.ai_personal_allowance,
            "ai_system_allowance": self.ai_system_allowance,
            "label_inventory_budget_seconds": self.label_inventory_budget_seconds,
            "label_inventory_static_name_count": len(self.label_inventory_static_names),
            # Selectors can contain customer label names and values. Count the policy, never log it.
            "expected_retention_policy_count": len(self.expected_retention_policy),
            "fleet_default_scrape_interval_seconds": self.fleet_default_scrape_interval_seconds,
        }


def load(
    *,
    tier: str,
    dry_run: bool = False,
    limit: int | None = None,
    stack: str | None = None,
    concurrency: int | None = None,
    deadline_seconds: float | None = None,
) -> Config:
    identity.verify_runtime_projection("scan")
    cap = os.environ.get("GCINSIGHT_READ_TOKEN", "").strip()
    if not cap:
        raise MissingCredential(
            "GCINSIGHT_READ_TOKEN is not set. Export it for local runs "
            "(e.g. `export GCINSIGHT_READ_TOKEN=$(grep ^GCINSIGHT_READ_TOKEN= ../.env | cut -d= -f2-)`); "
            "in deployment it comes from AWS Secrets Manager."
        )
    try:
        score_weights = observability_score.parse_weights(
            os.environ.get("GCINSIGHT_COVERAGE_SCORE_WEIGHTS", "")
        )
    except observability_score.InvalidWeights as exc:
        raise MissingConfig(f"GCINSIGHT_COVERAGE_SCORE_WEIGHTS is invalid ({exc})") from exc
    org_id = _require(*REQUIRED_ENV[0])
    write_stack, mimir_url, mimir_tenant, loki_url, loki_tenant = (
        os.environ.get(name, "").strip() if dry_run else _require(name, purpose)
        for name, purpose in REQUIRED_ENV[1:]
    )
    return Config(
        cap=cap,
        # Falls back to the read credential so a one-token interactive run still works. Deployment sets
        # both, and the runbook says so.
        write_token=os.environ.get("GCINSIGHT_WRITE_TOKEN", "").strip() or cap,
        org_id=org_id,
        tier=tier,
        dry_run=dry_run,
        limit=limit,
        stack=stack,
        concurrency=concurrency or HOST_CONCURRENCY_DEFAULT,
        # Deadlines are strictly shorter than the tier interval so a slow scan cannot overlap the next.
        # t3 dropped from 21600 when it moved to a 6-hour cadence (2026-08-19): the deadline must stay
        # strictly shorter than the interval, and 21600 WAS the new interval. Observed runtime is 22s.
        deadline_seconds=deadline_seconds
        or {"t1": 900, "t2": 3600, "t3": 3600, "t4": 900}.get(tier, 900),
        write_stack=write_stack,
        mimir_url=mimir_url,
        mimir_tenant=mimir_tenant,
        loki_url=loki_url,
        loki_tenant=loki_tenant,
        opt_out=tuple(s.strip() for s in os.environ.get(OPT_OUT_ENV, "").split(",") if s.strip()),
        coverage_score_weights=score_weights,
        dashboard_detail_enabled=_optional_bool(DASHBOARD_DETAIL_ENV),
        label_inventory_enabled=_optional_bool(LABEL_INVENTORY_ENV),
        loki_volume_enabled=_optional_bool(LOKI_VOLUME_ENV),
        rule_inventory_enabled=_optional_bool(RULE_INVENTORY_ENV),
        outcome_observer_enabled=_optional_bool(OUTCOME_OBSERVER_ENV),
        ai_billing_enabled=_optional_bool(AI_BILLING_ENV),
        ai_personal_allowance=ai_allowance(
            os.environ.get("GCINSIGHT_AI_PERSONAL_ALLOWANCE", "40000000"),
            "GCINSIGHT_AI_PERSONAL_ALLOWANCE",
        ),
        ai_system_allowance=ai_allowance(
            os.environ.get("GCINSIGHT_AI_SYSTEM_ALLOWANCE", "500000000"),
            "GCINSIGHT_AI_SYSTEM_ALLOWANCE",
        ),
        label_inventory_tunables=label_inventory_tunables(
            os.environ.get("GCINSIGHT_LABEL_INVENTORY_TUNABLES", "")
        ),
        label_inventory_static_names=label_inventory_static_names(
            os.environ.get("GCINSIGHT_LABEL_INVENTORY_STATIC_NAMES", "")
        ),
        label_inventory_budget_seconds=label_inventory_budget(
            os.environ.get("GCINSIGHT_LABEL_INVENTORY_BUDGET_SECONDS", "")
        ),
        expected_retention_policy=_retention_policy(),
        fleet_default_scrape_interval_seconds=_fleet_scrape_interval(),
    )
