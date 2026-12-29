"""Pillar B - cost maths, tested first because a wrong money figure is the worst defect here."""

from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

from collector.coverage import Coverage
from collector.emit import guard
from collector.emit.budget import CATALOGUE
from collector.pillars import cost, estate

TESTDATA = pathlib.Path(__file__).resolve().parent.parent / "testdata"


def _load():
    stacks = json.loads((TESTDATA / "gcom-instances-2026-08-17.json").read_text())["items"]
    dataplane = json.loads((TESTDATA / "t3-dataplane-2026-08-17.json").read_text())
    coverage = Coverage(tier="t3", total=len(stacks))
    for s in stacks:
        if s.get("status") == "paused":
            coverage.record_skipped(str(s["slug"]), "paused")
        else:
            coverage.record_ok(str(s["slug"]))
    return stacks, dataplane, coverage


class CostSummaryFixtureTest(unittest.TestCase):
    def test_cost_summary_fixture_matches_offline_rows(self):
        from bin import make_local_views

        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(make_local_views.main(["--out", directory]), 0)
            generated = json.loads((pathlib.Path(directory) / "cost_summary.json").read_text())
        fixture = json.loads((TESTDATA / "views" / "cost_summary.json").read_text())
        # Provenance has its own timestamp; the dashboard rows must match in full.
        self.assertEqual(fixture["rows"], generated["rows"])


