# Traps

Behaviour that has cost real time. Items record live observations or explicitly qualified source
evidence about Grafana Cloud, the gcom API, Mimir, Loki, Infinity or the v2 dashboard schema. Read the
relevant section before writing a panel, a PromQL expression, an Infinity query or a collector source.

A recurring shape: **a 200 proves nothing.** Several endpoints here answer 200 and return an empty or
wrong-shaped body. Where that is the case it says so.

## gcom and the org-realm token

- **An org-realm token spans every region on the data plane**, despite the region hint in its payload.
 The control plane is a different matter: access policies are stored per region and
 `/v1/accesspolicies` returns only the region asked for. Reading one region of a ten-region estate can
 show you 2% of the policies and look complete. Sweep every region the inventory names, unioned with
 the three control-plane realms (`us`, `eu`, `au`), which are no stack's `regionSlug`.
- **`grafana.com` rate-limits hard. 6 requests per second is a measured ceiling.** Unpaced, a
 ~800-call sweep draws HTTP 429s and silently covers about 70% of the estate. `Retry-After` comes back
 at 8-10 seconds and there are no `X-RateLimit-*` headers to read. The quota is **per credential**, so
 two concurrent scans share it.
- **Paused stacks answer HTTP 409.** They are skipped, not failed. Coverage must be a ratio against
 scannable stacks, never against total, or a handful of paused stacks caps it below 100% for ever and
 trains everyone to ignore the warning.
- **The org token cannot reach a stack's own Grafana API at all.** `https://<slug>.grafana.net/api/…`
 returns 401 `api-key.invalid` for every path, `/api/search` included, so it is not path-specific. The
 gcom proxy 404s anything outside `/api/serviceaccounts*`. Anything needing the stack API needs a
 per-stack service account.
- **Read a stack's hostname, never derive it.** A stack's `regionSlug` and `clusterSlug` can differ, and
 legacy values break string-munging. The `url` field is the only reliable hostname: `name` can be a
 prefixed form that gcom then 409s on, while `slug` is the subdomain.
- **There is no `stack-service-accounts:read` org scope.** The API rejects it as `unsupported scope`.
 Only `:write` exists, so it is not given to the collector. This does not make the inventory
 unreachable: the stack-local `serviceaccounts:read` action reads it through each stack's own API.
- **The gcom proxy does not support PATCH** (405). Create, token, search and delete only.
- **Token minting is `POST /v1/tokens?region=<region>` with `accessPolicyId` in the body.** The
 plausible-looking `/v1/accesspolicies/<id>/tokens` 404s.
- **A failed mint response does not mean the token was not created.** Parse defensively and always
 `GET` the token list before re-minting: token names are unique per organisation, so a retry after a
 mis-parsed success fails with `ErrTokenAlreadyExists` while the first token is live on the stack.
- **`fleet-management:read` covers Fleet Management's Connect-RPC `List*` methods even though they are
 POST.** The scope maps to the method, not the verb. Do not add a write scope to fix a 403 there.
- **Fixed-role assignment to a service account 403s even from an Admin service account.** It holds
 `roles:write` but not `users.roles:write`, which org Admin does not have on Grafana Cloud. Per-stack
 service accounts must use a basic role or a custom role.
- **`/instances/<slug>/dashboards` is always empty**, and `/instances/<slug>/datasources` is partial.
 Use the inventory's own count fields.

## Inventory fields that mislead

- **Stack `id`, `hpInstanceId` and `agentManagementInstanceId` collide** - the same integer, on every
 stack. Disambiguate the signal with `instance_type`, not the id. There are no cross-stack collisions
 though, so a bare id always resolves to exactly one stack.
- **`hmInstanceGraphiteId == hmInstancePromId + 1`** on nearly every stack. A naive per-signal breakdown
 therefore reports Graphite activity on about half the estate when the real number is a handful.
- **`billingActiveUsers` is the only user count valid for money.** `currentActiveUsers` answers a
 different question and runs higher. Never quote the spread as a constant; it moves day to day.
- **`dashboardQuota`, `alertQuota` and `userQuota` can be `-1` estate-wide**, meaning unlimited. Quota
 headroom is then not measurable at all, and a panel showing it renders nonsense.
- **`customAuth`, `customDomain` and `ssl` can be `true` on every stack.** Zero variance, so a panel
 reads 100% everywhere and says nothing.
- **`k6OrgId` is an id-or-null, not a 0/1.** Test truthiness.
- **A feature flag proves the flag is unset, never that the org does not pay for it.** Present a zero as
 an enablement gap at most, never as wasted spend, without the contract in front of you.
- **On many estates `login` IS the email address**, and gcom does not always populate `email`. Anything
 checking for identifying fields must look at `login`.
- **`createdBy` / `updatedBy` are not ownership.** They resolve overwhelmingly to an org-level token or
 to empty, with the vendor's own staff on a handful of stacks.

## `grafanacloud-usage`, the datasource you already have

Provisioned on every Grafana Cloud stack, carrying org-wide billing and usage series. A panel reads it
directly: no service account, no token, no collector code, no series against your budget. **If the data
is already a datasource on the target stack, a panel beats a pipeline.**

- **`id` is the per-SIGNAL instance id, not the stack.** One metric can carry roughly twice as many ids
 as there are stacks. `count(<metric> > 0)` therefore counts series and overstates, badly. Always
 `sum by(stack_id)` or `count by(stack_id)` first. A bare count is only honest on a metric measured
 1:1 per stack, and that is a property to verify per metric rather than assume.
- **`grafanacloud_grafana_instance_info` carries `stack_id` AND `slug`**, one series per stack, so
 naming a stack is a PromQL join:
 `<metric> * on(stack_id) group_left(slug) grafanacloud_grafana_instance_info`. `group_left`, not `+`:
 adding folds the info series' constant 1 into every value. Without the join every panel shows numeric
 ids, because a Grafana panel cannot join across datasources.
- **A `$stack` variable built from your own metrics does not apply here.** This datasource has no slug
 label except via that join, so these panels stay estate-level.
- **Never compare a rate-shaped series to zero instantaneously.** Every `*_per_second` and `*:rate5m`
 series is momentary, so `> 0` asks "is this happening right now", not "does this stack have a
 problem". Wrap it in `max_over_time(...[24h])`, or `min_over_time` where a dip is the defect. Measured
 instant against 24h, the answers differ by factors of two to thirty, and one finding dissolved
 entirely. A persistent condition reads the same either way, which is the control case, not proof the
 wrapper is unnecessary.
- **Units are not implied by the name.** In the same metric family, `..._percentage_complete_traces_flushed`
 is a **ratio 0-1** while `..._spans_more_than_5m_in_past_percent` is a **real percent 0-100**.
 Thresholding the ratio at `< 90` matches every stack that reports and invents an estate-wide outage.
 The ratio can also go slightly negative, because it is a computed difference.
- **Exclude `reason="requested-by-configuration"` from any data-loss count.** That is Adaptive Metrics
 dropping what it was told to drop. Counting it reports a stack as broken for adopting the cost lever
 the cost dashboard recommends.
- **A "write-only stacks" panel counts empty stacks unless you require active ingest.** Join with `and`
 on a positive ingest rate, or the panel is just the inventory again wearing a finding's clothes.
- **The legacy standalone-Incident flag does not mean incident response is unused.** IRM and OnCall do
 not set it. A stack can carry thousands of OnCall alert groups with that flag at zero. For genuine
 entitlement read `grafanacloud_product_activation_status`.
- **`grafanacloud_instance_active_integration_series` carries an `integration` label**, and so does
 `..._active_integration_host_series` at metric-name granularity. The value set is Grafana's own
 integration catalogue, so it is discovered rather than maintained: one live org returned 100 distinct
 values, 79 of them `aws/*` CloudWatch namespaces, plus named technology such as `mysql`, `mssql`,
 `redis`, `mongodb-atlas`, `elasticsearch`, `snowflake`, `temporal`, `vault`, `jvm`, `tomcat`, `iis`,
 `docker`, `kubernetes`, `linuxnode` and `windows`. It is the cheapest named technology inventory the
 platform can publish.
- **The datasource carries far more than the dashboards read** - one live org exposed 311
 `grafanacloud_*` metric names. List the names before building a pipeline for an estate figure.
 Observed-object counters that already exist include `app_observability_service_entity_count`,
 `asserts_instance_active_entities`, `instance_active_target_info_series`,
 `instance_active_kube_node_info_series`, `instance_active_kube_pod_container_info_series`,
 `instance_active_caas_targets_series`, `instance_active_faas_targets_series` and
 `logs_instance_active_streams`.
- **Every one of those counters is a count with no name label.** They answer "how many", never
 "which". Names come from the signal databases' own label APIs, not from here.
- **AI token and active-user gauges carry last month's value across the boundary.**
 `grafanacloud_ai_tokens_user_total_tokens`, `grafanacloud_ai_tokens_total_tokens` and the per-stack
 `grafanacloud_ai_tokens_active_users`/`_overage` series keep emitting the prior month's figure every
 minute until that identity or stack is next used, then restart in place. A restart whose first value
 is above the carried one shows no decrease, so `resets()` misses it. A bare `sum` early in a month
 therefore mixes two months, and `sum(by(email) > bool 0)` counts every prior-month user as active
 while `grafanacloud_org_ai_tokens_active_users` (which does restart) reports the true count. Scope
 with `(x != x @ <month start>) or (x unless x @ <month start>)`; join small per-stack integers to
 their stack's scoped tokens rather than testing their own change. Witnessed for August, September
 and November 2026, scoped reconciliation exactly zero at 3 Nov, 31 Oct, 20 Oct and 20 Sep. October's
 series rotated at the boundary instead, so one clean rollover proves nothing.
- **The per-region usage-insights datasources only see their own region.** A central stack therefore
 cannot provide honest org-wide attribution. Pillar J uses one reader per measured stack and filters the
 regional tenant to that stack; one-stack-per-region would use stack A's identity to read stack B.

### Public showback contracts (2026-10-12)

Bounded public-only research for GCI-0118 (public monetary contracts for showback) narrows one
org metric's interpretation, not the whole Commercial roster. No customer data, private source,
rate card or pricing model is evidence here.

- **Exact-name monetary evidence, not just a formatter.** Grafana's
 [invoice reconciliation documentation](https://grafana.com/docs/grafana-cloud/platform/cost-management-and-billing/manage-invoices/understand-your-invoice/reconcile-invoices/)
 says: "the metrics used to render dollar amount panels on the dashboard (for example,
 `grafanacloud_org_metrics_overage`) are written from the results of the billing script."
 This establishes dollar-amount intent and billing-script origin for that exact example. It does
 not specify an ISO currency code, tax/credit treatment or a universally applicable rate. In contrast,
 a frontend `currencyUSD` formatter, stacked chart or panel title alone proves only display intent.
