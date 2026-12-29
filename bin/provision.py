#!/usr/bin/env -S uv run --locked python
"""Provision and reconcile the per-stack read-only reader (PLAN 17D).

    ./bin/provision.py --dry-run          # what it would do, no writes anywhere
    ./bin/provision.py                    # reconcile the whole estate
    ./bin/provision.py --stack stack039   # one stack, for debugging

Decision logic lives in `collector/provision.py`; this file is the I/O and the ordering.

## The credential

`GCINSIGHT_PROVISION_TOKEN` - access policy `gcinsight-provisioner`, with scopes **exactly**
`stacks:read` + `stack-service-accounts:write`. Verified 2026-08-20: it can list the estate, list and
create service accounts and mint their tokens, and it is **401 on `/v1/accesspolicies`**  -  a leak cannot
escalate itself to a broader credential. It is deliberately NOT the collector's credential; the
collector reads SSM and never holds this token.

`stack-service-accounts:write` is the narrowest scope that exists  -  there is no `:create`  -  so this
token could in principle delete every service account on 273 stacks, including the organisation's own
`Observability Service Account(DO NOT MODIFY OR DELETE!)`. Two controls, not one:

1. **`_delete_sa` refuses any id this process did not itself create.** The ledger is authoritative, not
   a name pattern. `tests/test_provision_io.py` asserts the refusal.
2. **Pruning needs no gcom delete at all**  -  a deleted stack takes its service accounts with it, so
   removal is an SSM parameter delete. Steady-state gcom write surface is create-only.

## Why this does not use `ReadOnlyClient`

`collector/httpclient.ReadOnlyClient` **refuses any non-GET method by construction**
(`MethodNotAllowed`, SPEC §8)  -  that is a load-bearing property of the collector and is not weakened to
suit this script. The provisioner carries its own client, so the one component in this project that can
write to gcom is the one file whose whole purpose is provisioning. It shares the same 6 req/s pacing
(`config.HOST_RATE_LIMITS`) through a single bucket for reads AND writes, because gcom's limit is per
credential and two buckets would double the intended rate.

## Ordering, and why it is this order

The role must be correct BEFORE a token is minted, or we store a credential that 403s on everything.
The transient Admin identity is deleted LAST, because it is the only identity that can undo the role -
a teardown that removes it first leaves an orphaned role nothing can delete. That is not hypothetical:
it happened during the 17D spike and needed a fresh Admin service account to recover.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from collector import (
    awsio,
    identity,
)
from collector import provision as pr
from collector.httpclient import (
    MAX_ERROR_BYTES,
    RateLimiter,
    ReadOnlyClient,
    open_https,
    read_capped,
)
from collector.sources.stack_catalog import validated_base_url

GCOM = "https://grafana.com/api"
SSM_REGION = os.environ.get("GCINSIGHT_SSM_REGION", "eu-west-1")


class SsmStoreUnreadable(RuntimeError):
    """The credential store's contents are unknown, so reconciliation must stop.

    A successful empty response is a valid bootstrap state. A failed or malformed paginated read is
    not: treating either one as `{}` makes every healthy stack look as if it needs a new token and also
    gives pruning an incomplete view of the parameters it owns.
    """


class Ledger:
    """Every object this run created, recorded BEFORE the next call is made.

    Name matching is not a substitute. During the 17D spike a teardown that matched on a name substring
    deleted the wrong service account and orphaned a custom role; the ledger is what makes cleanup and
    the delete-refusal check exact.
    """

    def __init__(self) -> None:
        self.admin_sas: dict[str, int] = {}  # slug -> sa id
        self.created_sas: set[tuple[str, int]] = set()

    def record_admin(self, slug: str, sa_id: int) -> None:
        self.admin_sas[slug] = sa_id
        self.created_sas.add((slug, sa_id))

    def record_sa(self, slug: str, sa_id: int) -> None:
        self.created_sas.add((slug, sa_id))

    def created_here(self, slug: str, sa_id: int) -> bool:
        return (slug, sa_id) in self.created_sas


class Gcom:
    """Reads and writes against gcom, on ONE 6 req/s bucket (the limit is per credential).

    Not `ReadOnlyClient`: that class refuses non-GET by construction and keeping it that way is worth
    more than the code reuse.
    """

    def __init__(self, token: str, dry_run: bool, rate: float = 6.0) -> None:
        self._t = token
        self.dry_run = dry_run
        self._limiter = RateLimiter(rate)
        self.reads = 0
        self.writes = 0

    def _call(self, method: str, path: str, body: dict | None = None) -> tuple[int, Any]:
        self._limiter.acquire()
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(f"{GCOM}{path}", data=data, method=method)
        req.add_header("Authorization", f"Bearer {self._t}")
        if data:
            req.add_header("Content-Type", "application/json")
        try:
            with open_https(req, timeout=45) as r:
                raw = read_capped(r)
                try:
                    return r.status, json.loads(raw)
                except ValueError:
                    return r.status, None
        except urllib.error.HTTPError as e:
            raw = e.read(MAX_ERROR_BYTES)
            retry = e.headers.get("Retry-After")
            if e.code == 429 and retry:
                # gcom answers 429 with Retry-After: 8-10. Obeying it beats guessing.
                time.sleep(float(retry) + 1)
                return self._call(method, path, body)
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw[:200].decode(errors="replace")
        except Exception as exc:  # noqa: BLE001
            return 0, f"{type(exc).__name__}: {exc}"

    def get(self, path: str) -> tuple[int, Any]:
        self.reads += 1
        return self._call("GET", path)

    def _write(self, method: str, path: str, body: dict | None = None) -> tuple[int, Any]:
        if self.dry_run:
            shown = {k: v for k, v in (body or {}).items()}
            print(f"    DRY-RUN {method} {path} {json.dumps(shown)[:130]}")
            # Mirror the real API: service-account creation answers 201, token creation 200. A stub that
            # returns one status for every POST made the token branch look like a failure in dry runs.
            status = 200 if (method != "POST" or path.endswith("/tokens")) else 201
            return status, {
                "id": 0,
                "uid": "dry-run",
                "key": "dry-run",
                "role": "None",
                "name": "dry-run",
            }
        self.writes += 1
        return self._call(method, path, body)

    def post(self, path: str, body: dict) -> tuple[int, Any]:
        return self._write("POST", path, body)

    def patch(self, path: str, body: dict) -> tuple[int, Any]:
        return self._write("PATCH", path, body)

    def put(self, path: str, body: dict) -> tuple[int, Any]:
        return self._write("PUT", path, body)

    def delete(self, path: str) -> tuple[int, Any]:
        return self._write("DELETE", path)


class Stack:
    """Calls against one stack's own Grafana API, with a stack-local token."""

    def __init__(self, base_url: str, token: str, dry_run: bool) -> None:
        # The inventory URL is authoritative. A slug is not a hostname contract: custom domains and
        # historical stack names make `https://<slug>.grafana.net` a plausible route to the wrong host.
        if not isinstance(base_url, str) or not base_url.startswith("https://"):
            raise ValueError(f"stack inventory returned an unusable URL: {base_url!r}")
        self._inventory_url = base_url
        self.base = base_url.rstrip("/")
        self._t = token
        self.dry_run = dry_run

    NOT_INSPECTED = 0

    def _call(self, method: str, path: str, body: dict | None = None) -> tuple[int, Any]:
        if self.dry_run and self._t == "dry-run" and method == "GET":
            # A dry run has no real Admin token, so stack-side state genuinely CANNOT be read. Say so
            # with a distinct status rather than reporting a 401 that looks like a broken credential.
            return self.NOT_INSPECTED, None
        if self.dry_run and method != "GET":
            print(f"    DRY-RUN {method} {self.base}{path} {json.dumps(body or {})[:130]}")
            return 200, {"uid": "dry-run", "permissions": [], "message": "dry-run"}
        base, _ = validated_base_url({"url": self._inventory_url})
        if base is None:
            return 0, "stack inventory returned an unusable URL"
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(f"{base}{path}", data=data, method=method)
        req.add_header("Authorization", f"Bearer {self._t}")
        if data:
            req.add_header("Content-Type", "application/json")
        try:
            with open_https(req, timeout=45) as r:
                raw = read_capped(r)
                try:
                    return r.status, json.loads(raw)
                except ValueError:
                    return r.status, None
        except urllib.error.HTTPError as e:
            raw = e.read(MAX_ERROR_BYTES)
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw[:200].decode(errors="replace")
        except Exception as exc:  # noqa: BLE001
            return 0, f"{type(exc).__name__}: {exc}"

    def get_synthetic_datasources(self) -> tuple[int, Any]:
        """Privilege-bearing discovery: validated inventory origin, one bounded nonredirecting GET.

        Keep legacy provisioning writes separate. No foreign response may choose a query grant.
        """
        base, _ = validated_base_url({"url": self._inventory_url})
        if base is None:
            return 400, None
        if self.dry_run and self._t == "dry-run":
            return self.NOT_INSPECTED, None
        response = ReadOnlyClient(timeout=45).get(
            base + "/api/datasources", bearer=self._t, guarded=True
        )
        return response.status, response.json() if response.status == 200 else None

    get = lambda self, path: self._call("GET", path)
    post = lambda self, path, body: self._call("POST", path, body)
    put = lambda self, path, body: self._call("PUT", path, body)
    patch = lambda self, path, body: self._call("PATCH", path, body)
    delete = lambda self, path: self._call("DELETE", path)