class UnknownAdaptiveRulesTest(unittest.TestCase):
    def test_public_summary_explains_withheld_estate_rules_and_keeps_measured_subtotal(self):
        from collector.pillars import compose

        stacks = [{"slug": slug} for slug in ("measured", "unknown")]
        payload = {
            "measured": {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unsegmented",
                    "rules_applied": 7,
                    "recommendations_pending": 0,
                    "adopted": True,
                }
            },
            "unknown": {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "segmented",
                    "rules_applied": 100,
                }
            },
        }
        metrics, views, _ = compose.build_all(
            stacks, Coverage(tier="t3", total=2), dataplane=payload
        )
        summary = {row[" Metric"]: row["Value"] for row in views["cost_summary"]}
        self.assertEqual(summary["Adaptive rules applied (measured on 1 of 2 stacks)"], 7)
        self.assertNotIn("Adaptive rules applied", summary)
        self.assertIn("withheld", summary["Adaptive rules total qualification"])
        self.assertIn("measured subset", summary["Adaptive rules total qualification"])
        self.assertNotIn(
            "gcinsight_cost_adaptive_rules_applied_total", {name for name, _, _ in metrics}
        )

    def test_empty_partial_coverage_survives_compose_to_s3(self):
        """An empty measured subset must not erase unknown live stacks or imply a zero gauge."""
        from unittest import mock

        from collector.emit import s3
        from collector.pillars import compose, findings

        stacks = [
            {"slug": slug, "hmInstancePromUrl": "https://prom.example"}
            for slug in ("unknown", "first", "second")
        ]
        coverage = Coverage(tier="t3", total=3)
        for stack in stacks:
            coverage.record_ok(stack["slug"])
        payload = {
            slug: {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unsegmented",
                    "rules_available": True,
                    "rules_applied": 2,
                    "adopted": True,
                    "recommendations_pending": 1,
                }
            }
            for slug in ("first", "second")
        }
        metrics, views, view_coverage = compose.build_all(stacks, coverage, dataplane=payload)
        published = {}

        def capture(path, key, bucket, dry_run):
            published[key] = json.loads(path.read_text())
            return key

        with mock.patch.object(s3, "_put", side_effect=capture):
            s3.write_views(views, {"tier": "t3"}, bucket="offline", view_coverage=view_coverage)
        self.assertIn(
            "views/cost_adaptive_headroom.json",
            published,
            "empty partial 2/3 measured headroom envelope must be published",
        )
        envelope = published["views/cost_adaptive_headroom.json"]
        self.assertEqual(envelope["rows"], [])
        self.assertEqual(
            envelope["meta"]["rules_coverage"], {"measured": 2, "in_scope": 3, "complete": False}
        )
        _, totals = findings.derive(views, view_coverage)
        self.assertNotIn("adaptive_headroom", totals)
        self.assertNotIn(
            "gcinsight_cost_adaptive_rules_applied_total", {name for name, _, _ in metrics}
        )
        self.assertEqual(
            published["views/estate.json"],
            s3.view_payload(views["estate"], s3.view_stamp({"tier": "t3"})),
        )
        # Paused and departed payload members cannot inflate the live denominator or numerator.
        paused = {"slug": "paused", "status": "paused"}
        payload["paused"] = payload["first"]
        payload["departed"] = payload["first"]
        _, _, scoped = compose.build_all(stacks + [paused], coverage, dataplane=payload)
        self.assertEqual(scoped["cost_adaptive_headroom"], envelope["meta"]["rules_coverage"])
        # A complete, genuinely empty finding population emits an honest estate zero.
        payload["unknown"] = payload["first"]
        metrics, views, view_coverage = compose.build_all(stacks, coverage, dataplane=payload)
        with mock.patch.object(s3, "_put", side_effect=capture):
            s3.write_views(views, {"tier": "t3"}, bucket="offline", view_coverage=view_coverage)
        self.assertEqual(
            published["views/cost_adaptive_headroom.json"]["meta"]["rules_coverage"],
            {"measured": 3, "in_scope": 3, "complete": True},
        )
        self.assertEqual(published["views/cost_adaptive_headroom.json"]["rows"], [])
        _, totals = findings.derive(views, view_coverage)
        self.assertIn(
            ("gcinsight_findings", {"kind": "adaptive_headroom"}, 0.0), findings.metrics(totals)
        )
        self.assertNotIn(
            "adaptive_headroom",
            findings.derive(views)[1],
            "missing coverage cannot prove complete, even for empty rows",
        )
        summary = {r[" Metric"]: r["Value"] for r in views["cost_summary"]}
        self.assertEqual(summary["Adaptive rules applied"], 6)
        # No live measured rules means no total, not a zero population.
        metrics, views, view_coverage = compose.build_all(
            stacks, coverage, dataplane={"departed": payload["first"]}
        )
        self.assertNotIn("cost_adaptive_headroom", views)
        self.assertEqual(
            view_coverage["cost_summary"], {"measured": 0, "in_scope": 3, "complete": False}
        )
        for row in views["cost_summary"]:
            if row[" Metric"].startswith(
                (
                    "Adaptive rules applied",
                    "Active series on those stacks",
                    "Stacks with recommendations and zero rules applied",
                )
            ):
                self.assertIsNone(row["Value"])
        self.assertNotIn(
            "gcinsight_cost_adaptive_rules_applied_total", {name for name, _, _ in metrics}
        )

    def test_partial_publication_reaches_assembled_cost_dashboard(self):
        """The shipped table consumer must display a qualified subtotal, not an estate headline."""
        import pathlib
        import shutil
        import tempfile
        from unittest import mock

        from bin import dashboards
        from collector.dashboards import build
        from collector.emit import s3
        from collector.pillars import compose, findings

        stacks = [
            {
                "slug": slug,
                "hmInstancePromUrl": "https://prom.example",
                "hmInstancePromCurrentActiveSeries": 10000,
            }
            for slug in ("unknown", "empty", "adopted")
        ]
        coverage = Coverage(tier="t3", total=3)
        for stack in stacks:
            coverage.record_ok(stack["slug"])
        payload = {
            slug: {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unsegmented",
                    "rules_applied": applied,
                    "adopted": bool(applied),
                    "recommendations_pending": 2,
                }
            }
            for slug, applied in (("empty", 0), ("adopted", 2))
        }
        _, views, view_coverage = compose.build_all(stacks, coverage, dataplane=payload)
        with tempfile.TemporaryDirectory() as tmp:
            local = pathlib.Path(tmp)
            for existing in (TESTDATA / "views").glob("*.json"):
                shutil.copyfile(existing, local / existing.name)

            def capture(path, key, bucket, dry_run):
                shutil.copyfile(path, local / pathlib.Path(key).name)
                return key

            with mock.patch.object(s3, "_put", side_effect=capture):
                s3.write_views(views, {"tier": "t3"}, bucket="offline", view_coverage=view_coverage)
            with (
                mock.patch.object(build, "VIEWS_DIR", tmp),
                mock.patch.object(build, "BUCKET", "offline"),
            ):
                _, document = dashboards.assemble("cost", "infinity-offline")
            elements = document["spec"]["elements"]
            headroom = elements["headroom"]["spec"]
            self.assertIn("measured", headroom["title"].lower())
            self.assertIn("not the estate total", headroom["description"].lower())
            query = elements["summary"]["spec"]["data"]["spec"]["queries"][0]["spec"]["query"][
                "spec"
            ]
            self.assertEqual(query["root_selector"], "rows")
            self.assertIn(" Metric", [c["selector"] for c in query["columns"]])
            published = json.loads((local / query["url"].rsplit("/", 1)[-1]).read_text())
            displayed = {r[" Metric"]: r["Value"] for r in published["rows"]}
            self.assertEqual(displayed["Adaptive rules applied (measured on 2 of 3 stacks)"], 2)
            self.assertNotIn("Adaptive rules applied", displayed)
            self.assertEqual(
                published["meta"]["rules_coverage"],
                {"measured": 2, "in_scope": 3, "complete": False},
            )
            _, totals = findings.derive(views, view_coverage)
            self.assertNotIn("adaptive_headroom", totals)

    def test_t1_carry_cannot_resurrect_incomplete_adaptive_estate_totals(self):
        """An older complete total must not be re-stamped as current over a newly partial estate."""
        import datetime as dt
        from unittest import mock

        import scan
        from collector.emit import hydrate
        from tests.test_scan import FakeClient, cfg_for

        stacks = [
            {"slug": slug, "status": "active", "hmInstancePromUrl": "https://prom.example"}
            for slug in ("unknown", "first", "second")
        ]
        payload = {
            slug: {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unsegmented",
                    "rules_applied": 2,
                    "adopted": True,
                    "recommendations_pending": 1,
                    "series_counts_complete": True,
                    "remediable_series": 10,
                }
            }
            for slug in ("first", "second")
        }
        old_totals = [
            "gcinsight_cost_adaptive_rules_applied_total",
            "gcinsight_cost_stacks_without_adaptive",
            "gcinsight_value_savings_identified_series",
            "gcinsight_value_savings_unused_series",
            "gcinsight_value_savings_identified_currency",
            "gcinsight_value_savings_unused_currency",
        ]
        state = {
            "generated_at": dt.datetime.now(dt.UTC).isoformat(),
            "tier": "t3",
            "metrics": [[name, {}, 100.0] for name in old_totals]
            + [
                ["gcinsight_maturity_score", {"stack": "first", "version": "1"}, 49.0],
                ["gcinsight_scan_stacks_total", {"tier": "t3"}, 3.0],
            ],
        }
        with (
            mock.patch.object(scan.gcom, "fetch_inventory", return_value=stacks),
            mock.patch.object(scan.gcom, "fetch_access_policies", return_value=[]),
            mock.patch.object(
                scan.gcom, "fetch_org_members", return_value={"state": "ok", "members": []}
            ),
            mock.patch.object(scan, "gather_fleet", return_value=({}, [])),
            mock.patch.object(
                scan.hydrate, "hydrate", return_value=({"dataplane": payload}, hydrate.Provenance())
            ),
            mock.patch.object(scan, "assistant_gaps", return_value={}),
            mock.patch.object(scan, "load_ratecard", return_value=None),
            mock.patch.object(scan.carry, "load_state", return_value=state),
        ):
            result = scan.run_t1(FakeClient(), cfg_for("t1"))
        metrics = result["_emit"]["metrics"]
        names = {name for name, _, _ in metrics}
        self.assertTrue(
            set(old_totals).isdisjoint(names),
            "partial coverage must withhold carried Adaptive estate totals too",
        )
        # No stack has active users in the current inventory, so maturity deliberately omits scores.
        self.assertNotIn("gcinsight_maturity_score", names)
        self.assertIn(
            ("gcinsight_adaptive_recommendations", {"stack": "first", "status": "pending"}, 1.0),
            metrics,
        )
        self.assertIn(("gcinsight_scan_stacks_total", {"tier": "t3"}, 3.0), metrics)
        self.assertEqual(
            result["_emit"]["view_coverage"]["cost_summary"],
            {"measured": 2, "in_scope": 3, "complete": False},
        )

    def test_mixed_estate_excludes_unknown_rules_from_sums_and_adoption(self):
        from collector.pillars import findings
        from collector.pillars.compose import build_all

        stacks = [
            {
                "slug": slug,
                "hmInstancePromUrl": "https://prom.example",
                "hmInstancePromCurrentActiveSeries": 10000,
                "currentActiveUsers": 10,
                "billingActiveUsers": 10,
                "dashboardCnt": 20,
                "alertCnt": 10,
            }
            for slug in ("unknown", "empty", "adopted")
        ]
        coverage = Coverage(tier="t3", total=3)
        for stack in stacks:
            coverage.record_ok(stack["slug"])
        payload = {
            slug: {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unsegmented",
                    "rules_available": applied is not None,
                    "rules_applied": applied,
                    "adopted": bool(applied) if applied is not None else None,
                    "recommendations_pending": 2,
                }
            }
            for slug, applied in (("unknown", None), ("empty", 0), ("adopted", 2))
        }
        metrics, views, view_coverage = build_all(stacks, coverage, dataplane=payload)
        by = {(name, tuple(sorted(labels.items()))): value for name, labels, value in metrics}
        for name in (
            "gcinsight_cost_adaptive_rules_applied_total",
            "gcinsight_cost_stacks_without_adaptive",
        ):
            with self.subTest(estate_metric=name):
                self.assertNotIn((name, ()), by)
        self.assertNotIn(
            ("gcinsight_adaptive_recommendations", (("stack", "unknown"), ("status", "applied"))),
            by,
        )
        # The partial view is published, but cannot become an unqualified estate finding gauge.
        self.assertEqual([r[" Stack"] for r in views["cost_adaptive_headroom"]], ["empty"])
        self.assertEqual(
            view_coverage["cost_adaptive_headroom"],
            {"measured": 2, "in_scope": 3, "complete": False},
        )
        _, totals = findings.derive(views, view_coverage)
        self.assertNotIn("adaptive_headroom", totals)
        self.assertNotIn(
            ("gcinsight_findings", {"kind": "adaptive_headroom"}, 1.0), findings.metrics(totals)
        )
        summary = {r[" Metric"]: r["Value"] for r in views["cost_summary"]}
        self.assertEqual(summary["Stacks measured for Adaptive"], "2 of 3 scannable (3 total)")
        for key, expected in (
            ("Adaptive rules applied", 2),
            ("Stacks with recommendations and zero rules applied", 1),
            ("Active series on those stacks", 10000),
            ("Their share of org series %", 33.3),
        ):
            with self.subTest(summary=key):
                self.assertNotIn(key, summary, "no unqualified partial estate total")
                self.assertEqual(summary[f"{key} (measured on 2 of 3 stacks)"], expected)
        self.assertEqual(summary["Adaptive recommendations pending (measured stacks)"], 6)
        benchmark = next(
            r for r in views["value_benchmarks"] if r[" Dimension"] == "adaptive_adoption"
        )
        self.assertEqual(benchmark["Stacks with data"], 2)
        self.assertEqual(benchmark["Median"], 50)
        dimension = next(
            r
            for r in views["maturity_dimensions"]
            if r[" Stack"] == "unknown" and r["Dimension"] == "adaptive_adoption"
        )
        self.assertIsNone(dimension["Score"])
        self.assertFalse(dimension["Applicable"])
        savings = {r[" Metric"]: r["Value"] for r in views["value_savings"]}
        with self.subTest(consumer="value"):
            self.assertNotIn("Stacks with pending recommendations and zero rules applied", savings)
            self.assertEqual(
                savings[
                    "Stacks with pending recommendations and zero rules applied "
                    "(measured on 2 of 3 stacks)"
                ],
                1,
            )

        from collector.emit.diff import summarise

        with self.subTest(consumer="diff"):
            self.assertNotIn(
                "adaptive_applied", summarise({"data": {"stacks": stacks, "dataplane": payload}})
            )
        # Missing live members cannot be replaced by an equally sized payload containing departed stacks.
        payload.pop("unknown")
        payload["departed"] = payload["adopted"]
        metrics, views, view_coverage = build_all(stacks, coverage, dataplane=payload)
        self.assertNotIn("gcinsight_cost_adaptive_rules_applied_total", {n for n, _, _ in metrics})
        self.assertNotIn("gcinsight_cost_stacks_without_adaptive", {n for n, _, _ in metrics})
        self.assertEqual(
            next(
                r["Value"]
                for r in views["value_savings"]
                if r[" Metric"] == "Stacks with pending recommendations and zero rules applied "
                "(measured on 2 of 3 stacks)"
            ),
            1,
        )
        self.assertNotIn(
            "adaptive_applied", summarise({"data": {"stacks": stacks, "dataplane": payload}})
        )
        # A recovered, measured-empty live member restores honest estate totals, including zeros.
        payload["unknown"] = payload["empty"]
        metrics, views, view_coverage = build_all(stacks, coverage, dataplane=payload)
        by = {(n, tuple(sorted(labels.items()))): v for n, labels, v in metrics}
        self.assertEqual(by[("gcinsight_cost_adaptive_rules_applied_total", ())], 2)
        self.assertEqual(by[("gcinsight_cost_stacks_without_adaptive", ())], 2)
        self.assertEqual(
            summarise({"data": {"stacks": stacks, "dataplane": payload}})["adaptive_applied"], 2
        )
        self.assertEqual(
            [r[" Stack"] for r in views["cost_adaptive_headroom"]], ["unknown", "empty"]
        )
        _, totals = findings.derive(views, view_coverage)
        self.assertEqual(totals["adaptive_headroom"], 2)
        self.assertIn(
            ("gcinsight_findings", {"kind": "adaptive_headroom"}, 2.0), findings.metrics(totals)
        )
        # Known adopted plus unknown must not manufacture a zero finding gauge either.
        payload["empty"] = payload["adopted"]
        payload["unknown"] = {
            "adaptive_metrics": {
                "available": True,
                "segment_coverage_state": "unsegmented",
                "rules_available": False,
                "rules_applied": None,
                "adopted": None,
                "recommendations_pending": 2,
            }
        }
        _, views, view_coverage = build_all(stacks, coverage, dataplane=payload)
        self.assertEqual(views["cost_adaptive_headroom"], [])
        _, totals = findings.derive(views, view_coverage)
        self.assertNotIn("adaptive_headroom", totals)
        # Once every live member is measured and adopted, empty really means zero.
        payload["unknown"] = payload["adopted"]
        _, views, view_coverage = build_all(stacks, coverage, dataplane=payload)
        self.assertEqual(views["cost_adaptive_headroom"], [])
        _, totals = findings.derive(views, view_coverage)
        self.assertEqual(totals["adaptive_headroom"], 0)
        self.assertIn(
            ("gcinsight_findings", {"kind": "adaptive_headroom"}, 0.0), findings.metrics(totals)
        )


