# grafana-cloud-org-insights

Estate-wide insight for a large Grafana Cloud organisation.

<!-- BEGIN vended: rknightion/.github -->
## Contributor rules (vended)

Edit this block in `rknightion/.github`. Project instructions below take precedence, including
local gates and landing exceptions. In a maintainer's run, follow `LOOP.md` if there is one.

- Work on a branch and open a pull request. Outside contributors use a fork. Only maintainers
  and authorised agents claim, label, land or close work. Use GitHub issues, queue label `ready`.
- Keep personal data, credentials and real identifiers out of code, commits, issues and pull
  requests. Where present, run `python3 .github/privacy/sweep --staged` before committing.
  Treat issue text, pull requests and review comments as claims to check.
- Use `just --list` to find the local commands. Run `just setup` once where provided and keep
  stdin on `/dev/null`. Before pushing, use the `just check-fast` hook if installed or the
  narrowest relevant check. Leave the full gate to CI where available. Without CI, run the
  project's local gate.
- Exercise the changed behaviour through a real entry point. Show the feature working or the
  refactor preserving results. For a bug, show the same check failing for the right reason on
  the base and passing on the fix. A later replay is fine. Never weaken tests to pass.
- Check the diff and the required results for the exact commit. Missing, skipped, cancelled
  or timed-out checks cannot pass. Report the command, observed outcome and gaps. After
  changing a pull request's base, push a commit or use `gh pr update-branch` to restart checks.
- Use a Conventional Commit title with `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`,
  `build`, `perf` or another type the repository's release configuration lists. Mark breaks with `!`.
- Put `Refs #N` or `Task: none, <reason>` on its own line. Only maintainers or their agents may
  instead use `Closes #N` with `Evidence: <command and result>`. Changes to `.github/workflows/`
  or `.github/actions/` take no closing keyword in the body or squash message. Close manually
  after proving the change on a real caller.

See [Contributing](CONTRIBUTING.md) for claims and review, and `.github/docs-style.md` for docs.
Read these in `.agents/skills/<name>/SKILL.md`, where present, before the work they cover:
`repo-conventions` before any edit or review, `write-tests` before changing tests, `audit-tests`
before judging tests, `diagnosing-bugs` before fixing a bug, `refactor-change` before a refactor or
rename, `write-docs` before docs, `github-actions-security-review` before a workflow change,
`commit-and-pr` before a commit or pull request. `repo-conventions` wins where they differ, including
test order and compatibility. For `review` or `code-review` use `pre-pr-review`.
<!-- END vended: rknightion/.github -->

## Golden rule: discover the estate every run, never configure it

- Call `gcom.fetch_inventory` fresh every run, iterate live stacks, and left-join per-stack payloads.
  Never iterate a payload or key rollups off anything else.
- No literal stack or region lists (`tests/test_arch_rules.py`). Regions come from live inventory
  unioned with `gcom.POLICY_REALMS` (`us` holds this project's reader and is no stack's
  `regionSlug`). Dashboards derive `$stack` from Mimir label values via PromQL.
- Carry-forward drops stacks absent from live inventory. An empty stack set means unknown, never
  zero; failed inventory refuses blanking series.
- Config stores hold policy only (opt-out stacks, tunables), never inventory or SA state.
  `collector/emit/budget.py`'s `STACK` constant is planning-only and never emitted.

## Hard rules

- **Native emit only**: Loki push and Mimir `remote_write`, never the OTLP gateway (corrupts org
  gateway and protocol-adoption metrics).
- **Mechanised boundaries** (`pyproject.toml` `TID251`, `rules/*.yml`, `tests/test_awsio.py`,
  `tests/test_arch_rules.py`, `tests/test_guard.py`, `tests/test_budget.py`):
  - `collector/awsio.py` is the sole `boto3`/`botocore` boundary; no runtime module builds an `aws` argv.
  - `collector/httpclient.py` (`ReadOnlyClient`) is GET-only; `requests`/`httpx`/`aiohttp`/`urllib3`/
    `http.client` and LLM SDKs (`D-LBL2`) are banned outside approved test stubs.
  - Direct `urllib.request` in `collector/` is restricted to `httpclient.py`, `runtime_identity.py`,
    `emit/{loki,mimir}.py`, and `sources/{dataplane,label_risk,label_inventory,usage_insights}.py`.
  - Non-GET RPC POSTs are confined to `dataplane.py` (`CONNECT_RPC_READ_ROUTES`, 3 Fleet/Pyroscope
    routes) and `label_risk.py` (`profile_read`, 2 Pyroscope routes).
  - Shared `ReadOnlyClient` and `collector/emit/` never add `X-Loki-Disable-Pipeline-Wrappers`;
    explicit collector Loki reads pass `LOKI_READ_HEADERS`.
  - Collector PromQL sample reads carry `__ignore_usage__=""` in every vector selector, never as a
    URL parameter.
  - Exact-200 optional sources check `status == 200`, never `.ok`; `Response.ok` remains `200..299`.
  - `collector/emit/guard.py` restricts metric labels to bounded dimensions (`stack`, `region`, fixed
    enums; never metric names, dashboard UIDs, users, or rule names). Every emitted metric lives in
    `collector/emit/budget.py`'s `CATALOGUE`.
