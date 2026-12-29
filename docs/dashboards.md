---
kind: reference
reader: user
---

# Dashboards and alerts

The builder publishes twelve dashboards on the nominated write stack. The table below describes
their current panel groups. Each dashboard except Labelling has a development-stack screenshot rendered over a
24-hour range and reviewed for identifiers, not a current estate measurement. Cadences below are
module defaults; deployment overrides may differ. See the [operator timetable](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/RUNBOOK.md#scheduled-jobs)
for schedule times and the default UTC timezone.

This page describes current-main assembly, not a deployed browser readback. Stable v0.5.0 includes
Synthetic counts and qualified Adaptive totals, but later segmentation/product/dashboard changes are
not retroactive stable-release content. See [version and evidence boundaries](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/README.md#version-and-evidence-boundaries).
The [view reference](views.md) describes every composed publication family.

Scan-fed dashboards include coverage and input-age panels. A blank or missing series is not a
measured zero. The initial time range ends at now: Operations opens at `now-24h`, Commercial and
AI usage at `now-30d`, and the other dashboards at `now-7d`. Links between dashboards carry your
chosen time range and stack selection.

Stack selection does not filter panels that read the live `grafanacloud-usage` datasource, which
identifies stacks by numeric id rather than the selector's slug. Estate-wide view tables can also
ignore stack selection; their descriptions identify their scope. Where no panel uses the selection,
the control is hidden, but links still carry the selection to other dashboards. For filtered snapshot
tables, the selector narrows retained rows, not a fresh inventory. The View provenance tab describes
the whole published object and does not narrow with stack selection. See
[source and interpretation traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md)
before comparing unlike populations.

## Estate

![Estate dashboard screenshot](assets/screenshots/gcinsight-estate.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Overview, Composition, All stacks | What exists, where, and in what state? | Hourly org inventory and stack detail hydrated from its daily sweep. |
| Leakage, Change | Which identities or resources remain, and what changed? | Collector inventories and daily 1-day and 7-day diff. |
| Scan health, Data freshness | Which inputs and stacks were measured recently enough to trust? | Completion and input-age metrics. |

Inventory is configured state. A stack missing from a scan is not a deleted stack. Read the denominators and input ages. [Inventory traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#inventory-fields-that-mislead).

## Cost

![Cost dashboard screenshot](assets/screenshots/gcinsight-cost.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Overview, Biggest stacks, Signals | Where is consumption concentrated? | Collector cardinality and stack data plane, refreshed every 6 hours. |
| Levers, Savings available (including conditional DPM-aware pricing) | Which Adaptive Metrics changes have a supported saving? | Rules and verbose recommendations from the data-plane sweep; optional complete price basis. |
| Adaptive Logs | What reduction is proposed and already realised? | Daily recommendation sweep plus live billing datasource for realised drop. |

The rules-read coverage panels use each view's publication metadata, not the latest scan. Their
measured denominator proves neither recommendation-count validity nor pricing completeness. Partial
coverage yields qualified subtotals, not estate metrics/gauges. Segmented, unknown or legacy inputs
cannot qualify default-only figures as whole-stack savings; no additive segment saving is emitted.
The conditional DPM-aware calculation requires that billing basis, not a fixture-only tab.

Potential savings sum positive marginal reductions for add and update recommendations; active series is not the saving. Monetary estimates are absent without a complete rate card. Live billing panels have their own window and are not filtered by Stack. [Adaptive and pricing traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#adaptive-recommendations-and-rate-cards).

The optional group table on **Biggest stacks** is an estate-wide snapshot, independent of the Stack
selector. See [Stack groups](configuration.md#stack-groups-on-the-cost-dashboard) for the policy,
input requirements and interpretation, and the [view reference](views.md#consumption-and-adaptive-metricslogs)
for how paused stacks affect Cost observations.

## Usage

![Usage dashboard screenshot](assets/screenshots/gcinsight-usage.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Overview, Adoption, Engagement | Which datasource types and capabilities are provisioned, and where is there recorded use? | Daily stack inventory and collector signals. |
| Protocol adoption, Unread telemetry, Workload | What telemetry arrives, through which protocol, and which resources carry it? | Explicitly windowed signal inventory and data-plane measurements. |
| Configured Faro apps, Configured forecast jobs, Configured AWS accounts, Configured PDC private networks, Configured reports | What optional configured objects were measured? | Default-off T2 counts, with per-input age; reports include disabled objects, AWS excludes unknown other providers, and PDC requires complete realm/page reads. |
| Configured IRM integrations | How many integrations are configured? | Default-off daily counter; HTTP 206 is unavailable and count-integrity acceptance remains parked. |

Provisioning and production are distinct from human use. A sentinel detects its declared technology from a curated metric-name registry; the unmatched share remains visible and generic names are not treated as proof. [Signal classification traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#signal-label-inventory-mimir-loki-tempo-pyroscope).

## Maturity

![Maturity dashboard screenshot](assets/screenshots/gcinsight-maturity.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Overview, By dimension, Leaderboard | How do measured stacks score and rank? | Daily stack detail and 6-hour data plane. |
| How it is scored, Explain a score, Not scored | Which inputs contributed or were unavailable? | Collector score components and per-input provenance. |
| Who owns what | Which ownership information is present? | Stack and org inventory. |

A score covers measured and applicable components, not an assumed complete estate. An unscored component is not a zero. [Denominator traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#denominators).

If you maintain queries with `version="2"` on maturity metrics, update them to `version="3"` to
receive current scores. The older series receives no new samples. See the [maturity view reference](views.md#usage-maturity-and-value)
for the eligibility and signal-breadth rules.

## Risk

![Risk dashboard screenshot](assets/screenshots/gcinsight-risk.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Public dashboards, Delete protection, Access, Credentials | What exposure and access are configured? | Hourly org and daily stack inventories; daily public-share enumeration. |
| Data loss, Alerting health, Alert routing, Logs retention, Collectors | Where are gaps in collection, response configuration and retention? | Daily routing and retention, hourly Fleet, 6-hour data plane. |
| Label cardinality, Per stack | Which measured stacks need inspection? | Data-plane sweep and bounded finding views. |
| Label privacy risk | Which sampled label keys and values have classified privacy or cardinality risk? | Bounded daily label-API sample and per-signal coverage. |

Label hygiene is a bounded sample, not an exhaustive audit. Full classified matches appear only in
the approved S3 risk view and private hydration input, never in Loki or metric labels. The view
requires explicit privacy acceptance and targeted retention; see [Security](security.md).

Configured public shares include ones nobody opened. Dashboard usage separately records opens. Permission-filtered lists need their measured-stack denominator; an unreadable list is not empty. [Public dashboard and routing traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#public-dashboards-and-alert-routing).

## Value

![Value dashboard screenshot](assets/screenshots/gcinsight-value.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Overview, Savings, Benchmarks | Which potential savings and unit comparisons have sufficient inputs? | Collector data plane and optional rate card. |
| Adoption, Capability flags, Test and probe adoption, Capability gaps | Which services or tests are configured or producing signals? | Daily inventory and measured usage signals. |

A missing or partially priced rate card withholds currency. Capability flags describe availability or configuration; they do not establish a person's use or a business outcome. [Pricing traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#adaptive-recommendations-and-rate-cards).

## Operations

![Operations dashboard screenshot](assets/screenshots/gcinsight-operations.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Logs retention | Which billable log volume and retention shape is reported? | Live `grafanacloud-usage`. |
| Engagement, Response time, Ownership, Alert flow | Which OnCall groups have recorded acknowledgement, resolution or ownership? | Live `grafanacloud-usage`; rate panels use explicit 24-hour windows. |

These are panels over the existing billing datasource: no collector input or emitted series. Response ratios use only stacks with timing observations. A missing acknowledgement observation does not prove nobody looked. Stack selection does not filter these panels (the Stack selector is hidden here while links carry any active selection onward). [OnCall response traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#oncall-response-metrics).

## Commercial

![Commercial dashboard screenshot](assets/screenshots/gcinsight-commercial.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Commitment | What is the contracted baseline shown by the datasource? | Live `grafanacloud-usage`. |
| Run rate | What does current billable consumption imply? | Live `grafanacloud-usage`, current billing period. |
| Consumption vs term | How does the reported run rate compare with commitment? | Live billing series and their declared periods. |

These panels need no collector credential or series. Money units and period interpretations are stated on the panels; they are derived where the source does not declare them. Stack selection does not filter them (the Stack selector is hidden here while links carry any active selection onward). [Billing datasource traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#grafanacloud-usage-the-datasource-you-already-have).

## AI usage

![AI usage dashboard screenshot](assets/screenshots/gcinsight-ai.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Overview, Adoption by stack, Token consumption, People and identities, Commercial, Feature activity | What Assistant usage does the billing datasource report? | Live `grafanacloud-usage`, current billing period. |
| Assistant use per stack, Human vs machine, Enablement and configuration, Collection coverage | Which stacks report plugin usage and tenant configuration? | Daily per-stack Assistant collection, rolling 30-day plugin window. |

The billing period and rolling plugin window cannot be reconciled as the same measure. Plugin inventory is tenant-scoped: user-scoped skills and rules are invisible. Category shares describe only categorised messages and retain an uncategorised remainder. The live panels do not obey the Stack selector. [Assistant traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#grafana-assistant).

**Oldest credential gap** shows the age reported by the latest credential observation within 6 hours
before the selected range endpoint, when that observation has a dated gap. Blank means no dated gap
was available, not zero. The [credential-gap alert](operations.md#alert-recovery) uses the same
matching rule at its evaluation time.

## Dashboard usage

![Dashboard usage screenshot](assets/screenshots/gcinsight-dashboards.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Adoption, What people open | Which measured dashboards were opened, by how many authenticated viewers? | Daily per-stack usage-insights sweep over a rolling 24 hours. |
| Public dashboards | Which public shares had observed opens? | Usage-insights open events; Risk holds configured inventory. |
| Query behaviour, Grafana surfaces | What panel requests ran, from which reported surface and datasource type? | Usage-insights data-request events in the same 24-hour window. |
| Coverage | Which stacks had a readable datasource and usable events? | Per-stack reader and sweep status. |

A dashboard open is a `dashboard-view` event; a `data-request` is a query, not a page visit. A non-dashboard visit without a request is invisible. `scenes` combines Scenes apps, and the source does not identify individual apps. Distinct viewers summed across stacks are not org-wide unique people. Anonymous opens carry no person identity. The datasource query is scoped by each stack's `instance_id`. [Usage-insights traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#per-stack-reader-and-usage-insights).

### Query-mix panel

![Top datasource types and panel plugins by query request on the staff dev estate](assets/screenshots/gcinsight-dashboards-query-mix.png)

Rendered on a staff development stack on 2026-10-01 from published dashboard
`gcinsight-dashboards`, version 4, panel `1995666127`, with all stacks selected. This is the
**Top datasource types and panel plugins by query request** table, not a whole-dashboard refresh.
The displayed numeric request counts and backend names matched the actual backend data frame.
The rendered backend-value column is labelled `A`. Zero-count remainder rows do not establish
positive panel-plugin use; datasource type does not identify an app or a person.

## Coverage

![Coverage dashboard screenshot](assets/screenshots/gcinsight-coverage.png)

| Row or tab | Question answered | Source and window |
|---|---|---|
| Observed estate, Coverage depth, Named service register | Which named services and infrastructure assets produce signals, and how complete is their applicable coverage? | Daily explicit-window signal-label sweep and bounded S3 registers. |
| Adoption opportunities, Adjacent datasource estate, Adaptive Traces | Where do measured signals, provisioned datasources and queried types diverge? | Daily inventory and usage insights; live billing panels use 24-hour windows. |
| Outcome value, Unit economics | What recorded OnCall response and matched unit denominators exist? | Live billing datasource plus collector series. |
| Technology and cluster registers, Classification evidence, Summary | Which sentinel matches are supported, and what remains unclassified? | Versioned technology registry and daily signal inventory. |
| SLO inventory | How many SLO definitions were measured per stack, and where was the reader unavailable? | Optional, default-off daily count-only product read; no objectives, queries or history. |
| Synthetic inventory | Which check types/enabled counts and public/private probe classes are configured? | Default-off T2 counts requiring both Synthetic tokens and the exact discovered query UID; no targets, scripts, execution or result detail. |

Canonical service identity is exact after trim and case-folding; a generic Mimir `service` value stays separate. Technology matches use unambiguous sentinels, and the unmatched metric-name share is visible. Unavailable evidence leaves components unscored. Live billing panels have their own population and ignore the Stack selector. [Signal and sentinel traps](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#signal-label-inventory-mimir-loki-tempo-pyroscope).

### Backend producing-signal panel

![Backend producing signals by stack on the staff dev estate](assets/screenshots/gcinsight-coverage-producing-signals.png)

Rendered on a staff development stack on 2026-10-01 from published dashboard
`gcinsight-coverage`, version 4, panel `302633403`, with all stacks selected. This is the
**Backend producing signals by stack** table. Its actual backend data frame matched the visible
stack/signal rows, states and displayed values (rounded by Grafana). The rendered numeric-value
column is labelled `A`; long timestamp and explanation cells are truncated in this image.

These are 24-hour peaks from the documented usage metrics: Metrics active-series count and
Traces bytes received per second. `missing` means an absent series, not zero; `measured zero`
means a returned zero. Positive backend production does not prove a Grafana UI visit or human use.
See [backend production semantics](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/docs/traps.md#loki-retention-and-app-plugin-routes).

Both panel images above were reviewed by eye for identifiers. Their dashboard/panel JSON and
actual backend data-frame text were also checked for identifiers before publication. The text
checker does **not** scan PNG pixels. These are dated staff-estate captures, not current estate
measurements or exhaustive privacy evidence.

## Labelling

| Row or tab | Question answered | Source and window |
|---|---|---|
| Estate overview, Stack scorecard | What is the worst observed severity and score for each stack and signal, and how much of it was evaluated? | Daily default-off label inventory, scored with a versioned rule catalogue. |
| Cross-signal consistency | How far do the discovered service sets of different signals agree? | Counts only, from the same inventory. |
| Per-signal rules, Not evaluated and coverage | Which rules passed, failed or could not be evaluated? | Bounded finding views. |
| Label register | Which minimised label names, shape counts and distinct counts were seen? | At most 256 rows per stack and signal. |

The reader is off unless `GCINSIGHT_LABEL_INVENTORY_ENABLED` (Terraform `label_inventory_enabled`)
turns it on. A missing or withheld input means unknown, not zero. A score is absent below a weighted
coverage of 0.8, or a stricter configured floor, and scores compare only within one catalogue version.

## Publishing and alerts

The builder needs published S3 views for required scan-fed tables; a missing required view is a build
failure. Genuinely missing optional product objects omit only their table or empty product tab.
Readable older objects remain eligible and visibly age. Access, transport and parse errors are not
missing-object exemptions. Metadata-only coverage selectors guard missing fields to return no rows,
not fabricated zero coverage. Offline assembly and the upstream jsonframer API proof do not establish
installed-plugin, browser or deployed-binary behaviour. Legitimately empty finding views use explicit schemas. See [Getting started](getting-started.md#build-the-dashboards-without-deploying-anything) for a synthetic local build. Publishing writes dashboards to the chosen stack and reads them back to verify the v2 resource envelopes.

New alert rules publish paused and unrouted. Activation requires an explicit receiver; a plain publish preserves an existing rule's pause and routing. Each rule links to its recovery runbook and a dashboard panel. Check both links after publishing, including the [dashboard UID prefix](configuration.md#immutable-consumer-identity). See [Operations](operations.md) before activating a rule on a live write stack.
