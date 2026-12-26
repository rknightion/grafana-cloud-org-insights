"""Read-only HTTP client for the estate scan.

Two properties the rest of the collector depends on (SPEC §5.2, §8):

- **GET only.** Any other method raises. The credential the collector carries is not itself
  read-only, so this is the construction-level guard that a collector bug cannot write to a
  customer's estate.
- **Per-host concurrency, not global.** gcom is one shared control plane for all 271 stacks; the
  data plane is 271 separate tenants. A single global cap is simultaneously too aggressive for gcom
  and too conservative for the data plane.
"""

from __future__ import annotations

import base64
import http.client
import io
import json
import random
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Generator, Mapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from dataclasses import dataclass, field
from typing import Any

from collector.netbound import bounded_call

RETRY_STATUSES = frozenset({408, 429, 500, 502, 503, 504})


class DeadlineExceeded(RuntimeError):
    """The tier's wall-clock budget ran out. Raised instead of starting another attempt."""


class MethodNotAllowed(ValueError):
    """Something tried to use a method other than GET."""


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes
    url: str
    headers: Mapping[str, str] = field(default_factory=dict)

    def retry_after(self) -> float | None:
        """gcom answers 429 with `Retry-After: 8-10`. Obeying it beats guessing a backoff."""
        raw = next((v for k, v in self.headers.items() if k.lower() == "retry-after"), None)
        if raw is None:
            return None
        try:
            return max(0.0, float(raw))
        except ValueError:
            return None

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def json(self):
        return json.loads(self.body)


@dataclass
class Attempts:
    """Per-run counters, so a scan can report how much of its budget went on retries."""

    requests: int = 0
    retries: int = 0
    by_status: dict[int, int] = field(default_factory=dict)

    def record(self, status: int) -> None:
        self.by_status[status] = self.by_status.get(status, 0) + 1


