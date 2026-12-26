"""The public-repository identifier gate scans reachable history, not only HEAD."""

from __future__ import annotations

import os
import pathlib
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class IdentifierGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name) / "repo"
        (self.repo / "bin").mkdir(parents=True)
        shutil.copy(ROOT / "bin" / "check-customer-identifiers", self.repo / "bin")
        shutil.copy(ROOT / "justfile", self.repo / "justfile")
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.repo, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.invalid"], cwd=self.repo, check=True
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def commit(self, message: str) -> None:
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", message], cwd=self.repo, check=True)

    def patterns_file(self, pattern: str) -> str:
        path = self.repo.parent / "patterns.txt"
        path.write_text(pattern + "\n")
        return str(path)

    def git_shim(self, script: str) -> pathlib.Path:
        git = shutil.which("git")
        assert git is not None
        directory = self.repo.parent / "shim"
        directory.mkdir()
        shim = directory / "git"
        shim.write_text(f'#!/usr/bin/env bash\n{script}\nexec {shlex.quote(git)} "$@"\n')
        shim.chmod(0o755)
        return directory

    def run_gate(
        self, *args: str, shim: pathlib.Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        if "--patterns-file" in args:
            env.pop("GCINSIGHT_CUSTOMER_IDENTIFIER_PATTERN", None)
        else:
            env["GCINSIGHT_CUSTOMER_IDENTIFIER_PATTERN"] = "forbidden-customer"
        if shim is not None:
            env["PATH"] = f"{shim}{os.pathsep}{env['PATH']}"
        return subprocess.run(
            [str(self.repo / "bin" / "check-customer-identifiers"), *args],
            cwd=self.repo,
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )

    def test_gate_refuses_to_run_without_external_patterns(self):
        result = subprocess.run(
            [str(self.repo / "bin" / "check-customer-identifiers")],
            cwd=self.repo,
            text=True,
            capture_output=True,
            check=False,
            env={"PATH": os.environ["PATH"]},
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("provide --patterns-file", result.stderr)

    def test_gate_fails_closed_on_an_invalid_pattern(self):
        env = os.environ.copy()
        env["GCINSIGHT_CUSTOMER_IDENTIFIER_PATTERN"] = "["
        result = subprocess.run(
            [str(self.repo / "bin" / "check-customer-identifiers")],
            cwd=self.repo,
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("unable to scan", result.stderr)

    def test_gate_ignores_the_repo_local_virtualenv(self):
        venv_marker = self.repo / ".venv" / "marker.txt"
        venv_marker.parent.mkdir()
        venv_marker.write_text("forbidden-customer\n")

        result = self.run_gate()

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_gate_rejects_a_tracked_virtualenv(self):
        venv_marker = self.repo / ".venv" / "marker.txt"
        venv_marker.parent.mkdir()
        venv_marker.write_text("forbidden-customer\n")
        subprocess.run(["git", "add", "-f", ".venv/marker.txt"], cwd=self.repo, check=True)

        result = self.run_gate()

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(".venv must not be tracked", result.stderr)

    def test_gate_rejects_a_tracked_nested_virtualenv(self):
        venv_marker = self.repo / "tools" / ".venv" / "marker.txt"
        venv_marker.parent.mkdir(parents=True)
        venv_marker.write_text("forbidden-customer\n")
        subprocess.run(["git", "add", "-f", "tools/.venv/marker.txt"], cwd=self.repo, check=True)

        result = self.run_gate()

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(".venv must not be tracked", result.stderr)

    def test_history_mode_rejects_a_leak_removed_from_head(self):
        (self.repo / "artifact.txt").write_text("forbidden-customer\n")
        self.commit("add unsafe fixture")
        (self.repo / "artifact.txt").write_text("synthetic fixture\n")
        self.commit("anonymise fixture")

        self.assertEqual(self.run_gate().returncode, 0)
        history = self.run_gate(
            "--history", "--patterns-file", self.patterns_file("forbidden-customer")
        )
        self.assertEqual(history.returncode, 1)
        self.assertIn("historical file content", history.stderr)
        self.assertNotIn("forbidden-customer", history.stderr)

    def test_history_mode_rejects_a_leak_in_commit_metadata(self):
        (self.repo / "artifact.txt").write_text("synthetic fixture\n")
        self.commit("mention forbidden-customer in history")

        history = self.run_gate(
            "--history", "--patterns-file", self.patterns_file("forbidden-customer")
        )
        self.assertEqual(history.returncode, 1)
        self.assertIn("commit metadata", history.stderr)
        self.assertNotIn("forbidden-customer", history.stderr)

    def test_history_mode_rejects_a_leak_in_an_author_name(self):
        (self.repo / "artifact.txt").write_text("synthetic fixture\n")
        self.git("add", ".")
        self.git(
            "commit", "-qm", "add fixture", "--author=Forbidden-Customer <test@example.invalid>"
        )
        commit = self.git("rev-parse", "HEAD")

        history = self.run_gate(
            "--history", "--patterns-file", self.patterns_file("^forbidden-customer$")
        )
        self.assertEqual(history.returncode, 1)
        self.assertIn(f"{commit}: commit metadata", history.stderr)
        self.assertNotIn("Forbidden-Customer", history.stderr)

    def test_history_mode_rejects_a_leak_in_an_old_path_name(self):
        leaked = self.repo / "forbidden-customer\nnotes.txt"
        leaked.write_text("synthetic fixture\n")
        self.commit("add fixture")
        first = self.git("rev-parse", "HEAD")
        (self.repo / "unrelated").write_text("synthetic fixture\n")
        self.commit("add unrelated fixture")
        second = self.git("rev-parse", "HEAD")
        leaked.rename(self.repo / "fixture-notes.txt")
        self.commit("rename fixture")

        pattern = self.patterns_file(r'^"forbidden-customer\\nnotes\.txt"$')
        history = self.run_gate("--history", "--patterns-file", pattern)
        self.assertEqual(history.returncode, 1)
        self.assertIn(f"{first}: historical path name", history.stderr)
        self.assertIn(f"{second}: historical path name", history.stderr)
        self.assertNotIn("forbidden-customer", history.stderr)

    def test_history_mode_fails_closed_when_git_fails(self):
        self.commit("add fixture")
        shim = self.git_shim('if [ "$3" = rev-list ]; then exit 73; fi')
        history = self.run_gate(
            "--history", "--patterns-file", self.patterns_file("absent-marker"), shim=shim
        )
        self.assertEqual(history.returncode, 2, history.stderr)
        self.assertNotIn("customer identifier history: clean", history.stdout)

    def test_history_mode_stays_within_git_process_budget(self):
        artifact = self.repo / "artifact.txt"
        for index in range(12):
            artifact.write_text(f"synthetic fixture {index}\n")
            self.commit("add fixture")
        calls = self.repo.parent / "git-calls"
        shim = self.git_shim(f'printf "%s\\n" "$3" >> {shlex.quote(str(calls))}')

        history = self.run_gate(
            "--history", "--patterns-file", self.patterns_file("absent-marker"), shim=shim
        )
        self.assertEqual(history.returncode, 0, history.stderr)
        self.assertLessEqual(
            len(calls.read_text().splitlines()), 12, "history scan starts too many Git processes"
        )

    def git(self, *args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def test_origin_history_ignores_local_only_refs_but_rejects_origin_history(self):
        (self.repo / "artifact.txt").write_text("synthetic fixture\n")
        self.commit("clean origin fixture")
        clean = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", clean)
        (self.repo / "artifact.txt").write_text("forbidden-customer\n")
        self.commit("unsafe local fixture")
        unsafe = self.git("rev-parse", "HEAD")
        self.git("tag", "local-only-fixture", unsafe)
        self.git("checkout", "--detach", clean)

        result = self.run_gate("--history", "--origin-refs")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-parse", "refs/tags/local-only-fixture"), unsafe)
        for ci, expected in (("", 0), ("true", 1)):
            env = os.environ.copy()
            env["CI"] = ci
            env["GCINSIGHT_CUSTOMER_IDENTIFIER_PATTERN"] = "forbidden-customer"
            recipe = subprocess.run(
                ["just", "check-identifiers"],
                cwd=self.repo,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(recipe.returncode, expected, recipe.stderr)
        self.git("update-ref", "refs/remotes/origin/topic", unsafe)
        result = self.run_gate("--history", "--origin-refs")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("historical file content", result.stderr)

    def test_origin_history_includes_unpushed_head_only_on_origin_tracking_branch(self):
        (self.repo / "artifact.txt").write_text("synthetic fixture\n")
        self.commit("clean origin fixture")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("config", "remote.origin.url", "https://example.invalid/synthetic.git")
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.git("branch", "--set-upstream-to=origin/main")
        (self.repo / "artifact.txt").write_text("updated synthetic fixture\n")
        self.commit("mention forbidden-customer in local metadata")

        result = self.run_gate("--history", "--origin-refs")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("commit metadata", result.stderr)
        self.git("branch", "--unset-upstream")
        result = self.run_gate("--history", "--origin-refs")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_origin_history_fails_closed_without_origin_refs(self):
        (self.repo / "artifact.txt").write_text("synthetic fixture\n")
        self.commit("clean local fixture")
        result = self.run_gate("--history", "--origin-refs")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("requires origin refs", result.stderr)

    def test_history_mode_accepts_a_clean_lineage(self):
        (self.repo / "artifact.txt").write_text("synthetic fixture\n")
        self.commit("add synthetic fixture")

        result = self.run_gate("--history")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("customer identifier history: clean", result.stdout)


if __name__ == "__main__":
    unittest.main()
