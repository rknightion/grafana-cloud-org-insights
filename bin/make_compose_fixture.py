#!/usr/bin/env -S uv run --locked python
"""Export compose inputs from deployment S3 scans for later anonymisation.

`tests/test_hydrate.py::ViewInputsAreDerivedNotAssumed` re-derives the per-view input dependency table
by composing every subset of the optional inputs. A live input set is useful when a new branch has no
synthetic coverage yet, but it must never overwrite the committed synthetic fixture.

Trimmed to a sample of stacks so the fixture stays a sensible size, but the sample is chosen to keep
every dependency observable: stacks are only useful here if they appear in the dataplane and detail
maps too, so the sample is drawn from the intersection.

    ./bin/make_compose_fixture.py --output /tmp/compose-inputs-live.json [--stacks N]

The output can contain stack slugs, users, tenant ids and other deployment identifiers. Anonymise it
before deliberately replacing `tests/fixtures/compose_inputs.json`; the exporter refuses that path.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from collections.abc import Mapping

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from collector.emit import s3 as s3emit

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMMITTED_FIXTURE = ROOT / "tests" / "fixtures" / "compose_inputs.json"


def output_path(raw: str) -> pathlib.Path:
    """Resolve an explicit export path and protect the committed synthetic fixture."""
    path = pathlib.Path(raw).expanduser().resolve()
    if path == COMMITTED_FIXTURE.resolve():
        raise ValueError(
            "refusing to overwrite tests/fixtures/compose_inputs.json with live identifiers; "
            "export elsewhere and anonymise it first"
        )
    return path


def fetch(tier: str) -> dict:
    uri = f"s3://{s3emit.BUCKET}/scans/{tier}/latest.json"
    proc = subprocess.run(
        ["aws", "s3", "cp", uri, "-", "--region", s3emit.REGION, "--only-show-errors"],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(f"cannot read {uri}: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def add_synthetic_irm() -> int:
    """Offline, minimized schema projection only; never reads deployment scans."""
    original = COMMITTED_FIXTURE.read_text()
    payload = json.loads(original)
    active = [s for s in payload["stacks"] if s.get("status") != "paused"]
    projection = {
        str(stack["slug"]): {"available": True, "integration_count": index % 3}
        for index, stack in enumerate(active)
    }
    if "irm_integrations" in payload:
        if payload["irm_integrations"] != projection:
            raise ValueError("existing IRM fixture differs from the synthetic projection")
        return 0
    # Append only our top-level field; preserve all existing values and formatting.
    end = original.rfind("}")
    field = json.dumps({"irm_integrations": projection}, indent=1)[2:-2]
    COMMITTED_FIXTURE.write_text(original[:end].rstrip() + ",\n" + field + "\n" + original[end:])
    return 0


def add_synthetic_faro() -> int:
    """Append only count/type projection, preserving every upstream field and byte format."""
    original = COMMITTED_FIXTURE.read_text()
    payload = json.loads(original)
    projection = {
        str(stack["slug"]): {
            "available": True,
            "app_count": index % 3,
            "app_types": {"web": index % 3, "mobile": 0, "unknown": 0},
        }
        for index, stack in enumerate(s for s in payload["stacks"] if s.get("status") != "paused")
    }
    if "faro_apps" in payload:
        if payload["faro_apps"] != projection:
            raise ValueError("existing Faro fixture differs from the synthetic projection")
        return 0
    end = original.rfind("}")
    field = json.dumps({"faro_apps": projection}, indent=1)[2:-2]
    COMMITTED_FIXTURE.write_text(original[:end].rstrip() + ",\n" + field + "\n" + original[end:])
    return 0


def add_synthetic_ml() -> int:
    """Append only minimized ML counts; preserve existing values and formatting."""
    original = COMMITTED_FIXTURE.read_text()
    payload = json.loads(original)
    projection = {
        str(stack["slug"]): {"available": True, "job_count": index % 3}
        for index, stack in enumerate(s for s in payload["stacks"] if s.get("status") != "paused")
    }
    if "ml_jobs" in payload:
        if payload["ml_jobs"] != projection:
            raise ValueError("existing ML fixture differs from the synthetic projection")
        return 0
    end = original.rfind("}")
    field = json.dumps({"ml_jobs": projection}, indent=1)[2:-2]
    COMMITTED_FIXTURE.write_text(original[:end].rstrip() + ",\n" + field + "\n" + original[end:])
    return 0


def add_synthetic_cloud() -> int:
    """Append only minimized AWS counts; preserve existing values and formatting."""
    original = COMMITTED_FIXTURE.read_text()
    payload = json.loads(original)
    projection = {
        str(stack["slug"]): {"available": True, "account_count": index % 3}
        for index, stack in enumerate(s for s in payload["stacks"] if s.get("status") != "paused")
    }
    if "cloud_accounts" in payload:
        if payload["cloud_accounts"] != projection:
            raise ValueError("existing CSP fixture differs from the synthetic projection")
        return 0
    end = original.rfind("}")
    field = json.dumps({"cloud_accounts": projection}, indent=1)[2:-2]
    COMMITTED_FIXTURE.write_text(original[:end].rstrip() + ",\n" + field + "\n" + original[end:])
    return 0


def add_synthetic_pdc() -> int:
    """Append only minimized attributed policy counts; preserve upstream bytes."""
    original = COMMITTED_FIXTURE.read_text()
    payload = json.loads(original)
    projection = {
        str(stack["slug"]): {"available": True, "network_count": index % 3}
        for index, stack in enumerate(s for s in payload["stacks"] if s.get("status") != "paused")
    }
    if "pdc_networks" in payload:
        if payload["pdc_networks"] != projection:
            raise ValueError("existing PDC fixture differs from the synthetic projection")
        return 0
    end = original.rfind("}")
    field = json.dumps({"pdc_networks": projection}, indent=1)[2:-2]
    COMMITTED_FIXTURE.write_text(original[:end].rstrip() + ",\n" + field + "\n" + original[end:])
    return 0


def add_synthetic_reports() -> int:
    """Append only minimized report counts; preserve all pre-existing bytes."""
    original = COMMITTED_FIXTURE.read_text()
    payload = json.loads(original)
    projection = {
        str(stack["slug"]): {"available": True, "report_count": index % 3}
        for index, stack in enumerate(s for s in payload["stacks"] if s.get("status") != "paused")
    }
    if "reports_inventory" in payload:
        if payload["reports_inventory"] != projection:
            raise ValueError("existing reports fixture differs from the synthetic projection")
        return 0
    end = original.rfind("}")
    field = json.dumps({"reports_inventory": projection}, indent=1)[2:-2]
    COMMITTED_FIXTURE.write_text(original[:end].rstrip() + ",\n" + field + "\n" + original[end:])
    return 0


def add_synthetic_label_scores() -> int:
    """Offline: give several stacks DIFFERENT published labelling scores and applicable weights.

    Every envelope is a deep copy of the committed ideal `stack158` one with an invented numeric
    change, so maturity and value dependency derivation can tell labelling inputs apart. Never reads
    deployment scans. Idempotent: an existing identical projection is left untouched.
    """
    import copy

    original = COMMITTED_FIXTURE.read_text()
    payload = json.loads(original)
    inventory = payload["label_inventory"]
    base = inventory["stack158"]

    def fail_profiles(env):
        sample = env["signals"]["profiles"]["inputs"]["distinct_values"]["samples"][0]
        sample["value"], sample["population"] = 50000, 100000

    def full_metrics(env):
        inputs = env["signals"]["metrics"]["inputs"]
        inputs["metric_series"] = copy.deepcopy(inputs["distinct_values"])

    recipes = {
        # traces 100 at weight 8, profiles about 72.7 at weight 11.
        "stack177": (fail_profiles,),
        # metrics about 57.1 at weight 14, traces 100 at 8, profiles 100 at 11.
        "stack001b": (full_metrics,),
        # all three scored: metrics about 57.1 at 14, traces 100 at 8, profiles about 72.7 at 11.
        "stack019": (full_metrics, fail_profiles),
        # The median ranked stack and its neighbour, so a labelling score moves the estate median.
        "stack036": (),
        "stack072": (fail_profiles,),
    }
    added = {}
    for slug, steps in recipes.items():
        env = copy.deepcopy(base)
        for step in steps:
            step(env)
        added[slug] = env
    if all(inventory.get(slug) == env for slug, env in added.items()):
        return 0
    marker = '"label_inventory": '
    start = original.index(marker) + len(marker)
    _, end = json.JSONDecoder().raw_decode(original, start)
    merged = {**inventory, **added}
    block = json.dumps(merged, indent=1).replace("\n", "\n ")
    COMMITTED_FIXTURE.write_text(original[:start] + block + original[end:])
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stacks", type=int, default=40)
    ap.add_argument(
        "--synthetic-reports",
        action="store_true",
        help="add only synthetic minimized report counts, offline",
    )
    ap.add_argument(
        "--synthetic-pdc",
        action="store_true",
        help="add only synthetic minimized PDC policy counts, offline",
    )
    ap.add_argument(
        "--synthetic-cloud",
        action="store_true",
        help="add only synthetic minimized AWS account counts, offline",
    )
    ap.add_argument(
        "--synthetic-ml",
        action="store_true",
        help="add only synthetic minimized ML counts, offline",
    )
    ap.add_argument(
        "--synthetic-faro",
        action="store_true",
        help="add only synthetic minimized Faro counts, offline",
    )
    ap.add_argument(
        "--synthetic-irm",
        action="store_true",
        help="add only synthetic minimized IRM counts to the committed fixture, offline",
    )
    ap.add_argument(
        "--synthetic-label-scores",
        action="store_true",
        help="add only synthetic labelling envelopes with differing scores, offline",
    )
    ap.add_argument("--output", help="export path outside the committed synthetic fixture")
    args = ap.parse_args(argv)
    if args.synthetic_label_scores:
        if args.output:
            ap.error("--synthetic-label-scores cannot be combined with --output")
        return add_synthetic_label_scores()
    if args.synthetic_reports:
        if (
            args.output
            or args.synthetic_pdc
            or args.synthetic_cloud
            or args.synthetic_ml
            or args.synthetic_faro
            or args.synthetic_irm
        ):
            ap.error("--synthetic-reports cannot be combined with other export modes")
        return add_synthetic_reports()
    if args.synthetic_pdc:
        if (
            args.output
            or args.synthetic_cloud
            or args.synthetic_ml
            or args.synthetic_faro
            or args.synthetic_irm
        ):
            ap.error("--synthetic-pdc cannot be combined with other export modes")
        return add_synthetic_pdc()
    if args.synthetic_cloud:
        if args.output or args.synthetic_ml or args.synthetic_faro or args.synthetic_irm:
            ap.error("--synthetic-cloud cannot be combined with other export modes")
        return add_synthetic_cloud()
    if args.synthetic_ml:
        if args.output or args.synthetic_faro or args.synthetic_irm:
            ap.error("--synthetic-ml cannot be combined with other export modes")
        return add_synthetic_ml()
    if args.synthetic_faro:
        if args.output or args.synthetic_irm:
            ap.error("--synthetic-faro cannot be combined with --output or --synthetic-irm")
        return add_synthetic_faro()
    if args.synthetic_irm:
        if args.output:
            ap.error("--synthetic-irm cannot be combined with --output")
        return add_synthetic_irm()
    if not args.output:
        ap.error("--output is required for live exports")
    try:
        out = output_path(args.output)
    except ValueError as exc:
        ap.error(str(exc))

    t1, t2, t3 = fetch("t1"), fetch("t2"), fetch("t3")
    dataplane = t3["data"]["dataplane"]
    detail = t2["data"]["stack_detail"]
    policies = t1["data"]["access_policies"]
    # Pillar I. T2 gathers it alongside `stack_detail`, so a T2 scan predating PLAN 17E has no such key
    # and the derivation test then cannot exercise the `assistant` dependency at all. Empty rather than
    # absent so the fixture still loads; the test's own subset loop reports the dependency as unproven.
    assistant = t2["data"].get("assistant") or {}
    # Pillar J, same shape and the same caveat: a T2 scan predating it has no such key, and without one
    # the derivation test cannot exercise the `insights` dependency at all.
    insights = t2["data"].get("insights") or {}
    # Stage 19's two S3-only views. Keep empty mappings when the owning T2 has not published them yet;
    # the dependency harness can still distinguish an input-present empty view from an absent view.
    dashboard_inventory = t2["data"].get("dashboard_inventory") or {}
    datasource_query_cost = t2["data"].get("datasource_query_cost") or {}
    loki_config = t2["data"].get("loki_config") or {}
    # Pillar E's Fleet Management half, moved to T1 (PLAN 18.15). Same caveat as the two above: a T1 scan
    # predating the move has no such key, and the derivation test then cannot exercise the dependency.
    fleet = t1["data"].get("fleet") or {}
    # Stage 19's org-membership input is org-scoped. Keep the complete T1 payload: filtering it by the
    # sampled stack slugs would silently destroy the membership population the fixture must compose.
    raw_org_members = t1["data"].get("org_members")
    org_members = dict(raw_org_members) if isinstance(raw_org_members, Mapping) else {}

    # Only stacks present in BOTH optional maps can demonstrate a dependency on either, so the sample
    # comes from the intersection first, topped up with the rest to keep the inventory-only pillars
    # exercised over a mixed population.
    both = [
        s for s in t3["data"]["stacks"] if str(s["slug"]) in dataplane and str(s["slug"]) in detail
    ]
    rest = [s for s in t3["data"]["stacks"] if s not in both]
    stacks = both[: args.stacks] + rest[: max(0, args.stacks // 4)]
    slugs = {str(s["slug"]) for s in stacks}

    payload = {
        "_note": "LIVE export from bin/make_compose_fixture.py; anonymise before committing",
        "stacks": stacks,
        "scanned": len(stacks),
        "scannable": len(stacks),
        "dataplane": {k: v for k, v in dataplane.items() if k in slugs},
        "stack_detail": {k: v for k, v in detail.items() if k in slugs},
        "assistant": {k: v for k, v in assistant.items() if k in slugs},
        "insights": {k: v for k, v in insights.items() if k in slugs},
        "dashboard_inventory": {k: v for k, v in dashboard_inventory.items() if k in slugs},
        "datasource_query_cost": {k: v for k, v in datasource_query_cost.items() if k in slugs},
        "loki_config": {k: v for k, v in loki_config.items() if k in slugs},
        "fleet": {k: v for k, v in fleet.items() if k in slugs},
        "org_members": org_members,
        # Policies are org-scoped rather than per-stack, so they are kept whole but capped.
        "access_policies": policies[:120],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, default=str))
    print(
        f"wrote {out}  -  {len(stacks)} stacks, {len(payload['dataplane'])} dataplane, "
        f"{len(payload['stack_detail'])} detail, {len(payload['assistant'])} assistant, "
        f"{len(payload['insights'])} insights, "
        f"{len(payload['dashboard_inventory'])} dashboard inventories, "
        f"{len(payload['datasource_query_cost'])} datasource-cost records, "
        f"{len(payload['org_members'].get('members', []))} org members, "
        f"{len(payload['access_policies'])} policies"
    )
    if not payload["org_members"]:
        print(
            "WARNING: no `org_members` payload in scans/t1/latest.json  -  the org-membership "
            "dependency cannot be re-derived from this fixture",
            file=sys.stderr,
        )
    if not payload["insights"]:
        print(
            "WARNING: no `insights` payload in scans/t2/latest.json  -  the Pillar J dependency in "
            "VIEW_INPUTS cannot be re-derived from this fixture",
            file=sys.stderr,
        )
    if not payload["assistant"]:
        print(
            "WARNING: no `assistant` payload in scans/t2/latest.json  -  the Pillar I dependency in "
            "hydrate.VIEW_INPUTS will NOT be guarded by the derivation test. Run a full T2 first."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
