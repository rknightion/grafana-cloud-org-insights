---
kind: guide
reader: operator
---

# Getting started

The quickest useful live diagnostic is a dry-run T1 scan against your own org. It makes read-only
source calls, validates the Mimir and Loki payloads locally, and prints a bounded completion record.
It publishes nothing. Start with the synthetic dashboard build below if no live reads have been
authorised.

## What the first run tells you

The dry run discovers the live stack inventory. Once all tiers and their inputs have published,
[twelve dashboards](dashboards.md) separate configured state, signal production and recorded human
activity. A dry-run inventory alone does not measure use. Usage insights sees dashboard opens and
panel requests over a rolling window; it cannot see a non-dashboard page visit without a request or identify
individual apps inside the `scenes` bucket. Check each dashboard's population and input age before
using its numbers.

## Requirements

- Python 3.15 (the CI and container version) and `uv` for a local checkout, or a container runtime.
  `just setup` installs the locked dependencies for local use.
- A Grafana Cloud access policy token with the **org realm** and the read scopes in `collector.config.READER_SCOPES`. [Credentials and permissions](credentials.md) lists them and what each one reaches.
- Your numeric org id.

## A dry-run scan

```bash
export GCINSIGHT_READ_TOKEN=...   # access policy token, org realm
export GCINSIGHT_ORG_ID=...       # the org to scan

./scan.py --tier t1 --dry-run     # inventory, org identities and Fleet; no publication
```

You do not need a write stack, publishing endpoints or tenant ids for this diagnostic. Without an
S3 bucket, T1 leaves inputs from S3 unavailable. To include them, set `GCINSIGHT_S3_BUCKET` and
supply AWS read access. Dry-run suppresses writes, not reads.

## Other local diagnostics

These tiers can require S3 and per-stack SSM reader credentials. Set `GCINSIGHT_WRITE_STACK` if you
want T2 to read capability adoption or AI billing. Without it, those reads are unavailable and T2
can exit below its coverage floor. You still do not need Mimir or Loki publishing endpoints.

```bash
export GCINSIGHT_WRITE_STACK=...        # used by T2 org-usage reads
export GCINSIGHT_S3_BUCKET=...
export GCINSIGHT_STACK_TOKEN_PREFIX=/gcinsight/stack-token   # per-stack reader tokens in SSM

./scan.py --tier t2 --limit 6 --dry-run # bounded diagnostic; publishing a subset is refused
./scan.py --tier t3 --dry-run
./scan.py --tier t4 --dry-run           # diff gathers from S3, not Grafana source APIs
./scan.py --tier t2 --stack <slug> --dry-run # one-stack diagnostic
```

`GCINSIGHT_WRITE_TOKEN` publishes, and falls back to the read token when unset, so a single-credential interactive run works. A real deployment sets both, and the write token's realm should be the write stack alone.

Production and manual publishing require the write settings in [Configuration](configuration.md)
and use deployed ECS task definitions. See [Running scans](operations.md). Do not remove
`--dry-run` from a local command to publish.

The opt-in provisioner (daily by module default) uses a third org-realm token carrying only `stacks:read` and `stack-service-accounts:write`. The collector never receives it. Deployment cadence overrides may differ; see the
[operator timetable](https://github.com/rknightion/grafana-cloud-org-insights/blob/main/RUNBOOK.md#scheduled-jobs)
for module-default times and UTC timezone.

T1 rejects `--stack` and `--limit` with exit `2`, even with `--dry-run`. If you used either flag
with T1, remove it or use a T2 or T3 dry run for a stack-local diagnostic. T2 and T3 exit `1` and
refuse publication when a `--stack` slug is absent from fresh inventory; check the slug and retry.
A limited run cannot publish: a partial sweep published as a full one looks like an estate that shrank.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | fine |
| `1` | empty fresh estate, unknown T2 or T3 stack slug, or coverage below the publication floor |
| `2` | configuration, unsupported T1 filter, unsafe publication or lock-backend failure |
| `3` | the scan gathered everything but could not publish |
| `4` | lock collision - another scan holds the lock |

All `collector.config` configuration errors, including missing credentials, missing deployment
identifiers and invalid policy values, produce one stderr diagnostic and exit `2` before source,
metadata or publication calls. Unexpected exceptions are not configuration refusals: they retain
their traceback and non-`2` exit.

`3` is separate on purpose. "The estate is unreachable" and "we cannot write to the target stack" need different responses. `4` is not a failed scan; see [Running scans](operations.md).

## Build the dashboards without deploying anything

The dashboard builder needs published views, because Infinity's backend parser needs an explicit column spec - an empty one returns HTTP 500 for the whole panel. It reads views from S3, or from a local directory. Composing them from the committed synthetic fixture is the quickest way to see what a dashboard looks like before anything is provisioned.

```bash
./bin/make_local_views.py --out /tmp/gcinsight-views # keep generated views outside tracked files
export GCINSIGHT_VIEWS_DIR=/tmp/gcinsight-views
export GCINSIGHT_S3_BUCKET=gcinsight-test-bucket # synthetic URL placeholder only
uv run --locked python bin/dashboards.py --out /tmp/gcinsight-dashboards --ds-uid fixture-infinity
```

That local path is also how the test suite runs. It writes JSON offline; it does not render a Grafana
page. Do not publish the placeholder build. Live publication is a separate authorised write using
real published views, a configured Infinity datasource, `GCINSIGHT_WRITE_STACK_URL`,
`GCINSIGHT_WRITE_STACK_ID` and a short-lived `GCINSIGHT_GRAFANA_TOKEN`.

## Tests

```bash
just setup
just check
```

No AWS credentials, no network, no live estate. `testdata/` holds a synthetic estate and `tests/fixtures/` a synthetic scan.

## Next

- [Architecture](architecture.md) - how the tiers compose, and why a missing input withholds output rather than publishing zero.
- [Configuration](configuration.md) - runtime variables, consumer identity, the optional rate card, and the optional Firehose log path.
- [Deployment](deployment.md) - Terraform, the signed image, and digest pinning.