- **Invoice window is known; exact-series reset is not.** The same vendor page says:
 "The bill itself is calculated with data taken from exactly midnight at month start to midnight
 at month end (UTC)." It instructs users to set the time picker to "a few hours after midnight UTC
 at month end" because the final billing script runs after month end. This proves the invoice input
 window and delayed reconciliation, not a precise reset/cadence contract for every overage gauge.
 The page's pictured Logs amount reset has no exact metric name; do not generalize it to attributed
 series, commitment balances, or all org lines. Dashboard range and last non-null sample are not
 a producer billing window.
- **Official query evidence for metrics quantities.** Grafana's
 [usage-alert instructions](https://grafana.com/docs/grafana-cloud/platform/cost-management-and-billing/set-up/set-up-usage-alerts/)
 label `sum(grafanacloud_org_metrics_overage) / sum(grafanacloud_org_metrics_billable_series)`
 "Current price per billable-series (calculated from current usage levels and your contract)".
 They also label division by `sum(grafanacloud_org_metrics_included_dpm_per_series)`
 "Divide by \"Included DPM\" to approximate billable-series". These are official diagnostic
 queries: evidence for billable-series quantity and an included-DPM parameter, not a marginal
 tariff, fixed rate, per-stack allocation or wire-type/refresh specification. The instructions say
 "your month-to-date billable usage has exceeded $10,000" for a cost-panel threshold of `10000`;
 that panel-level description does not identify all underlying exact metric names.

**Remaining exact-name contracts.** In the roster below, unproved means money-vs-quantity (and
currency if monetary), producer window/reset, independent-charge/additivity and org-line/per-stack
mapping remain unknown unless explicitly narrowed above. A suffix, org prefix or successful
arithmetic is not a substitute for any of those contracts.

| Exact roster (brace notation enumerates names, not a discovery selector) | Public result / missing contract |
| --- | --- |
| `grafanacloud_org_metrics_overage` | Dollar-amount and billing-script evidence above; invoice window known. ISO currency, exact gauge reset/cadence, independent-charge status, inclusion in `total_overage` and per-stack mapping unproved. |
| `grafanacloud_org_total_overage` | All contracts unproved, including completeness and equality to the 24 Commercial components. |
| `grafanacloud_org_{grafana,grafana_plugin_users,irm_users,infra_o11y_host,infra_o11y_container,app_o11y,db_o11y,fe_o11y,sm,sm_browser,k6_virtual_user_hours,k6_ip,assistant,ai_tokens}_overage` | All contracts unproved for each of these 14 component names. |
| `grafanacloud_org_{logs,traces,profiles}_overage`, `grafanacloud_org_{logs,traces,profiles}_process_overage`, `grafanacloud_org_{logs,traces,profiles}_retention_overage` | All contracts unproved for each of these nine names; public evidence does not establish nine independent charges rather than overlapping rollups. |
| `grafanacloud_org_spend_commit_{credit,balance}_total`, `grafanacloud_org_forecast_months_remaining`, `grafanacloud_org_contract_{start,end}_date` | Currency/quantity or timestamp encoding, period/reset, matching populations and relation to overage unproved for each. A contract term does not identify a charge window. |
| `grafanacloud_instance_attributed_{active_series,samples_per_second,billable_usage,overage}` | Each exact producer contract unproved, including attributed dimension population, overlap, and mapping to org metrics charges. |
| `grafanacloud_logs_instance_attributed_{bytes_received_per_second,usage,overage,retention_usage,retention_overage}`, `grafanacloud_traces_instance_attributed_bytes_received_per_second` | Each exact producer contract unproved; no additive stack allocation or ingest/retention charge mapping established. |
| `grafanacloud_org_metrics_billable_series`, `grafanacloud_org_metrics_included_dpm_per_series` | Quantity/parameter evidence in the official queries above; exact measurement window/cadence, aggregation population and stack mapping unproved. |
| `grafanacloud_instance_billable_usage`, `grafanacloud_ai_tokens_total_tokens`, `grafanacloud_assistant_overage` | No exact public contract found in this search; local observations elsewhere do not constitute public producer documentation. |

**Search boundary.** Each of the 45 expanded names above was searched with GitHub's public code
API using `<exact-name> org:grafana is:public` and `per_page=20`; all returned `total_count: 0`.
No immutable official dashboard source was found. Firecrawl web searches (five-result limit) scoped
to `site:grafana.com` covered exact total, attributed metrics/logs overage, org logs overage,
commitment credit, metrics billable/attributed usage and metrics overage; broader billing,
process-overage and spend-commit searches supplemented them. The exact metrics-overage search
found the two official pages quoted above. Other hits were contextual product documentation or
community discussion, not exact producer contracts. The public
[usage-limits table](https://grafana.com/docs/grafana-cloud/platform/pricing-and-usage/usage-limits/)
describes the *different* name `grafanacloud_traces_instance_usage` as "Billable trace usage over the last month
for stacks in the organization"; that cannot qualify its attributed sibling. Search is bounded,
not proof that documentation cannot exist. Query/output logs and retrieved public passages are
retained at /Users/rob/repos/grafana-cloud-org-insights/codex/loop24-evidence/showback-docs/lane.md.
No money conversion, complete-total claim or showback implementation follows from this research.

## Per-stack reader and usage insights

- **Role drift is action plus scope, not action name.** The same action can be granted at multiple
 plugin scopes, and Grafana adds its own pseudo-folder grants. A name-only comparison can call a role
 complete while one source remains unreadable.
- **`datasources:read` and `datasources:query` are separate.** Wide metadata read does not permit
 querying customer datasources. Ordinary readers query only
 `datasources:uid:grafanacloud-usage-insights`; the write-stack reader additionally queries exact uid
 `grafanacloud-usage` for the bounded adoption input. Never use `datasources:*` on query.
- **Several list endpoints return 200 with permission-filtered results.** Search, folders, datasources
 and public-dashboard inventory can all return a plausible zero or short list without the matching
 action. Verify the role pair before trusting the count.
- **RBAC propagation can be partial.** The role body may show the new pair before an existing token can
 use every endpoint. Do not repair or re-mint on the first post-patch 403.
- **A working token must not be re-minted during an unrelated repair.** Token names are unique across
 the organisation; an unnecessary mint can create a timestamped token and orphan the original.
- **A usage-insights datasource exposes its whole region.** Every Pillar J selector must contain
 `instance_type="grafana"` and the current stack's `instance_id`. For Grafana events that id is the
 stack's own `id`, not its metrics tenant.
- **Build selectors through the one helper.** The query path refuses a template without the
 `instance_id` guard. A regional total repeated once per stack looks plausible because every event is
 real.
- **Aggregate raw events in Loki.** Raw usage-insights events are high volume; the collector runs
 scalar, grouped and top-N LogQL queries rather than downloading event lines. Request and error
 totals are summed from the per-datasource-type results, including the group with no type.
- **Query mix counts events, not `totalQueries`.** The top-20 remainder covers lower-ranked non-empty
 `datasourceType` or `panelPluginId` values. Requests without that field are excluded from its
 dimension; an absent panel plugin is not an `other` app. Datasource type is only a backend inference.
 In a guarded 24-hour dev read on 2026-09-23, two active stacks had 368 and 183 data requests, all
 with a datasource type and none with a non-empty `panelPluginId`. Do not claim the panel dimension
 is populated until a positive live observation exists. A mix query failure withholds the mix view,
 not the existing insights results.
- **`data-request.source` counts queries, not page visits.** A guarded seven-day live probe on five
 development and 50 customer-estate stacks found `dashboard`, `scenes`, `app`, `explore`,
 `grafana-assistant-app`, `unknown` and `grafana-k8s-app`. The development sample had 7,208 dashboard,
 807 app, 161 scenes, 129 unknown, 22 Assistant and two Explore requests. The customer sample had
 197,570 dashboard, 14,589 scenes, 11,373 app, 1,283 Explore, 392 Assistant, 78 Kubernetes-app and
 six unknown requests. These are sample counts, not estate totals or unique users. The query was
 `sum by (source) (count_over_time({instance_type="grafana", instance_id="<current stack id>"}
 | logfmt | eventName="data-request" [7d]))`, run separately per stack.
- **The observed `scenes` field alone does not identify one app.** Inspected live scenes lines had
 datasource type, datasource and dashboard fields, and `userId`, but no plugin or URL field. A grouped
 `source,datasourceType` query found Prometheus, Loki, Tempo and Pyroscope types; those describe
 backends, not app identity. A known Drilldown user's exact request was not independently identified
 in that probe. The later known Logs frontend control below reported generic `app`, not `scenes`.
 Do not label either bucket as one Drilldown app or attribute an app by datasource type.
- **A successful backend query is not a frontend `data-request` event.** On 2026-09-30, three
 controlled development-stack `POST /api/ds/query` reads (a Metrics-style query, a Logs-style query
 and the same Logs query with `X-Query-Tags: Source=grafana-lokiexplore-app`) each returned HTTP 200,
 result status 200 and one frame. Guarded usage-insights readbacks before, immediately after and
 approximately ten minutes after the requests found no `data-request` events in the controlled
 request window; the seven-day source counts stayed unchanged. These requests did not run a
 Drilldown frontend or send a frontend analytics event. The candidate header propagation path is
 therefore **unavailable from this tested backend-only experiment**, not disproven for a real
 frontend query. This does not prove that a header was stripped from a known Drilldown event, that
 every ingestion delay was covered, or that per-app attribution is universally impossible.
- **Backend plugin headers and frontend app identity are different seams.** In the deployed Grafana
 source, `DataSourceWithBackend` sets `X-Plugin-Id` from datasource plugin IDs and
 `X-Datasource-Uid` from datasource UIDs. `queryAnalytics.ts` instead takes the analytics `source`
 from frontend `data.request.app` and calls `reportMetaAnalytics` on query completion. See the
 [backend request builder](https://github.com/grafana/grafana/blob/1daf74a0ce11ca6c5555c6deea667a9ec5e10cc8/packages/grafana-runtime/src/utils/DataSourceWithBackend.ts#L242-L244)
 and [frontend analytics emitter](https://github.com/grafana/grafana/blob/1daf74a0ce11ca6c5555c6deea667a9ec5e10cc8/public/app/features/query/state/queryAnalytics.ts#L23-L48).
 The installed Logs Drilldown 2.6.0 source adds the source-tag header on resource reads, but its
 [ordinary query path](https://github.com/grafana/logs-drilldown/blob/e894c0eb6a6d3924b1cdba5aca4bcaccf51cab05/src/services/datasource.ts#L155-L179)
 delegates to `ds.query` without adding that header. Adding it to a controlled backend POST tests
 propagation, not the request shape or analytics emission of every real Logs Drilldown query.
- **A refreshed staff sample does not replace known-app proof.** Five separately guarded seven-day
 staff-stack probes on 2026-09-30 observed `dashboard`, `app`, `scenes` and `explore` across three
 active stacks; the other two returned no events. Nonempty, non-anonymous `userId` counts matched
 the observed source counts on those active stacks, proving field presence in this sample, not
 human identity or distinct people. Twenty recent scenes events on the controlled stack had no
 `panelPluginId`, `pluginId` or URL key. No sampled non-dashboard event had a nonempty `dashboardUid`
 that week; that bounded negative does not invalidate the older positive stale-dashboard evidence
 below. This discovery sample alone did not identify a known frontend Drilldown query. No per-app
 discriminator is accepted from the backend requests.
- **Known Logs Drilldown frontend queries can report generic `app`, not `scenes`.** On 2026-09-30,
 an isolated headless Chrome control loaded the genuine Logs Drilldown 2.6.0 UI on a staff stack,
 authenticated with an existing Admin service account. The page was logged in and titled Grafana
 Logs Drilldown. During 15:17:55-15:18:56 UTC it made 40 actual `/api/ds/query` POSTs; its own
 `/api/ma/events` batch contained 43 `data-request` events, all with `source="app"`, and returned
 HTTP 201. The captured event keys were `type`, `eventName`, `source`, `datasourceName`,
 `datasourceUid`, `datasourceType`, `dataSize`, `panelId`, `duration`, `totalQueries`, `cachedQueries`
 and `meta`, with no app-specific plugin ID or URL key. A subsequent usage-insights readback,
 guarded by `instance_type="grafana"` and that stack's exact `instance_id`, found 43 events with
 `source="app"` in the controlled window, no plugin ID or URL field, and empty dashboard UIDs.
 Request POST count and analytics-event count are different quantities, not a one-to-one contract.
 The machine-local evidence packet retains `browser-summary.json` and
 `guarded-browser-readback.json`; no raw identity or datasource UID is reproduced here.
- **That frontend control proves the known app, not human adoption or a working discriminator.**
 The principal was a service account, not an independently observed human Drilldown user. App
 identity is established by the controlled frontend page, not inferred from its datasource type;
 the ingested generic `app` value does not itself distinguish Logs from other apps. The source
 explanation above and the installed Logs
 [SceneApp construction](https://github.com/grafana/logs-drilldown/blob/e894c0eb6a6d3924b1cdba5aca4bcaccf51cab05/src/Components/LogExplorationPage.tsx#L11-L18)
 support the capture, but do not establish every app's runtime source. An earlier browser control
 blocked `/api/ma/events`, so that first run cannot prove actual analytics propagation or source
 absence. The successful second run resolves known-frontend transport proof; it does not retest
 the backend source-tag candidate, prove universal per-app impossibility, or measure human users.
 No working per-app discriminator was established for this tested UI and ingested schema.
- **A known-human sample still needs request-to-app correlation.** On 2026-10-01 a known human
 operator used Logs Drilldown, then Metrics Drilldown, then plain Explore on a staff stack. A
 guarded GET read for 06:45-07:10 UTC returned 211 `data-request` lines (limit 5,000), with this
 observed chronology. Times below are Loki line timestamps, not measured frontend execution times:

 | UTC line-time interval | source | datasourceType | Requests |
 | --- | --- | --- | ---: |
 | 06:57:09.313111-06:57:09.313139 | dashboard / app / scenes | prometheus | 1 / 3 / 3 |
 | 06:57:39.378593-06:57:49.322687 | app | wrapped-loki-ds | 117 |
 | 06:57:39.379147-06:57:49.322509 | app | grafana-knowledgegraph-datasource | 9 |
 | 06:58:09.331005-06:58:19.800027 | scenes / dashboard | prometheus | 66 / 5 |
 | 06:58:28.808948-06:58:48.549878 | explore | prometheus | 2 |
 | 06:58:48.549907-06:58:58.536559 | explore | loki | 5 |

 The exact LogQL was `{instance_type="grafana", instance_id="<current stack id>"}
 | logfmt | eventName="data-request"`, with `start=2026-10-01T06:45:00Z`,
 `end=2026-10-01T07:10:00Z`, `direction=forward`, `limit=5000`, through the guarded datasource
 proxy `query_range` GET. The placeholder redacts the actual stack guard, which was supplied on
 every request. Grouping all returned lines gives `app=129`, `scenes=69`, `dashboard=6`,
 `explore=7`. Of 205 non-dashboard lines, **zero** had a nonempty `dashboardUid`.

 Every line carried these field names: `cachedQueries`, `dashboardName`, `dashboardUid`,
 `datasourceName`, `datasourceType`, `datasourceUid`, `eventName`, `folderName`, `insight_logs`,
 `level`, `logger`, `msg`, `orgId`, `orgName`, `source`, `t`, `timestamp`, `tokenId`, `totalQueries`,
 `userId`, `username`. `duration` was present on 210 of 211 lines; `panelId` was present on all seven
 Explore lines and absent on the other 204. Thus `userId` presence is proven, without retaining
 its value or claiming distinct people. No line had a query-text, metric-name, service-name,
 plugin-ID or URL field with which to match the operator's exact requested content.

 Comparing the 117 wrapped-Loki `app` lines with the 69 Prometheus `scenes` lines, fields other
 than `datasourceType` whose value sets differed were `datasourceName`, `datasourceUid`, `duration`,
 `source`, `t`, `timestamp`, `totalQueries`. Only `source` is a plausible app discriminator:
 its sets were disjoint here (`app` versus `scenes`), but the other three early `app` Prometheus
 lines prevent treating backend type as a known-app mapping. Datasource name/UID identify the
 backend, not the app; duration and total query count overlapped; timestamps separate batches,
 not apps. Comparing those 117 lines with the five Loki Explore lines, differing fields were
 `datasourceName`, `datasourceUid`, `duration`, `panelId`, `source`, `t`, `timestamp`.
 `source` separated those groups (`app` versus `explore`); `panelId` presence also separated them
 on this sample, not as a universal app identifier. Datasource identities and timestamps were
 disjoint but are not app discriminators; duration overlapped.

 The middle and final bursts are consistent with the reported Logs-then-Metrics-then-Explore
 order, but there are earlier mixed events, only ingestion-side timestamps, and five Loki Explore
 events rather than a one-event-per-query control. **Exact A/B/C content attribution remains
 unproven.** This is one known-human sample on one stack, not an estate finding. `source` is a
 candidate separating the observed groups, not an accepted known-app discriminator until the
 human session's exact frontend requests are correlated independently. Do not identify apps by
 datasource type alone or promote this observation into collector classification.
- **Terminal step-0 research disposition (2026-10-12).** For GCI-0032.01 (Pillar J
 surface-breakdown discovery), the recorded probes above answer source presence and sample mix,
 confirm `userId` field presence, and show that the known Logs frontend can emit generic `app`.
 The five-stack refresh and the 211-event known-human sample support these bounded observations;
 neither turns datasource inference into per-app or human attribution. The 205 non-dashboard UID
 negatives in that human sample do not overturn the older stale-UID positive below. Discovery
 documentation is complete at this scope, using existing evidence only: exact human
 request-to-app correlation remains unproven, and no working per-app discriminator is accepted.
 This disposition adds no live probe, collector classification or distinct-human adoption claim.
- **Distinct people require a filtered `userId`, not request volume.** Nonempty, non-anonymous IDs
 occurred on four of five development and 41 of 50 sampled customer stacks. Aggregate distinct IDs
 inside Loki; do not put an identity or raw plugin-chosen `source` into a metric label.
- **Surface identity coverage is per surface.** One source carrying `userId` does not make another source
  identity-complete. The new bounded surface probe returned available results on one development and
  one customer-estate stack (24 guarded GET queries each); its classified request totals reconciled
  with the complete data-request count. Missing identity stays null in the per-stack view, and the
  estate view sums per-stack users rather than claiming distinct people across stacks.
- **A non-dashboard request can retain a dashboard UID.** Live `source="scenes"` events with a
 nonempty `dashboardUid` occurred in one development stack and eight sampled customer stacks, four
 and 94 events respectively. The field can reflect `getDashboardSrv().getCurrent()` after navigation.
 Classify the request by `source`, never by a nonempty dashboard UID. Upstream also suppresses panel
 editor requests with `editPanel` and omits `error` on Explore and correlations requests, so neither
 panel-editor volume nor those surfaces' error rate can be inferred from this event.

## Adaptive recommendations and rate cards

- **Adaptive Metrics needs `?verbose=true`.** The default recommendation payload has metric and rule
 shape but no before/after series counts. It looks complete and cannot support savings arithmetic.
- **Remediable means positive marginal reduction.** Sum before minus after for `add` and `update`.
 `keep` changes nothing and `remove` preserves or expands output. Unknown actions or missing count
 pairs make the total absent.
- **One recommendation per metric is an assumption to re-verify.** If duplicates appear, summing them
 can double-count the same series reduction.
- **A rate-card miss is `None`, never zero.** Missing dimensions and partially priced totals must stay
 visibly incomplete. Zero rates are rejected too: omit an unpriced/free dimension rather than letting
 a placeholder manufacture confident zero currency. Mixed currencies are rejected and series prices
 declare their per-1,000 unit. Metrics carries two bases: `base_rate_only` excludes DPM, while
 `dpm_aware` applies `max(active_series, total_dpm / included_dpm)` per stack. A DPM-aware card never
 falls back to the two-input base-series saving.
- **Adaptive Logs volume is residual and windowless.** It ranks pending work but cannot recover applied
 saving or support a monthly conversion. The applied drop rate already exists in
 `grafanacloud-usage` and belongs in a panel.

## Public dashboards and alert routing

- **Enumeration and events answer different questions.** Stack-local enumeration finds configured
 shares nobody opens; usage-insights finds public shares observed in use. Keep both.
- **Never store `accessToken`.** It is the live public URL.
- **An unrouted active alert rule inherits notification policy.** Report inherited routing explicitly,
 and require a named receiver before activating this platform's own rules.

## OnCall response metrics

- **Two OnCall metrics cover different populations, and mixing them is an order-of-magnitude error.**
 The alert-group counter spans every stack with OnCall provisioned; the response histogram spans only
 the stacks that report timing, which is far fewer. Any ratio must restrict its denominator with
 `and on(stack_id)`.
- **A missing histogram observation means no acknowledgement was recorded.** Say exactly that. It is not
 evidence that nobody looked, and the metric cannot prove intent.
- **The buckets top out at 3600s, so `histogram_quantile` saturates.** p90 and p99 both return exactly
 3600, meaning "at least an hour". Only p50 is a real number. Express the tail as a count above the top
 finite bucket instead.
- **`le` label values carry a decimal point.** `le="3600"` matches nothing and renders empty. Use
 `le="3600.0"`.

## Denominators

- **Measure a denominator over the same window as its numerator.** Read instantaneously, "stacks
 ingesting traces" can be a fraction of the 24h figure, because trace ingest is bursty. Using the
 instantaneous count once turned a real 10% adoption gap into an apparent 46% success.
- **A synthetic floor is not adoption.** Many stacks report exactly 2 series for a signal they do not
 use. Thresholding at `> 0` claims near-universal adoption of everything; threshold well above the
 floor.
- **The series denominator for your own footprint is the write stack, never the org.** Every series
 lands on one stack, so the org figure understates it by roughly the number of stacks in the org.
 Measure by querying the stack, not by counting what you sent.
- **Billing-side active-series metrics are an averaging window, not an instantaneous count.** They will
 disagree with a query against the stack. Never quote one as the other.

## Mimir, Loki and the emit path

- **Never emit through the OTLP gateway.** Routing your own telemetry through the org's gateway inflates
 their gateway request counts and corrupts any protocol-adoption measurement you then publish. Push
 natively: Mimir remote_write, Loki push.
- **The remote_write tenant is the stack's `hmInstancePromId`, not the stack id.** The stack id fails as
 a 401 rather than as anything resembling a configuration error. Loki's is `hlInstanceId`.
- **Loki stamps `detected_level=error` on any line without an explicit `level`.** A healthy scan then
 renders as hundreds of errors in Explore Logs. Set `level: info`.
- **Never use an instant PromQL query on a dashboard fed by a periodic collector.** Mimir's
 lookback-delta is 5 minutes and an hourly writer leaves a sample visible for 5 minutes in every 60.
 An instant query returns an empty frame while the same expression over a range returns every point.
 Use a range query with a `lastNotNull` reducer, plus a `reduce` transformation for bar charts.
- **An alert on a sparsely-written series needs `max_over_time`, and its window must exceed its own
 threshold.** Same root cause, one layer up: a bare instant selector evaluates empty, and a window
 shorter than the threshold makes the series vanish exactly when the rule should fire.
- **Alert on an AGE, not on a count.** A `count > 0` condition with a `for` clause never resets while
 new stacks keep appearing, so it eventually fires having never seen a real fault. The age of the
 oldest gap is the honest signal.
- **A gap is an absent series, never a zero.** A tier that cannot compute a metric must not emit it: a
 structural zero written hourly overwrites the real value published by a slower tier, and
 carry-forward cannot rescue it, because carry-forward correctly refuses to republish a series the live
 tier claims to own.
- **Append to the metric list before the cardinality guard and the push.** Appending after either means
 the series is neither checked nor written, and the only symptom is a metric that is quietly always
 absent.
- **Metric labels carry bounded dimensions only.** `stack`, `region`, fixed enums. Metric names,
 dashboard uids, user emails, rule names and version strings go to Loki or S3. A per-stack metric
 should carry at most one other label with a small closed enum: on a 271-stack estate a `{stack,kind}`
 metric with a ten-value enum is 2,710 series, not 271.
- **`snappy` and `protobuf` are not required dependencies.** The Prometheus write request and snappy
 block framing are both short enough to hand-roll, and a single uncompressed literal run is valid
 snappy.

## Loki retention and app-plugin routes

- **A reported global period that differs from a documented default is not override evidence.** The
  effective value is the contract. Confirm a per-stream override from `retention_stream`, not by
  comparing `retention_period` with documentation.
- **`/config/tenant/v1/limits` omits an empty `retention_stream` but always renders
  `retention_period`.** 2026-11-05 staff witness (robk, robknight, portina): exact 200, `retention_period:
  31d`, `max_query_lookback: 0s`, no `retention_stream` key. A readable default with no list is a
  measured "no stream rules"; streams no rule selects keep the tenant default. Without a readable
  default the omission stays unreadable.
- **Loki renders durations in Prometheus `model.Duration` notation.** Whole weeks and years fold
  (`14d` is `2w`, `365d` is `1y`, while `120d` stays `120d`); zero is `0s`.
  A parser accepting only `Nd`/`Nh` marks every `2w` rule's stack unreadable.
- **Billing `max_query_lookback` of `0` means unset**, which follows retention. Comparing it raw with
  `retention_period` flags every default stack as divergent (331 of 335 on a customer estate on
  2026-11-05, against 85 real candidates).
- **Grafana's `d` unit rescales**: 31 days renders as "4.43 week". Day-count columns use
  `suffix: d`.
- **An empty Databases Configuration request list means no self-serve request was returned.** It does
  not mean no override is in force: an engineering-applied override can exist without an app request.
  Keep the request and effective-limit views independent.
- **Do not use `/loki/api/v1/config/limits/applied`.** It is deprecated and needs a different scope.
  Read effective limits at `/config/tenant/v1/limits` with `hlInstanceId` and the existing
  `logs:read` org token. The path has no `/loki` prefix.
- **This effective-limits route is Loki-only.** Do not project it onto Mimir, Tempo or Pyroscope.
 Cross-signal explicit overrides are a separate control-plane surface and are outside this source.
- **Producing signals are backend observations.** The Coverage view uses a 24-hour peak of
 `grafanacloud_instance_active_series` and
 `grafanacloud_traces_instance_bytes_received_per_second` from `grafanacloud-usage`. Zero means the
 series was measured at zero; an absent series means unknown. A positive value does not prove a
 Grafana UI visit. The public definitions are in [Grafana invoice reconciliation](https://grafana.com/docs/grafana-cloud/platform/cost-management-and-billing/manage-invoices/understand-your-invoice/reconcile-invoices/)
 and [usage limits](https://grafana.com/docs/grafana-cloud/platform/pricing-and-usage/usage-limits/).
- **App-plugin proxy patterns are plugin-specific.** A resources route working for one plugin does
  not establish that it works for another. Discover a plugin's route by reading its settings module
  URL, fetching the module and named webpack chunks from the plugin CDN, then searching those chunks
  for `/api/plugins/` and `/api/datasources/proxy/` call sites. A 200 on the discovered route is the
  contract; a guessed sibling path is not.

## S3 and boto3

- **A missing object has two spellings, and neither is a missing bucket.** `GetObject` raises
 `NoSuchKey`; `HeadObject` for a missing key raises `404`. `NoSuchBucket` is a configuration failure
 and must not be read as absence. Classify by the `ClientError` code and HTTP status, never by message
 text: a provider or SDK change reshapes the prose and a missing object silently becomes an
 unreadable one.
- **Conditional writes are the lock's whole primitive.** `IfNoneMatch="*"` creates atomically and
 `IfMatch=<ETag>` replaces or deletes only that version. `412 PreconditionFailed` (and S3's `409
 ConditionalRequestConflict`) is the only "lost the race" signal; anything else is a backend failure,
 not contention.
- **Pass an ETag back exactly as S3 returned it, quotes included.** It is opaque; stripping quotes
 makes an `IfMatch` that never matches, and the lock then reads as constantly contended.
- **A streaming body has no size limit.** `ContentLength` is metadata, not a cap, and
 `StreamingBody.read()` will allocate the whole object. Read in chunks against an explicit bound;
 `collector/awsio.py` is the one place that does this.
- **The writer IAM policy needs delete on the lock prefix, not just put on scans and views.** Without
 `s3:DeleteObject` there, every run leaves its lock behind and the next run of that tier refuses to
 start, which reads as a scheduling bug and is an IAM one.
- **Prove the reader's scope with `simulate-principal-policy`, not by reading the JSON.** The dashboard
 datasource's credential must be denied on the scan and lock prefixes and allowed on views.
- **Never hardcode the bucket.** A task using a hardcoded default writes where its own role has no
 permission, and fails with an AccessDenied that reads like a broken policy.

## ECS, Fargate and EventBridge Scheduler

- **`ecs_parameters` has no `container_overrides`.** The AWS `EcsParameters` type does not support it,
 so a schedule cannot vary the tier. One task definition per tier is the consequence, not a
 preference.
- **Fargate `platform_version` 1.4.0 is a floor.** Injecting a single JSON key of a Secrets Manager
 secret needs it; 1.3.0 can only inject a whole secret. The grammar is `<secret-arn>:KEY::` and the
 unused trailing positions must still be present as colons, or ECS reads the whole string as a secret
 name.
- **A `deadline_seconds` must be strictly shorter than the tier's interval**, or a slow run overlaps the
 next and both write `latest.json`.
- **Three things are coupled to a tier's cadence.** Changing a schedule is not a cron edit: the
 deadline, the staleness alert threshold, and the carry-forward maximum age all move with it. The
 carry-forward age must stay longer than the alert threshold, so the alert fires before the panels
 blank rather than after.
- **A hand-run `aws ecs run-task` is untagged unless given `--propagate-tags TASK_DEFINITION`.**
 Scheduled runs are fine, because the schedule sets it. Distinguish them by `startedBy`.
- **EventBridge Scheduler schedules are taggable only via their schedule group.** A module using the
 shared `default` group leaves the schedules themselves untagged.

## Cost allocation

- **Only activated cost-allocation tag keys can be grouped by in Cost Explorer.** Every other tag on
 the resource is documentation. `aws ce get-tags` returns the keys that actually work; on a linked
 account `aws ce list-cost-allocation-tags` returns AccessDenied, because activation lives in the
 payer.
- **Cost allocation tags are not retroactive**, and there is roughly a day's lag before values appear.
 Tag before you want the data.
- **The AWS provider has no standalone tag resource for S3.** An adopted bucket can only be tagged out
 of band. Importing the bucket to fix that puts every scan and view in scope for `destroy`, which
 adoption exists to prevent. A secret, unlike a bucket, does have a standalone tag resource.
- **A first apply of standalone secret tags may error on one key while still applying it** - the
 provider's post-create read races the API's consistency. Check the live tags before believing it
 failed, then re-run.
- **`aws logs tag-resource` needs the log-group ARN with the trailing `:*` stripped.**

## The v2 dashboard schema

Target `dashboard.grafana.app/v2`, not classic and not `v2alpha1`, which has a different panel and query
shape. Read the schema at `/openapi/v3/apis/dashboard.grafana.app/v2` rather than inferring it.

- **The envelopes are not guessable, and getting one wrong renders the whole page as "plugin not
 found", not just the panel.**
 - query: `{"kind": "DataQuery", "group": "<plugin id>", "version": "v0", "datasource": {"name": "<uid>"}, "spec": {…}}`.
 `kind` is the literal string `DataQuery`, the plugin id goes in `group`, and the uid goes in
 `datasource.name` - not `uid`, and there is no `type`.
 - viz: `{"kind": "VizConfig", "group": "<panel type>", "version": "", "spec": {…}}`. Not
 `{"kind": "table"}`.
- **A dashboard link is the exception: it is FLAT, with no `kind`/`spec` wrapper.** Wrapping it by
 analogy with the other two is accepted by the API, which then drops the unknown keys and stores empty
 strings - you get header buttons pointing at `about:blank`. Required: `title`, `type`, `icon`,
 `tooltip`, `tags`, `asDropdown`, `targetBlank`, `includeVars`, `keepTime`. `tags` must be a list or it
 stores `null`, and `type` must be `"link"`, because `"dashboards"` ignores `url` and lists by tag.
- **An orphaned entry in `spec.elements` blanks the entire dashboard.** Validate that declared and
 placed elements match before publishing.
- **A `format: "table"` value column is named `Value #<refId>`**, so a `byName: "Value"` override
 silently matches nothing.
- **Forcing `query.kind: "prometheus"` on an Infinity-backed variable renders a 500.**
- **Read the dashboard back and assert the envelopes.** A test written from the implementation cannot
 catch the implementation being wrong about an external contract.

## Infinity

- **The deployed backend evaluates both sides of `and`.** Select nullable numeric
  comparisons with a conditional after the type check; an `and` guard can still raise an error.
- **Normalize UTC `+00:00` timestamps to `Z` before `$toMillis`.** The witnessed backend
  parses the offset form as date-only, but `Z` retains the time and fractional milliseconds.
  Keep the original displayed timestamp and existing age/skew limits.

- **A query needs `parser: "backend"` AND an explicit `columns` array AND a `root_selector`. All
 three.** Measured against a real view: all three gives rows; no `parser` key or
 `parser: "simple"` gives 200 with zero rows; no `root_selector` produces one malformed root row.
 Current Infinity versions can infer columns, but the inferred alphabetical schema loses explicit
 selection, types and stable display order.
- **Generate `columns` from the view rather than writing it out.** It is also what fixes display order,
 and a hand-written list goes stale the moment a pillar adds a column.
- **A legitimately empty view fails the whole dashboard build, not one panel**, because a column spec
 cannot be derived from no rows. Declare a fallback schema for any view where finding nothing is the
 good outcome. Only for those: leaving it off is what keeps "the tier has not run yet" a build failure
 rather than a silently blank page.
- **Column order is fixed by an `organize` transformation, not by the key names.** Infinity's backend
 parser alphabetises by the stripped display text, so a leading space in a key does not order the
 column - it only changes the key you must use to read the row.
- **Both AWS keys go in `secureJsonData`, as `awsAccessKey` and `awsSecretKey`.** Putting the id in
 `jsonData.aws.accessKey` yields `invalid/empty AWS access key` with HTTP 403.

## Grafana Assistant

- **The only working route is the plugin-resource proxy**:
 `https://<slug>.grafana.net/api/plugins/grafana-assistant-app/resources/<path>`. The region-level
 Assistant URL 401s and `/api/v1/...` on the stack 404s.
- **Usage endpoints take `start` and `end` in epoch MILLISECONDS.** `from`/`to` gives 400, ISO-8601
 gives 422, and **epoch seconds gives HTTP 200 with every value zero** - a silent wrong answer.
- **The response is a Grafana dataframe with parallel arrays**: `values[i]` belongs to `fields[i]`. A
 frame carrying only a `time` field means zero, not a set of zeros.
- **Every inventory figure is tenant-scoped, and the panels must say so.** A user-scoped skill or rule
 is invisible to every other identity including a full Admin, and `pagination.total` reads 0 for it.
 Say "tenant skills", never "skills".
- **Watcher agents, investigation inventory and user-scoped objects are product boundaries, not
 permission gaps.** `/api/v1/watcher-agents` 403s for a full Admin. A wider role fixes none of them.
- **A 403 from the plugin proxy can be transient.** Give the first call of each stack one re-attempt.
 401 and 404 should not be retried, because neither changes in three seconds.
- **The plugin API's window and the billing metrics' window are different**, a rolling 30 days against
 the current billing period. On the same stack and the same day they disagree by a wide margin. Never
 let a panel compare them, and never present one as the other.
- **Do not assume per-user AI tokens are lifetime counters.** Retained versioned producer evidence
 reviewed on 2026-10-13 describes `grafanacloud_ai_tokens_user_total_tokens` and stack token totals as
 current-month gauges. The 2026-10-15 aggregate customer witness supports the qualified, dated MTD
 model, with separately recorded BI/native observations and unverified rollover data withheld.
 Neither counter deltas nor a range maximum alone proves a complete calendar-month total. The
 backfill start does not prove when billing began. AI-active users are not automatically licensed seats.
- **Missing AI snapshots require a dashboard rebuild after first publication.** The builder renders
 explicit unavailable text when an optional AI view is absent; it never writes a synthetic empty view.
 Rebuild after the first accepted T2 publication to replace those text panels with snapshot queries.
 Access and transport errors remain fatal. Classify a `ClientError` by its code and HTTP status,
 never by message text; only `NoSuchKey` (or a HeadObject `404`) is absence, and `NoSuchBucket` is not.
 Do not treat every failed S3 read as absence.
- **`user_type="service"` is not proof of a service-account identity.** Live rows include human-shaped
 addresses. Present it as the service-token series category.
- **Self-managed usage folds into its connected Cloud stack.** The metrics carry no
 originating-instance label, so the datasource cannot split Cloud-native from self-managed use. That is
 not the same as self-managed use being zero, and unmatched ids are not an "external stack" count.
- **Message categorisation covers a minority of messages.** Every category figure needs an
 uncategorised remainder stated alongside it, and shares are of the categorised subset, not of total
 messages. The two sources can also disagree in both directions on the same stack, so clamp the
 remainder and show the disagreement rather than hiding it.

## Other data-plane endpoints

- **Tempo needs the `/tempo` path prefix.**
- **Fleet Management's basic-auth user is the stack id**, not a signal instance id.
- **`ListCollectors` returns a bare `{}` for a stack with no collectors**, not `{"collectors":[]}`.
 Read it with a defaulting accessor or a stack with nothing registered raises instead of counting zero.
- **`markedInactiveAt` alone understates dead Fleet registrations.** One live stack carried 26
 collectors with no `markedInactiveAt` whose `updatedAt` was eleven months old, and four of
 twenty-four sampled stacks had a newest `updatedAt` over ninety days. Recency of `updatedAt` is the
 stronger liveness test.
- **Fleet Management has no scrape-interval field.** Intervals exist only inside pipeline `contents`,
 as Alloy `scrape_interval = "15s"` or the OTel prometheus receiver's `scrape_interval: 15s`. An
 omitted Alloy `prometheus.scrape` interval is 60s; `pyroscope.scrape` also takes `scrape_interval`
 and adds no DPM, so match on the enclosing component, never on the attribute name alone. OTel pull
 receivers other than prometheus sample on `collection_interval`, whose default differs per receiver
 (10s for some), and an unwired receiver collects nothing.
- **`remotecfg_*` is NOT a Fleet Management sentinel.** Measured against `ListCollectors` ground truth
 it has recall 0.47 under both a has-collectors and a checked-in-recently definition: it misses more
 than half of the stacks genuinely using Fleet Management, and it fires on stacks with no
 registrations at all. What it actually tracks is Alloy scrape breadth - the k8s-monitoring chart
 ships an eleven-name `alloy_*` keep-list that excludes `remotecfg_*`, so its presence is a property
 of the metrics pipeline, not of the product. Fleet adoption comes from the API, never from a metric.
- **The Alertmanager's basic-auth user is `amInstanceId`**, which is its own instance id and matches no
 signal. `{amInstanceUrl}/alertmanager/api/v2/status` also returns the stack's RAW Alertmanager
 configuration in `config.original`, `http_config` included, so on a stack whose contact points live in
 Alertmanager it can carry webhook URLs and tokens. Never store, log or emit that body.
- **The Loki ruler answers 404 `no rule groups found` when a stack has no rules.** That is an empty
 inventory, not a permission failure. `{hlInstanceUrl}/prometheus/api/v1/rules` returns 200 with an
 empty group list for the same stack, so prefer it and read the 404 as zero.
- **`{prom}/api/prom/api/v1/alerts` returns firing instances with their full customer label sets.**
 Unbounded and identity-bearing. Count them; never carry them into a metric label.
- **Mimir's ruler config API is not at `config/v1/rules` on Grafana Cloud** - that 404s. Rule state is
 `{prom}/api/prom/api/v1/rules`.
- **The Adaptive Metrics plugin resource proxy returns 500 for EVERY path, so it can never settle a
 route question.** Measured on two independent stacks with a service-account token: every
 `/api/plugins/grafana-adaptive-metrics-app/resources/...` path answered
 `500 plugin.requestFailureError` - including a deliberately nonsensical control path AND the config
 path that answers 200 on the Mimir host. `/api/plugins/grafana-adaptive-metrics-app/settings`
 answers 200, so the plugin is installed and enabled. The 500 is the proxy failing uniformly, not a
 missing route, and it is the same behaviour already recorded for Adaptive Logs frontend resource
 paths. Always include a control path that cannot exist: without one this reads as a specific
 endpoint being absent.
- **Adaptive Traces is fully measurable from `grafanacloud-usage` with no credential.** Eight
 `..._adaptivetraces_*` series cover bytes received and dropped, spans and traces sampled per policy,
 global sampling and discards. Measured on one estate: two stacks of 270 report it at all, and on
 those two it drops 63 per cent of the trace bytes it receives. Never divide dropped bytes by the
 ESTATE trace total and call it an estate saving - the enabled population is the denominator and it
 must be stated. Discarded spans and sampled-out spans are different things and must not be summed.
- **The Adaptive Traces `policy` label is identity-bearing and semi-unbounded.** Its value is shaped
 `<instance-id>.<human-authored name>/<uuid>`, so it carries customer text and a uuid. It is a view
 column, never a metric label.
- **Adaptive Traces defines exactly ONE plugin role, `admin`,** bundling `config:write`,
 `policies:write`, `policies:delete` and `recommendations:apply` with the reads. There is no
 read-only role to assign. Cherry-pick the read actions into your own custom role and never assign
 the bundle. Adaptive Metrics by contrast ships granular reader roles per resource.
- **Adaptive Metrics is SEGMENT-aware and the collector does not know it.** `/aggregations/rules/segments`
 lists segments, each carrying an id, a name and a PromQL selector, and both `/aggregations/rules` and
 `/aggregations/recommendations` accept `?segment=<id>`. A stack with a segment has rules scoped to a
 selector rather than applying estate-wide, so summing its recommendations as if they were global
 misstates the saving. `/aggregations/rules/segments/<id>` is NOT a route - only the list and the query
 parameter are.
- **An org access-policy scope and a stack plugin RBAC action are different mechanisms, and the Adaptive
 Metrics surface uses both.** Rules, recommendations, segments and config are on the Mimir host and
 answer to the org token. Exemptions are served by the plugin backend and gated by the stack action
 `grafana-adaptive-metrics-app.exemptions:read`, so the org scope `adaptive-metrics-exemptions:read`
 reaches nothing however many paths you try - over forty 404, including on a stack with 316 applied
 rules, `auto_apply` on and a live segment. A scope name existing is not evidence of a route: the scope
 namespace mirrors resource families whether or not a public host route exists. Enumerate the real
 gates with `GET /api/access-control/roles?includeHidden=true` and filter for `plugins:`.
- **The plugin resource proxy can be broken stack-wide, not path-wide.** On one stack every
 `/api/plugins/<id>/resources/...` path returned `500 plugin.requestFailureError` for BOTH the Adaptive
 Metrics and Adaptive Logs apps, including `/resources/health` and the bare `/resources/`. A 500 on a
 path you invented therefore proves nothing about that path. Probe `/resources/health` first: if that
 500s, the proxy is down on that stack and no route conclusion can be drawn from it.
- **Adaptive Metrics config is `/aggregations/recommendations/config`.** `/aggregations/config` 404s,
 and no `/aggregations` exemptions path has answered 200 across eight tried variants.
- **Pyroscope's Connect-RPC returns 400 without a time range.**
- **Usage-insights `instance_type` has five values**: `alerts`, `grafana`, `logs`, `metrics`, `traces`.
 No `graphite`, no `profiles`.
- **A usage-insights endpoint can answer 200 to a labels call and then return zero streams** from
 `query_range` for the same credential. It needs a stack service-account token through the datasource
 proxy, not an org token.
- **`grafanacloud_grafana_instance_custom_datasource_count` has a floor of ONE, not zero**, and on the
 150 of 274 stacks sitting at that floor the single datasource is the auto-provisioned
 knowledge-graph one. `> 0` therefore claims universal adoption of nothing; threshold at `> 1`. The
 metric also equals `sum(datasourceCnts.values())` from the gcom inventory exactly, on every stack,
 so it is a lossier projection of a payload the collector already fetches - gcom carries the
 per-TYPE breakdown the billing datasource does not expose at all.
- **`grafana-knowledgegraph-datasource` is auto-provisioned everywhere.** Counted, it is the
 most-adopted plugin in the estate and means nothing. Exclude it from any adoption count.
- **Datasource type names are discovered vendor vocabulary, not a fixed metric enum.** Publish the
 stack/type/count mapping and per-type ranking as S3 views. Mimir may carry the scalar distinct-type
 count, never one labelled series per discovered vendor type or per stack.
- **Synthetic Monitoring rejects an org-realm token and 500s even from an Admin service account.**
- **Synthetic list bodies can exceed the ordinary guarded GET cap.** The opt-in Synthetic
 reader alone selects `MAX_SYNTHETIC_BYTES` (32 MiB) for its existing GET `/api/datasources`,
 `/api/datasources/proxy/uid/<validated-uid>/sm/check/list` and
 `/api/datasources/proxy/uid/<validated-uid>/sm/probe/list`. Every other guarded GET,
 including datasource discovery without the Synthetic body profile, retains
 `MAX_GUARDED_BYTES` (2 MiB). No route, query, uid validation, scope, credential or
 publication-floor change follows. An over-cap body remains `transport_error`, unavailable,
 never measured zero or proven datasource absence; dependent last-good views stay preserved.
 Two process-wide slots bound all larger-profile reads across hosts and client instances,
 including reads whose callers timed out. A worker holds its slot through transport and
 the final body copy; waiting for a slot consumes the same caller deadline. With eight
 `probe_all` workers, at most two can be reading above 2 MiB at once, not eight. The maximum
 in-flight response payload is `2 * (33,554,432 + 1) = 67,108,866` bytes (64 MiB plus two
 overflow sentinels). Conservatively counting a simultaneous bytearray-to-bytes copy and
 a 64 KiB read chunk for each slot gives `2 * (2 * 33,554,432 + 1 + 65,536) = 134,348,802`
 raw buffer-content bytes. Neither figure is peak RSS or a general collector memory bound:
 allocator slack, TLS/socket buffers, completed response bodies, JSON decoding and parsed
 objects retained by the eight probe workers are additional. Slots fence live transport,
 not parsed-object lifetimes or hard termination; never infer deployed memory usage from them.
- **`POST /api/v1/rule/backtest` returns HTTP 400 and is not worth pursuing.** To prove an alert fires,
 evaluate the live rule's own expression over a window where the fault really happened. That is
 stronger evidence than a synthetic backtest, because the fault window is real.

## Signal label inventory (Mimir, Loki, Tempo, Pyroscope)

The org CAP reads label names and values on all four signal databases with the same HTTP basic pattern
the collector already uses for cardinality: `<per-signal instance id>:<CAP>`, the username taken from
`dataplane.AUTH_FIELD`.

- **A widened access-policy scope reaches the signal databases MINUTES after the control plane, and the
 gap answers 401.** The access-policy API reflects a new scope immediately, so reading the policy back
 confirms only that the edit landed - not that the data plane will honour it. During the lag every
 affected signal answers
 `401 {"status":"error","error":"authentication error: invalid scope requested"}`, which reads exactly
 like a permanently wrong scope. Measured once: 401 within the first half hour of the policy update,
 200 on the same token, stack and username 46 minutes after it. **An existing token DOES pick up a
 scope added after it was minted - do not re-mint, and above all do not widen a scope further to chase
 the 401.** Wait, retry, and confirm with the same token against a broader-policy control before
 concluding anything.
- **One org-realm CAP reads all four signal databases across every region.** Verified on a live estate
 spanning eight Mimir regions: Mimir, Loki, Tempo and Pyroscope each answered 200 in all of them under
 a single region-`us` policy. The region hint in the token payload does not constrain the data plane.
- **A metric covered by an Adaptive Metrics rule answers HTTP 422 to a bare selector.** The body
 names the aggregated labels and says to use an aggregation function. Measured on two live stacks
 against a metric whose `collector_id`, `instance` and `job` labels were aggregated away. A panel or
 collector using the bare selector therefore errors on exactly the stacks that adopted the cost
 lever hardest. Wrap any selector that might be aggregated in `count(...)` or `sum(...)`.
- **`metrics:read` covers the whole Prometheus query API**, not only the cardinality endpoint.
 `label/<name>/values`, `series` and `query` all answer 200 under it.
- **`hmInstancePromUrl` carries no `/api/prom` suffix.** Every Mimir path is
 `{hmInstancePromUrl}/api/prom/api/v1/...`. Omitting it is a 404, which reads as a missing endpoint
 rather than a path bug.
- **Mimir's label-values endpoint defaults to the whole retention window.** Unbounded and 30d agree; a
 24h window can return a third fewer names, because a name that received nothing recently is still in
 retention. With no explicit `start`/`end` an asset inventory reports decommissioned technology as
 currently observed, and the answer looks entirely plausible. Loki's default is a short recent window
 rather than full retention, so the two databases disagree on what "no window" means. Pass the window
 explicitly on every call to every signal.
- **Pyroscope wants epoch MILLISECONDS** in `start`/`end` on
 `querier.v1.QuerierService/LabelValues`, and returns 400 without them.
- **Tempo tag values are objects, not strings**: `{"tagValues":[{"type":"string","value":"cart"}]}`.
 The scoped tag list is `/api/v2/search/tags`; values are `/api/v2/search/tag/<tag>/values` and the tag
 name is fully qualified, for example `resource.service.name`.
- **A signal with no data answers 200 with an empty list.** That is a measured absence and a real
 adoption finding. It is not a permission problem and must not be retried as one.
- **Named service inventory is unbounded and its size varies by three orders of magnitude.** Across six
 sampled stacks on one day, distinct Loki `service_name` values ranged from 2 to 2,721. A view keyed on
 service name needs a top-N bound, and a metric label on service name is never viable.
- **Distinct metric names per stack is the largest response on this path** and the only one worth
 sizing. Bound it with both `limit` and the window, and never carry the name list itself into a metric.
- **Four label reads per stack complete in roughly one to four seconds**, so the whole estate at the
 collector's existing concurrency is a couple of minutes. This belongs in a daily tier, not a fast one.
- **`target_info` is NOT a sentinel for OpenTelemetry instrumentation.** Measured on a 270-stack
 estate it is present on 231 stacks, and on 190 of those the ONLY series is a single per-stack
 synthetic health-check canary whose `job` and `service_name` are equal. Genuine OTel SDK resources
 were 19 stacks; every OTLP-protocol application instrumentation including eBPF and a Micrometer OTLP
 registry reached 26. The metric overstates by roughly nine times. What it actually means is 'an
 OTLP-to-Prometheus conversion has happened here at least once', and in practice that is dominated by
 synthetic probes, collector self-telemetry, and Collector infra receivers (postgres, hostmetrics,
 prometheus, ECS, k8s) that contain no SDK at all. The honest name-only sentinels are the HTTP semconv
 counters, which measured zero false positives.
- **`jvm_memory_used_bytes` is not an OTel sentinel** - eight of its stacks were Micrometer or JMX
 Prometheus exporters. It is a fine sentinel for a JVM, and a wrong one for instrumentation flavour.
- **A sparse sentinel flaps under an instant query.** A canary writing every few minutes was measured
 present on 40 stacks at one instant and 188 five minutes later, against 190 over an hour. Evaluate
 every sentinel-presence check over a range window of at least ten minutes; an hour is safer.
- **Metric labels in a customer estate can carry PII, and this platform must never widen it.** One live
 estate had an agent CLI exporting `user_email` as a metric label - per-person identity in Mimir
 labels at unbounded cardinality. Reading such a series is unavoidable when sweeping label values;
 carrying it into a published view, a log line or a metric label is not. Treat any label that could
 name a person as unpublishable, and report the finding to the estate owner rather than storing it.
- **A first-token metric-name prefix is not a technology.** `node`, `go`, `http`, `container`,
 `process`, `cluster` and `rest` are generic and classify confidently wrong. Match one unambiguous
 sentinel metric name per technology instead, and publish the unmatched share alongside every
 classification: a curated registry always lags the estate, and a panel that hides the remainder claims
 a completeness it does not have.

## Label inventory policy and stability traps

Config is not an evaluator/input schema extension: the policy mapping goes directly to
composition/evaluation, budget seconds to the existing source slice, and the static-name
allowlist to pre-minimization classification. Raising a deadline never enlarges body
caps, kills surviving daemon reads or proves peak process memory. The feature is default
off; shared opt-outs are not replaced by an estate list.

A route witness is not a shipping-extension claim. Base Mimir reads only head cardinality
names; no invented per-label series denominator or metric value shapes. Loki/Tempo/profile
samples remain bounded and can be partial below caps. Unsupported/missing inputs stay
absent, not measured zeros. Only S3 holds minimized names/counts/closed non-PII shapes;
never raw values, PII shapes, Loki/events/metrics/stdout/`--out`/errors. Applied self-serve
limits require a WRITE scope and remain unapproved; unreadable Tempo overrides stay parked.

`just verify-labelling-stability` only reads supplied local observation, scan, stopped-task,
schedule and measured-memory files. An exit-zero task or an asserted privacy bit is not
sufficient. It validates the frozen minimized input schema itself, and refuses absent
memory, missing artifacts, incomparable scores and less than 48 hours of consecutive
natural daily observations. This is schema/outcome evidence, not proof of raw-value absence
in every downstream sink or a universal memory bound. Exact artifact contract and
caller-chosen score-change tolerance: /Users/rob/repos/grafana-cloud-org-insights/RUNBOOK.md.

### D-LBL12: label inventory must not stop unrelated T2 publication

The owner decision on 2026-10-07 follows a dev T2 refusal at 17 of 20 measured label
stack-signals under the shared 10% failure ceiling. `scan.py` now uses its named
`LABEL_INVENTORY_FLOOR = 0.80` only for label inventory health. Exact 16/20 passes
(the binary floating-point complement of 0.80 must not reject that boundary); 15/20
is partial and 0/20 unavailable. Deadline and missing-input signals are unavailable,
not measured empty; accepted bounded partial reads still do not establish completeness.

Below-floor label inventory is excluded before composition and omitted from the new
saved owner envelope. Its source and provenance remain unhealthy, but it is not a
whole-T2 publication blocker: healthy unrelated inputs, views and telemetry still
publish. Last-good labelling views and historical accepted scan objects remain
untouched. The latest owner scan advances with unavailable provenance and no label
payload; it is not permission to read the previous owner input back into T2 or to
make downstream tiers report the failed input as fresh. All other source floors,
primary coverage and limited-run refusals are unchanged.

Assistant credential-gap state is a gather-time S3 side write, before the common
publication guard. Checking only blocking source failures there is insufficient:
non-blocking label failure can admit a healthy Assistant input from a limited run
or a run with primary coverage refusal. Apply those refusals before entering the
real gap-state update, or a later exit 2 can claim all writes were refused after
subset observations already changed estate-wide state. Limited dry-runs may still
compute the gap merge with `dry_run=True`, but never persist it.

The scan-owned gather wrapper observes returned classified stack-signal records,
left-joined to live scannable inventory. It reports/logs unavailable counts by fixed
signal and closed reason class only. Its `error_count` counts those unavailable
observations, not internally caught exceptions: the source exposes no exception list,
and zero unavailable observations cannot prove zero internal errors. Never echo a
register, label/attribute name, raw value, HTTP body or exception text into this report.
No source implementation, route, scope, bounds or default-off policy changed.

## Labelling route witnesses - 2026-10-07

GCI-0119.03 (Mimir labelling witness), GCI-0119.04 (Loki series/index witness),
GCI-0119.05 (Loki limits witness) and GCI-0119.06 (Tempo names/overrides witness):
these are staff route/auth/schema observations, not implementation or whole-estate findings.
Every names, cardinality, Loki series/index and Loki limits witness queried **robknight,
portina, portinapushtests, rkaidev and robk**. Root status complements establish exact
statuses where earlier probe summaries said only 2xx. No customer identifiers or raw values
are reproduced. No D-LBL11 policy change, scope addition or credential remint occurred;
there is no new policy object ID to record. Root-only READ-scope additions still require
fresh policy witness and readback; WRITE scopes are outside that allowance. D-LBL1
minimization/retention and witness-first exact-route fences remain unchanged.

### Mimir: bounded cardinality, not a complete value inventory

GET `/api/prom/api/v1/cardinality/label_names` and
`/api/prom/api/v1/cardinality/label_values` returned exact 200 for both staff Admin
positive controls and deployed org reader on all five. Names returned respectively
500, 421, 0, 52 and 500 rows. Selected `__name__` was actually witnessed on each
nonempty stack before the values read; portinapushtests was measured empty (zero
names, zero label rows, zero total series), not a failed selection. Values responses
had numeric series totals and per-label cardinality objects, not a flat string list.
Use `label_names[]`, selector and limit deliberately. At-limit names on robknight and
robk are bounded results, not exhaustive lists. Current upstream describes ingester
cardinality, `inmemory`/`active` count methods and possible query-result caching;
request limits constrain returned items, not necessarily backend work. Older docs'
500 maximum and later removal of that maximum are version-dependent, not a reason
to enlarge this witnessed bound. No retention-wide or time-window completeness follows.
Reference: https://grafana.com/docs/mimir/latest/references/http-api/.
Evidence: /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C1/root-status-scope.json
and /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C1-docs.json.

### Loki: one-hour service-name selection only

GET `/loki/api/v1/series`, `/loki/api/v1/index/stats` and
`/loki/api/v1/index/volume` returned exact 200 for Admin and deployed reader on all
five. The witness used a one-hour `service_name` matcher, not every stream. Series
returned label-set objects; stats returned numeric streams/chunks/entries/bytes;
volume returned a Prometheus-style vector. Reader series rows were respectively
286, 81, 0, 0 and 258 (portina Admin returned 80: no equality guarantee across reads).
Volume limit 20 was reached on robknight, portina and robk; the other two returned
zero rows. Index stats are approximate and exclude ingesters. None of this establishes
whole-stack or whole-estate ingest, exhaustive stream coverage or log-line permission
for the collector. Empty results measure only the selected window/matcher.
Reference: https://grafana.com/docs/loki/latest/reference/loki-http-api/.
Evidence: /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C2/root-status-scope.json
and /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C2-docs.log.

### Loki labels and label values omit `data` on an empty tenant

`/loki/api/v1/labels` and `/loki/api/v1/label/<name>/values` return HTTP 200 with the exact body
`{"status":"success"}` (no `data` key) for a tenant with no data, while `/series` still carries
`"data": []`. Only that exact body is a complete empty result; any extra key, other status, other
missing-data shape or non-200 stays unavailable. The empty logs signal is `unknown`/`partial`/`truncated`,
which the scan floor counts as available. Do not generalise this to other routes or signals.

### Loki limits: choose legacy effective tenant YAML, reject write-scoped applied

GET `/loki/api/v1/config/limits/applied` and `/config/tenant/v1/limits` both returned
Admin 200 on all five, **YAML even with Accept: application/json**. Applied uses
application/yaml; legacy tenant uses text/plain. Applied reader returned 401
`invalid_scope` on every stack. Official Cloud self-serve docs require logs WRITE:
this is outside D-LBL11 READ-only authority, so applied stays unapproved for collector
use and no scope was added. Legacy tenant reader returned exact 200 on all five;
choose that already-readable route, with no `/loki` prefix.

Tenant YAML exposes `otlp_config` as a mapping (one `resource_attributes` key),
`discover_service_name` as a 13-item list, and `discover_log_levels` and
`volume_enabled` as booleans (true in this witness). Applied exposed an OTLP mapping
with one key on robknight and empty mappings on the other four. Missing
`allow_structured_metadata` and `max_label_names_per_series` are **unknown**, never
inferred defaults. The original witness's local PyYAML analysis was not product
OTLP-subtree support or permission to add YAML features. D-LOKI23 below grants the
bounded three-field extension separately.
Reference: https://grafana.com/docs/grafana-cloud/send-data/logs/config-self-serve-api/.
Evidence: /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C3/root-status-scope.json,
/Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C3/tenant-reader-status.json
and /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C3-docs.log.

### D-LOKI23: bounded OTLP promotions, unknown Drilldown prerequisites

GCI-0119.11 (Loki OTLP index labels and Drilldown prerequisites) uses the root's
2026-10-12 **robk** exact-200 GET `/config/tenant/v1/limits` witness. The reduced
YAML contains `otlp_config.resource_attributes.attributes_config`, with an
`action: index_label` mapping and an indentless list of 21 attribute names,
including `k8s.pod.name` and `service.instance.id`; `discover_service_name` is an
indentless 13-name list and `discover_log_levels` is boolean true. Evidence:
/Users/rob/repos/grafana-cloud-org-insights/codex/loop23-evidence/telemetry/loki-approved-fields.yaml
and /Users/rob/repos/grafana-cloud-org-insights/codex/loop23-evidence/telemetry/loki-witness.json.
The names are configuration keys, not observed log values or traffic evidence.

The stdlib parser now accepts only bounded block mappings/sequences, empty `{}`
and `[]`, quoted/bare scalars and exact boolean literals for these three fields,
beside existing retention parsing. It rejects duplicate keys, anchors, aliases,
tags, multiline/flow constructs, unsupported OTLP subtrees and malformed shapes.
The ceiling is 2 MiB, 4096 YAML lines, depth 6, 256 items per collection and 4096
UTF-8 bytes per configuration name/regex; tighter caller response limits still
apply. A limits read reserves an existing Loki value-read slot. Only the exact
legacy route with live Loki coordinates and exact HTTP 200 is admitted; no applied
route, scope/role/policy/credential change or new default/version assumption.

Catalogue version 5 verifies the existing L7/L9 policies from the current official
OTLP and Drilldown docs, without extending the frozen numeric input schema. L7
reduces only explicit first-match `index_label` promotion of the two discouraged
OTLP names to a numeric positive lower bound. A preceding regex makes that target
unknown; regexes are never executed, subsequent demotions do not override a known
first match, and missing/default-only/safe mappings never manufacture a zero or
an exhaustive effective index-label set. Config names, discovery names, regexes
and raw bodies remain transient, absent from retention output, private input
registers, findings, metric labels, diagnostics and exporter output.

L9 needs all four prerequisites to pass: nonempty `discover_service_name`, true
`discover_log_levels`, true `volume_enabled` and true `allow_structured_metadata`.
The last two are deliberately outside this three-field parser grant. Therefore
the source emits unavailable `drilldown_missing`, and evaluation reports
`not_evaluated/missing_input`, not `route_parked`, zero or pass. It does not certify
Drilldown readiness. Both rules are now applicable to coverage; unknown inputs
can withhold scores through the existing floor. Other parked policies stay parked.

Sources: https://grafana.com/docs/loki/latest/send-data/otel/ and
https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/troubleshooting/.
Retained source passages:
/Users/rob/repos/grafana-cloud-org-insights/codex/loop23-evidence/telemetry/otlp-docs.md
and /Users/rob/repos/grafana-cloud-org-insights/codex/loop23-evidence/telemetry/drilldown-docs.md.
The rulebook's L7/L9 meaning is unchanged; qualitative published guidance retains
its existing policy threshold provenance. No ratios, overrides, measured totals,
customer enablement or live collector/deployment proof follow from this extension.

### Tempo: names readable, overrides parked

The daily signal-inventory service-name route
`/tempo/api/v2/search/tag/resource.service.name/values` can return a typed string
entry with its empty `value` omitted. Repeated exact-200 dev witnesses on
2026-10-14 returned 53 entries, including one `{"type":"string"}`. Tempo's
proto3 `TagValue.value` and default `jsonpb.Marshaler` omit empty string scalars;
this entry is valid, not a failed response. Accept this narrowly witnessed
representation without inventing a named service. Explicit null or non-string
values, missing values without `type:"string"`, and malformed envelopes remain
unavailable. This changes no route, scope, retry or publication floor. The
existing 10% failure ceiling already tolerates one unavailable stack among 300;
one among six exceeds it.
Upstream contract: https://github.com/grafana/tempo/blob/15157608fc54c5b9c6fa0872d7b9b0d832747941/pkg/tempopb/tempo.proto
and https://github.com/grafana/tempo/blob/15157608fc54c5b9c6fa0872d7b9b0d832747941/modules/frontend/combiner/common.go.

GET `/tempo/api/v2/search/tag/name/values` returned exact Admin and deployed-reader
200 on all five, with typed string objects. The 24-hour witness requested limit 500
and returned respectively 500, 7, 0, 49 and 500; robknight and robk were at limit.
Below-limit counts (including zero) do not prove completeness. The documented
1,000,000-byte default query cap was not live-config verified; byte/block caps can
limit results, and no pagination/completeness proof was established. Name reads
remain approved with those limitations, not an exhaustive intrinsic vocabulary.

On robk, user overrides GET `/tempo/api/overrides?scope=merged` returned deployed-reader
404. Root's tenant-specific effective GET `/tempo/status/overrides/{staff_tenant}`
returned Admin and reader 404. The placeholder avoids retaining a tenant identifier.
Overrides are unreadable/parked, not empty: infer no missing fields or default limits,
and exclude override-dependent rules from applicable weight. Earlier probe JSON parsing
failed on the 404 body; that failure is not an empty successful override schema.
References: https://grafana.com/docs/tempo/latest/api_docs/ and
https://grafana.com/docs/tempo/latest/operations/manage-advanced-systems/user-configurable-overrides/.
Evidence: /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C4/root-status-scope.json,
/Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C4/effective-overrides-status.json,
/Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C4/probe.log
and /Users/rob/repos/grafana-cloud-org-insights/codex/loop14-evidence/C4-docs.log.

## D-VOL20 / D-RULE20 wiring traps

- Loki GET `/loki/api/v1/index/volume` supplies a bounded `service_name` vector,
  top100 over 86400 seconds. A successful response, including one below the limit,
  provides no measured total/completeness marker. `total_bytes` / `other_bytes`
  remain null; never subtract from query-work stats or sum the vector as estate
  ingest. Complete means valid bounded response, not exhaustive inventory. Empty
  rows prove no returned producers for this matcher/window, not zero total bytes.
- Raw service values belong only to private hydration and S3
  `loki_volume_top_services`. The scanner strips them from `--out` and excludes
  that view before deriving Loki findings. They never become metric labels,
  errors or stdout. Dashboard tables explain unknown total/remainder and bounds.
- Count-only `rule_inventory` reads exact GETs: Mimir `/api/prom/api/v1/rules`
  and `/api/prom/api/v1/alerts`; Loki `/prometheus/api/v1/rules`; Alertmanager
  `/alertmanager/api/v2/alerts` and `/alertmanager/api/v2/silences` with fresh
  `amInstanceUrl` / `amInstanceId`. No status/config fallback. Names, expressions,
  labels, annotations, receivers and silence matchers are discarded at parse.
  Successful peers retain counts when a subroute is unavailable; null is not zero.
- Both default-off T2 inputs require exact 200 and retain the shared 10% failure
  ceiling, with each rule subroute checked separately. Only label inventory has
  D-LBL12's non-blocking floor. Empty fresh inventory is unknown and must fence
  gather side writes as well as final publication. Limited non-dry-run refusal,
  own-input non-revival and existing body/deadline bounds are unchanged. No
  scope/credential or customer consent change follows.

## Writing about any of this

- **Never put a measured figure in always-on prose** - a banner, a panel description that is really an
 assertion, a sentence in a README. It goes stale silently and is then quoted. State the rule and
 point at the panel that measures it.
- **Name the command, not the number.** Estate counts move day to day.
- **A view can legitimately be a whole table rather than a finding set.** A table of 4,964 rows with a
 `Flag` column marking the two that matter is not 4,964 findings. Filter deliberately, and do not
 filter twice.

## Bounded label risk source

The 2026-09-30 owner decision supersedes the older key-only/unpublishable-values instruction
above for this one source: classify values in process, retain full classified matches only in the
approved S3 risk view and private scan hydration. Do not republish them through generic Loki
findings, error diagnostics or stdout. Latest views overwrite normally; 90 days is the module
default of configurable `scan_retention_days`, not a fixed erasure deadline. See the canonical
[current/noncurrent retention contract](configuration.md#schedules-and-retention) for targeted
prefixes, publication-age resets and asynchronous expiry. Deployment access, encryption and
retention controls are a separate prerequisite, not proof supplied by a cardinality guard.

Native Pyroscope LabelNames AND LabelValues use `names` arrays; a successful `{}` is empty.
Send `application/json; allow-utf8-labelnames=true` in Accept or non-legacy key names can
silently disappear. Both request timestamps are integer milliseconds. Only those two POST
paths are allowed; GET-only transport and other RPC helpers are unchanged. Loki and native
Pyroscope ignore the guessed `limit` field. Mimir warnings mark truncation. Tempo intrinsics
are virtual vocabulary and must not count as measured attributes; preserve resource/span scope.
Unknown server completeness stays partial even for an empty successful result.

## Collector HTTP wall-time fences

`urllib`'s socket timeout does not bound DNS and is renewed across socket operations.
`ReadOnlyClient` now fences each complete attempt (host pacing/queue, DNS, TCP/TLS,
headers and body) with `collector.netbound`. Each attempt gets at most the configured
HTTP timeout, clamped to the tier's remaining budget. Retries/backoff still consume
the tier budget; with no tier deadline the finite attempt/backoff limits bound the
whole call. Guarded GET remains a single attempt. The two approved label-risk POST
reads use the same helper after their unchanged method/path/body validation.

This is a **caller wait bound, not hard termination**. Python cannot interrupt a
running stdlib resolver/HTTP operation. The fixed, process-wide pool has at most 32
daemon workers, including survivors, with at most 32 admitted operations in total;
there is no replacement worker or new thread per timed-out request. A surviving
GET retains its per-host concurrency slot until its transport exits. Once all workers
are stuck, new callers time out during admission rather than leaking more threads.
Queued work is cancelled on abandonment; running work can still complete a read
later. Survivors can retain request credentials and transient response bytes in
process memory until they finish or the process exits. Daemon shutdown does not wait
for them, and no hard cleanup/termination guarantee is made. Slow-drip normal/label
responses can also survive the caller fence; guarded sockets and direct label-risk sockets
additionally enforce the remaining read budget. This helper must not be used to disguise a live write
as cancellable. The general client remains GET-only.

These fences cover the shared GET client and label-risk native reads, not legacy
sources bypassing that client: `dataplane._connect_rpc` still uses direct `urlopen`
for Fleet list reads, and the no-client `usage_insights._query` probe seam does too.
Those paths require a separately owned call-site change before claiming every
collector HTTP path has the same wall-time fence.

Follow-up transport repair supersedes the two uncovered-source exceptions immediately
above: `dataplane._connect_rpc` and the no-client `usage_insights._query` seam now
fence their complete existing transport (open, body read and JSON decode) with the
same `bounded_call` and their existing timeout. Their path/instance-id guards,
request payloads and HTTP-error semantics are unchanged. In particular, this does
not tighten or newly approve the legacy substring-based Connect-RPC path guard;
that guard is not a template for new POST permissions. Source discovery found no
other direct HTTP transports outside these helpers, the GET client and label-risk
transport. Loki/Mimir publishing transports remain outside this source-call repair.
The fixed-pool survivor, credential-memory and no-hard-termination caveats above
apply equally to these legacy transports. Stalled DNS and stalled body reads were
exercised locally; dedicated stalled TCP/TLS handshake probes were not exercised.

The later Connect-RPC hardening supersedes the historical substring-guard description above:
`dataplane._connect_rpc` now permits only the three exact read routes declared in
`CONNECT_RPC_READ_ROUTES`, over HTTPS with no userinfo, query, fragment or encoded path. Its
shared HTTPS opener refuses redirects and preserves their HTTP status without forwarding credentials.
This is separate from label-risk's two-path native read-POST exception; it grants no new POST route.