class RateLimiter:
    """Token bucket, so we stay under a host's limit instead of discovering it with 429s.

    Measured 2026-08-17: an unthrottled 271-stack T2 sweep (813 calls) drew 77 HTTP 429s from
    grafana.com and covered only 71.6% of the estate. gcom is one shared control plane; proactive
    pacing is cheaper than 245 retries.
    """

    def __init__(
        self,
        rate_per_sec: float,
        burst: float | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if rate_per_sec <= 0:
            raise ValueError("rate_per_sec must be > 0")
        self._rate = rate_per_sec
        self._capacity = burst if burst is not None else max(1.0, rate_per_sec)
        self._tokens = self._capacity
        self._clock = clock
        self._sleep = sleep
        self._last = clock()
        self._lock = threading.Lock()

    def acquire(self, *, deadline: float | None = None) -> None:
        while True:
            with self._lock:
                now = self._clock()
                if deadline is not None and now >= deadline:
                    raise DeadlineExceeded("rate limiter deadline")
                self._tokens = min(self._capacity, self._tokens + (now - self._last) * self._rate)
                self._last = now
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    return
                wait = (1.0 - self._tokens) / self._rate
                if deadline is not None:
                    wait = min(wait, deadline - now)
            self._sleep(wait)

    def penalise(self, seconds: float) -> None:
        """Drain the bucket after a 429 so concurrent callers also back off, not just this one."""
        with self._lock:
            self._tokens = 0.0
            self._last = self._clock() + seconds


def _basic_auth(user: str, password: str) -> str:
    raw = f"{user}:{password}".encode()
    return "Basic " + base64.b64encode(raw).decode()


class ReadOnlyClient:
    """GET-only HTTP client with per-host concurrency caps, bounded retries and a deadline.

    `transport` exists so tests do not need a network. It takes a `urllib.request.Request` and
    returns a `Response`.
    """

    def __init__(
        self,
        *,
        host_concurrency: int = 8,
        host_concurrency_overrides: Mapping[str, int] | None = None,
        host_rate_limits: Mapping[str, float] | None = None,
        max_attempts: int = 6,
        backoff_base: float = 0.5,
        backoff_cap: float = 30.0,
        timeout: float = 30.0,
        deadline: float | None = None,
        transport: Callable[[urllib.request.Request, float], Response] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if host_concurrency < 1:
            raise ValueError("host_concurrency must be >= 1")
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        if not 0 < timeout < float("inf"):
            raise ValueError("timeout must be finite and > 0")
        self._host_concurrency = host_concurrency
        # gcom is one shared control plane and needs a lower cap than a per-tenant data-plane host.
        self._host_overrides = {h.lower(): n for h, n in (host_concurrency_overrides or {}).items()}
        self._max_attempts = max_attempts
        self._backoff_base = backoff_base
        self._backoff_cap = backoff_cap
        self._rate_config = {h.lower(): r for h, r in (host_rate_limits or {}).items()}
        self._limiters: dict[str, RateLimiter] = {}
        self._timeout = timeout
        self._transport = transport or _urllib_transport
        self._sleep = sleep
        self._clock = clock
        self._started = clock()
        self._deadline = deadline
        self._sem_lock = threading.Lock()
        self._semaphores: dict[str, threading.Semaphore] = {}
        self.attempts = Attempts()

    # -- public API ----------------------------------------------------------------

    def get(
        self,
        url: str,
        *,
        params: Mapping[str, object] | None = None,
        headers: Mapping[str, str] | None = None,
        bearer: str | None = None,
        basic: tuple[str, str] | None = None,
        guarded: bool = False,
        status_only: bool = False,
        synthetic: bool = False,
    ) -> Response:
        return self.request(
            "GET",
            url,
            params=params,
            headers=headers,
            bearer=bearer,
            basic=basic,
            guarded=guarded,
            status_only=status_only,
            synthetic=synthetic,
        )

    def request(
        self,
        method: str,
        url: str,
        *,
        params: Mapping[str, object] | None = None,
        headers: Mapping[str, str] | None = None,
        bearer: str | None = None,
        basic: tuple[str, str] | None = None,
        guarded: bool = False,
        status_only: bool = False,
        synthetic: bool = False,
    ) -> Response:
        if synthetic and not guarded:
            raise ValueError("synthetic body bound requires guarded transport")
        if status_only and not guarded:
            raise ValueError("status_only requires guarded transport")
        if method.upper() != "GET":
            raise MethodNotAllowed(
                f"{method} refused: this collector is read-only by construction (SPEC §8)"
            )
        full = _with_params(url, params)
        if synthetic:
            _validate_synthetic_route(full)
        req = urllib.request.Request(full, method="GET")
        for key, value in (headers or {}).items():
            req.add_header(key, value)
        if bearer:
            req.add_header("Authorization", f"Bearer {bearer}")
        if basic:
            req.add_header("Authorization", _basic_auth(*basic))
        if guarded:
            return self._send_guarded(
                req, _host_of(full), status_only=status_only, synthetic=synthetic
            )
        return self._send_with_retries(req, _host_of(full))

    def remaining(self) -> float:
        if self._deadline is None:
            return float("inf")
        return max(0.0, self._deadline - (self._clock() - self._started))

    # -- internals -----------------------------------------------------------------

    def _limiter(self, host: str) -> RateLimiter | None:
        rate = self._rate_config.get(host)
        if rate is None:
            return None
        with self._sem_lock:
            lim = self._limiters.get(host)
            if lim is None:
                lim = RateLimiter(rate, clock=self._clock, sleep=self._sleep)
                self._limiters[host] = lim
            return lim

    def _semaphore(self, host: str) -> threading.Semaphore:
        with self._sem_lock:
            sem = self._semaphores.get(host)
            if sem is None:
                limit = self._host_overrides.get(host, self._host_concurrency)
                sem = threading.Semaphore(limit)
                self._semaphores[host] = sem
            return sem

    def _send_guarded(
        self, req: urllib.request.Request, host: str, *, status_only: bool, synthetic: bool
    ) -> Response:
        """One fixed-route attempt; caller wait includes queue, DNS, connect and reads."""
        timeout = min(self._timeout, self.remaining())
        end = self._clock() + timeout
        try:
            return bounded_call(
                lambda: self._guarded_attempt(
                    req, host, end, status_only=status_only, synthetic=synthetic
                ),
                timeout,
            )
        except TimeoutError:
            raise DeadlineExceeded("guarded GET deadline") from None

    def _guarded_attempt(
        self,
        req: urllib.request.Request,
        host: str,
        end: float,
        *,
        status_only: bool,
        synthetic: bool,
    ) -> Response:
        # The worker owns the host slot, including if its caller has timed out.
        # Guarded socket reads additionally clamp to the remaining total budget.
        remaining = lambda: end - self._clock()
        limiter = self._limiter(host)
        if limiter is not None:
            limiter.acquire(deadline=end)
        sem = self._semaphore(host)
        wait = remaining()
        if wait <= 0 or not sem.acquire(timeout=wait):
            raise DeadlineExceeded("guarded GET deadline")
        oversized_slot = False
        max_bytes = MAX_SYNTHETIC_BYTES if synthetic else MAX_GUARDED_BYTES
        try:
            # Process-wide, not per host/client. The worker retains this slot even
            # after caller timeout, until its transport and body copy really exit.
            if synthetic and not status_only:
                wait = remaining()
                if wait <= 0 or not _SYNTHETIC_READS.acquire(timeout=wait):
                    raise DeadlineExceeded("Synthetic GET queue deadline")
                oversized_slot = True
            wait = remaining()
            if wait <= 0:
                raise DeadlineExceeded("guarded GET deadline")
            self.attempts.requests += 1
            if self._transport is _urllib_transport:
                resp = _guarded_transport(
                    req, remaining, status_only=status_only, max_bytes=max_bytes
                )
            else:
                # Injected network edge is trusted; enforce the output fences as well.
                resp = self._transport(req, wait)
                if status_only or not resp.ok:
                    resp = Response(resp.status, b"", resp.url, resp.headers)
                elif len(resp.body) > max_bytes:
                    raise ValueError("guarded GET response too large")
            if remaining() <= 0:
                raise DeadlineExceeded("guarded GET deadline")
            self.attempts.record(resp.status)
            return resp
        finally:
            if oversized_slot:
                _SYNTHETIC_READS.release()
            sem.release()

    def _send_with_retries(self, req: urllib.request.Request, host: str) -> Response:
        last: Response | Exception | None = None
        for attempt in range(1, self._max_attempts + 1):
            if self.remaining() <= 0:
                raise DeadlineExceeded(f"tier deadline reached before {req.full_url}")
            limiter = self._limiter(host)
            timeout = min(self._timeout, self.remaining())
            end = self._clock() + timeout
            try:
                resp = bounded_probe_call(lambda end=end: self._attempt(req, host, end), timeout)
            except Exception as exc:  # noqa: BLE001 - The bounded retry contract covers every transport failure, including injected edges.
                last = exc
            else:
                self.attempts.record(resp.status)
                if resp.ok or resp.status not in RETRY_STATUSES:
                    return resp
                last = resp

            if attempt == self._max_attempts:
                break
            self.attempts.retries += 1
            # A server that tells us how long to wait is more reliable than our own backoff curve.
            advised = last.retry_after() if isinstance(last, Response) else None
            if advised is not None:
                delay = min(self._backoff_cap, advised)
                if limiter is not None:
                    limiter.penalise(delay)
            else:
                delay = min(self._backoff_cap, self._backoff_base * (2 ** (attempt - 1)))
            delay += random.uniform(0, delay / 2) if delay else 0
            if delay >= self.remaining():
                raise DeadlineExceeded(f"backoff would exceed tier deadline for {req.full_url}")
            self._sleep(delay)

        if isinstance(last, Response):
            return last
        raise RuntimeError(f"GET {req.full_url} failed after {self._max_attempts} attempts: {last}")

    def _attempt(self, req: urllib.request.Request, host: str, end: float) -> Response:
        """A worker owns pacing and the host slot until the transport actually exits."""
        limiter = self._limiter(host)
        if limiter is not None:
            limiter.acquire(deadline=end)
        sem = self._semaphore(host)
        wait = end - self._clock()
        if wait <= 0 or not sem.acquire(timeout=wait):
            raise DeadlineExceeded("GET host queue deadline")
        try:
            wait = end - self._clock()
            if wait <= 0:
                raise DeadlineExceeded("GET deadline")
            self.attempts.requests += 1
            response = self._transport(req, wait)
            if self._clock() >= end:
                raise DeadlineExceeded("GET deadline")
            return response
        finally:
            sem.release()


def _with_params(url: str, params: Mapping[str, object] | None) -> str:
    if not params:
        return url
    pairs: list[tuple[str, str]] = []
    for key, value in params.items():
        if isinstance(value, (list, tuple)):
            pairs.extend((key, str(v)) for v in value)
        else:
            pairs.append((key, str(value)))
    sep = "&" if urllib.parse.urlparse(url).query else "?"
    return f"{url}{sep}{urllib.parse.urlencode(pairs)}"


def _host_of(url: str) -> str:
    return urllib.parse.urlparse(url).netloc.lower()


# A fence against a runaway body, well above the largest estate payload we expect.
MAX_RESPONSE_BYTES = 64 * 1024 * 1024
# Error bodies are only ever quoted in diagnostics, so they are truncated rather than refused.
MAX_ERROR_BYTES = 64 * 1024

MAX_GUARDED_BYTES = 2 * 1024 * 1024
MAX_SYNTHETIC_BYTES = 32 * 1024 * 1024
MAX_SYNTHETIC_READS = 2
_SYNTHETIC_READS = threading.BoundedSemaphore(MAX_SYNTHETIC_READS)


def _validate_synthetic_route(url: str) -> None:
    """The larger body profile grants no sibling route or query-bearing URL."""
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or not (
            parsed.path == "/api/datasources"
            or re.fullmatch(
                r"/api/datasources/proxy/uid/[A-Za-z0-9_-]{1,40}/sm/(check|probe)/list", parsed.path
            )
        )
    ):
        raise ValueError("invalid Synthetic GET route")


def run_label_probes[T](
    client: ReadOnlyClient,
    stacks: list[dict[str, Any]],
    *,
    concurrency: int,
    max_seconds: float,
    transport: Callable[[urllib.request.Request, float], Response],
    probe: Callable[
        [ReadOnlyClient, dict[str, Any], Callable[[urllib.request.Request, float], Response]], T
    ],
) -> dict[str, T]:
    """Run serial per-stack reads under a shared slice of the tier's budget, counting GETs and RPCs."""
    budget = min(max_seconds, client.remaining() / 4)
    counter_lock = threading.Lock()
    attempts = Attempts()

    def send(req: urllib.request.Request, timeout: float) -> Response:
        wait = min(timeout, bounded.remaining())
        if wait <= 0:
            raise TimeoutError("deadline")
        with counter_lock:
            attempts.requests += 1
        response = transport(req, wait)
        with counter_lock:
            attempts.record(response.status)
        return response

    bounded = ReadOnlyClient(max_attempts=1, timeout=10.0, deadline=budget, transport=send)
    selected = [s for s in stacks if str(s.get("status", "")).lower() != "paused"]
    with ThreadPoolExecutor(max_workers=max(1, min(concurrency, 8))) as pool:
        rows = pool.map(lambda s: probe(bounded, s, send), selected)
        result = {str(s["slug"]): row for s, row in zip(selected, rows, strict=True)}
    # A timed-out transport may still finish on a netbound worker. Merge only a consistent snapshot.
    with counter_lock:
        client.attempts.requests += attempts.requests
        for status, count in attempts.by_status.items():
            client.attempts.by_status[status] = client.attempts.by_status.get(status, 0) + count
    return result


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward credentials to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def open_https(req: urllib.request.Request, timeout: float):
    """Open a credentialed request: HTTPS only, and a 3xx surfaces as `HTTPError`.

    The method is the caller's, so the publishers and the provisioner share this. The collector's
    GET-only guard stays on `ReadOnlyClient`.
    """
    if urllib.parse.urlsplit(req.full_url).scheme != "https":
        raise ValueError("outbound requests require HTTPS")
    return urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout)


