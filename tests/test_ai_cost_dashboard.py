"""Cost queries must deduct shared allowances before aggregating identities or stacks."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from collector.dashboards import ai_cost, build


class AICostDashboardTest(unittest.TestCase):
    def document(self):
        with tempfile.TemporaryDirectory() as directory:
            for view in ("ai_cost_current", "ai_cost_monthly", "ai_cost_stacks"):
                Path(directory, view + ".json").write_text(json.dumps({"rows": []}))
            with (
                mock.patch.object(build, "BUCKET", "synthetic"),
                mock.patch.object(build, "VIEWS_DIR", directory),
            ):
                return build.dashboard(
                    "AI",
                    "",
                    ai_cost.elements("infinity"),
                    [ai_cost.tab()],
                    variables=ai_cost.variables(),
                )

    def queries(self):
        return {
            key: panel["spec"]["data"]["spec"]["queries"][0]["spec"]["query"]["spec"]
            for key, panel in self.document()["spec"]["elements"].items()
            if panel["spec"]["data"]["spec"]["queries"]
        }

    def test_monthly_dashboard_gauges_reject_prior_month_carryover(self):
        from bin import dashboards

        month = re.escape("${month_start:raw}")
        token = r"\bgrafanacloud_ai_tokens_(?:user_)?total_tokens\b"
        per_stack = r"\bgrafanacloud_ai_tokens_(?:active_users|overage)\b"
        labels = r"(?:\{[^}]*\})?"
        token_guard = re.compile(
            rf"\(\((?P<tokens>{token}{labels})\s*!=\s*(?P=tokens)\s*@\s*{month}\)"
            rf"\s*or\s*\((?P=tokens)\s+unless\s+(?P=tokens)\s*@\s*{month}\)\)"
        )
        stack_guard = re.compile(rf"{per_stack}{labels}\s+and on\(stack_id\)\s+TOKEN_GUARD")
        org_pin = rf"\bgrafanacloud_org_(?:ai_tokens|assistant)_\w+{labels}\s*@"
        views = Path(__file__).resolve().parents[1] / "testdata" / "views"
        with (
            mock.patch.object(build, "BUCKET", "synthetic"),
            mock.patch.object(build, "VIEWS_DIR", str(views)),
        ):
            document = dashboards.assemble("ai", "infinity")[1]["spec"]
            usage_stat = dashboards.d_usage("infinity")[3]["n_aitokens"]
        elements = document["elements"]
        self.assertIn("n_tokens", elements)
        self.assertIn("ai_cost_model_vs_billing", elements)
        for key, panel in {**elements, "n_aitokens": usage_stat}.items():
            for query in panel["spec"]["data"]["spec"]["queries"]:
                expr = query["spec"]["query"]["spec"].get("expr", "")
                remaining = stack_guard.sub("", token_guard.sub("TOKEN_GUARD", expr))
                self.assertNotRegex(remaining, token, f"{key}: unguarded monthly token selector")
                self.assertNotRegex(
                    remaining, per_stack, f"{key}: unguarded monthly stack selector"
                )
                self.assertNotRegex(expr, org_pin, f"{key}: org gauges reset without a guard")

        variable = next(v for v in document["variables"] if v["spec"]["name"] == "month_start")
        self.assertEqual(variable["kind"], "QueryVariable")
        self.assertEqual(variable["spec"]["hide"], "hideVariable")
        self.assertEqual(variable["spec"]["refresh"], "onTimeRangeChanged")
        self.assertTrue(variable["spec"]["skipUrlSync"])

    def test_assembled_dashboards_register_month_start_for_emitted_queries(self):
        from bin import dashboards

        apply_layout = dashboards.layout.apply

        def retain_usage_stat(name, elements, tabs, detail):
            stat = elements.get("n_aitokens") if name == "usage" else None
            tabs, canonical, row_links = apply_layout(name, elements, tabs, detail)
            if stat is not None and "n_aitokens" not in elements:
                elements["n_aitokens"] = stat
                tabs = [*tabs, build.tab("Token observation", ["n_aitokens"])]
            return tabs, canonical, row_links

        def check(name, *, panel, uses_month_start):
            _, dashboard = dashboards.assemble(name, "infinity")
            spec = json.loads(json.dumps(dashboard))["spec"]
            self.assertIn(panel, spec["elements"])
            queries = [
                target["spec"]["query"]["spec"].get("expr", "")
                for element in spec["elements"].values()
                for target in element["spec"]["data"]["spec"]["queries"]
            ]
            self.assertEqual(
                any("${month_start:raw}" in expr for expr in queries), uses_month_start
            )
            self.assertEqual(
                sum(var["spec"]["name"] == "month_start" for var in spec["variables"]),
                int(uses_month_start),
                f"{name}: a month_start reader must have one local variable",
            )

        views = Path(__file__).resolve().parents[1] / "testdata" / "views"
        with (
            mock.patch.object(build, "BUCKET", "synthetic"),
            mock.patch.object(build, "VIEWS_DIR", str(views)),
        ):
            check("ai", panel="n_tokens", uses_month_start=True)
            check("usage", panel="_canonical_ai", uses_month_start=False)
            # Exercise real assembly if the layout keeps the authored token stat in Usage.
            with mock.patch.object(dashboards.layout, "apply", side_effect=retain_usage_stat):
                check("usage", panel="n_aitokens", uses_month_start=True)

    def test_shared_allowance_queries_use_org_identity_population(self):
        queries = self.queries()
        excess = queries["ai_cost_personal_excess"]["expr"]
        count = queries["ai_cost_over_allowance"]["expr"]
        self.assertIn("sum by(email)", excess)
        self.assertIn("clamp_min", excess)
        self.assertIn("${personal_allowance:raw}", excess)
        self.assertIn("> bool (${personal_allowance:raw})", count)
        for key in (
            "ai_cost_personal_excess",
            "ai_cost_over_allowance",
            "ai_cost_seats",
            "ai_cost_model_total",
            "ai_cost_system_excess",
        ):
            expr = queries[key]["expr"]
            self.assertNotIn(
                "stack:regex", expr, "shared allowance must not be recalculated on a subset"
            )
            self.assertNotIn("vector(0)", expr, "missing source must remain absent")
            self.assertNotIn(
                "max_over_time", expr, "monthly gauges are not lifetime high-water marks"
            )
            self.assertTrue(queries[key]["instant"], "range reduction can revive a missing source")
            self.assertFalse(queries[key]["range"])

    def test_generated_artifact_guards_variables_and_protects_identity_boundary(self):
        for query in self.queries().values():
            if "expr" in query:
                expr = query["expr"]
                for selector in re.findall(r"grafanacloud_\w+\{([^}]*)\}", expr):
                    self.assertIn('__ignore_usage__=""', selector)
                self.assertEqual(expr.count("("), expr.count(")"))
                if "${" in expr.replace("${month_start:raw}", ""):
                    self.assertIn("< +Inf", expr)
                    self.assertIn(">= 0", expr)
            if "url" in query:
                self.assertNotIn("email", json.dumps(query))
                self.assertNotIn(
                    "${personal_allowance",
                    json.dumps(query),
                    "history cannot reconstruct a different personal allowance",
                )
        queries = self.queries()
        for key in ("ai_cost_captured_current", "ai_cost_history", "ai_cost_stack_history"):
            self.assertEqual(queries[key]["parser"], "backend")
            self.assertTrue(queries[key]["columns"])
            self.assertNotIn("email", json.dumps(queries[key]))
        self.assertIn("stack:regex", queries["ai_cost_stack_history"]["filterExpression"])
        self.assertNotIn("stack:regex", queries["ai_cost_history"].get("filterExpression", ""))
        doc = self.document()
        for panel in doc["spec"]["elements"].values():
            self.assertFalse(
                panel["spec"].get("links"), "identity panels must not create exports or links"
            )
        defaults = {
            v["spec"]["name"]: v["spec"]["current"]["value"] for v in doc["spec"]["variables"]
        }
        self.assertEqual(
            defaults,
            {
                "seat_price_usd": "20",
                "overage_per_million_usd": "2",
                "personal_allowance": "40000000",
                "system_allowance": "500000000",
            },
        )
        self.assertEqual(ai_cost.variables(seat_price=14)[0]["spec"]["current"]["value"], "14")
        for value in (-1, float("nan"), float("inf"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ai_cost.variables(seat_price=value)


class AbsentAIHistoryTest(unittest.TestCase):
    def test_unpublished_optional_history_keeps_live_model_and_access_errors_fatal(self):
        from unittest import mock

        real = build.read_view

        def missing(name):
            if name.startswith("ai_cost_"):
                raise FileNotFoundError(name)
            return real(name)

        with mock.patch.object(build, "read_view", side_effect=missing):
            elements = ai_cost.elements("synthetic")
        self.assertIn("ai_cost_model_total", elements)
        for key in ("ai_cost_captured_current", "ai_cost_history", "ai_cost_stack_history"):
            self.assertEqual(elements[key]["spec"]["vizConfig"]["group"], "text")
            self.assertEqual(elements[key]["spec"]["data"]["spec"]["queries"], [])
        with (
            mock.patch.object(build, "read_view", side_effect=RuntimeError("access denied")),
            self.assertRaises(RuntimeError),
        ):
            ai_cost.elements("synthetic")