def ssm_load_all() -> dict[str, dict[str, Any]]:
    """Every stored credential, by slug, in ONE paginated sweep.

    Deliberately not a `GetParameter` per stack: a per-stack request would cost 269 round trips, where
    `GetParametersByPath` returns 10 per page and the whole estate is ~27 requests through one client.

    A parameter whose value will not parse remains present as an invalid-record sentinel. That is the
    state a half-finished write leaves behind: the stack needs a re-mint, while pruning must still know
    that the parameter exists.
    """
    out: dict[str, dict[str, Any]] = {}
    try:
        parameters = awsio.get_parameters_by_path(
            pr.SSM_PREFIX, region=SSM_REGION, recursive=True, with_decryption=True
        )
    except awsio.AwsError as exc:
        raise SsmStoreUnreadable(str(exc)) from exc
    for param in parameters:
        slug = str(param.get("Name", "")).rsplit("/", 1)[-1]
        try:
            out[slug] = json.loads(param.get("Value") or "")
        except ValueError:
            # This parameter is known to exist but its credential is unusable. Keep the slug in the
            # inventory so pruning still sees the object; `probe` treats the missing token as the
            # repairable, per-stack state it is.
            out[slug] = {"invalid_record": True}
    return out


def ssm_put(slug: str, record: dict[str, Any], dry_run: bool) -> bool:
    if dry_run:
        keys = ",".join(sorted(k for k in record if k != "token"))
        print(f"    DRY-RUN ssm put {pr.ssm_path(slug)} (keys: {keys}, token redacted)")
        return True
    try:
        awsio.put_parameter(
            pr.ssm_path(slug),
            json.dumps(record),
            region=SSM_REGION,
            parameter_type="SecureString",
            overwrite=True,
        )
    except awsio.AwsError as exc:
        print(f"    ssm put FAILED for {slug}: {exc}", file=sys.stderr)
        return False
    return True


def ssm_delete(slug: str, dry_run: bool) -> bool:
    if dry_run:
        print(f"    DRY-RUN ssm delete {pr.ssm_path(slug)}")
        return True
    try:
        return awsio.delete_parameter(pr.ssm_path(slug), region=SSM_REGION)
    except awsio.AwsError:
        return False


def ssm_list_slugs() -> list[str]:
    """Slugs that currently hold a stored credential."""
    return sorted(ssm_load_all())