def read_capped(response) -> bytes:
    """The whole body, refusing one that is oversized or cut short."""
    body = response.read(MAX_RESPONSE_BYTES + 1)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("response too large")
    # `read(n)`, unlike `read()`, returns a truncated Content-Length body without complaint.
    missing = getattr(response, "length", None)
    if isinstance(missing, int) and missing > 0:
        raise http.client.IncompleteRead(body, missing)
    return body


class _DeadlineReader(io.RawIOBase):
    """Clamp every socket receive, including header reads, to the total budget."""

    def __init__(self, raw, sock, remaining):
        self.raw, self.sock, self.remaining = raw, sock, remaining

    def readable(self):
        return True

    def readinto(self, buffer):
        wait = self.remaining()
        if wait <= 0:
            raise DeadlineExceeded("guarded GET deadline")
        self.sock.settimeout(wait)
        result = self.raw.readinto(buffer)
        if self.remaining() <= 0:
            raise DeadlineExceeded("guarded GET deadline")
        return result

    def close(self):
        try:
            self.raw.close()
        finally:
            super().close()


class _DeadlineSocket:
    def __init__(self, sock, remaining):
        self.sock, self.remaining = sock, remaining

    def __getattr__(self, name):
        return getattr(self.sock, name)

    def makefile(self, mode, buffering=None):
        # HTTPResponse uses rb; retain socket.makefile's ownership/reference counting.
        if mode != "rb":
            raise ValueError("unexpected guarded socket mode")
        raw = self.sock.makefile("rb", buffering=0)
        return io.BufferedReader(_DeadlineReader(raw, self.sock, self.remaining))


