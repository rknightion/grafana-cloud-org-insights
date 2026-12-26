"""Test-wide configuration.

`collector.dashboards.build` resolves its view source at import time, so this has to run before any
test module imports it. pytest loads `conftest.py` first, which is exactly the hook that guarantees it.

Pointing the suite at `testdata/views/` is what makes the dashboard tests runnable with no AWS
credentials and no deployed bucket. Those views are composed from `tests/fixtures/compose_inputs.json`
by the pillars themselves, so a column spec asserted here is one the code really produces rather than
one somebody wrote down.
"""

from __future__ import annotations

import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent

os.environ.setdefault("GCINSIGHT_VIEWS_DIR", str(ROOT / "testdata" / "views"))
# The Infinity datasource URL is baked into a published dashboard, so it cannot fall back to a local
# directory. A placeholder keeps `bucket_url()` answerable in tests without implying a real bucket.
os.environ.setdefault("GCINSIGHT_S3_BUCKET", "gcinsight-test-bucket")

# The suite is offline by construction. boto3's default chain would otherwise read a developer's SSO
# profile or instance metadata, and a missed fake could reach a real account. Point every service at a
# discard port and empty the shared config, so a test that escapes its stub fails immediately instead
# of performing a live read or write.
os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
os.environ["AWS_CONFIG_FILE"] = os.devnull
os.environ["AWS_SHARED_CREDENTIALS_FILE"] = os.devnull
os.environ["AWS_ENDPOINT_URL"] = "http://127.0.0.1:9"


@pytest.fixture(autouse=True)
def no_stack_groups_object(monkeypatch):
    """The synthetic deployment has no grouping policy unless a test supplies an S3 response."""
    from collector import awsio

    get_object = awsio.get_object

    def read(bucket, key, **kwargs):
        if key == "config/stack-groups.csv":
            raise awsio.NotFound("GetObject", code="NoSuchKey", status=404)
        return get_object(bucket, key, **kwargs)

    monkeypatch.setattr(awsio, "get_object", read)