def _delete_sa(g: Gcom, ledger: Ledger, slug: str, sa_id: int) -> bool:
    """Refuses any service account this run did not create. The one hard safety check.

    `stack-service-accounts:write` is the narrowest scope gcom offers, so the credential itself cannot
    be prevented from deleting the organisation's own service accounts. This is what prevents it.
    """
    if not ledger.created_here(slug, sa_id):
        raise RuntimeError(
            f"REFUSING to delete service account {sa_id} on {slug}: not created by this run. "
            f"The provisioner is create-only against gcom by design (PLAN 17D-review)."
        )
    status, _ = g.delete(f"/instances/{slug}/api/serviceaccounts/{sa_id}")
    # Any 2xx: gcom's instance proxy confirms a delete with a non-200 success status, and demanding
    # exactly 200 reported every repaired stack as cleanup_failed after the account was gone (GCI-0146).
    if not 200 <= status < 300:
        print(
            f"    WARNING: transient Admin {sa_id} delete on {slug} answered HTTP {status}",
            file=sys.stderr,
        )
        return False
    return True


def created_sa(status: int, body: Any, name: str) -> bool:
    """A service-account create succeeded: any 2xx carrying the account we named.

    The API documents 201, but gcom's instance proxy has answered a successful create with another
    2xx and the created account as the body. Requiring exactly 201 left every new stack without a
    reader (GCI-0146). The body check still refuses an error payload or another account.
    """
    return (
        200 <= status < 300
        and isinstance(body, dict)
        and type(body.get("id")) is int
        and body["id"] > 0
        and body.get("name") == name
    )


def _create_ok(status: int, body: Any, name: str, dry_run: bool) -> bool:
    """`created_sa`, except a dry run accepts the write stub's canned account (id 0, name `dry-run`)."""
    if dry_run:
        return status == 201 and isinstance(body, dict)
    return created_sa(status, body, name)


def sweep_leftover_admin(g: Gcom, ledger: Ledger, slug: str, sas: list[dict]) -> int:
    """Remove an Admin identity a previous crashed run left behind.

    Matched on **exact equality** with our own reserved name  -  never a substring, and used for nothing
    but our own leftovers. A substring match is what orphaned a custom role during the 17D spike, and it
    is the same mistake that can leave pilot accounts on live customer stacks.

    The leftover is already inert: its token carries `ADMIN_TOKEN_TTL` (15 min), so a crashed run leaves
    a credential that expires almost immediately. This removes the account itself.
    """
    removed = 0
    for sa in sas:
        if sa.get("name") == pr.ADMIN_SA_NAME:
            # Adopt it into the ledger so the delete check permits exactly this id and no other.
            ledger.record_admin(slug, sa["id"])
            if _delete_sa(g, ledger, slug, sa["id"]):
                removed += 1
    return removed


def list_sas(g: Gcom, slug: str) -> tuple[int, list[dict]]:
    status, body = g.get(f"/instances/{slug}/api/serviceaccounts/search?perpage=300")
    if status != 200 or not isinstance(body, dict):
        return status, []
    return status, body.get("serviceAccounts") or []


def probe(
    slug: str,
    stack_url: str,
    sas: list[dict],
    stored: dict[str, dict[str, Any]],
    *,
    desired: Any = pr.DESIRED_PAIRS,
    removable: Any = pr.RETIRED_PAIRS,
) -> pr.Presence:
    """Phase 1: READ-ONLY. No gcom writes, no Admin identity, no stack-side role inspection.

    Role facts come from the stored token's own effective permissions, which is all that is knowable
    without Admin. `needs_repair` is written to respect that.
    """
    reader = next((s for s in sas if s.get("name") == pr.READER_SA_NAME), None)
    record = stored.get(slug)
    token_status: int | None = None
    # `{action: (scope, ...)}` once a token answers; empty until then. Drift needs the scopes.
    actions: dict[str, tuple[str, ...]] = {}

    if record and record.get("token"):
        status, body = Stack(stack_url, record["token"], dry_run=False).get(
            "/api/access-control/user/permissions"
        )
        token_status = status
        if status == 200 and isinstance(body, dict):
            # The FULL mapping, not `frozenset(body)`. The API answers `{action: [scopes]}`, and drift is
            # compared on (action, scope) pairs - keeping only the keys threw the scopes away and made a
            # grant at the wrong scope indistinguishable from the right one.
            actions = {a: tuple(sc) for a, sc in body.items()}
    return pr.Presence(
        sa_exists=reader is not None,
        secret_exists=bool(record and record.get("token")),
        token_status=token_status,
        basic_role=(reader or {}).get("role"),
        # Only meaningful once we have Admin; phase 1 infers from the token and `needs_repair` ignores it.
        role_exists=bool(actions),
        role_actions=actions,
        assigned=bool(actions) and not pr.role_drift(actions, desired, removable=removable),
    )


def discover_synthetic(
    st: Stack, current, *, write_stack: bool = False, product_reads: Iterable[str] = ()
) -> tuple[str | None, str]:
    """One per-stack, per-run lookup, reused through repair and verification."""
    uid, state = None, "not_selected"
    if pr.needs_synthetic_discovery(current, write_stack=write_stack, product_reads=product_reads):
        try:
            status, body = st.get_synthetic_datasources()
            uid, state = (
                pr.synthetic_datasource_uid(body)
                if status == 200
                else (None, "not_inspected" if status == Stack.NOT_INSPECTED else "unreadable")
            )
        except Exception:  # noqa: BLE001 - Report a closed discovery failure, never datasource configuration or exception text.
            state = "transport_error"
    return uid, state


def reader_policy(
    st: Stack,
    current,
    *,
    write_stack: bool = False,
    product_reads: Iterable[str] = (),
    synthetic_discovery: tuple[str | None, str] | None = None,
):
    """Build exact permission sets; the run's discovery is transient, never configured."""
    product_reads = frozenset(product_reads)
    uid, state = (
        synthetic_discovery
        if synthetic_discovery is not None
        else discover_synthetic(st, current, write_stack=write_stack, product_reads=product_reads)
    )
    permissions = pr.desired_permissions(
        write_stack=write_stack, product_reads=product_reads, synthetic_uid=uid
    )
    removable = pr.removable_pairs(
        write_stack=write_stack, product_reads=product_reads, synthetic_uid=uid, current=current
    )
    return permissions, removable, state


