"""Run every pillar the available data supports, and gate the result (PLAN 4.x, 5.2).

One entry point so a tier does not have to know which pillars it can feed. Each pillar decides for
itself what it can compute from what it is given, and returns `None`-shaped gaps rather than zeros.

**Re-emitting the same series from more than one tier is intended, not a bug.** T1 runs hourly with
inventory only and T3 runs weekly with the data plane too, so both emit the Pillar A and C inventory
rollups. That is the same mechanism PLAN 5.3 relies on: a Mimir series with one sample a week is only
resolvable inside the 5-minute lookback-delta, so the hourly tier re-emitting it is what stops every
weekly gauge rendering "No data" for 99.95% of the week.

What is *not* allowed is the same series twice **within one batch** - that would publish whichever
sample the encoder wrote last. `guard.check_no_duplicates` enforces it here, at the composition point.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from typing import Any

from collector.coverage import Coverage
from collector.emit import guard
from collector.pillars import (
    adaptive_traces as adaptive_traces_pillar,
)
from collector.pillars import (
    ai,
    ai_cost,
    cost,
    estate,
    insights_inventory,
    labelling,
    maturity,
    producer_inventory,
    producing_signals,
    retention,
    risk,
    usage,
    value,
)
from collector.pillars import cloud_accounts as cloud_accounts_pillar
from collector.pillars import (
    coverage as coverage_pillar,
)
from collector.pillars import faro_apps as faro_apps_pillar

# Aliased: the kwarg is `insights`, matching the hydrated input key so `**inputs` works.
from collector.pillars import insights as insights_pillar
from collector.pillars import irm_alert_groups as irm_alert_groups_pillar
from collector.pillars import irm_integrations as irm_integrations_pillar
from collector.pillars import (
    label_risk as label_risk_pillar,
)
from collector.pillars import library_panels as library_panels_pillar
from collector.pillars import ml_jobs as ml_jobs_pillar
from collector.pillars import pdc_networks as pdc_networks_pillar
from collector.pillars import playlists as playlists_pillar
from collector.pillars import reports as reports_pillar
from collector.pillars import slo as slo_pillar
from collector.pillars import synthetic as synthetic_pillar

Metrics = list[tuple[str, dict[str, str], float]]
Views = dict[str, list[dict[str, Any]]]


def _display_number(v: Any) -> Any:
    """A whole number stored as a float becomes an int.

    Grafana renders a large float in scientific notation, so a remediable-series count arrives on the
    dashboard as `5.783425e+06`. Nobody reads that as 5.8 million. Converting integral floats to int
    fixes it at the one place every view passes through, rather than in each pillar that happens to
    sum a float field.

    Deliberately narrow: a genuinely fractional value is left EXACTLY as the pillar produced it.
    Rounding here would quietly flatten a ratio like 0.446, and a tiny volume such as 8.9e-07 GB would
    round to zero, which turns "almost nothing" into "nothing".
    """
    if isinstance(v, bool) or not isinstance(v, float):
        return v
    if v != v or v in (float("inf"), float("-inf")):  # noqa: PLR0124 - NaN / inf survive untouched.
        return v
    return int(v) if v.is_integer() else v


def _display(views: Views) -> Views:
    return {
        name: [{k: _display_number(val) for k, val in row.items()} for row in rows]
        for name, rows in views.items()
    }


def build_all(
    stacks: list[dict[str, Any]],
    coverage: Coverage,
    *,
    dataplane: dict[str, Any] | None = None,
    stack_detail: dict[str, Any] | None = None,
    service_accounts: dict[str, Any] | None = None,
    access_policies: list[dict[str, Any]] | None = None,
    assistant: dict[str, Any] | None = None,
    gap_first_seen: dict[str, str] | None = None,
    ratecard: Any | None = None,
    stack_groups: Mapping[str, str] | None = None,
    insights: dict[str, Any] | None = None,
    fleet: dict[str, Any] | None = None,
    adaptive_logs: dict[str, Any] | None = None,
    adaptive_traces: dict[str, Any] | None = None,
    public_dashboards: dict[str, Any] | None = None,
    alert_routing: dict[str, Any] | None = None,
    org_members: dict[str, Any] | None = None,
    dashboard_inventory: dict[str, Any] | None = None,
    datasource_query_cost: dict[str, Any] | None = None,
    # Gathered and hydrated in GCI-0008.04; consumed by the single Pillar K wiring pass in .05.
    signal_inventory: dict[str, Any] | None = None,
    capability_adoption: dict[str, Any] | None = None,
    ai_billing: dict[str, Any] | None = None,
    slo_inventory: dict[str, Any] | None = None,
    synthetic_inventory: dict[str, Any] | None = None,
    irm_integrations: dict[str, Any] | None = None,
    irm_alert_groups: dict[str, Any] | None = None,
    faro_apps: dict[str, Any] | None = None,
    ml_jobs: dict[str, Any] | None = None,
    cloud_accounts: dict[str, Any] | None = None,
    pdc_networks: dict[str, Any] | None = None,
    reports_inventory: dict[str, Any] | None = None,
    playlists_inventory: dict[str, Any] | None = None,
    library_panels_inventory: dict[str, Any] | None = None,
    loki_config: dict[str, Any] | None = None,
    label_risk: dict[str, Any] | None = None,
    # Private minimized source input. Diagnostic and finding-event fences stay separate.
    label_inventory: dict[str, Any] | None = None,
    loki_volume: dict[str, Any] | None = None,
    rule_inventory: dict[str, Any] | None = None,
    label_inventory_tunables: dict[str, Any] | None = None,
    expected_retention_policy: tuple[dict[str, str], ...] = (),
    fleet_default_scrape_interval_seconds: float = 60.0,
    score_weights: dict[str, float] | None = None,
    now: dt.datetime | None = None,
) -> tuple[Metrics, Views, dict[str, dict[str, Any]]]:
    """Compose every pillar, then gate labels and duplicates before anything can be emitted."""
    metrics: Metrics = []
    views: Views = {}

    # Labelling is built first because maturity and value rank stacks on its published scores (D-LBL5).
    # It still lands in the same position in the pillar order below.
    labelling_result = labelling.build(
        stacks, label_inventory, signal_inventory, tunables=label_inventory_tunables
    )
    ranked_dataplane = maturity.with_labelling(
        dataplane, labelling_result[1].get("labelling_stack_summary")
    )

    for pillar_metrics, pillar_views in (
        estate.build(stacks, coverage, now=now),
        cost.build(stacks, coverage, dataplane, adaptive_logs, stack_groups=stack_groups),
        usage.build(stacks, coverage, stack_detail, now=now),
        maturity.build(
            stacks,
            coverage,
            ranked_dataplane,
            stack_detail,
            label_coverage_floor=(label_inventory_tunables or {}).get(
                "coverage_floor", maturity.DEFAULT_LABEL_COVERAGE_FLOOR
            ),
        ),
        risk.build(
            stacks,
            coverage,
            dataplane,
            stack_detail,
            access_policies,
            fleet=fleet,
            public_dashboards=public_dashboards,
            service_accounts=service_accounts,
            alert_routing=alert_routing,
            org_members=org_members,
            fleet_default_scrape_interval_seconds=fleet_default_scrape_interval_seconds,
            now=now,
        ),
        retention.build(
            stacks,
            coverage,
            loki_config,
            expected_policy=expected_retention_policy,
        ),
        value.build(stacks, coverage, ranked_dataplane, ratecard=ratecard),
        ai.build(
            stacks,
            coverage,
            assistant,
            capability_adoption=capability_adoption,
            gap_first_seen=gap_first_seen,
            now=now,
        ),
        ai_cost.build(stacks, ai_billing),
        insights_pillar.build(stacks, coverage, insights),
        insights_inventory.build(
            stacks,
            dashboard_inventory=dashboard_inventory,
            datasource_query_cost=datasource_query_cost,
        ),
        coverage_pillar.build(
            stacks,
            signal_inventory,
            dashboard_inventory=dashboard_inventory,
            alert_routing=alert_routing,
            capability_adoption=capability_adoption,
            dataplane=dataplane,
            adaptive_logs=adaptive_logs,
            score_weights=score_weights,
        ),
        producing_signals.build(stacks, capability_adoption),
        adaptive_traces_pillar.build(stacks, adaptive_traces),
        slo_pillar.build(stacks, slo_inventory),
        synthetic_pillar.build(stacks, synthetic_inventory),
        irm_integrations_pillar.build(stacks, irm_integrations),
        irm_alert_groups_pillar.build(stacks, irm_alert_groups),
        faro_apps_pillar.build(stacks, faro_apps),
        ml_jobs_pillar.build(stacks, ml_jobs),
        cloud_accounts_pillar.build(stacks, cloud_accounts),
        pdc_networks_pillar.build(stacks, pdc_networks),
        reports_pillar.build(stacks, reports_inventory),
        playlists_pillar.build(stacks, playlists_inventory),
        library_panels_pillar.build(stacks, library_panels_inventory),
        producer_inventory.build(stacks, loki_volume, rule_inventory),
        label_risk_pillar.build(stacks, label_risk),
        labelling_result,
    ):
        metrics.extend(pillar_metrics)
        for name, rows in pillar_views.items():
            if name in views:
                raise ValueError(f"two pillars produced a view named {name!r}")
            views[name] = rows

    # Both gates are errors, not warnings (SPEC §10.3).
    guard.check_all(metrics)
    guard.check_no_duplicates(metrics)
    # Independent of rows: a measured, empty subset is not proof of a complete zero estate.
    rules_cov = cost.rules_coverage(stacks, dataplane)
    view_coverage = {
        name: dict(rules_cov)
        for name in (
            "cost_summary",
            "cost_adaptive_headroom",
            "cost_adaptive_metric_recommendations",
        )
        if name in views
    }
    if "value_savings" in views:
        value_scope = [s for s in stacks if s.get("hmInstancePromUrl")]
        view_coverage["value_savings"] = cost.rules_coverage(value_scope, dataplane)
    return metrics, _display(views), view_coverage
