"""Live `grafanacloud-usage` panels for Logs retention divergence candidates.

The billing datasource reports numeric `stack_id`, not the dashboard's slug selector, so every panel
here is deliberately estate-wide. The collector is responsible for confirming an individual stack.
"""

from __future__ import annotations

from collector.dashboards import build


_LIMITS = "grafanacloud_logs_instance_limits"
_RETENTION = f'{_LIMITS}{{limit_name="retention_period"}}'
_LOOKBACK = f'{_LIMITS}{{limit_name="max_query_lookback"}}'
_DAYS = " / 1e9 / 86400"

# A zero `max_query_lookback` is Loki's "unset" (queries fall back to retention), not a divergent
# value: comparing it raw flagged every default stack. Only a set lookback can signal a likely
# longer per-stream rule.
_SET_LOOKBACK = f"({_LOOKBACK} > 0)"
_LOOKBACK_DIVERGES = f"({_SET_LOOKBACK} != on(stack_id) group_left() {_RETENTION})"
# The estate's typical retention is discovered each evaluation, never a literal product default.
_RETENTION_DIVERGES = f"({_RETENTION} != scalar(quantile(0.5, {_RETENTION})))"
# Keep the candidate set visibly identical wherever it is used. The billing metric has one value per
# stack and limit name, so `on(stack_id)` is its only join key. A candidate is not proof of a
# per-stream setting: the collector performs that confirmation stack by stack.
_CANDIDATE_STACKS = (
    f"(count by(stack_id) ({_RETENTION_DIVERGES}) or count by(stack_id) ({_LOOKBACK_DIVERGES}))"
)
_DIVERGENCE = f"count({_CANDIDATE_STACKS})"
# Billing reports nanoseconds; tables show whole days. Grafana's `d` unit rescales 31 days to
# "4.43 week", so day columns use a plain suffix instead.
DAYS_UNIT = "suffix: d"

_SCOPE = (
    "Estate-wide: grafanacloud-usage identifies numeric stack_id and does not follow the dashboard "
    "$stack slug selector. The collector tier confirms an individual stack."
)


def _stat(title: str, queries: list[tuple[str, str]], description: str) -> dict:
    """Return a multi-value stat panel from range queries against the live usage datasource."""
    return build._panel(  # noqa: SLF001 - the public stat helper accepts one expression only.
        title,
        description,
        [
            build.prom_query(
                expression, build.USAGE_UID, ref_id=chr(ord("A") + index), legend=legend
            )
            for index, (expression, legend) in enumerate(queries)
        ],
        build.viz(
            "stat",
            {
                "options": {
                    "reduceOptions": {
                        "calcs": ["lastNotNull"],
                        "fields": "",
                        "values": False,
                    },
                    "textMode": "auto",
                    "colorMode": "none",
                    "graphMode": "none",
                    "justifyMode": "auto",
                    "orientation": "auto",
                },
                "fieldConfig": {"defaults": {"unit": "short"}, "overrides": []},
            },
        ),
    )


def _table_query(expression: str, ref_id: str) -> dict:
    """A range Prometheus table query exposing string `stack_id` for a table join."""
    return build.data_query(
        "prometheus",
        build.USAGE_UID,
        {
            "expr": expression,
            "legendFormat": "__auto",
            "range": True,
            "instant": False,
            "editorMode": "code",
            "interval": "",
            "format": "table",
        },
        ref_id,
    )