class _ProbeConnections:
    """Sockets belong to a single serial stack probe, not to the netbound workers it borrows."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._closed = False
        self._idle: dict[str, http.client.HTTPSConnection] = {}

    def take(self, host: str) -> http.client.HTTPSConnection | None:
        with self._lock:
            return self._idle.pop(host, None)

    def recycle(self, host: str, connection: http.client.HTTPSConnection) -> None:
        # A timed-out worker may finish after another request has opened a replacement.
        with self._lock:
            if not self._closed and host not in self._idle:
                self._idle[host] = connection
                return
        connection.close()

    def close(self) -> None:
        with self._lock:
            self._closed = True
            idle, self._idle = self._idle, {}
        for connection in idle.values():
            connection.close()


_probe_connections: ContextVar[_ProbeConnections | None] = ContextVar(
    "label_probe_connections", default=None
)


@contextmanager
def label_probe_connections() -> Generator[None]:
    """Keep a probe thread's connections for one stack, without sharing across stacks."""
    connections = _ProbeConnections()
    token = _probe_connections.set(connections)
    try:
        yield
    finally:
        _probe_connections.reset(token)
        connections.close()


def bounded_probe_call[T](operation: Callable[[], T], timeout: float) -> T:
    """Carry probe affinity across the existing caller deadline and worker cap."""
    if _probe_connections.get() is None:
        return bounded_call(operation, timeout)
    context = copy_context()
    return bounded_call(lambda: context.run(operation), timeout)