def ensure_role(
    st: Stack,
    *,
    write_stack: bool = False,
    product_reads: Iterable[str] = (),
    synthetic_discovery: tuple[str | None, str] | None = None,
) -> tuple[bool, str, str]:
    """Create or reconcile `custom:gcinsight.reader`. Returns (ok, uid, note).

    GET → compare → PUT, never a blind POST: role creation is not idempotent (400 on a duplicate name),
    and the comparison is a SUBSET check on an unordered set so Grafana's self-attached `folders:read`
    does not look like drift and rewrite 273 roles every run.
    """
    product_reads = frozenset(product_reads)
    status, roles = st.get("/api/access-control/roles?includeHidden=true")
    if status == Stack.NOT_INSPECTED:
        # Dry run: the gcom write plan above is real, the stack-side plan cannot be known without
        # minting a genuine Admin token, which a dry run must not do.
        return True, "dry-run", "not inspected (dry run  -  needs a real Admin token)"
    if status != 200 or not isinstance(roles, list):
        return False, "", f"role list HTTP {status}"
    existing = next((r for r in roles if r.get("name") == pr.ROLE_NAME), None)

    if existing is None:
        desired_permissions, _, sm_state = reader_policy(
            st,
            {},
            write_stack=write_stack,
            product_reads=product_reads,
            synthetic_discovery=synthetic_discovery,
        )
        status, created = st.post(
            "/api/access-control/roles",
            {
                "version": 1,
                "name": pr.ROLE_NAME,
                "displayName": pr.ROLE_DISPLAY,
                "group": pr.ROLE_GROUP,
                "global": False,
                "description": "Read-only collector inventory; datasource queries remain exact-uid scoped.",
                "permissions": [dict(p) for p in desired_permissions],
            },
        )
        if status not in (200, 201) or not isinstance(created, dict):
            return False, "", f"role create HTTP {status}: {str(created)[:120]}"
        return True, created["uid"], f"created; synthetic discovery: {sm_state}"

    uid = existing["uid"]
    status, full = st.get(f"/api/access-control/roles/{uid}")
    if status != 200 or not isinstance(full, dict) or not isinstance(full.get("permissions"), list):
        return False, uid, f"role read HTTP {status}"
    permissions = [dict(p) for p in full["permissions"] if isinstance(p, dict) and p.get("action")]
    have: dict[str, list[str]] = {}
    for permission in permissions:
        have.setdefault(permission["action"], []).append(permission.get("scope") or "")
    desired_permissions, removable_pairs, sm_state = reader_policy(
        st,
        have,
        write_stack=write_stack,
        product_reads=product_reads,
        synthetic_discovery=synthetic_discovery,
    )
    desired_pairs = pr.permission_pairs(desired_permissions)
    dangerous = sorted(pr.dangerous_extra_pairs(have, desired_pairs, removable_pairs))
    if dangerous:
        shown = ", ".join(f"{action}@{scope or '*'}" for action, scope in dangerous)
        return (
            False,
            uid,
            (
                "REFUSED: the reader role carries unexpected blast-radius permissions: "
                + shown
                + f"; synthetic discovery: {sm_state}"
            ),
        )
    if not pr.role_drift(have, desired_pairs, removable=removable_pairs):
        return (
            True,
            uid,
            (
                "unchanged"
                if sm_state == "not_selected"
                else f"unchanged; synthetic discovery: {sm_state}"
            ),
        )

    # Replacing the role body is the only update API. Preserve every permission we did not declare,
    # except the explicitly retired pairs, including its scope: collapsing extras to `{action}` silently
    # broadens or destroys scoped grants.
    # Dangerous extras were refused above. Benign Grafana-added reads remain preserved.
    removed = [
        permission
        for permission in permissions
        if (permission["action"], permission.get("scope") or "") in removable_pairs
    ]
    extras = [
        permission
        for permission in permissions
        if (permission["action"], permission.get("scope") or "")
        not in (desired_pairs | removable_pairs)
    ]
    missing = sorted(pr.missing_pairs(have, desired_pairs))
    status, updated = st.put(
        f"/api/access-control/roles/{uid}",
        {
            "version": int(existing.get("version") or 1) + 1,
            "name": pr.ROLE_NAME,
            "displayName": pr.ROLE_DISPLAY,
            "group": pr.ROLE_GROUP,
            "global": False,
            "description": "Read-only collector inventory; datasource queries remain exact-uid scoped.",
            # Union, not replace: never strip an action somebody added deliberately on a customer stack.
            "permissions": [dict(p) for p in desired_permissions] + extras,
        },
    )
    if status not in (200, 201):
        return False, uid, f"role update HTTP {status}: {str(updated)[:120]}"
    shown = ",".join(f"{action}@{scope or '<global>'}" for action, scope in missing)
    return (
        True,
        uid,
        (
            f"patched (added {len(missing)} pair(s), removed {len(removed)} unconfigured pair(s): "
            f"{shown[:80]})"
        ),
    )


def validate_write_stack(
    stacks: list[dict[str, Any]],
    opted_out: list[str],
    write_stack_slug: str,
) -> str | None:
    """Reject a stale or ineligible write-stack nomination before any repair can write."""
    matches = [stack for stack in stacks if str(stack.get("slug") or "") == write_stack_slug]
    if len(matches) != 1:
        return "is absent from live inventory" if not matches else "is duplicated in live inventory"
    state = pr.classify(matches[0], opted_out)
    if state != pr.PROVISIONABLE:
        return f"is not provisionable ({state})"
    return None


# Read-only re-probes after a repair, and the waits before each retry. Role assignments take seconds
# to propagate: a wave 2 dev run exited 1 on two stacks whose pairs a fresh readback minutes later showed
# were all in place (GCI-0045). A bounded wait tells propagation from persistent drift; it never mints,
# so the no-remint rule holds whatever the outcome.
VERIFY_BACKOFF_SECONDS = (5.0, 15.0, 30.0)

