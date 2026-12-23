---
kind: guide
reader: operator
---

# Troubleshooting

Most of these look like missing data and are not.

## An empty periodic Prometheus panel

Confirm it is a range query reduced with `lastNotNull`. An instant query against a periodic collector metric is empty outside Mimir's lookback delta, and renders exactly like a metric that was never written.

## T2 or T3 data missing in a six-hour dashboard window

Inspect hydration and the owning scan envelope. T1/T2/T3 compose the full view set by hydrating inputs they do not own from the owning tier's latest envelope, so a stalled T3 shows up as gaps in a T1-published view.

A view whose inputs are unsatisfied is withheld, leaving the last good S3 object visible with its older timestamp. A table that stops advancing is the signal.

## A confident zero from a list endpoint

Several stack-local list endpoints return HTTP 200 with a permission-filtered empty list. Confirm the matching role action/scope pair is present before trusting the response.

The Loki ruler is the inverse case: it answers **404 with `no rule groups found`** when a stack has no rules. That is an empty inventory, not a permission failure. `/prometheus/api/v1/rules` on the same host returns 200 with an empty group list for the same stack.

## Usage-insights values repeated across stacks

Inspect the `instance_id` selector immediately. Each stack's usage-insights datasource exposes a whole region, so a selector missing `instance_id` returns the region's data for every stack in it. The query helper refuses a selector without the regional guard; a hand-written query bypasses that.

## An Adaptive saving that equals all series on unadopted stacks

Confirm the recommendations were requested with `?verbose=true`, and check the marginal arithmetic. Remediable series are the sum of positive `current_series_count - recommended_series_count` reductions for `add` and `update` actions only. `keep` and `remove` are not unrealised reductions.

An unknown action or a missing before/after pair makes the aggregate unavailable, not zero.

## Rules coverage looks complete but savings are absent

Rules-read coverage does not establish recommendation-count or price completeness. Check each
separately. Current-main segment discovery also requires known unsegmented state for whole-stack
confidence; segmented/unknown/legacy input cannot qualify default-only savings. Qualified measured
subtotals are not estate totals and changing coverage is not remediation.

## Currency missing from a value panel

Absence is correct when the card or that dimension is unpriced - `price()` returns `None`, never `0.0`. Inspect the disclosure: a partially priced card names the omitted components and must not present its subtotal as a complete estate total.

## A per-stack sweep comes back empty

Simulate SSM access on the bare token-prefix ARN, not only on a child ARN. `ssm:GetParametersByPath` authorises the path itself.

## The provisioner performs widespread writes on a healthy estate

Stop and inspect the drift and mint classification. Healthy steady state is reads with no token mint, and the repair path must not mint while the stored token still works.

Token names are organisation-wide unique, so an unnecessary mint creates a timestamped credential and orphans the original.

## T4 reports movement after a coverage change

Compare measured populations before calling it estate movement. A change in how many stacks were scannable moves the diff without anything in the estate having moved.

## Exit code 4

A lock collision - another scan holds the lock. It is not a failed scan, and disabling a schedule is not the fix.

## Coverage never reaches 100%

Coverage is a ratio against **scannable** stacks. Paused stacks answer the control plane with a conflict response and are skipped, not failed. If a deployment computes coverage against the total instead, a handful of paused stacks caps it below 100% for ever.

## Tasks fail to start immediately after the first apply

Almost always ordering. See [Deployment](deployment.md) for the steps in order. The two that bite hardest: an x86 image on an ARM64 task definition fails at runtime with `exec format error` rather than at plan time, and schedules enabled before the secret is populated start failing tasks at the configured cadence. The module does not schedule four tasks every hour; see the [default timetable](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/RUNBOOK.md#scheduled-jobs).

## T2 exits 1 at coverage 0.0 on a brand-new deployment

First check whether the provisioner has run successfully and populated the configured SSM path.
Missing stack-local credentials do not by themselves prove that the org-realm reader token is broken.

Every stack-local source - service accounts, Assistant, usage insights, dashboard inventory, datasource query cost, Adaptive Logs, public dashboards, alert routing - reports `no_credential` and `0 of N available`, so the tier refuses all S3, Mimir and Loki writes. Those sources authenticate as the per-stack reader the provisioner mints into SSM, not as the org-realm reader, so none of them can work before it has run once. With separate live-run authorization, reconcile the provisionable stacks, confirm their SSM
parameters and reader access, and re-run T2. Paused and opted-out stacks are not failures.

## `PutSubscriptionFilter` says the Firehose stream is not ACTIVE

The stream can be ACTIVE while the same message reports a role-assumption failure. CloudWatch Logs
passes the **bare log-group ARN** as `aws:SourceArn`; the current module matches that exact ARN and also
checks `aws:SourceAccount`. A trust policy matching `<log-group-arn>:*` indicates an older pinned module
revision or drift.

Inspect the planned trust policy, update the pinned revision or repair the drift, and retry against a
log group which has never had a subscription filter. An existing filter keeps working without
re-evaluating the creation-time condition and is not acceptance evidence.

## `--publish all` raises `EmptyView`

An existing view has zero rows and the panel has no usable fallback schema. Legitimately empty
finding tables, including idle leftovers and dead Fleet registrations, have declared schemas and are
supported. Identify the failing view and panel; if empty is legitimate, report the missing schema.
A missing required S3 object fails during the view read: check the owning scan and input freshness.
Only genuinely missing optional product objects omit their table/tab. Older retained views remain
readable and age; access, transport and parse errors are explicit, never missing-object exemptions.
See [Empty or missing views](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/RUNBOOK.md#empty-or-missing-views); do not fabricate rows or assume every
small estate must skip affected dashboards.