class _LabelHTTPSHandler(urllib.request.HTTPSHandler):
    """Lease a direct connection until this request's capped reader has finished."""

    def __init__(self, tls: ssl.SSLContext, remaining: Callable[[], float]) -> None:
        super().__init__(context=tls)
        self._tls = tls
        self._remaining = remaining
        self._pool = _probe_connections.get()
        self._connection: http.client.HTTPSConnection | None = None
        self._host = ""
        self._reusable = False

    def https_open(self, req):
        # Preserve urllib's proxy/tunnel and auth behaviour; only direct reads reuse sockets.
        if self._pool is None or req._tunnel_host or req.has_proxy():
            return super().https_open(req)
        self._host = req.host.lower()
        wait = self._remaining()
        if wait <= 0:
            raise TimeoutError("deadline")
        conn = self._pool.take(self._host)
        self._connection = conn = conn or http.client.HTTPSConnection(
            req.host, timeout=wait, context=self._tls
        )
        if conn.sock is None:
            conn.connect()
        wait = self._remaining()
        if wait <= 0:
            raise TimeoutError("deadline")
        if not isinstance(conn.sock, _DeadlineSocket):
            conn.sock = _DeadlineSocket(conn.sock, self._remaining)
        else:
            conn.sock.remaining = self._remaining
        conn.sock.settimeout(wait)
        headers = dict(req.unredirected_hdrs)
        headers.update(req.headers)
        # A peer can close an idle connection without notice. Do not replay a failed request.
        conn.request(req.get_method(), req.selector, req.data, headers)
        response = conn.getresponse()
        response.url = req.full_url
        # Match urllib's HTTPSHandler response shape for its HTTPErrorProcessor.
        response.msg = response.reason  # ty: ignore[invalid-assignment]
        return response

    def complete(self, response) -> None:
        if (
            self._connection is None
            or self._remaining() <= 0
            or response.status != 200
            or not response.isclosed()
        ):
            return
        # The risk reader's status/cap policy is unchanged. Reuse only an unambiguously framed body.
        lengths = response.headers.get_all("Content-Length") or []
        encodings = response.headers.get_all("Transfer-Encoding") or []
        self._reusable = (response.length == 0 and len(lengths) == 1 and not encodings) or (
            response.chunked and not lengths and [v.lower() for v in encodings] == ["chunked"]
        )

    def close(self) -> None:
        conn = self._connection
        if conn is None:
            return
        if self._reusable and conn.sock is not None and self._pool is not None:
            self._pool.recycle(self._host, conn)
        else:
            conn.close()


