"""Architectural and boundary invariants pushed from AGENTS.md into static checks."""

from __future__ import annotations

import ast
import pathlib
import re
import subprocess

from collector.httpclient import Response
from collector.sources import ai_billing, capability_adoption

ROOT = pathlib.Path(__file__).resolve().parent.parent
COLLECTOR = ROOT / "collector"
SOURCES = COLLECTOR / "sources"
PILLARS = COLLECTOR / "pillars"
DASHBOARDS = COLLECTOR / "dashboards"

BANNED_HTTP_LIBS = frozenset({"requests", "httpx", "aiohttp", "urllib3"})
BANNED_LLM_LIBS = frozenset({"anthropic", "openai", "google.genai", "litellm", "langchain"})

APPROVED_URLLIB_COLLECTOR_MODULES = frozenset(
    {
        "collector/httpclient.py",
        "collector/runtime_identity.py",
        "collector/emit/loki.py",
        "collector/emit/mimir.py",
        "collector/sources/dataplane.py",
        "collector/sources/label_risk.py",
        "collector/sources/label_inventory.py",
        "collector/sources/usage_insights.py",
    }
)
APPROVED_POST_SOURCES = frozenset(
    {
        "collector/sources/dataplane.py",
        "collector/sources/label_risk.py",
    }
)

EXACT_200_SOURCE_MODULES = (
    "ai_billing.py",
    "capability_adoption.py",
    "cloud_accounts.py",
    "faro_apps.py",
    "irm_alert_groups.py",
    "irm_integrations.py",
    "label_inventory.py",
    "library_panels.py",
    "loki_volume.py",
    "ml_jobs.py",
    "pdc_networks.py",
    "playlists.py",
    "plugin_catalog.py",
    "reports.py",
    "rule_inventory.py",
)

LOKI_READ_MODULES = (
    "label_inventory.py",
    "label_risk.py",
    "loki_config.py",
    "loki_volume.py",
    "rule_inventory.py",
    "signal_inventory.py",
    "usage_insights.py",
)

REGION_LITERAL_RE = re.compile(r"\bprod-(?:us|eu|ap|au|ca|gb|sa)-[a-z0-9-]+-\d+\b")
SELECTOR_RE = re.compile(r"grafanacloud_[a-z0-9_]+\{([^}]*)\}")
HOME_DIR_PATH_RE = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")


def _py_files(*dirs: pathlib.Path) -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for base in dirs:
        if base.is_file():
            files.append(base)
        else:
            files.extend(sorted(base.rglob("*.py")))
    return files


def _imported_modules(tree: ast.AST) -> set[str]:
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module)
    return mods


def _docstring_node_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            ids.add(id(node.body[0].value))
    return ids


def test_no_banned_http_or_llm_imports_anywhere():
    banned = BANNED_HTTP_LIBS | BANNED_LLM_LIBS
    offenders: list[str] = []
    for path in _py_files(COLLECTOR, ROOT / "bin", ROOT / "scan.py", ROOT / "tests"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for mod in _imported_modules(tree):
            if any(mod == b or mod.startswith(b + ".") for b in banned):
                offenders.append(f"{path.relative_to(ROOT)}:{mod}")
    assert offenders == []


def test_collector_layer_import_isolation():
    offenders: list[str] = []
    for path in _py_files(COLLECTOR):
        rel = str(path.relative_to(ROOT))
        mods = _imported_modules(ast.parse(path.read_text(), filename=str(path)))
        for mod in sorted(mods):
            if mod in {"bin", "tests"} or mod.startswith(("bin.", "tests.")):
                offenders.append(f"{rel} imports {mod}")
            if path.is_relative_to(SOURCES) and (
                mod == "collector.awsio"
                or mod.startswith(("collector.pillars", "collector.dashboards", "collector.emit"))
            ):
                offenders.append(f"{rel} imports {mod}")
            if (path.is_relative_to(PILLARS) or path.is_relative_to(DASHBOARDS)) and mod in {
                "collector.awsio",
                "collector.httpclient",
                "collector.emit.loki",
                "collector.emit.mimir",
                "collector.emit.s3",
            }:
                offenders.append(f"{rel} imports {mod}")
    assert offenders == []


def test_urllib_request_and_post_boundaries():
    urllib_offenders: list[str] = []
    post_offenders: list[str] = []

    for path in _py_files(COLLECTOR, ROOT / "scan.py"):
        rel = str(path.relative_to(ROOT))
        tree = ast.parse(path.read_text(), filename=str(path))
        mods = _imported_modules(tree)

        uses_urllib_request = "urllib.request" in mods
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module == "urllib"
                and any(a.name == "request" for a in node.names)
            ):
                uses_urllib_request = True
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id == "urllib"
                and node.attr == "request"
            ):
                uses_urllib_request = True

        if rel == "scan.py":
            # scan.py retains `import urllib.request` solely as a test patch seam.
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Attribute)
                    and node.value.attr == "request"
                    and node.attr in {"urlopen", "build_opener", "Request"}
                ):
                    urllib_offenders.append(f"{rel}:{node.lineno}")
            continue

        if uses_urllib_request and rel not in APPROVED_URLLIB_COLLECTOR_MODULES:
            urllib_offenders.append(rel)

        if path.is_relative_to(SOURCES) and rel not in APPROVED_POST_SOURCES:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    is_request_ctor = (
                        isinstance(func, ast.Attribute) and func.attr == "Request"
                    ) or (isinstance(func, ast.Name) and func.id == "Request")
                    if is_request_ctor:
                        for kw in node.keywords:
                            if kw.arg == "method" and not (
                                isinstance(kw.value, ast.Constant)
                                and str(kw.value.value).upper() == "GET"
                            ):
                                post_offenders.append(f"{rel}:{node.lineno}")

    assert urllib_offenders == []
    assert post_offenders == []