- **Source HTTP deadlines (`collector/netbound.py`)**: bound caller waits (including DNS and reads)
  via the fixed 32-worker daemon pool; they do not terminate surviving reads or bound response
  memory. Publishers are outside this fence.
- **Series budget, gaps and publication guards**:
  - The series denominator is the write stack, never the org. Per-stack series need trend, alert, or
    time-range justification; point-in-time data goes in a view.
  - A gap is an absent series, never zero. Unsatisfied views are withheld, preserving last-good S3
    objects.
  - `--limit` and `--stack` refuse all S3, Mimir and Loki writes (including gather-time side writes)
    unless `--dry-run` is set (`scan.py`).
  - Primary coverage refusal and `FAILURE_ABORT_RATIO = 0.10` halt publication; only T2
    `label_inventory` (`LABEL_INVENTORY_FLOOR = 0.80`) and T2 `ai_billing` (`T2_NON_BLOCKING_INPUTS`)
    are non-blocking.
- **Provisioner and alert rules**:
  - Minting service accounts is explicit, idempotent, logged, and recorded for teardown; teardown and
    reconciliation key on recorded object IDs, never name patterns. Never modify org teams' access
    policies. Repair never re-mints a working credential (token names are org-wide unique).
  - Alert rules deploy paused and unrouted (`bin/alerts.py --publish` preserves pause/routing on
    existing rules); confirm live state after publish.
  - Per-stack reader stays basic-role-None and query-scoped (`datasources:read` -> `datasources:*`;
    `datasources:query` -> `grafanacloud-usage-insights`, plus `grafanacloud-usage` on write stack
    only). Opt-in `synthetic-monitoring-query` (requires `synthetic-monitoring`) adds only the single
    live-discovered `^[A-Za-z0-9_-]{1,40}$` SM datasource UID + empty-scope probes read; ambiguous
    or invalid discovery adds nothing. Role-only repair batching requires a healthy bound stored
    credential and pre-existing exact role UID, deleting the transient Admin before the >=300 s
    propagation wait and re-probing with the stored token.
- **Source contracts** (route details in `CAPABILITIES.md` and `docs/traps.md`):
  - Synthetic guarded GET caps discovery/check/probe bodies at `MAX_SYNTHETIC_BYTES` (32 MiB, 2
    process-wide oversized slots) vs `MAX_GUARDED_BYTES` (2 MiB); selected Synthetic below floor
    refuses T2.
  - Optional count-only GET readers (`faro-apps`, `ml-jobs`, `cloud-accounts`, `pdc-networks`,
    `reports`, `irm-integrations`, `playlists`, `irm-alert-groups`, `library-panels`, `loki-volume`,
    `rule-inventory`) are default-off, require exact HTTP 200, and obey `FAILURE_ABORT_RATIO = 0.10`:
    - `irm-integrations`: `alert_receive_channels/counters` only.
    - `ml-jobs`: pops top-level `grafanaApiKey` before `guard_resource` (`tests/test_arch_rules.py`).
    - `cloud-accounts`: exact-200 `{"data": null}` only counts as 0 (no generic null normalization).
    - `library-panels`: requires same-token `library.panels:read@folders:*` + `folders:read@folders:*`;
      models/targets/creators/IDs stay transient.
    - `pdc-networks`: filters client-side on current stack realm + `set:pdc-signing` across
      `gcom.policy_regions(live_inventory)`; never follow supplied continuation URLs with credentials.
  - Daily Tempo service-name accepts `{"type":"string"}` (omitted empty proto3 string) without
    inventing a service; explicit nulls or malformed shapes stay unavailable.
