"""Validated consumer identity and runtime-projection helpers.

Core code uses the canonical ``gcinsight`` identity. A customer consumer may select a stable external
identity at the output/generation seams without forking the collector. Secrets are deliberately absent
from every projection: the digest proves non-secret configuration, while ECS secret selectors are
validated separately by Terraform.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Iterable, Mapping
from typing import Any

CANONICAL_METRIC_PREFIX = "gcinsight"
_SAFE_ID = re.compile(r"^[a-z][a-z0-9_.-]*$")

# An all-absent additive group preserves old consumer digests. Explicit upgrades freeze defaults.
LABEL_INVENTORY_DEFAULTS = {
    "GCINSIGHT_LABEL_INVENTORY_ENABLED": "0",
    "GCINSIGHT_LABEL_INVENTORY_TUNABLES": "{}",
    "GCINSIGHT_LABEL_INVENTORY_STATIC_NAMES": '["cluster","host","hostname","k8s.cluster.name","k8s.namespace.name","k8s.node.name","k8s_cluster_name","k8s_namespace_name","k8s_node_name","namespace","node"]',
    "GCINSIGHT_LABEL_INVENTORY_BUDGET_SECONDS": "900",
}

# Independent additive default-off flags. Absence preserves pre-feature manifest digests.
PRODUCER_RULE_DEFAULTS = {
    "GCINSIGHT_LOKI_VOLUME_ENABLED": "0",
    "GCINSIGHT_RULE_INVENTORY_ENABLED": "0",
}

OUTCOME_OBSERVER_DEFAULTS = {"GCINSIGHT_OUTCOME_OBSERVER_ENABLED": "0"}
AI_BILLING_DEFAULTS = {
    "GCINSIGHT_AI_BILLING_ENABLED": "0",
    "GCINSIGHT_AI_PERSONAL_ALLOWANCE": "40000000",
    "GCINSIGHT_AI_SYSTEM_ALLOWANCE": "500000000",
}
ADDITIVE_SCAN_DEFAULTS = {
    **PRODUCER_RULE_DEFAULTS,
    **OUTCOME_OBSERVER_DEFAULTS,
    **AI_BILLING_DEFAULTS,
}

SCAN_ENV = (
    "GCINSIGHT_ORG_ID",
    "GCINSIGHT_WRITE_STACK",
    "GCINSIGHT_MIMIR_URL",
    "GCINSIGHT_MIMIR_TENANT",
    "GCINSIGHT_LOKI_URL",
    "GCINSIGHT_LOKI_TENANT",
    "GCINSIGHT_S3_BUCKET",
    "GCINSIGHT_S3_REGION",
    "GCINSIGHT_SSM_REGION",
    "GCINSIGHT_STACK_TOKEN_PREFIX",
    "GCINSIGHT_METRIC_PREFIX",
    "GCINSIGHT_LOKI_JOB",
    "GCINSIGHT_USER_AGENT",
    "GCINSIGHT_OPT_OUT",
    "GCINSIGHT_COVERAGE_SCORE_WEIGHTS",
    "GCINSIGHT_DASHBOARD_DETAIL_ENABLED",
    "GCINSIGHT_EXPECTED_RETENTION_POLICY",
    "GCINSIGHT_FLEET_DEFAULT_SCRAPE_INTERVAL",
    "GCINSIGHT_READER_PRODUCT_READS",
    "GCINSIGHT_LABEL_INVENTORY_ENABLED",
    "GCINSIGHT_LABEL_INVENTORY_TUNABLES",
    "GCINSIGHT_LABEL_INVENTORY_STATIC_NAMES",
    "GCINSIGHT_LABEL_INVENTORY_BUDGET_SECONDS",
    "GCINSIGHT_LOKI_VOLUME_ENABLED",
    "GCINSIGHT_RULE_INVENTORY_ENABLED",
    "GCINSIGHT_OUTCOME_OBSERVER_ENABLED",
    "GCINSIGHT_AI_BILLING_ENABLED",
    "GCINSIGHT_AI_PERSONAL_ALLOWANCE",
    "GCINSIGHT_AI_SYSTEM_ALLOWANCE",
)
PROVISIONER_ENV = (
    "GCINSIGHT_ORG_ID",
    "GCINSIGHT_SSM_REGION",
    "GCINSIGHT_STACK_TOKEN_PREFIX",
    "GCINSIGHT_ROLE_NAME",
    "GCINSIGHT_ROLE_DISPLAY",
    "GCINSIGHT_ROLE_GROUP",
    "GCINSIGHT_READER_SA_NAME",
    "GCINSIGHT_ADMIN_SA_NAME",
    "GCINSIGHT_TOKEN_NAME_PREFIX",
    "GCINSIGHT_OPT_OUT",
    "GCINSIGHT_READER_PRODUCT_READS",
)
DASHBOARD_ENV = (
    "GCINSIGHT_WRITE_STACK_ID",
    "GCINSIGHT_WRITE_STACK_URL",
    "GCINSIGHT_S3_BUCKET",
    "GCINSIGHT_S3_REGION",
    "GCINSIGHT_METRIC_PREFIX",
    "GCINSIGHT_DASHBOARD_UID_PREFIX",
    "GCINSIGHT_DASHBOARD_TITLE_PREFIX",
    "GCINSIGHT_DASHBOARD_DS_NAME",
    "GCINSIGHT_DASHBOARD_FOLDER_TITLE",
    "GCINSIGHT_DASHBOARD_TAG",
    "GCINSIGHT_INSIGHTS_FOLDER_UID",
)
ALERT_ENV = (
    "GCINSIGHT_WRITE_STACK_URL",
    "GCINSIGHT_INSIGHTS_FOLDER_UID",
    "GCINSIGHT_PROM_DS_UID",
    "GCINSIGHT_METRIC_PREFIX",
    "GCINSIGHT_ALERT_RULE_GROUP",
    "GCINSIGHT_ALERT_RULE_UIDS_JSON",
    "GCINSIGHT_ALERT_TITLE_PREFIX",
    "GCINSIGHT_ALERT_TITLE_SEPARATOR",
    "GCINSIGHT_ALERT_SERVICE_LABEL",
)
PROJECTION_ENVS = {
    "scan": SCAN_ENV,
    "provisioner": PROVISIONER_ENV,
    "dashboards": DASHBOARD_ENV,
    "alerts": ALERT_ENV,
}
OPTIONAL_EMPTY_ENV = frozenset(
    {
        "GCINSIGHT_OPT_OUT",
        "GCINSIGHT_EXPECTED_RETENTION_POLICY",
        "GCINSIGHT_READER_PRODUCT_READS",
    }
)


class InvalidIdentity(ValueError):
    """A consumer identity or runtime projection is incomplete or contradictory."""


def env(name: str, default: str) -> str:
    value = os.environ.get(name, default).strip()
    if not value:
        raise InvalidIdentity(f"{name} must not be empty")
    return value


def metric_prefix() -> str:
    value = env("GCINSIGHT_METRIC_PREFIX", CANONICAL_METRIC_PREFIX)
    if not _SAFE_ID.fullmatch(value):
        raise InvalidIdentity(f"GCINSIGHT_METRIC_PREFIX is not a safe metric prefix: {value!r}")
    return value.rstrip("_")


def external_metric_name(name: str) -> str:
    canonical = f"{CANONICAL_METRIC_PREFIX}_"
    if not name.startswith(canonical):
        if metric_prefix() == CANONICAL_METRIC_PREFIX:
            return name
        raise InvalidIdentity(f"metric {name!r} is outside the canonical {canonical!r} namespace")
    return f"{metric_prefix()}_{name[len(canonical) :]}"


def canonical_metric_name(name: str) -> str:
    external = f"{metric_prefix()}_"
    if name.startswith(external):
        return f"{CANONICAL_METRIC_PREFIX}_{name[len(external) :]}"
    return name


def replace_metric_text(value: str) -> str:
    return value.replace(f"{CANONICAL_METRIC_PREFIX}_", f"{metric_prefix()}_")


def map_tree(value: Any) -> Any:
    """Apply metric identity to every string in a generated dashboard/alert document."""
    if isinstance(value, str):
        return replace_metric_text(value)
    if isinstance(value, list):
        return [map_tree(item) for item in value]
    if isinstance(value, tuple):
        return tuple(map_tree(item) for item in value)
    if isinstance(value, dict):
        return {key: map_tree(item) for key, item in value.items()}
    return value


# Projection values that carry JSON. Terraform renders them with `jsonencode(jsondecode(value))`, which
# sorts object keys, drops whitespace and writes an integral float as an integer. The manifest holds
# whatever a person typed. Hashing the raw strings made the same policy produce two digests and every
# task refuse to start (GCI-0045), so both sides hash the value in this one canonical form instead.
JSON_VALUED_ENV = frozenset(
    {
        "GCINSIGHT_COVERAGE_SCORE_WEIGHTS",
        "GCINSIGHT_EXPECTED_RETENTION_POLICY",
        "GCINSIGHT_ALERT_RULE_UIDS_JSON",
        "GCINSIGHT_LABEL_INVENTORY_TUNABLES",
        "GCINSIGHT_LABEL_INVENTORY_STATIC_NAMES",
    }
)


def _integral(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_integral(item) for item in value]
    if isinstance(value, dict):
        return {key: _integral(item) for key, item in value.items()}
    return value


def canonical_json_text(raw: str) -> str:
    """The Terraform-equivalent rendering of a JSON value, or the input unchanged if it is not JSON.

    Unparseable text is left alone rather than rejected here: the loader that consumes the value owns
    that error and names the variable.
    """
    try:
        value = json.loads(raw)
    except TypeError, ValueError:
        return raw
    return json.dumps(_integral(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_projection(kind: str, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    try:
        names = PROJECTION_ENVS[kind]
    except KeyError as exc:
        raise InvalidIdentity(f"unknown runtime projection {kind!r}") from exc
    source = os.environ if environ is None else environ
    if kind == "scan" and not any(name in source for name in LABEL_INVENTORY_DEFAULTS):
        names = tuple(name for name in names if name not in LABEL_INVENTORY_DEFAULTS)
    if kind == "scan":
        names = tuple(
            name for name in names if name not in ADDITIVE_SCAN_DEFAULTS or name in source
        )
    out = {name: str(source.get(name, "")).strip() for name in names}
    return {
        name: canonical_json_text(value) if name in JSON_VALUED_ENV and value else value
        for name, value in out.items()
    }


def projection_digest(kind: str, environ: Mapping[str, str] | None = None) -> str:
    payload = json.dumps(
        canonical_projection(kind, environ), sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def verify_runtime_projection(kind: str, *, environ: Mapping[str, str] | None = None) -> str | None:
    """Verify a customer task's non-secret config, or allow generic defaults when no digest is set."""
    source = os.environ if environ is None else environ
    expected = str(source.get("GCINSIGHT_RUNTIME_CONFIG_DIGEST", "")).strip()
    required = str(source.get("GCINSIGHT_REQUIRE_EXPLICIT_CONFIG", "")).strip() == "1"
    if not expected:
        if required:
            raise InvalidIdentity("GCINSIGHT_RUNTIME_CONFIG_DIGEST is required for this consumer")
        return None
    actual = projection_digest(kind, source)
    if kind == "scan" and actual != expected:
        # Strip only exact default-off additions. Enabled policy can never use an old digest.
        legacy_candidates = [dict(source)]
        for name, default in ADDITIVE_SCAN_DEFAULTS.items():
            if str(source.get(name, default)).strip() == default:
                legacy_candidates += [
                    {key: value for key, value in candidate.items() if key != name}
                    for candidate in list(legacy_candidates)
                ]
        for legacy in legacy_candidates:
            legacy_digest = projection_digest(kind, legacy)
            if legacy_digest == expected:
                actual = legacy_digest
                break
    if kind == "scan" and actual != expected:
        # Old immutable consumers can run the default-off additive interface. Never accept an old
        # digest for a changed policy: every new field must render the exact canonical default.
        defaults_match = all(
            canonical_json_text(str(source.get(name, default)).strip())
            == canonical_json_text(default)
            if name in JSON_VALUED_ENV
            else str(source.get(name, default)).strip() == default
            for name, default in LABEL_INVENTORY_DEFAULTS.items()
        )
        if defaults_match:
            for candidate in legacy_candidates:
                legacy = {
                    name: value
                    for name, value in candidate.items()
                    if name not in LABEL_INVENTORY_DEFAULTS
                }
                legacy_digest = projection_digest(kind, legacy)
                if legacy_digest == expected:
                    actual = legacy_digest
                    break
    if actual != expected:
        raise InvalidIdentity(
            f"{kind} runtime projection digest mismatch: expected {expected}, resolved {actual}"
        )
    missing = [
        name
        for name, value in canonical_projection(kind, source).items()
        if not value and name not in OPTIONAL_EMPTY_ENV
    ]
    if required and missing:
        raise InvalidIdentity(
            f"{kind} runtime projection has empty required fields: {', '.join(missing)}"
        )
    return actual


def json_mapping(
    name: str, default: Mapping[str, str], *, optional_defaults: Mapping[str, str] | None = None
) -> dict[str, str]:
    optional = optional_defaults or {}
    raw = os.environ.get(name, "").strip()
    if not raw:
        return {**default, **optional}
    try:
        body = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise InvalidIdentity(f"{name} is not valid JSON: {exc}") from exc
    if not isinstance(body, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in body.items()
    ):
        raise InvalidIdentity(f"{name} must be a JSON object of string values")
    missing, extra = default.keys() - body.keys(), body.keys() - default.keys() - optional.keys()
    if missing or extra:
        raise InvalidIdentity(
            f"{name} keys differ: missing={sorted(missing)}, extra={sorted(extra)}"
        )
    return {**optional, **body}


def externalize_metrics(
    metrics: Iterable[tuple[str, Mapping[str, str], float]],
) -> list[tuple[str, Mapping[str, str], float]]:
    return [(external_metric_name(name), labels, value) for name, labels, value in metrics]