class UnknownAdaptivePendingTest(unittest.TestCase):
    def test_known_rules_with_unknown_pending_do_not_publish_zero_headroom(self):
        from collector.pillars import compose, findings

        stacks = [{"slug": "example", "hmInstancePromUrl": "https://prom.example"}]
        coverage = Coverage(tier="t3", total=1)
        coverage.record_ok("example")
        payload = {
            "example": {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unsegmented",
                    "rules_applied": 0,
                    "adopted": False,
                    "recommendations_pending": None,
                    "series_counts_complete": False,
                }
            }
        }
        metrics, views, view_coverage = compose.build_all(stacks, coverage, dataplane=payload)
        self.assertNotIn("gcinsight_cost_stacks_without_adaptive", {name for name, _, _ in metrics})
        self.assertIn(
            ("gcinsight_cost_adaptive_rules_applied_total", {}, 0.0),
            metrics,
            "readable rules remain independently measured",
        )
        self.assertNotIn("cost_adaptive_headroom", views)
        self.assertNotIn("adaptive_headroom", findings.derive(views, view_coverage)[1])
        self.assertEqual(
            view_coverage["cost_summary"], {"measured": 1, "in_scope": 1, "complete": True}
        )
        summary = {row[" Metric"]: row["Value"] for row in views["cost_summary"]}
        self.assertIsNone(summary["Stacks with recommendations and zero rules applied"])
        self.assertIsNone(summary["Active series on those stacks"])
        self.assertIsNone(summary["Their share of org series %"])
        self.assertFalse(any(name.startswith("gcinsight_value_savings_") for name, _, _ in metrics))

    def test_pending_unknown_zero_and_partial_totals_remain_distinct(self):
        stacks = [{"slug": slug} for slug in ("unknown", "empty", "known")]
        coverage = Coverage(tier="t3", total=3)
        for stack in stacks:
            coverage.record_ok(stack["slug"])
        payload = {
            slug: {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unsegmented",
                    "rules_applied": None,
                    "adopted": None,
                    "recommendations_pending": pending,
                }
            }
            for slug, pending in (("unknown", None), ("empty", 0), ("known", 4))
        }
        metrics, views = cost.build(stacks, coverage, payload)
        pending = {
            labels["stack"]: value
            for name, labels, value in metrics
            if name == "gcinsight_adaptive_recommendations" and labels["status"] == "pending"
        }
        self.assertEqual(pending, {"empty": 0.0, "known": 4.0})
        rows = {row[" Stack"]: row for row in views["cost"]}
        self.assertIsNone(rows["unknown"]["Adaptive recs pending"])
        self.assertEqual(rows["empty"]["Adaptive recs pending"], 0)
        summary = {row[" Metric"]: row["Value"] for row in views["cost_summary"]}
        label = "Adaptive recommendations pending (measured stacks)"
        self.assertNotIn(label, summary)
        self.assertEqual(summary[f"{label} (measured on 2 of 3 stacks)"], 4)
        self.assertNotIn("cost_adaptive_headroom", views)
        for entry in payload.values():
            entry["adaptive_metrics"]["recommendations_pending"] = None
        metrics, views = cost.build(stacks, coverage, payload)
        summary = {row[" Metric"]: row["Value"] for row in views["cost_summary"]}
        self.assertIsNone(summary[label])
        self.assertNotIn("gcinsight_adaptive_recommendations", {name for name, _, _ in metrics})