# A mass role update can take minutes to show in a reader's effective permissions: a product-reads
# change on a ~300-stack estate left 61 stacks failing the in-run backoff, and every one held its pairs a
# probe later (GCI-0050). A stack still propagating after the backoff is probed once more at the end of
# the run, at least this long after its repair. Read-only, never mints, and the waits overlap, so the run
# grows by at most this much however many stacks are pending.
FINAL_VERIFY_MIN_AGE_SECONDS = 300.0
# Failures printed in full at the end of a run; the rest are counted.
FAILURE_LINES = 20


def _still_propagating(outcome: pr.Outcome) -> bool:
    """The only verification failure waiting can fix: a readable reader that is missing pairs."""
    return outcome.action == pr.VERIFICATION_PENDING or (
        outcome.action == "verification_failed"
        and outcome.detail.startswith("post-repair probe")
        and "sa=False" not in outcome.detail
    )


def reverify_pending(
    g: Gcom,
    outcomes: list[pr.Outcome],
    pending: dict[str, tuple[str, bool, float] | tuple[str, bool, float, int]],
    stored: dict[str, dict[str, Any]],
    *,
    product_reads: Iterable[str] = (),
    synthetic_discoveries=None,
    clock=None,
    sleep=None,
) -> list[pr.Outcome]:
    """Give each still-propagating repair one final read-only probe with its stored credential.

    `pending` maps a slug to (stack URL, is write stack, clock time of its repair). The credential is the
    one in the store after the run, which is the one every scan will use.
    """
    clock = clock or time.monotonic
    sleep = sleep or time.sleep
    result: list[pr.Outcome] = []
    for outcome in outcomes:
        entry = pending.get(outcome.slug)
        token = (stored.get(outcome.slug) or {}).get("token")
        if entry is None or not token or not _still_propagating(outcome):
            result.append(outcome)
            continue
        stack_url, write_stack, repaired_at = entry[:3]
        expected_sa_id = entry[3] if len(entry) == 4 else None
        if outcome.action == pr.VERIFICATION_PENDING and (
            type(expected_sa_id) is not int
            or expected_sa_id <= 0
            or type((stored.get(outcome.slug) or {}).get("sa_id")) is not int
            or (stored.get(outcome.slug) or {}).get("sa_id") != expected_sa_id
        ):
            result.append(
                pr.Outcome(
                    outcome.slug,
                    outcome.state,
                    outcome.action,
                    "durable reader identity unavailable or changed; not verified",
                )
            )
            continue
        wait = FINAL_VERIFY_MIN_AGE_SECONDS - (clock() - repaired_at)
        if wait > 0:
            sleep(wait)
        identity_guard = {"expected_sa_id": expected_sa_id} if expected_sa_id is not None else {}
        verified, detail = _verify_reader_once(
            g,
            outcome.slug,
            stack_url,
            token,
            write_stack=write_stack,
            product_reads=product_reads,
            synthetic_discovery=(synthetic_discoveries or {}).get(outcome.slug),
            **identity_guard,
        )
        result.append(
            pr.Outcome(outcome.slug, outcome.state, pr.OK, "role repaired; verified at end of run")
            if verified
            else pr.Outcome(
                outcome.slug,
                outcome.state,
                outcome.action,
                f"{detail}; still failing at end of run",
            )
        )
    return result


def verify_reader(
    g: Gcom,
    slug: str,
    stack_url: str,
    token: str,
    *,
    write_stack: bool = False,
    product_reads: Iterable[str] = (),
    synthetic_discovery: tuple[str | None, str] | None = None,
    sleep=time.sleep,
) -> tuple[bool, str]:
    """Re-probe the durable reader after repair, allowing bounded propagation time."""
    verified, detail = _verify_reader_once(
        g,
        slug,
        stack_url,
        token,
        write_stack=write_stack,
        product_reads=product_reads,
        synthetic_discovery=synthetic_discovery,
    )
    for wait in VERIFY_BACKOFF_SECONDS:
        # Only a readable reader that is still missing pairs can be propagation. A failed listing or an
        # absent account will not heal by waiting, and each wait holds the transient Admin account open.
        if verified or not detail.startswith("post-repair probe") or "sa=False" in detail:
            break
        sleep(wait)
        verified, detail = _verify_reader_once(
            g,
            slug,
            stack_url,
            token,
            write_stack=write_stack,
            product_reads=product_reads,
            synthetic_discovery=synthetic_discovery,
        )
    return verified, detail


def _verify_reader_once(
    g: Gcom,
    slug: str,
    stack_url: str,
    token: str,
    *,
    write_stack: bool = False,
    product_reads: Iterable[str] = (),
    synthetic_discovery: tuple[str | None, str] | None = None,
    expected_sa_id: int | None = None,
) -> tuple[bool, str]:
    """One read-only probe; accepted writes are not proof they took effect."""
    product_reads = frozenset(product_reads)
    status, sas = list_sas(g, slug)
    if status != 200:
        return False, f"service-account verification HTTP {status}"
    if expected_sa_id is not None:
        readers = [s for s in sas if s.get("name") == pr.READER_SA_NAME]
        if (
            len(readers) != 1
            or type(readers[0].get("id")) is not int
            or readers[0]["id"] != expected_sa_id
            or readers[0].get("role") != "None"
        ):
            return False, "reader identity or explicit basic-None role not verified"
    verified = probe(slug, stack_url, sas, {slug: {"token": token}})
    permissions, removable, _sm_state = reader_policy(
        Stack(stack_url, token, dry_run=False),
        verified.role_actions,
        write_stack=write_stack,
        product_reads=product_reads,
        synthetic_discovery=synthetic_discovery,
    )
    desired = pr.permission_pairs(permissions)
    if pr.needs_repair(verified, desired, removable=removable):
        return False, (
            f"post-repair probe still needs {pr.plan_action(verified, desired, removable=removable)} "
            f"(sa={verified.sa_exists} secret={verified.secret_exists} "
            f"token={verified.token_status} basic_role={verified.basic_role})"
        )
    return True, "verified"