def _candidate_table() -> dict:
    """Build the divergent-stack table with retention and lookback as separate numeric columns."""
    retention = f"(max by(stack_id) ({_RETENTION}) and on(stack_id) {_CANDIDATE_STACKS}){_DAYS}"
    lookback = f"(max by(stack_id) {_SET_LOOKBACK} and on(stack_id) {_CANDIDATE_STACKS}){_DAYS}"
    panel = build._panel(  # noqa: SLF001 - this table needs two Prometheus result frames.
        "Candidate stacks: retention and lookback days",
        "Latest returned retention and lookback values per stack within the selected range. A stack is "
        "listed when its global retention differs from the estate median, or when a query lookback is "
        "set (non-zero) and differs from retention. A blank lookback means unset, which follows "
        "retention. A past divergence may remain visible after the values converge. A set lookback is a "
        "candidate signal of a likely per-stream retention override, not confirmation; the Risk "
        "dashboard's effective retention table lists the rules actually in force. Slugs come only from a "
        "unique unit-valued range-end info observation, not historical identity reconstruction. "
        + _SCOPE,
        [
            _table_query(retention, "A"),
            _table_query(lookback, "B"),
            build.data_query(
                "prometheus",
                build.USAGE_UID,
                {
                    # Only an unambiguous unit-valued info series provides a slug. Do not multiply
                    # durations by this mapping: unmatched or ambiguous identities keep their rows.
                    "expr": '(grafanacloud_grafana_instance_info{slug!=""} == 1) and on(stack_id) '
                    "(count by(stack_id) (grafanacloud_grafana_instance_info) == 1)",
                    "legendFormat": "__auto",
                    "range": False,
                    "instant": True,
                    "editorMode": "code",
                    "interval": "",
                    "format": "table",
                },
                "C",
            ),
        ],
        build.viz(
            "table",
            {
                "options": {
                    "showHeader": True,
                    "footer": {"show": False, "fields": []},
                    "cellHeight": "sm",
                },
                "fieldConfig": {
                    "defaults": {"custom": {"filterable": True, "align": "auto"}},
                    "overrides": [
                        {
                            "matcher": {"id": "byName", "options": "Retention days"},
                            "properties": [{"id": "unit", "value": DAYS_UNIT}],
                        },
                        {
                            "matcher": {"id": "byName", "options": "Lookback days"},
                            "properties": [{"id": "unit", "value": DAYS_UNIT}],
                        },
                    ],
                },
            },
        ),
    )
    panel["spec"]["data"]["spec"]["transformations"] = [
        # Range-table conversion returns every timestamp per stack in each A/B frame.
        # Reduce within each identity first; joining raw samples multiplies matching rows.
        {
            "kind": "groupBy",
            "spec": {
                "id": "groupBy",
                "options": {
                    "fields": {
                        "stack_id": {"operation": "groupby", "aggregations": []},
                        "Value #A": {"operation": "aggregate", "aggregations": ["last"]},
                        "Value #B": {"operation": "aggregate", "aggregations": ["last"]},
                        "slug": {"operation": "aggregate", "aggregations": ["last"]},
                    }
                },
            },
        },
        {
            "kind": "joinByField",
            "spec": {
                "id": "joinByField",
                "options": {
                    "byField": "stack_id",
                    "mode": "outerTabular",
                },
            },
        },
        # Info-only stacks are not retention candidates. Keep any A or B observation.
        {
            "kind": "filterByValue",
            "spec": {
                "id": "filterByValue",
                "options": {
                    "type": "include",
                    "match": "any",
                    "filters": [
                        {
                            "fieldName": "Value #A (last)",
                            "config": {"id": "isNotNull", "options": {}},
                        },
                        {
                            "fieldName": "Value #B (last)",
                            "config": {"id": "isNotNull", "options": {}},
                        },
                    ],
                },
            },
        },
        {
            "kind": "organize",
            "spec": {
                "id": "organize",
                "options": {
                    "indexByName": {
                        "stack_id": 0,
                        "slug (last)": 3,
                        "Value #A (last)": 1,
                        "Value #B (last)": 2,
                    },
                    "excludeByName": {"Time": True},
                    "renameByName": {
                        "stack_id": "Stack ID",
                        "slug (last)": "Stack",
                        "Value #A (last)": "Retention days",
                        "Value #B (last)": "Lookback days",
                    },
                },
            },
        },
    ]
    return panel


def _global_retention_stat(retention_days: str) -> dict:
    """Show the modal duration itself, not the number of stacks carrying it.

    PromQL's ``count_values`` keeps the grouped sample value in a label and uses the sample value for
    the group count.  Promote that label to a field before the stat reduction; otherwise the headline
    would display the winning group's population while calling it a duration.
    """
    panel = _stat(
        "Modal global retention days and distinct values",
        [
            (
                f'topk(1, count_values("retention_days", {retention_days}))',
                "{{retention_days}}",
            ),
            (
                f'count(count_values("retention_days", {retention_days}))',
                "distinct retention values",
            ),
        ],
        "Shows the reported retention-day value distribution: the modal value is the most common "
        "retention_days result and the companion value counts distinct reported values. " + _SCOPE,
    )
    panel["spec"]["data"]["spec"]["transformations"] = [
        {
            "kind": "labelsToFields",
            "spec": {"id": "labelsToFields", "options": {"mode": "columns"}},
        },
        {
            "kind": "merge",
            "spec": {"id": "merge", "options": {}},
        },
        {
            "kind": "organize",
            "spec": {
                "id": "organize",
                "options": {
                    "excludeByName": {"Time": True, "Value #A": True},
                    "indexByName": {"retention_days": 0, "Value #B": 1},
                    "renameByName": {
                        "retention_days": "Modal retention days",
                        "Value #B": "Distinct retention values",
                    },
                },
            },
        },
    ]
    return panel


def retention_panels() -> dict[str, dict]:
    """Return the five frozen Operations elements for live Logs retention reporting.

    The caller owns dashboard placement and registry wiring; this function has no credentials, network
    access, collector output, or side effects.
    """
    retention_days = f"{_RETENTION}{_DAYS}"
    return {
        "_ret_denom": _stat(
            "Stacks reporting retention and any Logs limit",
            [
                (f"count(count by(stack_id) ({_RETENTION}))", "retention period"),
                (f"count(count by(stack_id) ({_LIMITS}))", "any Logs limit"),
            ],
            "Compares the stacks reporting a retention period with stacks reporting any Logs limit, so "
            "the other retention panels have a visible reporting denominator. " + _SCOPE,
        ),
        "_ret_global": _global_retention_stat(retention_days),
        "_ret_candidates": build.stat_panel(
            "Candidate stacks with non-default retention",
            _DIVERGENCE,
            ds_uid=build.USAGE_UID,
            description="Counts stacks whose global retention differs from the estate median, or whose "
            "query lookback is set (non-zero) and differs from retention. A set lookback is a candidate "
            "signal of a likely per-stream retention override, not confirmation. " + _SCOPE,
        ),
        "_ret_candidate_table": _candidate_table(),
        "_ret_trend": build.timeseries_panel(
            "Candidate stacks with non-default retention over time",
            [(_DIVERGENCE, "candidate stacks")],
            ds_uid=build.USAGE_UID,
            description="Trend of stacks whose global retention differs from the estate median, or whose "
            "query lookback is set (non-zero) and differs from retention. A set lookback is a candidate "
            "signal of a likely per-stream retention override, not confirmation. " + _SCOPE,
        ),
    }