def test_hydrated_cost_excludes_paused_stack_observations():
    import datetime as dt

    from collector.emit import hydrate
    from collector.pillars import compose

    stacks = [
        {
            "slug": slug,
            "status": slug,
            "hmInstancePromUrl": "https://prom.example",
            "hmInstancePromCurrentActiveSeries": 5000,
            "billingActiveUsers": 2,
        }
        for slug in ("active", "paused")
    ]
    coverage = Coverage(tier="t1", total=2)
    coverage.record_ok("active")
    coverage.record_skipped("paused", "paused")
    dataplane = {
        s["slug"]: {
            "adaptive_metrics": {
                "available": True,
                "segment_coverage_state": "unsegmented",
                "rules_applied": 1,
                "recommendations_pending": 2,
                "adopted": True,
                "series_counts_complete": True,
                "remediable_series": 50,
                "sample_recommendations": [{"metric": "synthetic_metric", "remediable_series": 50}],
            },
            "cardinality": {
                "available": True,
                "label_values_count_total": 100,
                "label_names_count": 4,
            },
        }
        for s in stacks
    }
    adaptive_logs = {
        s["slug"]: {
            "available": True,
            "recommendations": 3,
            "pending": 2,
            "pending_bytes": 1024**3,
        }
        for s in stacks
    }
    now = dt.datetime(2026, 1, 2, 12, tzinfo=dt.UTC)
    meta = {"generated_at": (now - dt.timedelta(hours=1)).isoformat()}
    scans = {
        "t2": {"meta": meta, "data": {"adaptive_logs": adaptive_logs}},
        "t3": {"meta": meta, "data": {"dataplane": dataplane}},
    }
    inputs, provenance = hydrate.hydrate("t1", {}, now=now, loader=lambda tier, _: scans.get(tier))
    metrics, views, _ = compose.build_all(stacks, coverage, now=now, **inputs)
    views, _ = hydrate.filter_views(views, provenance)

    adaptive = {
        (name.removeprefix("gcinsight_"), labels["stack"], labels.get("status")): value
        for name, labels, value in metrics
        if name
        in {"gcinsight_adaptive_recommendations", "gcinsight_cost_adaptivelogs_pending_bytes"}
    }
    assert adaptive == {
        ("adaptive_recommendations", "active", "applied"): 1.0,
        ("adaptive_recommendations", "active", "pending"): 2.0,
        ("cost_adaptivelogs_pending_bytes", "active", None): 1024**3,
    }, "hydrated Adaptive samples must describe only the active stack"
    assert ("gcinsight_cost_adaptivelogs_pending_bytes_total", {}, 1024**3) in metrics
    assert ("gcinsight_cost_adaptivelogs_stacks_measured", {}, 1.0) in metrics
    for name in (
        "cost_adaptive_logs",
        "cost_adaptive_metric_recommendations",
        "cost_cardinality_outliers",
    ):
        assert [row[" Stack"] for row in views[name]] == ["active"], name
    rows = {row[" Stack"]: row for row in views["cost"]}
    for field, value in (
        ("Adaptive rules applied", 1),
        ("Adaptive recs pending", 2),
        ("Adaptive adopted", True),
        ("Removable series", 50),
        ("Label values", 100),
        ("Label names", 4),
    ):
        assert rows["paused"][field] is None, field
        assert rows["active"][field] == value, field
    assert views["cost_by_group"][0]["Pending GB"] == 1
    assert views["cost_by_group"][0]["Logs savings measured stacks"] == 1
    # Unrelated inventory-backed series still describe the paused stack.
    assert ("gcinsight_stack_active_series", {"stack": "paused"}, 5000.0) in metrics
    assert ("gcinsight_stack_billed_users", {"stack": "paused"}, 2.0) in metrics
    assert rows["paused"]["Active series"] == 5000


class CostMathsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stacks, cls.dataplane, cls.coverage = _load()
        cls.metrics, cls.views = cost.build(cls.stacks, cls.coverage, cls.dataplane)
        cls.by = {}
        for name, labels, value in cls.metrics:
            cls.by[(name, tuple(sorted(labels.items())))] = value

    def test_series_per_billed_user_uses_billing_not_current_users(self):
        """811 vs 973 is a 17% error. Pin the divisor, not just the shape."""
        series = sum(s.get("hmInstancePromCurrentActiveSeries") or 0 for s in self.stacks)
        billed = sum(s.get("billingActiveUsers") or 0 for s in self.stacks)
        current = sum(s.get("currentActiveUsers") or 0 for s in self.stacks)
        self.assertEqual(billed, 811)
        self.assertEqual(current, 973)
        got = self.by[("gcinsight_cost_series_per_billed_user", ())]
        self.assertEqual(got, round(series / billed, 1))
        self.assertNotEqual(got, round(series / current, 1))

    def test_adaptive_headline_matches_the_findings_register(self):
        self.assertEqual(self.by[("gcinsight_cost_adaptive_rules_applied_total", ())], 3635.0)
        self.assertEqual(self.by[("gcinsight_cost_stacks_without_adaptive", ())], 106.0)
        pending = sum(
            v
            for (n, l), v in self.by.items()
            if n == "gcinsight_adaptive_recommendations" and ("status", "pending") in l
        )
        self.assertEqual(pending, 35064.0)

    def test_unadopted_stacks_hold_the_reported_share_of_org_series(self):
        """FINDINGS.md claims 5,685,608 series = 51% of the org. If that drifts, the finding is stale."""
        rows = self.views["cost_adaptive_headroom"]
        self.assertEqual(len(rows), 106)
        self.assertEqual(sum(r["Active series"] for r in rows), 5_685_608)
        share = self.views["cost_summary"][5]
        self.assertEqual(share[" Metric"], "Their share of org series %")
        self.assertEqual(share["Value"], 51.4)

    def test_headroom_is_sorted_by_remediable_volume_not_by_spend(self):
        rows = self.views["cost_adaptive_headroom"]
        self.assertEqual(rows[0][" Stack"], "stack084")
        self.assertEqual(
            [r["Active series"] for r in rows],
            sorted((r["Active series"] for r in rows), reverse=True),
        )
        for r in rows:
            self.assertEqual(r["Rules applied"], 0, "an unadopted stack has applied nothing")
            self.assertGreater(r["Recs pending"], 0, "and has something to apply")

    def test_adaptive_recommendation_queue_is_bounded_named_and_sorted(self):
        rows = self.views["cost_adaptive_metric_recommendations"]
        self.assertLessEqual(len(rows), 10 * len(self.stacks))
        if rows:
            self.assertEqual(
                list(rows[0]),
                [
                    " Stack",
                    "Metric",
                    "Current series",
                    "Recommended series",
                    "Removable series",
                    "Dependencies",
                    "Auto apply",
                    "Auto apply raw",
                ],
            )
            self.assertEqual(
                [row["Removable series"] for row in rows],
                sorted((row["Removable series"] for row in rows), reverse=True),
            )

    def test_cardinality_outlier_is_synthetic_leader_by_an_order_of_magnitude(self):
        rows = self.views["cost_cardinality_outliers"]
        self.assertEqual(rows[0][" Stack"], "stack084")
        self.assertEqual(rows[0]["Label values"], 398_773)
        self.assertGreater(rows[0]["Label values"], 7 * rows[1]["Label values"])

    def test_current_and_billing_usage_are_reported_separately_never_merged(self):
        rows = {r[" Signal"]: r for r in self.views["cost_signal_usage"]}
        # Measured disagreement: the whole reason both columns exist.
        self.assertNotEqual(
            rows["logs"]["Stacks above floor (current)"],
            rows["logs"]["Stacks above floor (billing)"],
        )
        for r in rows.values():
            self.assertIn("Current usage", r)
            self.assertIn("Billing usage", r)

    def test_signal_usage_thresholds_at_the_synthetic_floor_not_at_zero(self):
        """~178 stacks report exactly 2 series. '>0' would claim near-universal adoption."""
        self.assertEqual(cost.USAGE_FLOOR, 1000)
        above_zero = len([s for s in self.stacks if (s.get("hmInstancePromCurrentUsage") or 0) > 0])
        rows = {r[" Signal"]: r for r in self.views["cost_signal_usage"]}
        self.assertLess(rows["metrics"]["Stacks above floor (current)"], above_zero)

    def test_savings_in_currency_says_it_is_unavailable_rather_than_rendering_blank(self):
        row = next(r for r in self.views["cost_summary"] if r[" Metric"] == "Savings in currency")
        self.assertIn("not available", str(row["Value"]))

    def test_summary_leads_with_the_denominator(self):
        first = self.views["cost_summary"][0]
        self.assertEqual(first[" Metric"], "Stacks measured for Adaptive")
        self.assertIn("267 scannable", str(first["Value"]))

    def test_every_metric_passes_the_label_guard(self):
        self.assertEqual(guard.check_all(self.metrics), len(self.metrics))

    def test_offender_names_never_become_labels(self):
        """Cardinality data is full of unbounded strings. None may reach a metric label value."""
        slugs = {str(s["slug"]) for s in self.stacks}
        allowed_values = slugs | {"pending", "applied"} | set(cost.SIGNAL_USAGE)
        for name, labels, _ in self.metrics:
            for key, value in labels.items():
                self.assertIn(
                    value,
                    allowed_values,
                    f"{name} label {key}={value!r} is not a slug or a declared enum",
                )
        # The worst-label NAME is unbounded, so it exists only as a view column.
        self.assertIn("Worst label", self.views["cost_cardinality_outliers"][0])
        self.assertNotIn("label", {k for _, labels, _ in self.metrics for k in labels})


