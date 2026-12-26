"""Cross-tier input hydration  -  the fix for tiers overwriting each other's views (PLAN 16.1).

## The defect this exists to prevent

Every tier called `compose.build_all` with only the inputs *it* had gathered, and then wrote **all 31
views** to S3. The pillars are honest about a missing input  -  they emit `None` and say "needs a T3 scan"
rather than a zero  -  but honesty per-run is not honesty on the dashboard, because the next tier's write
lands on top of the last one's. So the hourly T1, holding inventory alone, flattened nine views that only
T3 can compute:

    cost, cost_summary, risk, risk_admin_sprawl, risk_delete_protection,
    risk_summary, usage_summary, value_benchmarks, value_summary

Measured on the live bucket: `cost_summary` read "0 of 269 scannable" measured for Adaptive and zero
recommendations, while `cost_adaptive_headroom` beside it  -  written by T3 and *not* produced by T1, so
never overwritten  -  listed 114 stacks and ~36k pending recommendations. Two panels on one dashboard,
both live, disagreeing by the entire finding. A customer reading the summary would conclude the estate
has no Adaptive Metrics headroom at all.

**A view that renders a confident zero is worse than one that renders blank**, which is the same
principle `carry.py` was written for, one layer out.

## Why per-view tier ownership is not sufficient

The obvious fix  -  declare an owning tier per view and let lower tiers skip it  -  cannot work, because
two views need inputs that **no single tier gathers**:

- `risk_summary` needs `access_policies` (T1) **and** `stack_detail` (T2) **and** `dataplane` (T3).
- `maturity_owners` needs `stack_detail` (T2) **and** `dataplane` (T3).

Under tier ownership, whichever tier owns `risk_summary` still publishes it wrong. `maturity_owners`
is the proof this was already biting: no production tier can build it, so the copy on the bucket was a
**2-row artifact from a `--limit 2` hand-run**  -  its own meta said `stacks_total: 2`  -  while the real
answer is 268 stacks. It had sat there for two days looking like a finding about the organisation having almost no
discoverable stack ownership.

## The mechanism

Each tier gathers what it can, then **hydrates the rest from the other tiers' `scans/<tier>/latest.json`**
 -  the same S3-read pattern T4 already uses to diff. Every tier then composes the *complete* input set and
writes a complete, self-consistent view set.

Hydration is not a licence to present stale data as fresh. Two guards:

1. **`MAX_INPUT_AGE`**  -  an input older than the cap is refused, exactly as `carry.carry_forward`
   refuses stale state. It is deliberately the same constant, so the platform has ONE staleness story
   rather than two that can drift apart.
2. **A view whose inputs are not satisfied is WITHHELD, never written.** `VIEW_INPUTS` declares what
   each view needs and `filter_views` drops the rest, so the previous good copy survives on the bucket
   with its own older `generated_at`  -  visibly stale instead of silently wrong.

Provenance rides in every view's `meta.inputs`, so a panel can show per-input freshness. That replaces
the banner's old single "Data age", which read T1's timestamp on all eight dashboards and therefore
claimed hourly freshness for figures that came from the 6-hourly tier.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable, Collection, Mapping
from typing import Any

from collector import awsio
from collector.emit import s3 as s3emit
from collector.emit.carry import MAX_CARRY_AGE, MAX_FUTURE_SKEW

# One cap for every hydrated input, shared with carry-forward on purpose (see the module docstring).
MAX_INPUT_AGE = MAX_CARRY_AGE

# Which tier natively gathers each optional input. `stacks` (inventory) is deliberately absent: it is
# gathered by T1, T2 and T3 alike and is never hydrated, because a tier with no inventory has nothing
# to compose at all.
INPUT_OWNER: dict[str, str] = {
    "access_policies": "t1",
    # One org-level gcom membership response. T1 owns it because it is control-plane inventory and
    # costs one GET for the whole org. A failed owner read is never hydrated from T1's previous run.
    "org_members": "t1",
    "stack_detail": "t2",
    # Service-account inventory has its own availability and request path. Keeping it inside
    # `stack_detail` made a successful user/plugin scan mask a total failure of this source.
    "service_accounts": "t2",
    "dataplane": "t3",
    # Per-stack Assistant reads (PLAN 17E). T2's second gatherer, and it is why hydration matters for
    # Pillar I: T2 runs daily, the dashboards default to a 6-hour window, so without T1 hydrating this
    # every AI panel would have at most one sample in range  -  the same defect PLAN 16.1 fixed for T2's
    # identity detail.
    "assistant": "t2",
    # Per-stack usage-insights reads. T2's third gatherer, and hydrated for the same reason as
    # `assistant`: it is measured daily, the dashboards default to a shorter window, and without
    # hydration every Pillar J panel would have at most one sample in range.
    "insights": "t2",
    # Fleet Management, moved out of the 6-hourly `dataplane` input to the HOURLY tier (PLAN 18.15).
    # A collector fleet changes by the minute - one stack moved 831 -> 1,791 -> 2,302 -> 1,906
    # registrations inside two days - so a 6-hourly reading was a snapshot of something already gone.
    # It costs one Connect-RPC pair per stack against per-stack FM hosts, which share no rate limit with
    # gcom.
    "fleet": "t1",
    # Adaptive Logs recommendations, read through each stack's own app-plugin proxy with the per-stack
    # reader token (PLAN 18.16). T2's fourth gatherer, and daily is the right cadence: these are
    # aggregate pattern recommendations, not events, and a full estate sweep is 269 requests against 269
    # DIFFERENT hosts, so it shares no rate limit with gcom. Hydrated into T1 for the usual reason - the
    # dashboards default to a 6-hour window and a daily input would otherwise have at most one sample.
    "adaptive_logs": "t2",
    "adaptive_traces": "t2",
    # Public-dashboard ENUMERATION per stack (PLAN 18.17). T2's fifth gatherer, one GET per stack against
    # each stack's own API with the per-stack reader token - measured 269 stacks in 94s. Daily is right:
    # this is a compliance check against a policy of zero, and the remediation conversation is measured
    # in days, not minutes.
    "public_dashboards": "t2",
    # Alert-rule to contact-point routing inventory. A separate daily stack-local source: neither gcom
    # detail nor Grafana's org usage datasource can prove whether a rule inherits or names a receiver.
    "alert_routing": "t2",
    # Stage 19 identity-bearing S3 views. Each combines a stack-local catalogue with the matching
    # usage-insights observation; neither emits metric labels for dashboard or datasource identity.
    "dashboard_inventory": "t2",
    "datasource_query_cost": "t2",
    # Daily, atomic four-signal label inventory. Names stay in the hydrated S3 input and never become
    # metric labels; Pillar K derives only bounded counts and enums from it.
    "signal_inventory": "t2",
    # One org-usage query through the write-stack reader. It is separate from signal_inventory because
    # either source can fail independently; the opportunity views need both and are withheld on either.
    "capability_adoption": "t2",
    "ai_billing": "t2",
    # Effective Loki per-stream retention and the self-serve request queue. Both reads are daily:
    # the approval path is measured in business days, and their independent availability is retained
    # inside each per-stack record rather than flattened into a structural zero.
    "loki_config": "t2",
    # SLO definitions and configured burn alerting: minimized counts, never firing instances.
    "slo_inventory": "t2",
    # Opt-in minimized point-in-time Synthetic Monitoring check and probe counts.
    "synthetic_inventory": "t2",
    "irm_integrations": "t2",
    "irm_alert_groups": "t2",
    "faro_apps": "t2",
    "ml_jobs": "t2",
    "cloud_accounts": "t2",
    "pdc_networks": "t2",
    "reports_inventory": "t2",
    "playlists_inventory": "t2",
    "library_panels_inventory": "t2",
    # Bounded classified label matches. Clear values stay in this private input and S3-only risk views.
    "label_risk": "t2",
    # Private minimized names/counts, default-off. Labelling consumes only strict envelopes;
    # diagnostics still exclude the input and register. Each signal records head or 24h.
    "label_inventory": "t2",
    "loki_volume": "t2",
    "rule_inventory": "t2",
}

# Per-input writer version and highest version this consumer understands. Version 1 introduces the
# explicit envelope contract; version 0 is the unversioned legacy shape (including qualified nullable
# Adaptive counts). Payload layouts stay unchanged. Bump the affected input for a breaking change,
# never infer a version from fields or promote a hydrated input to the running binary's version.
INPUT_SCHEMA_VERSION: dict[str, int] = {name: 1 for name in INPUT_OWNER}

# What each view actually needs, beyond inventory.
#
# DERIVED AND MECHANICALLY CHECKED. For every view, the declared inputs must reproduce the full-input
# output byte for byte and no proper subset may do so. Comparing the declared set with the full build
# catches an omitted dependency; checking every globally smaller candidate catches redundant or
# alternate inputs. `tests/test_hydrate.py::ViewInputsAreDerivedNotAssumed` caps that proof before
# composing any subsets, so adding inputs cannot turn the gate into an exponential resource failure.
VIEW_INPUTS: dict[str, frozenset[str]] = {
    "ai_cost_current": frozenset({"ai_billing"}),
    "ai_cost_monthly": frozenset({"ai_billing"}),
    "ai_cost_stacks": frozenset({"ai_billing"}),
    # Re-derived through the existing fixture/subset composition harness, including every singleton.
    "loki_volume_top_services": frozenset({"loki_volume"}),
    "alerting_rule_inventory": frozenset({"rule_inventory"}),
    # Re-derived from all subsets through size two against the synthetic private envelope fixture.
    "labelling_findings": frozenset({"label_inventory"}),
    "labelling_stack_summary": frozenset({"label_inventory"}),
    "labelling_label_register": frozenset({"label_inventory"}),
    "labelling_cross_signal": frozenset({"label_inventory", "signal_inventory"}),
    # Derived from the offline minimized IRM projection in compose_inputs.json.
    "irm_integrations": frozenset({"irm_integrations"}),
    # Mechanically derived by ViewInputsAreDerivedNotAssumed from compose_inputs.json.
    "irm_alert_groups": frozenset({"irm_alert_groups"}),
    "faro_apps": frozenset({"faro_apps"}),
    "ml_jobs": frozenset({"ml_jobs"}),
    "cloud_accounts": frozenset({"cloud_accounts"}),
    "pdc_networks": frozenset({"pdc_networks"}),
    # Derived from full fixture versus absent and every singleton input.
    "reports_inventory": frozenset({"reports_inventory"}),
    "playlists_inventory": frozenset({"playlists_inventory"}),
    # Mechanically derived from full fixture, empty input and every singleton input.
    "library_panels_inventory": frozenset({"library_panels_inventory"}),
    # Derived from the anonymized captured SLO projection in compose_inputs.json.
    "coverage_slo_inventory": frozenset({"slo_inventory"}),
    # Mechanically derived from full fixture versus absent and all singleton inputs.
    "coverage_synthetic_inventory": frozenset({"synthetic_inventory"}),
    "risk_label_hygiene": frozenset({"label_risk"}),
    "risk_label_hygiene_coverage": frozenset({"label_risk"}),
    # Pillar J. These views need the per-stack usage-insights sweep; none can be computed without it,
    # so they are withheld rather than published as zeros by a tier that did not gather it.
    "insights_dashboard_usage": frozenset({"insights"}),
    "insights_public_dashboards": frozenset({"insights"}),
    "insights_top_dashboards": frozenset({"insights"}),
    "insights_datasource_types": frozenset({"insights"}),
    "insights_query_mix": frozenset({"insights"}),
    "insights_coverage": frozenset({"insights"}),
    "insights_summary": frozenset({"insights"}),
    "insights_surface_usage": frozenset({"insights"}),
    "insights_surface_usage_estate": frozenset({"insights"}),
    "insights_surface_unmapped": frozenset({"insights"}),
    "insights_dashboard_opening_31d": frozenset({"dashboard_inventory"}),
    "insights_datasource_query_cost": frozenset({"datasource_query_cost"}),
    # Pillar K. Derived from the compose fixture: the named service register includes explicit
    # dashboard tags and alert-rule labels, so all three inputs are required. Every other asset view
    # is a projection of the atomic four-signal inventory alone.
    "coverage_service_register": frozenset(
        {
            "signal_inventory",
            "dashboard_inventory",
            "alert_routing",
        }
    ),
    "coverage_technology_register": frozenset({"signal_inventory"}),
    "coverage_metric_name_register": frozenset({"signal_inventory"}),
    "coverage_cluster_register": frozenset({"signal_inventory"}),
    "coverage_legacy_service_register": frozenset({"signal_inventory"}),
    "coverage_summary": frozenset({"signal_inventory"}),
    "coverage_capability_adoption": frozenset(
        {
            "signal_inventory",
            "capability_adoption",
            "dataplane",
            "adaptive_logs",
        }
    ),
    "coverage_capability_opportunities": frozenset({"signal_inventory", "capability_adoption"}),
    "coverage_producing_signals": frozenset({"capability_adoption"}),
    "cost": frozenset({"dataplane"}),
    "cost_by_group": frozenset({"dataplane", "adaptive_logs"}),
    "cost_adaptive_headroom": frozenset({"dataplane"}),
    "cost_adaptive_metric_recommendations": frozenset({"dataplane"}),
    # Adaptive LOGS, not metrics - a different input from a different tier. DERIVED by the test, not
    # reasoned about: it needs `adaptive_logs` alone and notably NOT `dataplane`, so a T1 run that has
    # hydrated the daily logs sweep publishes it correctly even when T3 has never run.
    "cost_adaptive_logs": frozenset({"adaptive_logs"}),
    # Derived against the anonymized captured-contract compose fixture.
    "coverage_adaptive_traces_inventory": frozenset({"adaptive_traces"}),
    "risk_public_dashboards": frozenset({"public_dashboards"}),
    "risk_alert_routing": frozenset({"alert_routing"}),
    "risk_alert_routing_findings": frozenset({"alert_routing"}),
    # GCI-0022. Re-derived from the compose fixture: all three views disappear without the atomic
    # Loki configuration input and reproduce the full-input output with that input alone.
    "risk_retention_change_requests": frozenset({"loki_config"}),
    "risk_retention_stream": frozenset({"loki_config"}),
    "risk_retention_policy_gaps": frozenset({"loki_config"}),
    "risk_retention_policy_status": frozenset({"loki_config"}),
    "cost_cardinality_outliers": frozenset({"dataplane"}),
    "risk_label_cardinality": frozenset({"dataplane"}),
    "cost_summary": frozenset({"dataplane"}),
    # Rubric v2 (D-LBL5): the labelling dimension reads label_inventory, so these three need it too.
    # Re-derived by ViewInputsAreDerivedNotAssumed; `maturity_rubric` is text only and stays dataplane.
    "maturity": frozenset({"dataplane", "label_inventory"}),
    "maturity_dimensions": frozenset({"dataplane", "label_inventory"}),
    "maturity_owners": frozenset({"dataplane", "stack_detail"}),
    "maturity_rubric": frozenset({"dataplane"}),
    "maturity_summary": frozenset({"dataplane", "label_inventory"}),
    "risk": frozenset({"fleet", "service_accounts"}),
    "risk_access_policies": frozenset({"access_policies"}),
    "risk_org_members": frozenset({"org_members"}),
    # These three are narrow projections, so only the source whose fields they display can withhold
    # them. Admin and delete-protection are inventory-only; Fleet dead needs Fleet alone.
    "risk_fleet_dead": frozenset({"fleet"}),
    "risk_fleet_attributes": frozenset({"fleet"}),
    "risk_fleet_pipelines": frozenset({"fleet"}),
    "risk_fleet_scrape_intervals": frozenset({"fleet"}),
    "risk_plugin_drift": frozenset({"stack_detail"}),
    "risk_service_accounts": frozenset({"service_accounts"}),
    "risk_summary": frozenset({"access_policies", "dataplane", "service_accounts"}),
    # Derived against full fixture, empty and every singleton input: only stack_detail reproduces
    # the minimized current public catalogue joins byte for byte (no new hydration input).
    "usage_enterprise_catalogue": frozenset({"stack_detail"}),
    "usage_plugin_adoption": frozenset({"stack_detail"}),
    "usage_datasource_inventory": frozenset({"stack_detail"}),
    "usage_summary": frozenset({"stack_detail"}),
    "usage_user_recency": frozenset({"stack_detail"}),
    "ai_assistant": frozenset({"assistant"}),
    "ai_category_surface": frozenset({"assistant"}),
    "ai_config_disabled": frozenset({"assistant"}),
    "ai_credential_coverage": frozenset({"assistant"}),
    "ai_enablement_gap": frozenset({"assistant"}),
    "ai_mcp_auth_failed": frozenset({"assistant"}),
    # Mechanically derived against full compose fixture; Agent reporting is independent.
    "ai_summary": frozenset({"assistant", "capability_adoption"}),
    "ai_agent_observability": frozenset({"capability_adoption"}),
    "ai_tenant_config": frozenset({"assistant"}),
    "ai_token_outliers": frozenset({"assistant"}),
    # D-LBL5: both rank stacks on the maturity score, so they read label_inventory through it.
    "value_benchmarks": frozenset({"dataplane", "label_inventory"}),
    "value_savings": frozenset({"dataplane"}),
    "value_summary": frozenset({"dataplane", "label_inventory"}),
}


class Provenance(dict):
    """Per-input origin and age. A dict so it serialises straight into the view meta."""

    def satisfied(self, name: str) -> bool:
        entry = self.get(name) or {}
        return bool(entry.get("available")) and not entry.get("stale")

    def unsatisfied(self) -> list[str]:
        return sorted(n for n in self if not self.satisfied(n))


# Per view: inputs whose provenance `state == "disabled"` (source not selected in configuration) do not
# withhold it. The view composes without that input and the dependent figure is simply not evaluable.
# Only an exact "disabled" is skipped: unavailable, partial, stale and incompatible inputs still
# withhold, so an ENABLED source that failed never publishes a quietly degraded view.
DISABLED_OK: dict[str, frozenset[str]] = {
    "maturity": frozenset({"label_inventory"}),
    "maturity_dimensions": frozenset({"label_inventory"}),
    "maturity_summary": frozenset({"label_inventory"}),
    "value_benchmarks": frozenset({"label_inventory"}),
    "value_summary": frozenset({"label_inventory"}),
}


def _load_latest(tier: str, bucket: str) -> dict[str, Any] | None:
    """Read `scans/<tier>/latest.json`. A missing or unreadable object is not an error.

    A tier that has never run has no `latest.json`, which is the normal state of a fresh deployment.
    Failing the hydrating tier for it would mean T1 could not run until T2 and T3 both had.
    """
    try:
        fetched = awsio.get_object(bucket, f"scans/{tier}/latest.json", region=s3emit.REGION)
    except awsio.AwsError:
        return None
    try:
        return json.loads(fetched.body)
    except json.JSONDecodeError:
        return None


def _age(generated_at: Any, now: dt.datetime) -> dt.timedelta | None:
    """`None` for anything unparseable  -  treated as infinitely old by the caller.

    A scan whose timestamp cannot be read must not be trusted as fresh. Same rule as
    `carry.carry_forward`, where a bad timestamp refuses the carry rather than defaulting to zero age.
    """
    try:
        stamp = dt.datetime.fromisoformat(str(generated_at))
    except TypeError, ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.UTC)
    return now - stamp


def hydrate(
    tier: str,
    own: dict[str, Any],
    *,
    unavailable: Mapping[str, Mapping[str, Any] | str] | None = None,
    enabled: Collection[str] = (),
    bucket: str = s3emit.BUCKET,
    now: dt.datetime | None = None,
    max_age: dt.timedelta = MAX_INPUT_AGE,
    loader: Callable[[str, str], dict[str, Any] | None] = _load_latest,
) -> tuple[dict[str, Any], Provenance]:
    """Fill in the optional inputs `tier` did not gather itself.

    `own` holds whatever this run measured *and accepted for publication*. `unavailable` records inputs
    the owning tier did gather but refused because their independently measured coverage was below the
    publication floor. Keeping those separate matters: an empty credential store is unavailable, while
    one successful stack out of an estate is partial; neither is permission to compose an estate total.

    Anything simply absent or falsy is fetched from the owning tier's latest scan. Returns the merged
    inputs (suitable for `compose.build_all(**inputs)`) and the provenance record. Accepted inputs carry
    integer `schema_version` in provenance, serialized by the runners as `meta.inputs[name]`.
    Missing version metadata means legacy version 0. Explicit malformed or newer versions are
    unavailable before composition, so `filter_views` preserves their dependent last-good views.
    `enabled` is the current configuration's eligible input set. A historical disabled owner
    envelope is unavailable for an enabled reader until that owner gathers fresh data; it is
    neither an available empty inventory nor permission to suppress failures indefinitely.
    D-LBL12 makes below-floor label_inventory non-blocking for unrelated T2 publication, not
    available for hydration: its rejected owner envelope still withholds labelling on other tiers.
    The owning tier never revives its previous accepted label input to hide the current failure.
    """
    now = now or dt.datetime.now(dt.UTC)
    inputs: dict[str, Any] = {}
    prov = Provenance()
    unavailable = unavailable or {}
    scans_by_owner: dict[str, dict[str, Any] | None] = {}

    for name, owner in sorted(INPUT_OWNER.items()):
        if name in unavailable:
            detail = unavailable[name]
            if isinstance(detail, Mapping):
                state = str(detail.get("state") or "unavailable")
                reason = str(detail.get("reason") or state)
            else:
                state = "unavailable"
                reason = str(detail)
            prov[name] = {
                "available": False,
                "source": "own",
                "tier": tier,
                "age_seconds": None,
                "stale": False,
                "state": state,
                "reason": reason,
            }
            continue
        if own.get(name):
            inputs[name] = own[name]
            prov[name] = {
                "available": True,
                "source": "own",
                "tier": tier,
                "age_seconds": 0.0,
                "stale": False,
            }
            continue

        if owner != tier and owner not in scans_by_owner:
            scans_by_owner[owner] = loader(owner, bucket)
        scan = scans_by_owner.get(owner)
        if not scan:
            # A tier cannot hydrate from ITSELF: if this run did not gather the input, its own
            # latest.json does not have it either, and reading last run's copy back would make a
            # broken gatherer look healthy for ever.
            prov[name] = {
                "available": False,
                "source": "missing",
                "tier": owner,
                "age_seconds": None,
                "stale": True,
                "reason": f"no readable scans/{owner}/latest.json",
            }
            continue

        meta = scan.get("meta") or {}
        source_health = (meta.get("sources") or {}).get(name)
        age = _age(meta.get("generated_at"), now)
        if age is not None and -MAX_FUTURE_SKEW <= age < dt.timedelta(0):
            age = dt.timedelta(0)
        versions = meta.get("inputs", {})
        version_entry = versions.get(name, {}) if isinstance(versions, Mapping) else None
        version = (
            version_entry.get("schema_version", 0) if isinstance(version_entry, Mapping) else None
        )
        # bool is an int subclass in Python, but is not an integer schema version on the wire.
        valid_version = type(version) is int and version >= 0
        if not valid_version or version > INPUT_SCHEMA_VERSION[name]:
            prov[name] = {
                "available": False,
                "source": "hydrated",
                "tier": owner,
                "age_seconds": None if age is None else age.total_seconds(),
                "stale": False,
                "schema_version": version if valid_version else None,
                "state": "incompatible_schema",
                "reason": (
                    f"input schema version {version} newer than supported "
                    f"{INPUT_SCHEMA_VERSION[name]}"
                    if valid_version
                    else "invalid input schema version: expected a non-negative integer"
                ),
            }
            continue
        if (isinstance(version_entry, Mapping) and version_entry.get("state") == "disabled") or (
            isinstance(source_health, Mapping) and source_health.get("state") == "disabled"
        ):
            prov[name] = {
                "available": False,
                "source": "hydrated",
                "tier": owner,
                "age_seconds": None,
                "stale": False,
                "schema_version": version,
                "state": "unavailable" if name in enabled else "disabled",
                "reason": (
                    "enabled by current configuration; awaiting fresh owner gather"
                    if name in enabled
                    else "disabled by configuration in owner scan"
                ),
            }
            continue
        if isinstance(source_health, Mapping) and source_health.get("healthy") is False:

            def _count(value: Any) -> int:
                try:
                    return int(value or 0)
                except TypeError, ValueError:
                    return 0

            measured = _count(source_health.get("available"))
            expected = _count(source_health.get("expected"))
            state = "partial" if measured else "unavailable"
            prov[name] = {
                "available": False,
                "source": "hydrated",
                "tier": owner,
                "age_seconds": None if age is None else age.total_seconds(),
                "stale": False,
                "state": state,
                "reason": f"owner scan rejected {state} input: {measured} of {expected} available",
            }
            continue

        payload = (scan.get("data") or {}).get(name)
        if not payload:
            prov[name] = {
                "available": False,
                "source": "missing",
                "tier": owner,
                "age_seconds": None if age is None else age.total_seconds(),
                "stale": True,
                "reason": f"scans/{owner}/latest.json carries no {name!r}",
            }
            continue
        if age is not None and age < -MAX_FUTURE_SKEW:
            prov[name] = {
                "available": False,
                "source": "hydrated",
                "tier": owner,
                "age_seconds": age.total_seconds(),
                "stale": False,
                "schema_version": version,
                "state": "future_timestamp",
                "reason": (
                    f"generated_at is {-age.total_seconds():g}s in the future, "
                    f"cap is {MAX_FUTURE_SKEW.total_seconds():g}s"
                ),
            }
            continue
        if age is None or age > max_age:
            prov[name] = {
                "available": False,
                "source": "stale",
                "tier": owner,
                "age_seconds": None if age is None else age.total_seconds(),
                "stale": True,
                "reason": (
                    "unparseable generated_at"
                    if age is None
                    else f"{age.total_seconds() / 3600:.1f}h old, cap is "
                    f"{max_age.total_seconds() / 3600:.0f}h"
                ),
            }
            continue

        inputs[name] = payload
        prov[name] = {
            "available": True,
            "source": "hydrated",
            "tier": owner,
            "age_seconds": age.total_seconds(),
            "stale": False,
            "schema_version": version,
        }
        # Optional display evidence travels only with an accepted input, never changes eligibility,
        # and never rebases original collection times to this tier's composition/envelope marker.
        # Old producers and unsupported display versions remain usable with unknown exact evidence.
        evidence = meta.get("evidence")
        if (
            isinstance(evidence, Mapping)
            and type(evidence.get("version")) is int
            and evidence["version"] == s3emit.EVIDENCE_VERSION
        ):
            original = evidence.get("inputs")
            detail = s3emit.accepted_input_evidence(
                name, original.get(name) if isinstance(original, Mapping) else None
            )
            if detail is not None and detail["owner_tier"] == owner and detail["available"] is True:
                prov[name]["evidence"] = detail

    for name, entry in prov.items():
        entry.setdefault(
            "schema_version", INPUT_SCHEMA_VERSION[name] if entry["source"] == "own" else 0
        )
    return inputs, prov


def filter_views[Rows](
    views: Mapping[str, Rows], prov: Provenance
) -> tuple[dict[str, Rows], dict[str, str]]:
    """Split composed views into the ones safe to publish and the ones to withhold.

    Withholding leaves the previous copy on the bucket. That is the point: an older `generated_at` on a
    correct table beats a current one on a table of zeros, and the freshness panels make the age
    visible. A view absent from `VIEW_INPUTS` needs inventory only and always publishes.
    """
    keep: dict[str, Rows] = {}
    withheld: dict[str, str] = {}
    for name, rows in views.items():
        missing = sorted(
            n
            for n in VIEW_INPUTS.get(name, frozenset())
            if not prov.satisfied(n)
            and not (
                n in DISABLED_OK.get(name, frozenset())
                and (prov.get(n) or {}).get("state") == "disabled"
            )
        )
        if missing:
            reasons = "; ".join(
                f"{n}: {(prov.get(n) or {}).get('reason', 'unavailable')}" for n in missing
            )
            withheld[name] = reasons
        else:
            keep[name] = rows
    return keep, withheld


def _maturity_metric(name: str, labels: Mapping[str, str]) -> bool:
    return name.startswith("gcinsight_maturity_") or (
        name == "gcinsight_value_benchmark" and labels.get("kind") == "maturity_score"
    )


def filter_metrics(
    metrics: list[tuple[str, dict[str, str], float]], prov: Provenance
) -> tuple[list[tuple[str, dict[str, str], float]], int]:
    """Drop every series whose value rests on the maturity score when label_inventory is ENABLED
    and unsatisfied. A gap is an absent series, never a renormalised value. A DISABLED
    label_inventory (the same exact state `DISABLED_OK` honours) leaves them untouched. Returns the
    kept series and how many were dropped."""
    entry = prov.get("label_inventory")
    if entry is None or prov.satisfied("label_inventory") or entry.get("state") == "disabled":
        return metrics, 0
    kept = [m for m in metrics if not _maturity_metric(m[0], m[1])]
    return kept, len(metrics) - len(kept)


def report_metrics(prov: Provenance, tier: str) -> list[tuple[str, dict[str, str], float]]:
    """Per-input age as a gauge, so input staleness is alertable and panellable.

    Emitted with the age of the input, NOT of the tier that consumed it. An unavailable input emits no
    age at all rather than a zero, because a zero would read as "gathered just now"  -  the same reason
    `carry.report_metrics` omits it.
    """
    out: list[tuple[str, dict[str, str], float]] = []
    for name, entry in sorted(prov.items()):
        # Disabled is not healthy data and not a failed read. Omit both gauges, so the
        # unavailable alert has no zero series and freshness cannot suggest a measurement.
        if entry.get("state") == "disabled":
            continue
        out.append(
            (
                "gcinsight_input_available",
                {"tier": tier, "input": name},
                1.0 if entry.get("available") else 0.0,
            )
        )
        # `age_seconds` on an unavailable provenance entry is the age of the failed owner envelope,
        # not the age of usable data. Emitting it made a freshly failed scan look like fresh input.
        if entry.get("available") and entry.get("age_seconds") is not None:
            out.append(
                (
                    "gcinsight_input_age_seconds",
                    {"tier": tier, "input": name},
                    float(entry["age_seconds"]),
                )
            )
    return out


def summarise(prov: Provenance, withheld: dict[str, str]) -> str:
    parts = []
    for name, entry in sorted(prov.items()):
        if entry.get("available"):
            age = entry.get("age_seconds") or 0.0
            parts.append(
                f"{name}={entry['source']}"
                + (f"({age / 3600:.1f}h)" if entry["source"] == "hydrated" else "")
            )
        elif entry.get("state") == "disabled":
            parts.append(f"{name}=DISABLED({entry.get('reason', '?')})")
        else:
            parts.append(f"{name}=UNAVAILABLE({entry.get('reason', '?')})")
    line = "inputs: " + ", ".join(parts)
    if withheld:
        line += f"\nwithheld {len(withheld)} view(s): " + ", ".join(sorted(withheld))
    return line