def label_https_opener():
    """Share TLS setup across the bounded label-risk reads without sharing their sockets."""
    tls = ssl.create_default_context()
    tls.set_alpn_protocols(["http/1.1"])
    if tls.post_handshake_auth is not None:
        tls.post_handshake_auth = True

    @contextmanager
    def open_response(req: urllib.request.Request, remaining: Callable[[], float]):
        if urllib.parse.urlsplit(req.full_url).scheme != "https":
            raise ValueError("bounded label reads require HTTPS")
        handler = _LabelHTTPSHandler(tls, remaining)
        opener = urllib.request.build_opener(NoRedirect(), handler)
        try:
            wait = remaining()
            if wait <= 0:
                raise TimeoutError("deadline")
            with opener.open(req, timeout=wait) as response:
                yield response
                handler.complete(response)
        finally:
            handler.close()

    return open_response


class _GuardedHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, remaining):
        super().__init__()
        self.remaining = remaining

    def https_open(self, req):
        remaining = self.remaining

        class Connection(http.client.HTTPSConnection):
            def connect(self):
                super().connect()
                if remaining() <= 0:
                    self.close()
                    raise DeadlineExceeded("guarded GET deadline")
                self.sock.settimeout(remaining())
                self.sock = _DeadlineSocket(self.sock, remaining)

        # HTTPSHandler sets _context in CPython; its typeshed stub omits the attribute.
        return self.do_open(Connection, req, context=self._context)  # ty: ignore[missing-attribute]


def _guarded_transport(req, remaining, *, status_only, max_bytes=MAX_GUARDED_BYTES):
    """No redirect or error body. Read at most the selected cap plus one sentinel.

    DNS resolution and initial TCP/TLS connect run behind netbound's caller fence;
    urllib cannot interrupt DNS. A surviving worker retains its bounded pool/host slot.
    Header/body socket receives use the remaining total budget, not a renewed timeout.
    JSON parsing is subsequent bounded local work, not part of the network deadline.
    """
    if urllib.parse.urlsplit(req.full_url).scheme != "https":
        raise ValueError("guarded GET requires HTTPS")
    opener = urllib.request.build_opener(NoRedirect(), _GuardedHTTPSHandler(remaining))
    try:
        response = opener.open(req, timeout=remaining())
    except urllib.error.HTTPError as exc:
        response = exc
    with response as fh:
        status = fh.code
        if status_only or not 200 <= status < 300:
            return Response(status, b"", req.full_url, dict(fh.headers))
        # read1 deliberately does not wait to fill its buffer, but unlike read() it
        # does not enforce Content-Length completeness itself. Preserve that fence.
        raw_length = fh.headers.get("Content-Length")
        expected = None
        if raw_length is not None:
            if not raw_length.isascii() or not raw_length.isdigit():
                raise ValueError("invalid guarded GET content length")
            expected = int(raw_length)
            if expected > max_bytes:
                raise ValueError("guarded GET response too large")
        body = bytearray()
        while True:
            if remaining() <= 0:
                raise DeadlineExceeded("guarded GET deadline")
            chunk = fh.read1(min(64 * 1024, max_bytes + 1 - len(body)))
            if remaining() <= 0:
                raise DeadlineExceeded("guarded GET deadline")
            if not chunk:
                break
            body.extend(chunk)
            if len(body) > max_bytes:
                raise ValueError("guarded GET response too large")
        if expected is not None and len(body) != expected:
            raise ValueError("incomplete guarded GET response")
        return Response(status, bytes(body), req.full_url, dict(fh.headers))


def _urllib_transport(req: urllib.request.Request, timeout: float) -> Response:
    try:
        with open_https(req, timeout) as fh:
            return Response(
                status=fh.status, body=read_capped(fh), url=req.full_url, headers=dict(fh.headers)
            )
    except urllib.error.HTTPError as exc:
        # An HTTP error status is data, not an exception - retry logic decides what to do with it.
        return Response(
            status=exc.code,
            body=exc.read(MAX_ERROR_BYTES),
            url=req.full_url,
            headers=dict(exc.headers),
        )