class CostBudgetConformanceTest(unittest.TestCase):
    """Pillar B is the first pillar big enough to break the budget. Prove it does not."""

    @classmethod
    def setUpClass(cls) -> None:
        stacks, dataplane, coverage = _load()
        cls.metrics, _ = cost.build(stacks, coverage, dataplane)
        cls.declared = {
            (s.name, tuple(sorted(s.labels))): s for s in CATALOGUE if s.store == "mimir"
        }

    def test_every_emitted_metric_is_declared(self):
        for name, labels, _ in self.metrics:
            self.assertIn((name, tuple(sorted(labels))), self.declared, f"{name} undeclared")

    def test_actual_series_are_within_the_declared_cardinality(self):
        actual: dict[tuple, int] = {}
        for name, labels, _ in self.metrics:
            key = (name, tuple(sorted(labels)))
            actual[key] = actual.get(key, 0) + 1
        for key, count in actual.items():
            self.assertLessEqual(
                count,
                self.declared[key].series,
                f"{key[0]} emitted {count}, declared {self.declared[key].series}",
            )


class AutoApplyViewTest(unittest.TestCase):
    def _build(self, adaptive_metrics):
        stacks = [{"slug": "example", "status": "active"}]
        coverage = Coverage(tier="t3", total=1)
        coverage.record_ok("example")
        metrics, views = cost.build(
            stacks,
            coverage,
            {
                "example": {
                    "adaptive_metrics": {
                        "available": True,
                        "segment_coverage_state": "unsegmented",
                        "adopted": False,
                        "rules_applied": 0,
                        "recommendations_pending": 1,
                        "remediable_series": 9,
                        "remediable_series_unused": 9,
                        "sample_recommendations": [
                            {
                                "metric": "synthetic_metric",
                                "current_series": 10,
                                "recommended_series": 1,
                                "remediable_series": 9,
                                "used_in": 0,
                            }
                        ],
                        **adaptive_metrics,
                    }
                }
            },
        )
        return metrics, views["cost_adaptive_metric_recommendations"][0]

    def test_auto_apply_has_exactly_three_explicit_states(self):
        cases = (
            (
                {
                    "auto_apply_state": "enabled",
                    "auto_apply": {
                        "enabled": True,
                        "gate": {"policy": "synthetic"},
                    },
                },
                "enabled",
                '{"enabled":true,"gate":{"policy":"synthetic"}}',
            ),
            ({"auto_apply_state": "absent"}, "absent", None),
            ({"auto_apply_state": "unreadable"}, "unreadable", None),
        )
        metric_sets = []
        for payload, state, raw in cases:
            with self.subTest(state=state):
                metrics, row = self._build(payload)
                self.assertEqual(row["Auto apply"], state)
                self.assertEqual(row["Auto apply raw"], raw)
                self.assertNotEqual(row["Auto apply"], "false")
                metric_sets.append(
                    {
                        (name, tuple(sorted(labels.items())), value)
                        for name, labels, value in metrics
                    }
                )
        self.assertEqual(
            metric_sets[1:],
            metric_sets[:-1],
            "auto-apply state is view-only and must not add a metric",
        )