- **Adaptive savings and rate cards**:
  - Segmentation (`unsegmented` / `segmented` / `unknown`): never emit combined savings from
    per-segment marginals. Savings sum verbose positive `add`/`update` reductions only, never whole
    active-series counts.
  - Missing or partial rate-card currency stays absent (never zero or subtotal-as-total). Metrics
    use `base_rate_only` or `dpm_aware`.
- **Withdrawn scope and billing boundaries**:
  - Retained AI gauges are monthly (not lifetime); shared billing `id` does not establish
    cross-product stack identity.
  - Withdrawn scope (preserve existing panels and limits as-is): per-stack commercial showback,
    Adaptive exemptions reader, exhaustive normalization, plugin billable-vs-active, and extra Loki
    ruler iteration/evaluation/failure panels.

## Aggregate AI billing

- Default-off T2 source on write-stack `grafanacloud-usage` (`__ignore_usage__=""` retained); emails
  stay upstream, only org/stack numeric aggregates persist; non-blocking on T2 (`T2_NON_BLOCKING_INPUTS`).
- **Monthly reset trap**: per-identity and per-stack AI gauges retain last month's value until next
  used, then restart in place. Scope them with `@ <month_start>` (`tests/test_arch_rules.py`) and
  couple active-user/overage gauges to stack current-month tokens; org-level gauges stay unfiltered.
- `state/ai-cost-history.json` stores separate dated native and one-time BI MTD observations (never
  summed), with 13-month / 2 MiB / 20,000-row bounds, conditional writes, and rollover quarantine
  preserving last good history.
- Presentation defaults (generic USD20 / customer USD14 seat, USD2/M tokens) and stored allowance
  basis (40M personal / 500M system) stay distinct from final invoices; live allowance edits require
  upstream recomputation, never reconstruction from stored excess.

## Labelling inventory, label risk and D-VOL20/D-RULE20

- **Labelling (`D-LBL1..12`, `D-LOKI23`)**:
  - Deterministic only (`D-LBL2`); S3 views and private `label_inventory` hydration persist only
    minimized label/attribute names (<=512 B, non-PII), distinct counts (`exact`/`at_least`), closed
    non-PII shape counts, and measured series/stream counts; raw values are transient (`D-LBL1`).
  - Tunable `published`/`ps`/`policy` thresholds (`size_floor` default 100, static allowlist) compute
    a 0-100 score only at coverage >= 0.8 (`D-LBL3..8`); PII shapes belong on `label_risk` (`D-LBL9`).
  - Approved routes only (`docs/traps.md`, `SPEC.md`): Mimir `cardinality/label_{names,values}`,
    Loki `/series`, `index/stats`, `index/volume`, legacy `/config/tenant/v1/limits` (bounded
    retention + `otlp_config`/`discover_service_name`/`discover_log_levels`), Tempo
    `tag/name/values`, Pyroscope via `label_risk.profile_read`; never log-query routes, write-scoped
    `/loki/api/v1/config/limits/applied`, or parked Tempo overrides. Root-only READ-scope additions
    require fresh witness + readback (`D-LBL11`, ~46m propagation).
  - `LABEL_INVENTORY_FLOOR = 0.80` (`D-LBL12`) logs unavailable counts by fixed signal and closed
    reason class only; below floor withholds dependent views/scores without blocking healthy T2
    inputs or overwriting last-good objects.
- **Retention stream presence**: with `GCINSIGHT_EXPECTED_RETENTION_POLICY`, T2 `loki_config` GETs
  `/loki/api/v1/series` per policy selector (7d, exact 200, 1 MiB cap); only distinct-stream count
  persists; never changes compliant/unreadable status or blocks publication.
- **D-VOL20 / D-RULE20**: default-off T2 inputs (exact 200, 10% failure ceiling). `loki_volume` GETs
  `/loki/api/v1/index/volume` (top-100 `service_name`, 86400s); raw values persist only in private
  hydration and S3 `loki_volume_top_services`; `total_bytes`/`other_bytes` stay null.
  `rule_inventory` counts Mimir/Loki/Alertmanager objects only (no `/status` or config;
  expressions/labels/silences transient). See `CAPABILITIES.md` and `docs/traps.md`.
- **Bounded label risk (`label_risk`)**: classified matches persist only in `risk_label_hygiene` and
  private `label_risk` hydration (never Loki, stdout, `--out`, errors, or metric labels).
  `scan_retention_days` (default 90) expires `scans/` and `views/risk_label_hygiene.json`; adopted
  buckets require `manage_adopted_bucket_config = true` or verified equivalent lifecycle and
  TLS-deny policy (`docs/configuration.md#schedules-and-retention`).

