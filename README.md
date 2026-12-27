# grafana-cloud-org-insights - Multi-stack Grafana Cloud estate insights

[![Docs](https://img.shields.io/badge/docs-m7kni.io-003f40)](https://m7kni.io/grafana-cloud-org-insights/)
[![Release](https://img.shields.io/github/v/release/rknightion/grafana-cloud-org-insights)](https://github.com/rknightion/grafana-cloud-org-insights/releases/latest)
[![CI](https://github.com/rknightion/grafana-cloud-org-insights/actions/workflows/ci.yml/badge.svg)](https://github.com/rknightion/grafana-cloud-org-insights/actions/workflows/ci.yml)
[![Container](https://img.shields.io/badge/ghcr.io-grafana--cloud--org--insights-003f40)](https://github.com/rknightion/grafana-cloud-org-insights/pkgs/container/grafana-cloud-org-insights)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/rknightion/grafana-cloud-org-insights/badge)](https://scorecard.dev/viewer/?uri=github.com/rknightion/grafana-cloud-org-insights)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-003f40)](LICENSE)

Compare cost drivers, metric cardinality, dashboard usage and governance risks across the stacks
in a Grafana Cloud organisation. A scheduled AWS ECS Fargate collector discovers stacks through
Grafana Cloud APIs, gathers read-only measurements and publishes results to Mimir, Loki and S3
for dashboards on one nominated Grafana Cloud stack.

- [See the dashboards](docs/dashboards.md) to find which views answer your questions about spend,
  Adaptive Metrics or usage.
- [Try a dry run or build dashboards from fixtures](docs/getting-started.md) to evaluate the
  collector before deploying it.
- [Deploy on AWS with Terraform](docs/deployment.md) to schedule scans using the signed container
  image.

It exists because past a couple of dozen stacks nobody can answer simple questions any more. Which
stacks cost the most and why. Who has admin on what. What is provisioned but has no observed use in the measured window. Which stacks
are on last quarter's build. Answering those by hand, stack by stack, is a day's work that goes stale
the moment it finishes.

Two audiences, two cadences. A platform team reads it weekly and wants to know who is struggling, who
is over-alerting and who needs help. Leadership reads it quarterly and wants to know whether the spend
is defensible and whether adoption is growing.

## Version and evidence boundaries

These docs describe current main unless a release is named. Stable v0.5.0 includes Synthetic
configuration counts and coverage-qualified Adaptive totals. Conservative segmentation discovery,
Faro/ML/AWS/PDC/report counters and later dashboard improvements landed afterward; they are not
retroactively part of that stable release or evidence of a deployed upgrade. Dev v0.5.0 runtime
acceptance remains unproven because AWS authentication blocked rollout before execution.
A signed image or automated RC is not a deployment proof or authority for another stable release.

Optional families default off and require separate deployment/read-permission approval. IRM's counter
implementation exists but count-integrity acceptance is parked on its HTTP 206 handling. Library and
playlist empty controls remain parked; k6 has no admitted collector route. No new customer read
grant, token replacement, feature activation or deployment follows from this documentation.

## What it is not

- Not a replacement for showback. If your org already emails per-owner cost reports, this answers "which
 lever moves that number", not "what did it cost".
- Not an agent on your stacks. Nothing is installed anywhere. The collector runs in your AWS account and
 talks to `grafana.com` and to each stack's own API over HTTPS.
- Not a customer mutation path. The scanning credential has read scopes, and the general HTTP client
 refuses any method other than GET. Fleet list RPCs and native Pyroscope label reads are
 exact read-only POST exceptions: the three-route observed-name/Fleet helper and the separate
 two-route label-risk source are not general POST authority. Publishing uses a second credential whose realm is a single stack;
 per-stack reader provisioning is a separate, explicitly authorised write operation.

## How it works

```mermaid
flowchart LR
    subgraph SOURCES["Grafana Cloud estate (discovered every run)"]
        GCOM["grafana.com org API (read-only)"]
        STACKS["Per-stack APIs and usage-insights (read-only)"]
    end

    subgraph AWS["AWS ECS Fargate (EventBridge schedules)"]
        TIERS["Scan tiers: T1 hourly, T2 daily, T3 every 6h"]
        T4["Diff tier: T4 daily (1-day and 7-day)"]
        PROV["Provisioner (opt-in): per-stack reader SAs"]
    end

    subgraph LAND["Three landing zones"]
        MIMIR["Mimir remote_write (bounded trends and alerts)"]
        LOKI["Loki push (finding detail)"]
        S3["S3 views/ and scans/ (tables, hydration, diffs)"]
    end

    USAGE["Live grafanacloud-usage datasource"]
    DASH["Grafana v2 dashboards (nominated write stack)"]

    GCOM --> TIERS
    STACKS --> TIERS
    PROV -.-> GCOM
    TIERS --> MIMIR
    TIERS --> LOKI
    TIERS <--> S3
    S3 <--> T4
    MIMIR --> DASH
    LOKI --> DASH
    S3 --> DASH
    USAGE --> DASH
```

Four scheduled scan tiers plus an opt-in provisioner, all ECS Fargate tasks on EventBridge schedules.
The table gives module-default cadences; T1 runs at :05 and the schedule timezone defaults to UTC.
Deployment overrides may differ. See the [operator timetable](RUNBOOK.md#scheduled-jobs) for the
canonical schedule and enablement gates. The estate is discovered afresh on each inventory tier run.

| | Module-default cadence | Gathers |
|---|---|---|
| T1 | hourly | org inventory, access policies, org members and Fleet Management |
| T2 | daily | per-stack users, plugins, service accounts, Assistant, usage insights, public dashboards, alert routing, Loki retention, signal labels, bounded label risk, Adaptive Logs/Traces, capability adoption and optional configured product counts |
| T3 | every 6h | the data plane: cardinality and Adaptive Metrics rules/recommendations |
| T4 | daily | the estate diff, two windows: 7 days and 1 day |
| provisioner | daily, opt-in | reconciles one read-only service account per stack |

Three landing zones, each chosen for what it is good at:

- **Mimir** takes bounded metrics, for trends and alerting. Labels carry `stack`, `region` and fixed
 enums only.
- **Loki** takes finding detail. Identity-bearing fields such as dashboard uids and user logins
 require deployment acceptance and controls for minimisation, access, encryption and retention; they
 never become metric labels.
- **S3** takes pre-shaped tables the dashboards render directly, plus a raw scan archive for the diff
 and for audit. Long-term history lives in Mimir, not in the archive.

T1, T2 and T3 compose the full view set from the full input set, hydrating whatever they did not
gather from the other tiers' latest scans. T4 publishes independent historical diff views. A view whose inputs are unsatisfied is withheld rather than
written as zeros, retaining the last-good object and its older observation timestamp. An hourly
publication is not a fresh daily observation. Optional product tables omit only genuinely missing
objects; older retained objects remain readable and visibly age, while access/parse errors stay
explicit. See the [published view reference](docs/views.md) and
[optional reader settings](docs/configuration.md#optional-product-readers).

## What you can observe

The dashboards answer distinct platform and leadership questions across inventory, cost, usage,
maturity, risk, value, operations, commercial consumption, AI usage, dashboard usage, observed
coverage and label hygiene. The source and window matter: configured inventory, telemetry production
and human activity are different observations. Scan-fed dashboards include measured-population and
input-age context; a missing value is not a measured zero. Each image below is a reviewed
development-stack screenshot, rendered over a 24-hour range, not a current measurement. Cadences
below describe module defaults; deployment schedule overrides may differ.

| Dashboard | Question it answers | Source | Cadence or window | Fidelity |
|---|---|---|---|---|
| [Estate](docs/dashboards.md#estate) | Which stacks exist and what changed? | Org inventory and scan history | Hourly inventory; daily 1-day and 7-day diff | Configured |
| [Cost](docs/dashboards.md#cost) | Which stacks and signals drive cost, and where can rules reduce it? | Collector, Adaptive Metrics and Logs, billing datasource | 6-hour data plane; daily Logs; live billing period | Producing and configured |
| [Usage](docs/dashboards.md#usage) | Which capabilities and datasources are configured or producing telemetry? | Stack inventory and signal measurements | Daily inventory; 24-hour signal windows where labelled | Configured and producing |
| [Maturity](docs/dashboards.md#maturity) | How does each measured stack score, and why? | Collector inventory and data plane | Daily and 6-hour inputs | Configured and producing |
| [Risk](docs/dashboards.md#risk) | Where are access, routing, retention and public-share risks? | Org, stack and signal inventories | Hourly, daily and 6-hour inputs | Configured; public opens are used |
| [Value](docs/dashboards.md#value) | What savings and capability gaps can be evidenced? | Collector and optional rate card | Daily and 6-hour inputs | Configured and producing |
| [Operations](docs/dashboards.md#operations) | Are OnCall alerts acknowledged and owned? | Live `grafanacloud-usage` | Billing datasource; 24-hour windows for rates | Producing and recorded response |
| [Commercial](docs/dashboards.md#commercial) | How do current run rate and commitment compare? | Live `grafanacloud-usage` | Current billing period | Billed consumption |
| [AI usage](docs/dashboards.md#ai-usage) | Where is Assistant enabled and reporting use? | Live billing datasource and daily Assistant read | Billing period and rolling 30-day plugin window | Configured and reported use |
| [Dashboard usage](docs/dashboards.md#dashboard-usage) | Which dashboards were opened and what did panels query? | Per-stack `grafanacloud-usage-insights` | Daily sweep of a rolling 24-hour window | Used by people and panel requests |
| [Coverage](docs/dashboards.md#coverage) | Which services, technologies and infrastructure are observed? | Signal labels, stack inventory, S3 registers and live billing datasource | Daily sweep; explicit signal windows; live 24-hour panels | Producing, with configured context |
| [Labelling](docs/dashboards.md#labelling) | How consistent and well formed are labels in each stack and signal? | Default-off label inventory | Daily sweep; scores compare within one catalogue version | Producing, where enabled |

### Estate

[![Estate dashboard screenshot showing org-wide stack count, active stacks, dashboard count, billed users and estate growth over time](docs/assets/screenshots/gcinsight-estate.png)](docs/dashboards.md#estate)

### Cost

[![Cost dashboard screenshot showing org active series, Adaptive Metrics pending recommendations, applied rules and series trends](docs/assets/screenshots/gcinsight-cost.png)](docs/dashboards.md#cost)

<details>
<summary>More reviewed dashboard screenshots (Usage, Maturity, Risk, Value, Operations, Commercial, AI usage, Dashboard usage, Coverage)</summary>

### Usage

[![Usage dashboard screenshot](docs/assets/screenshots/gcinsight-usage.png)](docs/dashboards.md#usage)

### Maturity

[![Maturity dashboard screenshot](docs/assets/screenshots/gcinsight-maturity.png)](docs/dashboards.md#maturity)

### Risk

[![Risk dashboard screenshot](docs/assets/screenshots/gcinsight-risk.png)](docs/dashboards.md#risk)

### Value

[![Value dashboard screenshot](docs/assets/screenshots/gcinsight-value.png)](docs/dashboards.md#value)

### Operations

[![Operations dashboard screenshot](docs/assets/screenshots/gcinsight-operations.png)](docs/dashboards.md#operations)

### Commercial

[![Commercial dashboard screenshot](docs/assets/screenshots/gcinsight-commercial.png)](docs/dashboards.md#commercial)

### AI usage

[![AI usage dashboard screenshot](docs/assets/screenshots/gcinsight-ai.png)](docs/dashboards.md#ai-usage)

### Dashboard usage

[![Dashboard usage screenshot](docs/assets/screenshots/gcinsight-dashboards.png)](docs/dashboards.md#dashboard-usage)

[Query-mix panel capture](docs/dashboards.md#query-mix-panel) shows the published
per-stack datasource-type and panel-plugin table from staff dev on 2026-10-01. Request counts
are not page visits, and a datasource type is not an app identity.

### Coverage

[![Coverage dashboard screenshot](docs/assets/screenshots/gcinsight-coverage.png)](docs/dashboards.md#coverage)

[Backend producing-signal panel capture](docs/dashboards.md#backend-producing-signal-panel)
shows the published Metrics and Traces table from staff dev on 2026-10-01, including the
difference between missing series and measured zero. Backend production is not proof of UI use.

</details>

Two of them - `operations` and `commercial` - are panels only. They read `grafanacloud-usage`, a
Prometheus datasource already provisioned on every Grafana Cloud stack, so those panels need no collector collection, credential or emitted series. If data is already a
datasource on the target stack, a panel can present it directly.

The `dashboards` surface is Pillar J. It reads each stack's own
`grafanacloud-usage-insights` datasource through that stack's datasource proxy, with a basic-role-None
reader whose query permission is scoped to that datasource uid. It measures what people open and which
datasources panels actually query. The Risk dashboard independently enumerates configured public
dashboards, because usage events cannot see a share nobody opens.

## What it cannot see

- Provisioned plugins, datasources, dashboards and capabilities do not prove anyone uses them. A
  produced signal proves ingest or requests, not a person's intent or business value.
- Usage insights records dashboard opens and panel data requests. A non-dashboard page visit without a request is
  invisible. A `source` value counts requests, not visits; the generic `scenes` bucket cannot identify
  individual Scenes apps. Panel-editor requests are suppressed upstream. Explore and correlation
  errors are not reliably populated.
- Distinct viewers summed across stacks are not distinct people across the org. Anonymous opens have
  no person identity. Assistant tenant inventory cannot see user-scoped skills or rules, and its
  billing and plugin windows are different.
- A missing series can mean no telemetry, an unavailable reader, an unmeasured stack or a stale input.
  Read each panel's denominator and freshness before treating absence as a finding. Currency is absent
  when no complete price basis exists.
- The platform does not measure application business outcomes or prove that a configured alert was
  seen by a human. OnCall response panels report recorded acknowledgements and their measured
  population; they do not infer attention from a missing timing event.

## Running a scan

See the [Getting started guide](https://m7kni.io/grafana-cloud-org-insights/getting-started/) for
full walkthrough steps, credential scopes and fixture dashboard generation.

```bash
export GCINSIGHT_READ_TOKEN=... # access policy token, org realm, the read scopes in config.READER_SCOPES
export GCINSIGHT_ORG_ID=... # the org to scan
export GCINSIGHT_WRITE_STACK=... # the ONE stack results are published to
export GCINSIGHT_MIMIR_URL=... # https://prometheus-prod-NN-<region>.grafana.net
export GCINSIGHT_MIMIR_TENANT=... # the write stack's hmInstancePromId
export GCINSIGHT_LOKI_URL=... # https://logs-prod-NNN.grafana.net
export GCINSIGHT_LOKI_TENANT=... # the write stack's hlInstanceId
export GCINSIGHT_S3_BUCKET=...
export GCINSIGHT_STACK_TOKEN_PREFIX=/gcinsight/stack-token # per-stack reader tokens in SSM

./scan.py --tier t1 --dry-run # inventory, org identities and Fleet; bounded completion record
./scan.py --tier t2 --limit 6 --dry-run # bounded diagnostic; publishing a subset is refused
./scan.py --tier t3 --dry-run
./scan.py --tier t4 --dry-run # diff gathers from S3; no Grafana source API calls
./scan.py --tier t2 --stack <slug> --dry-run # one-stack diagnostic
```

The deployment identifiers above have no defaults. The generic SSM prefix defaults to
`/gcinsight/stack-token`; set it explicitly for your deployment. Even a dry run requires the org,
write stack, signal endpoints and tenants because `config.load()` validates the full configuration.
S3-backed hydration and rate-card reads need a bucket and AWS read access where used. Dry-run means
no publication, not no network reads. Local publishing is refused: production and manual publishing
must use a verified deployed ECS task definition; see [Manual scans](RUNBOOK.md#manual-scans).

No deployment identifier has a default. A default org id or tenant would be one deployment's identifiers baked
into everyone else's collector, and the failure is silent rather than loud: the scan authenticates,
succeeds, and writes a plausible set of series into somebody else's tenant.

`GCINSIGHT_WRITE_TOKEN` publishes and falls back to the read token when unset, so a single-credential
interactive run works. A deployment sets both, and the write token's realm should be the write stack
alone. The opt-in provisioner (daily by module default) uses a third org-realm token with only `stacks:read` and
`stack-service-accounts:write`; the collector never receives it.

Exit codes: `0` fine, `1` scan coverage or owner-input health below the publication floor, `2` configuration or unsafe publication, `3` gathering succeeded but publication failed, `4` lock collision. `3` is separate on purpose - "the estate is unreachable" and
"we cannot write to the target stack" need different responses.

## Building the dashboards

The dashboard builder needs the published views, because Infinity's backend parser needs an explicit
column spec and an empty one returns HTTP 500 for the whole panel. It reads them from S3, or from a
local directory:

The Cost dashboard needs the third-party panel plugin `marcusolsson-treemap-panel` 2.1.1 to render
its cardinality treemap. Without the plugin, the native **Cardinality outliers** table beside it
still works.

These are the minimum versions verified as Grafana 13.3 compatible from installed manifests:

| Plugin ID | Minimum verified version |
|---|---:|
| `volkovlabs-echarts-panel` | 7.2.5 |
| `volkovlabs-table-panel` | 3.6.5 |
| `volkovlabs-variable-panel` | 5.2.0 |
| `marcusolsson-treemap-panel` | 2.1.1 |

The other plugins are optional unless an adopted panel requires one of them.

```bash
./bin/make_local_views.py --out /tmp/gcinsight-views # compose the committed fixture outside tracked files
export GCINSIGHT_VIEWS_DIR=/tmp/gcinsight-views
export GCINSIGHT_S3_BUCKET=gcinsight-test-bucket # synthetic URL placeholder, never publish this build
uv run --locked python bin/dashboards.py --out /tmp/gcinsight-dashboards --ds-uid fixture-infinity
```

That local path is how the test suite runs. It builds JSON offline and does not render a Grafana page.
For an authorised live publication, use real published views and a configured Infinity datasource,
set `GCINSIGHT_WRITE_STACK_URL`, `GCINSIGHT_WRITE_STACK_ID` and a short-lived
`GCINSIGHT_GRAFANA_TOKEN`, then run `uv run --locked python bin/dashboards.py --publish all`.

## Deploying it

Start with [Clean-room validation](docs/clean-room-validation.md) to rehearse from fresh product and
deployment clones without live mutation. It distinguishes local validation from the credentialed
candidate-plan and go-live approval gates, including the private CI identifier-pattern prerequisite.

`terraform/` is a reusable module with no provider block: ECS Fargate, one EventBridge schedule per
tier, S3, IAM, and a Secrets Manager container for the credentials.
`terraform/examples/standalone/` is the copy-and-edit root. Read `terraform/README.md` for the
first-deployment order and explicitly disable schedules until prerequisites have been verified.

```bash
just image --repo <ecr-uri> # build the image; ARM64, no Python dependencies
just publish-image --repo <ecr-uri> # confirm, then push immutable :sha-<commit>
uv run --locked python bin/alerts.py --list # the health alert rules and their routing
uv run --locked python bin/trace.py --live --context <gcx-context> # independently recompute the declared trace figures
uv run --locked python bin/probe_usage_signals.py --context <gcx-context> --out <new-artifact.json> # live read; existing output requires --overwrite
just check-tags # audit the cost-allocation tag; pass --fix to repair
```

Fargate pulls the image reference in its task definition at task start. A consumer pinned by digest requires a reviewed deployment change to move that reference.

For a customer deployment, use the immutable consumer contract in `consumer/`. The deployment repository
owns the manifest and customer values; this repository owns the schema, validation, build, execution,
upgrade tooling, and Terraform module. `consumer/ARCHITECTURE.md` explains the boundary and
`consumer/MIGRATION-RUNBOOK.md` gives the exact upgrade, provenance, deployment gate, and rollback flow.
Customer consumers pin both the module commit and image digest, so changing a candidate requires a
reviewed deployment change; it is not picked up merely because a tag moved.

### Public container image

Release and edge images are published to `ghcr.io/rknightion/grafana-cloud-org-insights` for both
`linux/amd64` and `linux/arm64`. Release tags are signed with Sigstore keyless signing and carry GitHub
build provenance plus SPDX and CycloneDX SBOMs. A deployment must resolve a reviewed tag to its immutable
manifest digest and pin the digest, for example:

```hcl
image = "ghcr.io/rknightion/grafana-cloud-org-insights@sha256:<reviewed-manifest-digest>"
```

The normal deployment pulls the public GHCR image anonymously and directly when its task subnets have
outbound registry access. Amazon ECR pull-through cache is an optional customer policy choice. ECR
supports GHCR as an upstream, but AWS requires an upstream credential in a same-account, same-region
Secrets Manager secret for that cache rule even when the source package is public. Its name must begin
with `ecr-pullthroughcache/`, and its value carries the GHCR username and personal access token. The
generic product does not create or own that credential. Whether the chosen reference is direct or
ECR-cached, the task definition must pin the reviewed manifest digest. Neither a moving tag nor a Git
push changes an existing task definition.

New alert rules are published **paused and unrouted**; ordinary publication preserves existing pause
and routing state, and going live is a deliberate step that requires
naming a receiver. The write stack is a real stack whose notification policy may route hundreds of rules
that are not yours, some to production ticketing; a rule with no `notification_settings` inherits that
policy. `uv run --locked python bin/alerts.py --activate --receiver <contact point>`.

## Tests

```bash
just test
```

No AWS credentials, no network, no live estate. `testdata/` holds a synthetic estate and
`tests/fixtures/` a synthetic scan - see `testdata/README.md` for what that means and what it does not.

## Read next

- `SPEC.md` - the design: capability model, architecture, correlation traps, security posture.
- `docs/views.md` - published table meanings, populations, optional counters and freshness limits.
- `docs/traps.md` - the API and dashboard behaviour that has cost real time. Read it before writing a
 panel, a PromQL expression or an Infinity query.
- `CAPABILITIES.md` - what an org-realm token reaches and what it does not, endpoint by endpoint.
- `RUNBOOK.md` - operating a deployment: rotation, rollback, teardown, and what to tell the org before
 the first scheduled scan.
- `consumer/ARCHITECTURE.md` - the generic-core/deployment-overlay ownership boundary.
- `consumer/MIGRATION-RUNBOOK.md` - immutable consumer upgrades, drift proof, provenance, deployment
 stopping conditions, and rollback.
- `BUDGET.md` - the declared metric catalogue and the series it costs, generated from
 `collector/emit/budget.py`.
- `IDEAS.md` - the insight menu the capability set draws from, including the ones measured and rejected.

## Licence

Apache 2.0.