class PillarInteractionTest(unittest.TestCase):
    """Two pillars emitting the same series would publish whichever sample encoded last."""

    def test_pillar_a_and_b_together_emit_no_duplicate_series(self):
        stacks, dataplane, coverage = _load()
        a, _ = estate.build(stacks, coverage)
        b, _ = cost.build(stacks, coverage, dataplane)
        combined = a + b
        self.assertEqual(guard.check_no_duplicates(combined), len(combined))

    def test_the_duplicate_guard_actually_catches_a_collision(self):
        with self.assertRaises(guard.DuplicateSeries):
            guard.check_no_duplicates([("m", {"stack": "a"}, 1.0), ("m", {"stack": "a"}, 2.0)])

    def test_cost_pillar_does_not_recompute_pillar_as_billed_user_total(self):
        """`gcinsight_cost_billed_users` is Pillar A's. B owns the ratio, not the total."""
        stacks, dataplane, coverage = _load()
        b, _ = cost.build(stacks, coverage, dataplane)
        self.assertNotIn("gcinsight_cost_billed_users", {n for n, _, _ in b})


class CostWithoutDataplaneTest(unittest.TestCase):
    """T1/T2 run without T3 data. Missing Adaptive data must read as unknown, never as zero."""

    def test_adaptive_views_are_ABSENT_not_empty_when_the_dataplane_is_absent(self):
        """An empty view is worse than a missing one: every tier writes every view it returns, so a T1
        run would overwrite T3's 106-row headroom table with an empty one and the panel would read
        'nothing to fix'. Measured - T3 blanked risk_access_policies from 754 rows to 0."""
        stacks, _, coverage = _load()
        metrics, views = cost.build(stacks, coverage, dataplane=None)
        self.assertNotIn("cost_adaptive_headroom", views)
        self.assertNotIn("cost_cardinality_outliers", views)
        # The inventory-derived views are still published.
        self.assertIn("cost", views)
        self.assertIn("cost_summary", views)
        for row in views["cost"]:
            self.assertIsNone(row["Adaptive recs pending"])
            self.assertIsNone(row["Adaptive adopted"])
        self.assertNotIn("gcinsight_adaptive_recommendations", {n for n, _, _ in metrics})
        # But the inventory-derived half still works.
        self.assertTrue(any(n == "gcinsight_stack_active_series" for n, _, _ in metrics))

    def test_zero_billed_users_yields_none_not_a_division_error(self):
        stacks, _, coverage = _load()
        _, views = cost.build(stacks, coverage, dataplane=None)
        nobilled = [r for r in views["cost"] if r["Users (billed)"] == 0]
        self.assertTrue(nobilled)
        for r in nobilled:
            self.assertIsNone(r["Series per billed user"])


