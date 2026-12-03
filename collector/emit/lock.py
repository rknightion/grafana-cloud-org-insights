"""Single-run lock per tier (PLAN 1.7).

EventBridge and ECS `RunTask` do not deduplicate. A schedule that fires while the previous run of the
same tier is still going gives two scans writing `scans/<tier>/latest.json`, and the one that finishes
*second* wins regardless of which started later - so the estate can silently go backwards in time.
They also share the `grafana.com` rate-limit quota, which is per credential, so a double run does not
merely duplicate work, it halves the effective pacing and pushes both toward the 429 wall that cost
77 stacks of coverage once already.

The primitive is S3 itself, not DynamoDB: a conditional put (`If-None-Match: *`) is an atomic create
that fails with 412 when the key exists, and a conditional delete (`If-Match: <etag>`) is a
compare-and-delete. Both are S3 API primitives, reached through `collector.awsio`. That keeps the lock
in the bucket the collector already owns, with no second service to provision, IAM or explain in the
runbook.

**A lock is only as good as its expiry.** A Fargate task killed by OOM, a spot reclaim or `StopTask`
never runs its release, so a naive lock wedges that tier until a human deletes an object they have no
reason to know exists. Every lock therefore carries `expires_at`, and a contender past that point
breaks it and says so. The TTL is derived from the tier's own deadline plus a grace margin, so the
ordering is always: the scan is killed by its deadline *first*, and only then can its lock be
declared stale. A live run is never overtaken.
"""

from __future__ import annotations

import json
import os
import socket
import time
from collections.abc import Callable
from typing import Any

from collector import awsio

LOCK_PREFIX = "locks/"
MAX_LOCK_BYTES = 64 * 1024

# Added to the tier deadline to get the lock TTL. It must be strictly positive so a scan that runs
# right up to its deadline still holds a valid lock when it is killed, rather than having already been
# overtaken by the next fire. Five minutes also covers ECS task-stop draining and clock skew between
# two Fargate tasks.
LOCK_GRACE_SECONDS = 300.0


class PreconditionFailed(RuntimeError):
    """S3 answered 412 - the key already existed on a conditional create."""


class LockHeld(RuntimeError):
    """Another run of this tier holds the lock and it has not expired."""


class LockBackendFailed(RuntimeError):
    """The lock could not be read or written at all. Distinct from `LockHeld`: this is an S3 or IAM
    problem, and it must not be mistaken for "someone else is running"."""


def ttl_for(deadline_seconds: float) -> float:
    return float(deadline_seconds) + LOCK_GRACE_SECONDS


def default_holder() -> str:
    """Identify the runner well enough to debug a stuck lock from the object alone.

    On ECS the task ARN is the only durable handle - the container hostname is the task id, which is
    what `ECS_CONTAINER_METADATA_URI_V2` would give more slowly. Falls back to host:pid locally.
    """
    task = os.environ.get("ECS_TASK_ARN") or os.environ.get("ECS_CONTAINER_METADATA_URI_V2")
    if task:
        return task.rstrip("/").rsplit("/", 1)[-1]
    return f"{socket.gethostname()}:{os.getpid()}"


class S3Backend:
    """The three S3 calls the lock needs. Separated so the lock's decision logic is testable without
    AWS - the interesting behaviour is staleness and release-safety, not provider plumbing.
    """

    def __init__(self, bucket: str, region: str) -> None:
        self.bucket = bucket
        self.region = region

    def put_if_absent(self, key: str, body: str) -> str:
        try:
            etag = awsio.put_object(
                self.bucket,
                key,
                body.encode(),
                region=self.region,
                content_type="application/json",
                if_none_match="*",
            )
        except awsio.PreconditionFailed as exc:
            raise PreconditionFailed(key) from exc
        except awsio.AwsError as exc:
            raise LockBackendFailed(f"put {key}: {exc}") from exc
        if etag is None:
            raise LockBackendFailed(f"put {key}: provider returned no ETag")
        return etag

    def get(self, key: str) -> tuple[str, str] | None:
        """Return `(body, etag)`, or None if the key is absent."""
        try:
            fetched = awsio.get_object(
                self.bucket, key, region=self.region, max_bytes=MAX_LOCK_BYTES
            )
        except awsio.NotFound:
            return None
        except awsio.AwsError as exc:
            raise LockBackendFailed(f"get {key}: {exc}") from exc
        if fetched.etag is None:
            raise LockBackendFailed(f"get {key}: provider returned no ETag")
        return fetched.body.decode(), fetched.etag

    def delete_if_match(self, key: str, etag: str) -> bool:
        try:
            return awsio.delete_object(self.bucket, key, region=self.region, if_match=etag)
        except awsio.AwsError as exc:
            raise LockBackendFailed(f"delete {key}: {exc}") from exc