def repair(
    g: Gcom,
    ledger: Ledger,
    slug: str,
    stack_url: str,
    sas: list[dict],
    dry_run: bool,
    *,
    presence: pr.Presence,
    existing_token: str | None,
    write_stack: bool = False,
    product_reads: Iterable[str] = (),
    synthetic_discovery: tuple[str | None, str] | None = None,
    defer_role_verification: bool = False,
    existing_sa_id: int | None = None,
    existing_role_uid: str | None = None,
) -> pr.Outcome:
    """Phase 2: the only place that writes. Creates a transient Admin identity, repairs, cleans up.

    The Admin service account is deleted in the `finally`, LAST  -  it is the only identity that can undo
    the role, so removing it earlier can orphan one (this happened during the 17D spike).

    `presence` decides whether a reader token has to be minted. It is a required, validated fact: an
    unknown presence must fail before the first write rather than restoring unconditional minting.
    """
    product_reads = frozenset(product_reads)
    if not isinstance(presence, pr.Presence):
        raise TypeError(
            "repair requires a probed Presence; refusing writes with unknown token state"
        )
    status, admin = g.post(
        f"/instances/{slug}/api/serviceaccounts", {"name": pr.ADMIN_SA_NAME, "role": "Admin"}
    )
    if not _create_ok(status, admin, pr.ADMIN_SA_NAME, dry_run):
        detail = f"HTTP {status}: {str(admin)[:140]}"
        if isinstance(admin, dict) and admin.get("messageId") == "serviceaccounts.ErrAlreadyExists":
            detail = "a previous run left an Admin identity behind; swept next run"
        return pr.Outcome(slug, pr.PROVISIONABLE, "admin_sa_failed", detail)
    # Recorded BEFORE anything else, so a crash from here on is still cleanable.
    ledger.record_admin(slug, admin["id"])
    try:

        def apply_repair():
            nonlocal sas
            status, tok = g.post(
                f"/instances/{slug}/api/serviceaccounts/{admin['id']}/tokens",
                {"name": f"{pr.ADMIN_SA_NAME}-{slug}", "secondsToLive": pr.ADMIN_TOKEN_TTL},
            )
            if status not in (200, 201) or not isinstance(tok, dict):
                return pr.Outcome(slug, pr.PROVISIONABLE, "admin_token_failed", str(tok)[:140])
            st = Stack(stack_url, tok["key"], dry_run=dry_run)

            readers = [s for s in sas if s.get("name") == pr.READER_SA_NAME]
            eligible = (
                defer_role_verification
                and not dry_run
                and len(readers) == 1
                and type(existing_sa_id) is int
                and existing_sa_id > 0
                and readers[0].get("id") == existing_sa_id
                and readers[0].get("role") == "None"
                and presence.basic_role == "None"
                and presence.sa_exists
                and presence.secret_exists
                and presence.token_status == 200
                and bool(existing_token)
                and isinstance(existing_role_uid, str)
                and bool(existing_role_uid)
            )
            # A structured live witness excludes first installation and recreated roles from batching.
            preexisting_role_uid = None
            if eligible:
                role_status, roles = st.get("/api/access-control/roles?includeHidden=true")
                if role_status == 200 and isinstance(roles, list):
                    matches = [
                        r for r in roles if isinstance(r, dict) and r.get("name") == pr.ROLE_NAME
                    ]
                    if len(matches) == 1 and matches[0].get("uid") == existing_role_uid:
                        preexisting_role_uid = existing_role_uid

            ok, role_uid, note = ensure_role(
                st,
                write_stack=write_stack,
                product_reads=product_reads,
                synthetic_discovery=synthetic_discovery,
            )
            if not ok:
                # A brand-new stack may not have the Assistant plugin yet, so its actions are unknown to
                # RBAC. Retry next run rather than failing the sweep.
                state = pr.NO_ASSISTANT if "assistant" in note.lower() else pr.PROVISIONABLE
                return pr.Outcome(slug, state, "role_failed", note)

            reader = next((s for s in sas if s.get("name") == pr.READER_SA_NAME), None)
            if reader is None:
                status, created = g.post(
                    f"/instances/{slug}/api/serviceaccounts",
                    {"name": pr.READER_SA_NAME, "role": "None"},
                )
                if (
                    status == 400
                    and isinstance(created, dict)
                    and created.get("messageId") == "serviceaccounts.ErrAlreadyExists"
                ):
                    # Verified behaviour: names cannot duplicate. Re-read rather than treating it as failure.
                    _, sas = list_sas(g, slug)
                    reader = next((s for s in sas if s.get("name") == pr.READER_SA_NAME), None)
                elif not _create_ok(status, created, pr.READER_SA_NAME, dry_run):
                    return pr.Outcome(
                        slug,
                        pr.PROVISIONABLE,
                        "reader_sa_failed",
                        f"HTTP {status}: {str(created)[:140]}",
                    )
                else:
                    reader = created
                    ledger.record_sa(slug, created["id"])
            if reader is None:
                return pr.Outcome(
                    slug, pr.PROVISIONABLE, "reader_sa_failed", "not found after create"
                )
            sa_id = reader["id"]

            # The read-only claim depends on this staying `None`.
            if reader.get("role") not in (None, "None"):
                status, changed = st.patch(f"/api/serviceaccounts/{sa_id}", {"role": "None"})
                if status not in (200, 201):
                    return pr.Outcome(
                        slug,
                        pr.PROVISIONABLE,
                        "basic_role_failed",
                        f"HTTP {status}: {str(changed)[:120]}",
                    )

            status, assigned = st.post(
                f"/api/access-control/users/{sa_id}/roles", {"roleUid": role_uid, "global": False}
            )
            if status not in (200, 201):
                return pr.Outcome(
                    slug,
                    pr.PROVISIONABLE,
                    "role_assignment_failed",
                    f"HTTP {status}: {str(assigned)[:120]}",
                )

            # A role patch does not invalidate a working credential, so do not mint one. Minting here
            # unconditionally is what would have left an orphaned token on every stack in the estate.
            reader_token = existing_token
            if not pr.needs_token_mint(presence):
                if not reader_token:
                    return pr.Outcome(
                        slug,
                        pr.PROVISIONABLE,
                        "verification_failed",
                        "existing credential was not supplied for post-repair verification",
                    )
            else:
                status, minted = g.post(
                    f"/instances/{slug}/api/serviceaccounts/{sa_id}/tokens",
                    {"name": pr.token_name(slug)},
                )
                if status not in (200, 201) or not isinstance(minted, dict):
                    return pr.Outcome(slug, pr.PROVISIONABLE, "token_failed", str(minted)[:140])
                reader_token = minted.get("key")
                if not reader_token:
                    return pr.Outcome(
                        slug,
                        pr.PROVISIONABLE,
                        "token_failed",
                        "mint response did not contain a key",
                    )
                minted_id = minted.get("id")
                if minted_id is None:
                    return pr.Outcome(
                        slug,
                        pr.PROVISIONABLE,
                        "token_failed",
                        "mint response did not contain a token id",
                    )
                record = {
                    "slug": slug,
                    "sa_id": sa_id,
                    "token_id": minted_id,
                    "role_uid": role_uid,
                    "token": reader_token,
                    "provisioned_at": dt.datetime.now(dt.UTC).isoformat(),
                }
                store_error = ""
                try:
                    stored = ssm_put(slug, record, dry_run)
                except Exception as exc:  # noqa: BLE001
                    stored = False
                    store_error = f" ({type(exc).__name__}: {exc})"
                if not stored:
                    cleanup_status, cleanup_body = st.delete(
                        f"/api/serviceaccounts/{sa_id}/tokens/{minted_id}"
                    )
                    if cleanup_status not in (200, 204):
                        return pr.Outcome(
                            slug,
                            pr.PROVISIONABLE,
                            "ssm_write_failed",
                            "token minted but NOT stored; exact-token revocation failed "
                            f"with HTTP {cleanup_status}: {str(cleanup_body)[:100]}",
                        )
                    return pr.Outcome(
                        slug,
                        pr.PROVISIONABLE,
                        "ssm_write_failed",
                        f"token minted but NOT stored{store_error}; token {minted_id} revoked",
                    )

            if dry_run:
                return pr.Outcome(
                    slug,
                    pr.PROVISIONABLE,
                    pr.OK,
                    f"role {note}; post-repair probe not available in dry-run",
                )
            if eligible and preexisting_role_uid == role_uid:
                return pr.Outcome(
                    slug,
                    pr.PROVISIONABLE,
                    pr.VERIFICATION_PENDING,
                    "existing credential kept; effective permissions await end-of-run verification",
                )
            verified, detail = verify_reader(
                g,
                slug,
                stack_url,
                reader_token,
                write_stack=write_stack,
                product_reads=product_reads,
                synthetic_discovery=synthetic_discovery,
            )
            if not verified:
                return pr.Outcome(slug, pr.PROVISIONABLE, "verification_failed", detail)
            kept = ", existing credential kept" if not pr.needs_token_mint(presence) else ""
            return pr.Outcome(slug, pr.PROVISIONABLE, pr.OK, f"role {note}{kept}; verified")

        outcome = apply_repair()
    finally:
        try:
            cleaned = _delete_sa(g, ledger, slug, admin["id"])
        except Exception as exc:  # noqa: BLE001
            cleaned = False
            print(
                f"    WARNING: could not remove the transient Admin identity on {slug}: {exc}",
                file=sys.stderr,
            )
    if not cleaned:
        return pr.Outcome(
            slug,
            pr.PROVISIONABLE,
            "cleanup_failed",
            "recorded transient Admin deletion not confirmed; verification refused",
        )
    return outcome


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="probe and plan, write nothing to gcom, the stacks or SSM",
    )
    ap.add_argument("--stack", help="one slug, for debugging")
    ap.add_argument("--limit", type=int, help="first N stacks, for debugging")
    ap.add_argument(
        "--no-prune",
        action="store_true",
        help="skip deleting stored credentials for stacks that have left the estate",
    )
    args = ap.parse_args(argv)

    try:
        product_reads = pr.parse_product_reads(os.environ.get(pr.PRODUCT_READS_ENV))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        identity.verify_runtime_projection("provisioner")
    except identity.InvalidIdentity as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    token = os.environ.get("GCINSIGHT_PROVISION_TOKEN", "").strip()
    if not token:
        print(
            "error: GCINSIGHT_PROVISION_TOKEN is not set. It is the `gcinsight-provisioner` "
            "policy token (stacks:read + stack-service-accounts:write), NOT the collector's "
            "reader.",
            file=sys.stderr,
        )
        return 2

    org_id = os.environ.get("GCINSIGHT_ORG_ID", "").strip()
    if not org_id:
        print(
            "error: GCINSIGHT_ORG_ID is not set (Grafana Cloud organisation to provision)",
            file=sys.stderr,
        )
        return 2

    write_stack_slug = os.environ.get("GCINSIGHT_WRITE_STACK", "").strip()
    if not write_stack_slug:
        print(
            "error: GCINSIGHT_WRITE_STACK is not set (the only reader allowed to query "
            "grafanacloud-usage)",
            file=sys.stderr,
        )
        return 2

    g = Gcom(token, dry_run=args.dry_run)
    ledger = Ledger()

    status, body = g.get(f"/instances?orgId={org_id}")
    if status != 200 or not isinstance(body, dict):
        print(f"error: inventory HTTP {status}", file=sys.stderr)
        return 1
    stacks = body.get("items") or []
    print(f"estate: {len(stacks)} stacks discovered")
    if product_reads:
        print(f"product reader grants: {', '.join(sorted(product_reads))}")

    opted_out = [s for s in os.environ.get("GCINSIGHT_OPT_OUT", "").split(",") if s.strip()]
    if opted_out:
        print(f"opt-out list: {', '.join(opted_out)}")

    write_stack_error = validate_write_stack(stacks, opted_out, write_stack_slug)
    if write_stack_error:
        print(f"error: GCINSIGHT_WRITE_STACK {write_stack_error}", file=sys.stderr)
        return 2

    if args.stack is not None:
        stacks = [s for s in stacks if str(s.get("slug")) == args.stack]
        if not stacks:
            print(f"error: unknown --stack slug {args.stack!r} in live inventory", file=sys.stderr)
            return 2
    elif args.limit:
        stacks = stacks[: args.limit]

    try:
        stored = ssm_load_all()
    except SsmStoreUnreadable as exc:
        print(
            f"error: credential store unreadable; refusing repair and prune: {exc}", file=sys.stderr
        )
        return 1
    print(f"credential store: {len(stored)} stack(s) already hold a token")

    outcomes: list[pr.Outcome] = []
    pending: dict[str, tuple[str, bool, float] | tuple[str, bool, float, int]] = {}
    synthetic_discoveries: dict[str, tuple[str | None, str] | None] = {}
    for s in stacks:
        slug = str(s.get("slug"))
        state = pr.classify(s, opted_out)
        if state != pr.PROVISIONABLE:
            outcomes.append(pr.Outcome(slug, state, pr.OK, "skipped"))
            continue

        stack_url = s.get("url")
        if not isinstance(stack_url, str) or not stack_url.startswith("https://"):
            outcomes.append(
                pr.Outcome(
                    slug,
                    pr.PROVISIONABLE,
                    "invalid_stack_url",
                    "inventory did not provide an authoritative HTTPS stack URL",
                )
            )
            continue

        status, sas = list_sas(g, slug)
        if status != 200:
            outcomes.append(pr.Outcome(slug, pr.PROVISIONABLE, "sa_list_failed", f"HTTP {status}"))
            continue

        swept = sweep_leftover_admin(g, ledger, slug, sas)
        if swept:
            print(f"  {slug}: removed {swept} leftover Admin identity(ies) from an earlier run")
            _, sas = list_sas(g, slug)

        is_write_stack = slug == write_stack_slug
        presence = probe(slug, stack_url, sas, stored)
        record = stored.get(slug) or {}
        st = Stack(
            stack_url, record.get("token") or "dry-run", dry_run=not bool(record.get("token"))
        )
        discovery = discover_synthetic(
            st, presence.role_actions, write_stack=is_write_stack, product_reads=product_reads
        )
        synthetic_discoveries[slug] = None if discovery[1] == "not_inspected" else discovery
        permissions, removable, sm_state = reader_policy(
            st,
            presence.role_actions,
            write_stack=is_write_stack,
            product_reads=product_reads,
            synthetic_discovery=discovery,
        )
        desired = pr.permission_pairs(permissions)
        if sm_state not in {"not_selected", "available"}:
            print(f"  {slug}: synthetic discovery: {sm_state}")
        if not pr.needs_repair(presence, desired, removable=removable):
            outcomes.append(pr.Outcome(slug, pr.PROVISIONABLE, pr.OK, "already provisioned"))
            continue

        action = pr.plan_action(presence, desired, removable=removable)
        print(
            f"  {slug}: {action} (sa={presence.sa_exists} secret={presence.secret_exists} "
            f"token={presence.token_status} basic_role={presence.basic_role})"
        )
        if action == pr.UNEXPLAINED_403:
            outcomes.append(
                pr.Outcome(
                    slug,
                    pr.PROVISIONABLE,
                    pr.UNEXPLAINED_403,
                    "credential authenticates and the role carries every declared action, and the API "
                    "still refuses  -  needs a human, do not re-mint",
                )
            )
            continue
        record = stored.get(slug) or {}
        outcomes.append(
            repair(
                g,
                ledger,
                slug,
                stack_url,
                sas,
                args.dry_run,
                presence=presence,
                existing_token=record.get("token"),
                write_stack=is_write_stack,
                product_reads=product_reads,
                synthetic_discovery=synthetic_discoveries[slug],
                defer_role_verification=True,
                existing_sa_id=record.get("sa_id"),
                existing_role_uid=record.get("role_uid"),
            )
        )
        if _still_propagating(outcomes[-1]):
            stamp = (stack_url, is_write_stack, time.monotonic())
            pending[slug] = (
                (*stamp, record["sa_id"])
                if outcomes[-1].action == pr.VERIFICATION_PENDING
                else stamp
            )

    if pending and not args.dry_run:
        print(f"re-verifying {len(pending)} repair(s) still propagating")
        try:
            # Re-read: a repair may have minted and stored a new credential during the run.
            final_store = ssm_load_all()
        except SsmStoreUnreadable as exc:
            print(
                f"  WARNING: credential store unreadable; keeping in-run verdicts: {exc}",
                file=sys.stderr,
            )
        else:
            outcomes = reverify_pending(
                g,
                outcomes,
                pending,
                final_store,
                product_reads=product_reads,
                synthetic_discoveries=synthetic_discoveries,
            )

    if not args.no_prune and not args.stack and not args.limit:
        gone = pr.prune_targets(
            sorted(stored), [str(s.get("slug")) for s in (body.get("items") or [])]
        )
        for slug in gone:
            # No gcom delete: a stack that has left took its service accounts with it.
            print(f"  prune {slug}: stack no longer in the estate")
            ssm_delete(slug, args.dry_run)
        if gone:
            print(f"pruned {len(gone)} stored credential(s)")

    by_state: dict[str, int] = {}
    for o in outcomes:
        key = o.state if o.state != pr.PROVISIONABLE else f"provisionable/{o.action}"
        by_state[key] = by_state.get(key, 0) + 1
    print("\nsummary: " + ", ".join(f"{k}={v}" for k, v in sorted(by_state.items())))
    print(f"gcom: {g.reads} reads, {g.writes} writes")
    for name, labels, value in pr.coverage_metrics(outcomes):
        print(f"  {name}{labels or ''} = {value}")
    failed = [o for o in outcomes if o.action != pr.OK]
    if failed:
        print(f"\n{len(failed)} stack(s) not provisioned:")
        for o in failed[:FAILURE_LINES]:
            print(f"  {o.slug}: {o.action}  -  {o.detail}")
        if len(failed) > FAILURE_LINES:
            print(f"  ... and {len(failed) - FAILURE_LINES} more")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