def _group_scan(policy, output, patches):
    from types import SimpleNamespace

    import scan
    from collector.httpclient import ReadOnlyClient
    from tests.test_scan import cfg_for

    stacks = [
        {
            "slug": slug,
            "hmInstancePromUrl": "https://prom.example",
            "hmInstancePromCurrentActiveSeries": series,
            "billingActiveUsers": users,
        }
        for slug, series, users in (("first", 600, 3), ("second", 200, 4), ("third", 50, 1))
    ]

    def probe(client, stack, cap):
        slug = stack["slug"]
        return {
            "adaptive_metrics": {
                "available": True,
                "segment_coverage_state": "segmented" if slug == "third" else "unsegmented",
                "adopted": False,
                "rules_applied": 0,
                "recommendations_pending": 1,
                "series_counts_complete": True,
                "remediable_series": {"first": 90, "second": 20, "third": 900}[slug],
                "sample_recommendations": [{"metric": "example_metric", "remediable_series": 5}],
            },
            "cardinality": {
                "available": True,
                "label_values_count_total": 50,
                "label_names_count": 3,
            },
        }

    def read(bucket, key, **kwargs):
        if key == "config/stack-groups.csv" and policy is not None:
            return scan.awsio.Fetched(policy)
        if key == "scans/t2/latest.json":
            return scan.awsio.Fetched(
                json.dumps(
                    {
                        "meta": {
                            "generated_at": scan.dt.datetime.now(scan.dt.UTC).isoformat(),
                            "tier": "t2",
                        },
                        "data": {
                            "adaptive_logs": {
                                "first": {
                                    "slug": "departed",
                                    "available": True,
                                    "recommendations": 1,
                                    "pending_bytes": 2 * 1024**3,
                                },
                                "second": {"available": True, "recommendations": 0},
                            }
                        },
                    }
                ).encode()
            )
        raise scan.awsio.NotFound("GetObject", code="NoSuchKey", status=404)

    def capture(path, key, bucket, dry_run):
        assert dry_run
        if key.startswith("views/"):
            (output / pathlib.Path(key).name).write_bytes(path.read_bytes())
        return key

    patches.setattr(scan.awsio, "get_object", read)
    patches.setattr(scan.gcom, "fetch_inventory", lambda *_: stacks)
    patches.setattr(scan.dataplane, "probe_stack", probe)
    patches.setattr(scan.s3emit, "_put", capture)
    return scan.run(ReadOnlyClient(), cfg_for("t3"), SimpleNamespace(out=None))


def test_cost_group_policy_reconciles_published_views_and_dashboard(tmp_path, monkeypatch):
    import shutil

    from bin import dashboards
    from collector.dashboards import build

    baseline = tmp_path / "baseline"
    baseline.mkdir()
    assert _group_scan(None, baseline, monkeypatch) == 0
    grouped = tmp_path / "grouped"
    shutil.copytree(TESTDATA / "views", grouped)
    policy = b"stack,group\nfirst,Platform\nsecond,Platform\ndeparted,Retired\n"
    assert _group_scan(policy, grouped, monkeypatch) == 0

    def rows(directory, name):
        return json.loads((directory / f"{name}.json").read_text())["rows"]

    for name in (
        "cost",
        "cost_adaptive_headroom",
        "cost_cardinality_outliers",
        "cost_adaptive_metric_recommendations",
        "cost_adaptive_logs",
    ):
        previous, actual = rows(baseline, name), rows(grouped, name)
        assert previous
        assert all(row.pop("Group") == "Unallocated" for row in previous)
        for row in actual:
            assert row.pop("Group") == ("Unallocated" if row[" Stack"] == "third" else "Platform")
        assert actual == previous
    assert [r[" Stack"] for r in rows(grouped, "cost_adaptive_logs")] == ["first"]

    monkeypatch.setattr(build, "VIEWS_DIR", str(grouped))
    _, dashboard = dashboards.assemble("cost", "infinity-offline")
    assert [var["spec"]["name"] for var in dashboard["spec"]["variables"]] == ["stack"]
    panel = dashboard["spec"]["elements"]["cost_by_group"]["spec"]
    query = panel["data"]["spec"]["queries"][0]["spec"]["query"]["spec"]
    assert query["root_selector"] == "rows"
    assert "filterExpression" not in query
    assert {c["selector"]: c["type"] for c in query["columns"]}["Removable series"] == "number"
    groups = rows(grouped, pathlib.Path(query["url"]).stem)
    assert rows(baseline, "cost_by_group")[0][" Group"] == "Unallocated"
    assert [r[" Group"] for r in groups] == ["Platform", "Unallocated"]
    platform, unallocated = groups
    for field, total in (("Active series", 800), ("Users (billed)", 7), ("Removable series", 110)):
        assert platform[field] == total == sum(r[field] for r in rows(grouped, "cost")[:2])
    assert (
        platform["Metrics savings measured stacks"] == platform["Logs savings measured stacks"] == 2
    )
    assert (
        platform["Pending GB"]
        == sum(r["Pending GB"] for r in rows(grouped, "cost_adaptive_logs"))
        == 2
    )
    assert unallocated["Active series"] == 50
    assert unallocated["Removable series"] is None and unallocated["Pending GB"] is None


def test_malformed_cost_group_policy_refuses_publication(tmp_path, monkeypatch, capsys):
    for policy, problem in (
        (b"stack,group\nfirst,PrivateGroup\nfirst,other\n", "duplicate stack slug"),
        (b"stack,group\nfirst,PrivateGroup\nsecond,\xff\n", "expected UTF-8 CSV"),
    ):
        assert _group_scan(policy, tmp_path, monkeypatch) == 2
        error = capsys.readouterr().err
        assert "config/stack-groups.csv" in error and problem in error
        assert "PrivateGroup" not in error
        assert not list(tmp_path.iterdir())


if __name__ == "__main__":
    unittest.main()
