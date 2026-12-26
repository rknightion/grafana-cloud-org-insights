"""Replay the edge image change gate with real Git trees and a stubbed Checks API."""

import json
import os
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"


def test_edge_publish():
    edge = WORKFLOWS / "edge-publish.yml"
    assert edge.is_file(), "Edge publication has no post-CI image input gate"
    script = re.search(
        r"^        run: \|\n((?:^          .*\n|^\n)+)", edge.read_text(), re.MULTILINE
    )
    assert script is not None, "Edge publication does not check which image inputs changed"

    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        checkout = scratch / "checkout"
        checkout.mkdir()
        output = scratch / "output"
        gh = scratch / "gh"
        gh.write_text(
            '#!/bin/sh\n[ "$*" = "api repos/owner/repo/check-suites/42" ] || exit 1\n'
            'printf "%s\\n" "$CHECK_SUITE"\n'
        )
        gh.chmod(0o755)
        env = {
            "PATH": f"{scratch}:{os.environ.get('PATH', os.defpath)}",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.test",
            "GIT_COMMITTER_EMAIL": "fixture@example.test",
        }

        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=checkout, env=env, text=True, timeout=5
            ).strip()

        def commit(path, contents):
            (checkout / path).write_text(contents)
            git("add", "--", path)
            git("commit", "-qm", "fixture")
            return git("rev-parse", "HEAD")

        def detect(
            before,
            head,
            *,
            latest=None,
            workflow_sha=None,
            ref="refs/heads/main",
            checkout_sha=None,
        ):
            git("update-ref", "refs/remotes/origin/main", latest or head)
            git("checkout", "--quiet", "--detach", checkout_sha or head)
            output.write_text("")
            done = subprocess.run(
                ["bash", "--noprofile", "--norc", "-c", textwrap.dedent(script[1])],
                cwd=checkout,
                env={
                    **env,
                    "GITHUB_OUTPUT": str(output),
                    "GITHUB_REPOSITORY": "owner/repo",
                    "GITHUB_REF": ref,
                    "GITHUB_SHA": workflow_sha or head,
                    "CHECK_SUITE_ID": "42",
                    "HEAD_SHA": head,
                    "CHECK_SUITE": json.dumps(
                        {"before": before, "after": head, "head_sha": head, "head_branch": "main"}
                    ),
                },
                check=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
            return done, output.read_text()

        git("init", "-q")
        base = commit("scan.py", "image code\n")
        docs = commit("README.md", "docs only\n")
        done, result = detect(base, docs)
        assert done.returncode == 0 and result == "changed=false\n", (done, result)

        commit("scan.py", "changed image code\n")
        tip = commit("README.md", "docs-only tip of a multi-commit push\n")
        done, result = detect(docs, tip)
        assert done.returncode == 0 and result == "changed=true\n", (done, result)

        ignore = commit(".dockerignore", "*.md\n")
        done, result = detect(tip, ignore)
        assert done.returncode == 0 and result == "changed=true\n", (done, result)

        done, result = detect("missing", tip)
        assert done.returncode != 0 and result == "", (done, result)

        git("checkout", "--quiet", "--detach", ignore)
        later_docs = commit("README.md", "later docs-only push\n")
        later_image = commit("scan.py", "newer image code\n")
        done, result = detect(tip, ignore, latest=later_image)
        assert done.returncode == 0 and result == "changed=false\n", (
            "Stale CI would publish an older image",
            done,
            result,
        )

        done, result = detect(tip, ignore, latest=later_docs, workflow_sha=later_docs)
        assert done.returncode == 0 and result == "changed=true\n", (done, result)
        assert "::warning::" in done.stdout and ignore in done.stdout and later_docs in done.stdout

        for mismatch in (
            {"ref": "refs/heads/other"},
            {"checkout_sha": tip},
            {"latest": tip},
            {"workflow_sha": tip},
        ):
            done, result = detect(tip, ignore, **mismatch)
            assert done.returncode != 0 and result == "", (mismatch, done, result)