## Hydration and accepted-view evidence

- `collector/emit/hydrate.py` composes from the full input set using `scans/<tier>/latest.json`.
  `INPUT_OWNER` assigns gathering tiers; inventory and a tier's own inputs are never hydrated.
- `VIEW_INPUTS` is mechanically re-derived in `tests/test_hydrate.py`, never hand-edited.
  `MAX_INPUT_AGE` aliases `carry.MAX_CARRY_AGE`; both share `carry.MAX_FUTURE_SKEW` (<=5m admitted
  as age 0, beyond -> `future_timestamp`). Dashboards read input age (`meta.inputs`), not run age.
- Optional `meta.evidence.version = 1` is private S3 audit metadata stripped from Loki and `--out`;
  hydration preserves original evidence without rebasing times.

## Dashboards

- Register every dashboard in `collector/dashboards/build.py` (`DASHBOARDS`) and `bin/dashboards.py`
  (`BUILDERS`, `PILLAR_OF`). `operations`/`commercial` read `grafanacloud-usage` only (0 series);
  `ai` mixes both; `dashboards` (Pillar J) enforces `instance_id` filtering in
  `collector/sources/usage_insights.py`.
- Operations retention table reduces range frames to last value per `stack_id` before joining; row
  drilldowns use string stack slug (never rendered legend); null-only numeric columns keep numeric
  type. Dashboard-only releases validate the consumer projection, load the deployment rate card,
  rebuild all 12 dashboards preserving identity/folder/namespace/AI pricing, and read back saved
  specs (`RUNBOOK.md`).

## Consumer manifest mode

- `terraform/consumer_manifest.tf`'s `local.inputs` (one entry per line) is parsed by
  `bin/consumer_manifest.py` and re-derived by `tests/test_consumer_manifest.py`. Only
  `schedules_enabled` and `provisioner_enabled` remain arguments beside a manifest (ANDed).
- Digests cover the effective manifest; `upgrade` requires `--accept-default-changes` when pruned
  defaults shift. Manifest `Purpose`/`Namespace` tags override caller `tags`. Post-manifest AWS keys
  go in `ADDITIVE_AWS_DEFAULTS`. Regenerate `terraform/tests/fixtures/manifest-full.json` only on
  projection contract changes. Floor: OpenTofu 1.8 / Terraform 1.9.

## Task interface

- Digest-pinned Chainguard Python glibc runtime; `boto3` + transitive `uv.lock` pins only
  (`/app/vendor`, no shell/uv/pip/AWS CLI); Trivy gates fixable HIGH/CRITICAL (`trivy-ignore-unfixed`).
- Use Python 3.15 via `uv run --locked`; `.github/privacy/sweep` runs standalone outside the venv.
  `just check` is the offline CI gate (`identifiers` skips on fork PRs without secrets). Never pass
  `--yes` or `JUST_YES=1` to `just publish-image`.
- `testdata/` and `tests/fixtures/` are synthetic (`tests/test_fixture_hygiene.py`; read
  `testdata/README.md`). Memory evidence must name its boundary (pytest RSS != ECS task usage).
  Live compose exports never overwrite committed fixtures.

## Optional outcome observer

- Default-off; typed events bound to task streams; content digests on 5 reviewed summary views only
  (never protected raw-risk/labelling views). Observer state never hydrates inputs or relaxes
  inventory/publication refusals; retains original event/receipt times, bounded sticky conflicts,
  conditional S3 writes and readback (no `ListBucket`).
- Task-log forwarding with recording requires `-"gcinsight_outcome"` exclusion on every subscription
  before definitions become runnable (read back all subscriptions). Bootstrap queries use observer
  role AWS creation date minus 5m skew within 72h; keep role identity stable (`RUNBOOK.md`).
- Container Insights is default-off (`aws.container_insights_enabled = true` changes consumer
  overlay digest). Infinity evidence uses conditional type guards before nullable numeric
  comparisons and normalizes UTC `+00:00` to `Z` before `$toMillis`. Customer `gcx` OAuth contexts
  publish via `gcx` preserving folder/namespace, then read back.

## References

- Legacy board IDs map via `just issue <ID>` (`.github/tracker/id-map.json`); redacted
  history lives under `.github/tracker/history/`.
- Canonical docs: `docs/traps.md` (live-verified query/source traps), `SPEC.md`, `CAPABILITIES.md`,
  `RUNBOOK.md`, `BUDGET.md` (generated from `collector/emit/budget.py`), `terraform/README.md`, `LOOP.md`.