def test_exact_200_sources_never_use_ok_and_response_ok_is_2xx():
    # Response.ok must preserve standard 2xx semantics; exact-200 sources check status == 200.
    assert Response(200, b"", "https://example.test").ok is True
    assert Response(206, b"", "https://example.test").ok is True
    assert Response(300, b"", "https://example.test").ok is False

    offenders: list[str] = []
    for name in EXACT_200_SOURCE_MODULES:
        path = SOURCES / name
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr == "ok":
                offenders.append(f"{name}:{node.lineno}")
    assert offenders == []


def test_loki_wrapper_header_scoped_to_explicit_loki_reads():
    shared_offenders: list[str] = []
    for path in _py_files(COLLECTOR / "httpclient.py", COLLECTOR / "emit"):
        text = path.read_text()
        if "LOKI_READ_HEADERS" in text or "X-Loki-Disable-Pipeline-Wrappers" in text:
            shared_offenders.append(str(path.relative_to(ROOT)))
    assert shared_offenders == []

    missing_header: list[str] = []
    for name in LOKI_READ_MODULES:
        path = SOURCES / name
        text = path.read_text()
        if "LOKI_READ_HEADERS" not in text:
            missing_header.append(name)
    assert missing_header == []


def test_promql_usage_selectors_keep_ignore_usage_and_month_scoping():
    for key, expr in {
        **capability_adoption.QUERIES,
        **capability_adoption.FOOTPRINT_QUERIES,
    }.items():
        selectors = SELECTOR_RE.findall(expr)
        assert selectors, f"{key} has no metric selector"
        for labels in selectors:
            assert '__ignore_usage__=""' in labels, f"{key} missing __ignore_usage__: {expr}"

    for key, expr in ai_billing.queries(month_start=1_700_000_000).items():
        selectors = SELECTOR_RE.findall(expr)
        assert selectors, f"{key} has no metric selector"
        for labels in selectors:
            assert '__ignore_usage__=""' in labels, f"{key} missing __ignore_usage__: {expr}"
        if "grafanacloud_ai_tokens_total_tokens" in expr or "user_total_tokens" in expr:
            assert "@ 1700000000" in expr, f"{key} dropped month-start @ scoping: {expr}"

    for mod_path in (SOURCES / "capability_adoption.py", SOURCES / "ai_billing.py"):
        tree = ast.parse(mod_path.read_text(), filename=str(mod_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                for key_node in node.keys:
                    assert not (
                        isinstance(key_node, ast.Constant) and key_node.value == "__ignore_usage__"
                    ), f"{mod_path.name}:{node.lineno} passes __ignore_usage__ as a URL param"


def test_no_hardcoded_grafana_region_slugs_in_runtime_code():
    offenders: list[str] = []
    for path in _py_files(COLLECTOR, ROOT / "bin", ROOT / "scan.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        doc_ids = _docstring_node_ids(tree)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in doc_ids
                and REGION_LITERAL_RE.search(node.value)
            ):
                offenders.append(f"{path.relative_to(ROOT)}:{node.lineno}:{node.value!r}")
    assert offenders == []


def test_ml_jobs_drops_grafana_api_key_before_guard_resource():
    path = SOURCES / "ml_jobs.py"
    tree = ast.parse(path.read_text(), filename=str(path))
    fetch = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "fetch_ml_jobs"
    )
    pop_lines = [
        n.lineno
        for n in ast.walk(fetch)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr == "pop"
        and n.args
        and isinstance(n.args[0], ast.Constant)
        and n.args[0].value == "grafanaApiKey"
    ]
    guard_lines = [
        n.lineno
        for n in ast.walk(fetch)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "guard_resource"
    ]
    assert pop_lines and guard_lines and max(pop_lines) < min(guard_lines)


def test_no_absolute_home_directory_paths_in_tracked_files():
    if not (ROOT / ".git").exists():
        return
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    offenders: list[str] = []
    for raw_rel in tracked.split(b"\0"):
        if not raw_rel:
            continue
        rel = raw_rel.decode("utf-8", "replace")
        path = ROOT / rel
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        for lineno, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
            for match in HOME_DIR_PATH_RE.finditer(line):
                if rel == "Dockerfile" and match.group(0) == "/" + "home/collector":
                    continue
                offenders.append(f"{rel}:{lineno}:{match.group(0)}")
    assert offenders == []
