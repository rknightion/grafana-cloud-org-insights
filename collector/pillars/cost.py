"""Pillar B - cost, framed as diagnosis rather than as an invoice (PLAN 4.2, 0.5).

**Many orgs already run showback.** A per-owner monthly cost email telling each
stack owner what their stack cost. So a second "here is your number" table adds nothing, and this pillar
deliberately does not build one. It answers the two questions the email cannot: *why* is the number that
size, and *which lever moves it*.

Three levers, ordered by the volume they can actually remove in the current deployment:

1. **Adaptive Metrics headroom** - marginal series reductions from pending recommendations.
2. **Cardinality outliers** - stacks and labels whose cardinality is concentrated enough to act on.
3. **Efficiency ratio** - series per *billed* user, which normalises a big stack against a busy one.

Money rules, both learned the hard way:

- **`billingActiveUsers` is the only user count valid for money**, never `currentActiveUsers`.
- **`CurrentUsage` and `BillingUsage` are different questions.** Every figure here names which one it
  used; nothing averages them.

Currency is emitted only for dimensions present in the optional rate card. Adaptive Metrics savings use
the verbose response's marginal before-minus-after reduction; a missing rate or missing count remains
absent rather than becoming a zero or an inferred total.
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Mapping
from typing import Any

from collector.coverage import Coverage
from collector.stack_groups import UNALLOCATED

# Inventory field pairs per billable signal. Graphite is included because 2 stacks genuinely use it;
# it is absent from usage-insights `instance_type`, which is a different thing entirely.
SIGNAL_USAGE = {
    "metrics": ("hmInstancePromCurrentUsage", "hmInstancePromBillingUsage"),
    "logs": ("hlInstanceCurrentUsage", "hlInstanceBillingUsage"),
    "traces": ("htInstanceCurrentUsage", "htInstanceBillingUsage"),
    "profiles": ("hpInstanceCurrentUsage", "hpInstanceBillingUsage"),
    "graphite": ("hmInstanceGraphiteCurrentUsage", "hmInstanceGraphiteBillingUsage"),
}

# A synthetic two-series floor makes > 0 too permissive for series counts; see
# `evidence/otlp-floor.json`. This floor is for series, not volumes.
USAGE_FLOOR = 1000

VIEW_SCHEMAS: dict[str, tuple[tuple[str, str], ...]] = {
    "cost": (
        (" Stack", "string"),
        ("Group", "string"),
        ("Region", "string"),
        ("Active series", "number"),
        ("Users (billed)", "number"),
        ("Series per billed user", "number"),
        ("Adaptive rules applied", "number"),
        ("Adaptive recs pending", "number"),
        ("Adaptive adopted", "boolean"),
        ("Label values", "number"),
        ("Label names", "number"),
        ("Removable series", "number"),
    ),
    "cost_by_group": (
        (" Group", "string"),
        ("Stacks", "number"),
        ("Active series", "number"),
        ("Users (billed)", "number"),
        ("Removable series", "number"),
        ("Metrics savings measured stacks", "number"),
        ("Pending GB", "number"),
        ("Logs savings measured stacks", "number"),
    ),
    "cost_adaptive_headroom": (
        (" Stack", "string"),
        ("Group", "string"),
        ("Active series", "number"),
        ("Recs pending", "number"),
        ("Rules applied", "number"),
        ("Share of org series %", "number"),
    ),
    "cost_cardinality_outliers": (
        (" Stack", "string"),
        ("Group", "string"),
        ("Label values", "number"),
        ("Label names", "number"),
        ("Active series", "number"),
        ("Worst label", "string"),
        ("Worst label values", "number"),
    ),
    "cost_adaptive_metric_recommendations": (
        (" Stack", "string"),
        ("Group", "string"),
        ("Metric", "string"),
        ("Current series", "number"),
        ("Recommended series", "number"),
        ("Removable series", "number"),
        ("Dependencies", "number"),
        ("Auto apply", "string"),
        ("Auto apply raw", "string"),
    ),
    "cost_adaptive_logs": (
        (" Stack", "string"),
        ("Group", "string"),
        ("Recommendations", "number"),
        ("Pending", "number"),
        ("Applied", "number"),
        ("Pending GB", "number"),
        ("Pending GB (unqueried)", "number"),
        ("Levels", "string"),
    ),
}


def _num(stack: dict[str, Any], field: str) -> float:
    return float(stack.get(field) or 0)


def above_usage_floor(signal: str, amount: float | None) -> bool:
    """Count positive GB volumes, but require series counts to exceed the series floor."""
    floor = 0 if signal in {"logs", "traces", "profiles"} else USAGE_FLOOR
    return amount is not None and amount > floor


def adaptive_eligible(am: dict[str, Any]) -> bool:
    """Legacy/missing discovery is unknown, never confident whole-stack evidence."""
    return bool(am.get("available") and am.get("segment_coverage_state") == "unsegmented")


def segment_qualification(stacks: list[dict[str, Any]], dataplane: dict[str, Any]) -> str:
    """Bounded counts over the live scope, not payload membership or raw discovery detail."""
    states = [
        ((dataplane.get(str(s["slug"])) or {}).get("adaptive_metrics") or {}).get(
            "segment_coverage_state"
        )
        for s in stacks
        if s.get("status") != "paused"
    ]
    return (
        f"{states.count('unsegmented')} unsegmented; {states.count('segmented')} segmented; "
        f"{sum(state not in ('unsegmented', 'segmented') for state in states)} unknown. "
        "Whole-stack rules, savings and adoption withheld for segmented or unknown discovery."
    )


def _adaptive(dataplane: dict[str, Any], slug: str) -> dict[str, Any] | None:
    entry = (dataplane or {}).get(slug) or {}
    am = entry.get("adaptive_metrics") or {}
    return am if adaptive_eligible(am) else None


def rules_coverage(
    stacks: list[dict[str, Any]], dataplane: dict[str, Any] | None
) -> dict[str, Any]:
    """Coverage of rules reads, left-joined to the live non-paused inventory, never to view rows."""
    in_scope = [s for s in stacks if s.get("status") != "paused"]
    measured = sum(
        1
        for s in in_scope
        if (am := _adaptive(dataplane or {}, str(s["slug"]))) is not None
        and am.get("rules_applied") is not None
    )
    return {
        "measured": measured,
        "in_scope": len(in_scope),
        "complete": bool(in_scope) and measured == len(in_scope),
    }


def qualified_label(label: str, measured: int, in_scope: int) -> str:
    """Keep complete totals unqualified; name the measured subset directly otherwise."""
    if measured == 0 or (in_scope > 0 and measured == in_scope):
        return label
    return f"{label} (measured on {measured} of {in_scope} stacks)"


def _auto_apply(am: dict[str, Any]) -> tuple[str, str | None]:
    """Return the explicit auto-apply state and a deterministic copy of its full object."""
    state = am.get("auto_apply_state")
    if state == "unreadable":
        return "unreadable", None
    if state == "absent":
        if "auto_apply" not in am:
            return "absent", None
        return "absent", json.dumps(am["auto_apply"], sort_keys=True, separators=(",", ":"))

    # The direct object fallback keeps injected scan records and older callers useful while still
    # treating a missing source state as unreadable when no object was supplied.
    if "auto_apply" not in am:
        return "unreadable", None
    raw = am["auto_apply"]
    if state != "enabled":
        state = "enabled" if isinstance(raw, Mapping) and raw.get("enabled") is True else "absent"
    return state, json.dumps(raw, sort_keys=True, separators=(",", ":"))


def _cardinality(dataplane: dict[str, Any], slug: str) -> dict[str, Any] | None:
    entry = (dataplane or {}).get(slug) or {}
    card = entry.get("cardinality") or {}
    return card if card.get("available") else None


def _by_group(rows: list[dict[str, Any]], pending_gb: dict[str, float]) -> list[dict[str, Any]]:
    members: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        members[row["Group"]].append(row)
    result = []
    for group, group_rows in sorted(members.items()):
        metrics = [r["Removable series"] for r in group_rows if r["Removable series"] is not None]
        logs = [pending_gb[r[" Stack"]] for r in group_rows if r[" Stack"] in pending_gb]
        result.append(
            {
                " Group": group,
                "Stacks": len(group_rows),
                "Active series": sum(r["Active series"] for r in group_rows),
                "Users (billed)": sum(r["Users (billed)"] for r in group_rows),
                "Removable series": sum(metrics) if metrics else None,
                "Metrics savings measured stacks": len(metrics),
                "Pending GB": round(sum(logs), 6) if logs else None,
                "Logs savings measured stacks": len(logs),
            }
        )
    return result


def build(
    stacks: list[dict[str, Any]],
    coverage: Coverage,
    dataplane: dict[str, Any] | None = None,
    adaptive_logs: dict[str, Any] | None = None,
    *,
    stack_groups: Mapping[str, str] | None = None,
) -> tuple[list[tuple[str, dict[str, str], float]], dict[str, list[dict[str, Any]]]]:
    """Inventory is required; `dataplane` (T3) and `adaptive_logs` (T2) each add an optional half."""
    dataplane = dataplane or {}
    adaptive_logs = adaptive_logs or {}
    groups = stack_groups or {}

    def group_for(slug: str) -> str:
        return groups.get(slug, UNALLOCATED)

    rows: list[dict[str, Any]] = []
    metrics: list[tuple[str, dict[str, str], float]] = []

    for s in stacks:
        slug = str(s["slug"])
        series = _num(s, "hmInstancePromCurrentActiveSeries")
        billed = _num(s, "billingActiveUsers")
        # Keep inventory usage for paused stacks, but don't re-emit older observations for them.
        if s.get("status") == "paused":
            am = card = None
        else:
            am = _adaptive(dataplane, slug)
            card = _cardinality(dataplane, slug)

        rows.append(
            {
                " Stack": slug,
                "Group": group_for(slug),
                "Region": s.get("regionSlug"),
                "Active series": int(series),
                "Users (billed)": int(billed),
                # The efficiency ratio. A stack with 3M series and 17 users is a different problem from
                # one with 3M series and 400.
                "Series per billed user": round(series / billed, 1) if billed else None,
                "Adaptive rules applied": am["rules_applied"] if am else None,
                "Adaptive recs pending": am.get("recommendations_pending") if am else None,
                "Adaptive adopted": am["adopted"] if am else None,
                "Label values": card["label_values_count_total"] if card else None,
                "Label names": card["label_names_count"] if card else None,
                # Same qualification as Pillar F: never sum the bounded action queue or segment marginals.
                "Removable series": am.get("remediable_series")
                if (
                    am
                    and s.get("hmInstancePromUrl")
                    and am.get("rules_applied") is not None
                    and am.get("series_counts_complete") is True
                )
                else None,
            }
        )

        metrics.append(("gcinsight_stack_active_series", {"stack": slug}, series))
        metrics.append(("gcinsight_stack_billed_users", {"stack": slug}, billed))
        if am:
            # Qualified newer scans can keep HTTP availability while counts remain unknown.
            # Unknown is an absent sample, not float(None) and not a fabricated zero.
            if am.get("recommendations_pending") is not None:
                metrics.append(
                    (
                        "gcinsight_adaptive_recommendations",
                        {"stack": slug, "status": "pending"},
                        float(am["recommendations_pending"]),
                    )
                )
            if am.get("rules_applied") is not None:
                metrics.append(
                    (
                        "gcinsight_adaptive_recommendations",
                        {"stack": slug, "status": "applied"},
                        float(am["rules_applied"]),
                    )
                )

    # --- Estate rollups. `cost_billed_users` is Pillar A's; recomputing it here would duplicate a
    # --- series (guard.check_no_duplicates), so this pillar owns the ratio, not the total.
    total_series = sum(_num(s, "hmInstancePromCurrentActiveSeries") for s in stacks)
    total_billed = sum(_num(s, "billingActiveUsers") for s in stacks)
    metrics.append(
        (
            "gcinsight_cost_series_per_billed_user",
            {},
            round(total_series / total_billed, 1) if total_billed else 0.0,
        )
    )

    for signal, (current_field, billing_field) in SIGNAL_USAGE.items():
        # `CurrentUsage`, named explicitly. The billing figure is a separate column in the view, never
        # merged with this one - they disagree by up to 31 stacks.
        metrics.append(
            (
                "gcinsight_cost_usage_by_signal",
                {"signal": signal},
                sum(_num(s, current_field) for s in stacks),
            )
        )

    in_scope = [s for s in stacks if s.get("status") != "paused"]
    adaptive = [(_adaptive(dataplane, str(s["slug"])), s) for s in in_scope]
    measured = [(am, s) for am, s in adaptive if am]
    rules_measured = [(am, s) for am, s in measured if am.get("rules_applied") is not None]
    pending_measured = [
        (am, s) for am, s in measured if am.get("recommendations_pending") is not None
    ]
    # An unqualified additive estate total needs every live, non-paused inventory stack.
    # Payload membership alone cannot prove coverage: missing live stacks are unknown too.
    rules_complete = rules_coverage(stacks, dataplane)["complete"]
    rules_label = lambda label: qualified_label(label, len(rules_measured), len(in_scope))
    headroom_measured = [
        (am, s) for am, s in rules_measured if am.get("recommendations_pending") is not None
    ]
    headroom_label = lambda label: qualified_label(label, len(headroom_measured), len(in_scope))
    # Rules coverage remains an independent contract. A missing pending count cannot turn a known
    # rules population into a confident zero finding, even when every rules read succeeded.
    pending_complete = bool(in_scope) and len(pending_measured) == len(in_scope)
    headroom_readable = len(headroom_measured) == len(rules_measured)
    unadopted = [
        (am, s)
        for am, s in headroom_measured
        if am["adopted"] is False and am["recommendations_pending"]
    ]

    # Emit ONLY if the data plane was actually measured. Without it these are both structurally 0, and a
    # 0 published at a later timestamp than the real T3 value overwrites it - so an hourly T1 would erase
    # the estate's single largest finding every hour. The carry-forward cannot save a series the live
    # tier claims to own (PLAN 5.3).
    if rules_complete:
        metrics.append(
            (
                "gcinsight_cost_adaptive_rules_applied_total",
                {},
                float(sum(am["rules_applied"] for am, _ in rules_measured)),
            )
        )
        if pending_complete:
            metrics.append(("gcinsight_cost_stacks_without_adaptive", {}, float(len(unadopted))))

    # --- Adaptive LOGS. A separate input from a separate tier, so it gets its own guard: the same
    # "a gap is an absent series, never a zero" rule that stops an hourly T1 erasing T3's findings.
    #
    # **Only the PENDING saving is emitted, and there is deliberately no applied-saving metric here.**
    # The API reports a pattern's RESIDUAL volume, so one already dropped at a high rate reports almost
    # no bytes and `volume * configured/100` computes to nothing. The applied half is measured by
    # `grafanacloud_logs_instance_adaptivelogs_bytes_dropped_
    # per_second` on the usage datasource, which needs no credential and no series of ours. Panel, not
    # pipeline.
    logs_ok = {
        slug: v
        for s in in_scope
        if isinstance(v := adaptive_logs.get(slug := str(s["slug"])), dict) and v.get("available")
    }
    if logs_ok:
        with_recs = [v for v in logs_ok.values() if v.get("recommendations")]
        metrics.append(("gcinsight_cost_adaptivelogs_stacks_measured", {}, float(len(logs_ok))))
        metrics.append(
            ("gcinsight_cost_adaptivelogs_stacks_with_recommendations", {}, float(len(with_recs)))
        )
        # The headline: stacks holding recommendations that have applied NONE of them.
        metrics.append(
            (
                "gcinsight_cost_adaptivelogs_stacks_none_applied",
                {},
                float(len([v for v in with_recs if not v.get("applied")])),
            )
        )
        metrics.append(
            (
                "gcinsight_cost_adaptivelogs_recommendations_total",
                {},
                float(sum(v.get("recommendations") or 0 for v in logs_ok.values())),
            )
        )
        metrics.append(
            (
                "gcinsight_cost_adaptivelogs_pending_total",
                {},
                float(sum(v.get("pending") or 0 for v in logs_ok.values())),
            )
        )
        metrics.append(
            (
                "gcinsight_cost_adaptivelogs_pending_bytes_total",
                {},
                float(sum(v.get("pending_bytes") or 0 for v in logs_ok.values())),
            )
        )
        # The subset needing no review conversation, because nothing has queried those lines.
        metrics.append(
            (
                "gcinsight_cost_adaptivelogs_pending_bytes_unqueried",
                {},
                float(sum(v.get("pending_bytes_unqueried") or 0 for v in logs_ok.values())),
            )
        )
        for slug, v in logs_ok.items():
            if v.get("recommendations"):
                metrics.append(
                    (
                        "gcinsight_cost_adaptivelogs_pending_bytes",
                        {"stack": slug},
                        float(v.get("pending_bytes") or 0),
                    )
                )

    views: dict[str, list[dict[str, Any]]] = {
        "cost": sorted(rows, key=lambda r: -(r["Active series"] or 0)),
    }
    if logs_ok:
        # Only stacks that HAVE recommendations. Including every measured stack would make this the inventory again -
        # the same mistake `risk_service_accounts` and `cost_cardinality_outliers` had to be filtered
        # out of. `Applied` is a COUNT of patterns already dropped, never a saving: see the metric
        # block above for why the bytes cannot be recovered.
        views["cost_adaptive_logs"] = [
            {
                " Stack": slug,
                "Group": group_for(slug),
                "Recommendations": v.get("recommendations"),
                "Pending": v.get("pending"),
                "Applied": v.get("applied"),
                "Pending GB": round((v.get("pending_bytes") or 0) / 1024**3, 6),
                "Pending GB (unqueried)": round(
                    (v.get("pending_bytes_unqueried") or 0) / 1024**3, 6
                ),
                "Levels": ", ".join(v.get("levels") or []) or None,
            }
            for slug, v in sorted(
                ((slug, v) for slug, v in logs_ok.items() if v.get("recommendations")),
                key=lambda item: -(item[1].get("pending_bytes") or 0),
            )
        ]
    # A successful Logs read without recommendations is measured zero, even when absent from the queue.
    pending_gb = dict.fromkeys(logs_ok, 0.0)
    pending_gb.update({r[" Stack"]: r["Pending GB"] for r in views.get("cost_adaptive_logs", ())})
    views["cost_by_group"] = _by_group(rows, pending_gb)
    # Emit ONLY with the data plane. Every tier writes every view it returns, so a T1 run would
    # overwrite T3's 106-row headroom table with an empty one and the panel would read "nothing to fix".
    if measured:
        # The bounded action list behind the estate saving. Each stack source retains at most ten
        # recommendations, so this is a review queue rather than an unbounded metric-name inventory.
        # Metric identity is deliberately a view field, never a Mimir label.
        views["cost_adaptive_metric_recommendations"] = sorted(
            [
                {
                    " Stack": str(s["slug"]),
                    "Group": group_for(str(s["slug"])),
                    "Metric": recommendation.get("metric"),
                    "Current series": recommendation.get("current_series"),
                    "Recommended series": recommendation.get("recommended_series"),
                    "Removable series": recommendation.get("remediable_series"),
                    "Dependencies": recommendation.get("used_in"),
                    "Auto apply": auto_apply_state,
                    "Auto apply raw": auto_apply_raw,
                }
                for am, s in measured
                for recommendation in (am.get("sample_recommendations") or [])
                for auto_apply_state, auto_apply_raw in (_auto_apply(am),)
            ],
            key=lambda row: (-(row["Removable series"] or 0), row[" Stack"], row["Metric"] or ""),
        )
        # Partial rows are honest when accompanied by independent publication coverage. Findings
        # consumes that channel separately and still withholds the unqualified estate gauge.
        # Partial rules coverage may still publish an explicitly qualified measured subset, but
        # unknown pending counts within that subset withhold the view (and its finding gauge).
        if rules_measured and headroom_readable:
            views["cost_adaptive_headroom"] = sorted(
                [
                    {
                        " Stack": str(s["slug"]),
                        "Group": group_for(str(s["slug"])),
                        "Active series": int(_num(s, "hmInstancePromCurrentActiveSeries")),
                        "Recs pending": am["recommendations_pending"],
                        "Rules applied": am["rules_applied"],
                        "Share of org series %": round(
                            100 * _num(s, "hmInstancePromCurrentActiveSeries") / total_series, 2
                        )
                        if total_series
                        else None,
                    }
                    for am, s in unadopted
                ],
                key=lambda r: -(r["Active series"] or 0),
            )
    if any(_cardinality(dataplane, str(s["slug"])) for s in in_scope):
        views["cost_cardinality_outliers"] = sorted(
            [
                {
                    " Stack": str(s["slug"]),
                    "Group": group_for(str(s["slug"])),
                    "Label values": card["label_values_count_total"],
                    "Label names": card["label_names_count"],
                    "Active series": int(_num(s, "hmInstancePromCurrentActiveSeries")),
                    # Names are unbounded, so the worst offender rides in the view, never a label.
                    "Worst label": (
                        card["top_labels"][0]["label"] if card.get("top_labels") else None
                    ),
                    "Worst label values": (
                        card["top_labels"][0]["values"] if card.get("top_labels") else None
                    ),
                }
                for s in in_scope
                for card in [_cardinality(dataplane, str(s["slug"]))]
                if card and card.get("label_values_count_total")
            ],
            key=lambda r: -(r["Label values"] or 0),
        )
    views["cost_signal_usage"] = [
        {
            " Signal": signal,
            "Current usage": sum(_num(s, cur) for s in stacks),
            "Billing usage": sum(_num(s, bill) for s in stacks),
            # Two different questions; the gap is the interesting column.
            "Stacks above floor (current)": sum(
                above_usage_floor(signal, _num(s, cur)) for s in stacks
            ),
            "Stacks above floor (billing)": sum(
                above_usage_floor(signal, _num(s, bill)) for s in stacks
            ),
        }
        for signal, (cur, bill) in SIGNAL_USAGE.items()
    ]
    views["cost_summary"] = [
        {
            # The denominator, first row, because every figure below it is measured over this many
            # stacks and not over 271. A partial T3 must not read as a small estate (SPEC §5.2).
            " Metric": "Stacks measured for Adaptive",
            "Value": f"{len(rules_measured)} of {len(in_scope)} scannable ({len(stacks)} total)",
        },
        {
            " Metric": qualified_label(
                "Adaptive recommendations pending (measured stacks)",
                len(pending_measured),
                len(in_scope),
            ),
            "Value": (
                sum(am["recommendations_pending"] for am, _ in pending_measured)
                if pending_measured
                else None
            ),
        },
        {
            " Metric": rules_label("Adaptive rules applied"),
            "Value": sum(am["rules_applied"] for am, _ in rules_measured)
            if rules_measured
            else None,
        },
        {
            " Metric": headroom_label("Stacks with recommendations and zero rules applied"),
            "Value": len(unadopted) if headroom_measured else None,
        },
        {
            " Metric": headroom_label("Active series on those stacks"),
            "Value": int(sum(_num(s, "hmInstancePromCurrentActiveSeries") for _, s in unadopted))
            if headroom_measured
            else None,
        },
        {
            " Metric": headroom_label("Their share of org series %"),
            "Value": round(
                100
                * sum(_num(s, "hmInstancePromCurrentActiveSeries") for _, s in unadopted)
                / total_series,
                1,
            )
            if total_series and headroom_measured
            else None,
        },
        {
            " Metric": "Series per billed user (estate)",
            "Value": round(total_series / total_billed, 1) if total_billed else None,
        },
        {
            # Loud on purpose. A savings panel that renders blank reads as "no savings available".
            " Metric": "Savings in currency",
            "Value": "not available - needs per-recommendation series reduction and the contracted rate card "
            "(SPEC §11.3). Volume is the honest unit until then.",
        },
        {
            " Metric": "Adaptive rules total qualification",
            "Value": "Estate total withheld unless every non-paused live stack has measured "
            "unsegmented rules. A qualified measured subset is shown alongside when available; "
            "unknown rules or segment coverage are not zero rules.",
        },
        {
            " Metric": "Adaptive segment coverage",
            "Value": segment_qualification(in_scope, dataplane),
        },
    ]
    return metrics, views