class ScanLock:
    """Mutual exclusion for one tier, with expiry.

    Use as a context manager so an exception in the scan cannot leave the tier locked:

        with ScanLock(tier="t1", ttl_seconds=ttl_for(cfg.deadline_seconds), backend=...):
            run_scan()
    """

    def __init__(
        self,
        *,
        tier: str,
        ttl_seconds: float,
        backend: Any,
        holder: str | None = None,
        now: Callable[[], float] = time.time,
        dry_run: bool = False,
    ) -> None:
        self.tier = tier
        self.ttl_seconds = float(ttl_seconds)
        self.backend = backend
        self.holder = holder or default_holder()
        self._now = now
        self.dry_run = dry_run
        self.key = f"{LOCK_PREFIX}{tier}.lock"
        self.held = False
        self.broke_stale_lock = False
        self._etag: str | None = None

    def _body(self) -> str:
        now = self._now()
        return json.dumps(
            {
                "tier": self.tier,
                "holder": self.holder,
                "acquired_at": now,
                "expires_at": now + self.ttl_seconds,
                "ttl_seconds": self.ttl_seconds,
            }
        )

    def acquire(self) -> None:
        # A dry run writes nothing, so it can neither collide with a real run nor be blocked by one.
        # Taking a lock here would let `--dry-run` on a laptop stall the scheduled scan.
        if self.dry_run:
            return
        try:
            self._etag = self.backend.put_if_absent(self.key, self._body())
            self.held = True
            return
        except PreconditionFailed:
            pass

        incumbent = self.backend.get(self.key)
        if incumbent is None:
            # Released in the window between our 412 and this read. That is a free lock.
            self._etag = self.backend.put_if_absent(self.key, self._body())
            self.held = True
            return

        body, etag = incumbent
        expires_at, holder = self._parse(body)
        if expires_at is not None and self._now() <= expires_at:
            raise LockHeld(
                f"{self.tier}: held by {holder} until "
                f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(expires_at))} "
                f"({expires_at - self._now():.0f}s remaining) - refusing to start a second scan"
            )

        # Stale, or unreadable. Either way the alternative is wedging this tier forever.
        if not self.backend.delete_if_match(self.key, etag):
            # Someone else broke it first and now holds it; they win.
            raise LockHeld(f"{self.tier}: stale lock was taken over by another run")
        self._etag = self.backend.put_if_absent(self.key, self._body())
        self.held = True
        self.broke_stale_lock = True

    @staticmethod
    def _parse(body: str) -> tuple[float | None, str]:
        try:
            parsed = json.loads(body)
            return float(parsed["expires_at"]), str(parsed.get("holder", "unknown"))
        except (ValueError, KeyError, TypeError):
            # Truncated, hand-edited or written by an older version. Treat as stale rather than
            # letting a malformed object deadlock the tier.
            return None, "unparseable"

    def release(self) -> None:
        if not self.held or self._etag is None:
            return
        # ETag-guarded: if we overran and were declared stale, this lock is now someone else's and
        # deleting it would green-light a third run while the second is still scanning.
        self.backend.delete_if_match(self.key, self._etag)
        self.held = False

    def __enter__(self) -> ScanLock:  # noqa: PYI034 - Keep the existing return type without Python 3.11 typing.Self.
        self.acquire()
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()
