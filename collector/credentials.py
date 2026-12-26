"""Read the per-stack credential store. READ ONLY - the collector cannot write or delete a token.

The store is SSM Parameter Store `SecureString`, one parameter per stack at
`/gcinsight/stack-token/<slug>` (PLAN 17D). `bin/provision.py` owns every write; this module owns
the only read path the collector has, and deliberately exposes no `put` or `delete` so a collector bug
cannot reach them. The IAM split is the same shape: the collector task role holds
`GetParameter{,s,sByPath}` + `kms:Decrypt` and nothing else.

**One paginated sweep, never a call per stack.** `GetParametersByPath` returns 10 per page, so the
estate costs ~27 API requests through one boto3 client. A per-stack `GetParameter` would cost 269
requests, and the rejected pre-pagination shape cost 269 fresh Python processes at roughly a second
each - 4.5 minutes of a Fargate task's life spent starting interpreters, measured 2026-08-20.

A parameter whose JSON will not parse is treated as **absent**, not as a crash: that is exactly the state
a half-finished provisioning write leaves behind, and the repair for it is for the provisioner to re-mint.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from typing import Any

from collector import awsio, identity

SSM_PREFIX = identity.env("GCINSIGHT_STACK_TOKEN_PREFIX", "/gcinsight/stack-token")
SSM_REGION = os.environ.get("GCINSIGHT_SSM_REGION", "eu-west-1").strip() or "eu-west-1"

type Loader = Callable[[], dict[str, dict[str, Any]]]


class StoreUnavailable(RuntimeError):
    """The credential store could not be read at all - not the same as 'no stacks have a token'.

    Distinguished on purpose. An empty sweep and a failed sweep look identical downstream, and treating
    an IAM or network failure as "the whole estate is missing its credential" would fire the coverage
    alert on all 273 stacks and publish an estate of zeros.
    """


def ssm_path(slug: str) -> str:
    return f"{SSM_PREFIX}/{slug}"


def load_all() -> dict[str, dict[str, Any]]:
    """Every stored credential record, keyed by slug, from one paginated sweep."""
    out: dict[str, dict[str, Any]] = {}
    try:
        parameters = awsio.get_parameters_by_path(
            SSM_PREFIX, region=SSM_REGION, recursive=True, with_decryption=True
        )
    except awsio.AwsError as exc:
        raise StoreUnavailable(f"ssm get-parameters-by-path {SSM_PREFIX} failed: {exc}") from exc
    for param in parameters:
        slug = str(param.get("Name", "")).rsplit("/", 1)[-1]
        try:
            record = json.loads(param.get("Value") or "")
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("token"):
            out[slug] = record
    return out
