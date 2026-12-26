"""Cross-tier input hydration (PLAN 16.1).

The defect being defended against is specific and it shipped: the hourly tier held inventory alone,
composed nine views the pillars could only fill with `None`, and wrote them over the 6-hourly tier's
real figures. `cost_summary` read "0 of 269 scannable measured for Adaptive" on the live dashboard
while `cost_adaptive_headroom` beside it listed 114 stacks - one dashboard disagreeing with itself by
the entire finding.

So the tests that matter here are not "does hydration merge dicts". They are:

  1. A view whose inputs are unsatisfied is WITHHELD, never written with zeros.
  2. A stale input is refused rather than presented as current.
  3. `VIEW_INPUTS` matches what the pillars ACTUALLY need - re-derived, not restated.
  4. A tier cannot hydrate an input from its own previous scan, which would make a broken gatherer
     look healthy indefinitely.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import unittest
from typing import ClassVar
from unittest import mock

from collector.coverage import Coverage
from collector.emit import guard, hydrate
from collector.pillars import compose
from tests import aws_stub
from tests.combinatorics import subsets_up_to

NOW = dt.datetime(2026, 8, 19, 20, 0, tzinfo=dt.UTC)
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


def _scan(tier: str, key: str, payload, age: dt.timedelta = dt.timedelta(hours=1)):
    return {
        "meta": {"tier": tier, "generated_at": (NOW - age).isoformat()},
        "data": {key: payload},
    }


def _loader(**by_tier):
    """A `loader` stand-in so no test touches S3."""
    return lambda tier, bucket: by_tier.get(tier)


class HydrationSourcesTest(unittest.TestCase):
    def test_own_input_is_used_and_marked_own(self):
        inputs, prov = hydrate.hydrate("t3", {"dataplane": {"a": 1}}, now=NOW, loader=_loader())
        self.assertEqual(inputs["dataplane"], {"a": 1})
        self.assertEqual(prov["dataplane"]["source"], "own")
        self.assertEqual(prov["dataplane"]["age_seconds"], 0.0)

    def test_a_missing_input_is_pulled_from_the_owning_tier(self):
        inputs, prov = hydrate.hydrate(
            "t1",
            {"access_policies": [{"p": 1}]},
            now=NOW,
            loader=_loader(
                t2=_scan("t2", "stack_detail", {"s": 1}, dt.timedelta(hours=14)),
                t3=_scan("t3", "dataplane", {"d": 1}, dt.timedelta(hours=2)),
            ),
        )
        self.assertEqual(inputs["stack_detail"], {"s": 1})
        self.assertEqual(inputs["dataplane"], {"d": 1})
        self.assertEqual(prov["stack_detail"]["source"], "hydrated")
        self.assertEqual(prov["dataplane"]["age_seconds"], 2 * 3600)
        self.assertEqual(prov["access_policies"]["source"], "own")

    def test_foreign_owner_is_loaded_once_per_hydration(self):
        reads: list[str] = []
        scans = {"t1": _scan("t1", "access_policies", [{"p": 1}])}

        def load(owner: str, bucket: str):
            reads.append(owner)
            return scans.get(owner)

        inputs, prov = hydrate.hydrate("t3", {}, now=NOW, loader=load)
        self.assertCountEqual(reads, ["t1", "t2"], "load each foreign owner once")
        self.assertEqual(inputs, {"access_policies": [{"p": 1}]})
        self.assertTrue(prov.satisfied("access_policies"))
        self.assertFalse(prov.satisfied("org_members"))  # Same scan, different input.
        self.assertFalse(prov.satisfied("stack_detail"))  # Unreadable owner scan.

        reads.clear()
        scans["t1"] = _scan("t1", "access_policies", [{"p": 2}])
        scans["t2"] = _scan("t2", "stack_detail", {"s": 1})

        inputs, prov = hydrate.hydrate("t3", {}, now=NOW, loader=load)
        self.assertCountEqual(reads, ["t1", "t2"], "read both owners again on the next call")
        self.assertEqual(inputs, {"access_policies": [{"p": 2}], "stack_detail": {"s": 1}})
        self.assertTrue(prov.satisfied("stack_detail"))

    def test_the_age_recorded_is_the_inputs_age_not_the_running_tiers(self):
        """The whole point of the provenance record. T1 runs hourly; a dataplane it hydrated can be
        hours old, and a dashboard reading T1's own timestamp would call that data minutes old."""
        _, prov = hydrate.hydrate(
            "t1",
            {},
            now=NOW,
            loader=_loader(t3=_scan("t3", "dataplane", {"d": 1}, dt.timedelta(hours=5))),
        )
        self.assertEqual(prov["dataplane"]["age_seconds"], 5 * 3600)

    def test_a_tier_never_hydrates_its_own_input_from_its_own_last_scan(self):
        """T3's gatherer failing must show as unavailable, not as T3 quietly reusing last run's probe."""
        _, prov = hydrate.hydrate(
            "t3", {}, now=NOW, loader=_loader(t3=_scan("t3", "dataplane", {"d": 1}))
        )
        self.assertFalse(prov.satisfied("dataplane"))
        self.assertEqual(prov["dataplane"]["source"], "missing")

    def test_no_scan_at_all_is_not_an_error(self):
        """A fresh deployment has no latest.json for any tier. T1 must still run."""
        inputs, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader())
        self.assertEqual(inputs, {})
        self.assertEqual(
            prov.unsatisfied(),
            sorted(hydrate.INPUT_OWNER),
            "derived from INPUT_OWNER so adding an input does not need this list edited",
        )

    def test_a_scan_that_carries_no_such_input_is_unavailable(self):
        _, prov = hydrate.hydrate(
            "t1", {}, now=NOW, loader=_loader(t3=_scan("t3", "something_else", {"x": 1}))
        )
        self.assertFalse(prov.satisfied("dataplane"))
        self.assertIn("carries no", prov["dataplane"]["reason"])

    def test_an_empty_input_counts_as_absent_not_as_measured_empty(self):
        """`{}` from a failed probe must not publish as 'we looked and there is nothing'."""
        _, prov = hydrate.hydrate("t3", {"dataplane": {}}, now=NOW, loader=_loader())
        self.assertFalse(prov.satisfied("dataplane"))

    def test_an_owner_rejected_partial_input_is_not_composed_as_available(self):
        inputs, prov = hydrate.hydrate(
            "t2",
            {"insights": {"one-stack": {"available": True}}},
            unavailable={
                "insights": {
                    "state": "partial",
                    "reason": "partial: 1 of 269 stacks available, below the publication floor",
                }
            },
            now=NOW,
            loader=_loader(),
        )
        self.assertNotIn("insights", inputs)
        self.assertFalse(prov.satisfied("insights"))
        self.assertEqual(prov["insights"]["state"], "partial")
        self.assertFalse(prov["insights"]["stale"], "current failure is not stale data")

    def test_a_downstream_tier_refuses_a_partial_owner_envelope_even_if_it_carries_payload(self):
        """Defence in depth for owner scans written by an older binary before rejection moved early."""
        partial = _scan("t2", "insights", {"one-stack": {"available": True}})
        partial["meta"]["sources"] = {
            "insights": {"expected": 269, "available": 1, "healthy": False}
        }
        inputs, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t2=partial))
        self.assertNotIn("insights", inputs)
        self.assertFalse(prov.satisfied("insights"))
        self.assertEqual(prov["insights"]["state"], "partial")
        self.assertIn("1 of 269", prov["insights"]["reason"])

    def test_malformed_source_health_counts_withhold_instead_of_aborting_hydration(self):
        malformed = _scan("t2", "insights", {"one-stack": {"available": True}})
        malformed["meta"]["sources"] = {
            "insights": {"expected": {"not": "a count"}, "available": "many", "healthy": False}
        }

        inputs, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t2=malformed))

        self.assertNotIn("insights", inputs)
        self.assertFalse(prov.satisfied("insights"))
        self.assertEqual(prov["insights"]["state"], "unavailable")
        self.assertIn("0 of 0", prov["insights"]["reason"])


class DisabledInputContract(unittest.TestCase):
    def test_current_enabled_policy_rejects_historical_disabled_owner_payload(self):
        name = "library_panels_inventory"
        for marker in ("inputs", "sources"):
            for payload in ({}, {"old": {"available": True}}):
                owner = _scan("t2", name, payload)
                owner["meta"][marker] = {name: {"state": "disabled", "schema_version": 1}}
                for tier in ("t1", "t3", "t4"):
                    with self.subTest(marker=marker, payload=payload, tier=tier):
                        inputs, prov = hydrate.hydrate(
                            tier, {}, enabled={name}, now=NOW, loader=_loader(t2=owner)
                        )
                        self.assertNotIn(name, inputs)
                        self.assertFalse(prov.satisfied(name))
                        self.assertEqual(prov[name]["state"], "unavailable")
                        self.assertIn(
                            ("gcinsight_input_available", {"tier": tier, "input": name}, 0.0),
                            hydrate.report_metrics(prov, tier),
                        )
                        self.assertNotIn(name, hydrate.filter_views({name: []}, prov)[0])

    def test_disabled_owner_round_trips_without_alert_series_on_every_tier(self):
        name = "library_panels_inventory"
        _, own_prov = hydrate.hydrate(
            "t2",
            {},
            unavailable={name: {"state": "disabled", "reason": "disabled by configuration"}},
            now=NOW,
            loader=_loader(),
        )
        owner = _scan("t2", name, {})
        owner["meta"]["inputs"] = json.loads(json.dumps(own_prov))
        owner["meta"]["sources"] = {name: {"state": "disabled", "healthy": True}}
        for tier in ("t1", "t2", "t3", "t4"):
            with self.subTest(tier=tier):
                inputs, prov = (
                    ({}, own_prov)
                    if tier == "t2"
                    else hydrate.hydrate(tier, {}, now=NOW, loader=_loader(t2=owner))
                )
                self.assertFalse(prov.satisfied(name))
                self.assertNotIn(name, inputs)
                self.assertEqual(prov[name].get("state"), "disabled")
                metrics = hydrate.report_metrics(prov, tier)
                # The shipped min_over_time(...[6h]) < 1 rule fires on this zero.
                alert_series = [
                    value
                    for metric, labels, value in metrics
                    if metric == "gcinsight_input_available" and labels["input"] == name
                ]
                self.assertEqual(
                    alert_series, [], "disabled must not supply the alert's zero series"
                )
                keep, withheld = hydrate.filter_views({name: []}, prov)
                self.assertNotIn(name, keep)
                self.assertIn(name, withheld)

    def test_enabled_failure_keeps_the_unavailable_alert_zero(self):
        name = "library_panels_inventory"
        _, prov = hydrate.hydrate("t2", {}, now=NOW, loader=_loader())
        self.assertIn(
            ("gcinsight_input_available", {"tier": "t2", "input": name}, 0.0),
            hydrate.report_metrics(prov, "t2"),
        )


class MaturityPublishesWithoutDisabledLabelInventoryTest(unittest.TestCase):
    """D-LBL5 owner decision: a DISABLED label_inventory leaves the labelling dimension not
    evaluable but maturity still publishes; an ENABLED one that is unavailable withholds it."""

    VIEWS = (
        "maturity",
        "maturity_dimensions",
        "maturity_summary",
        "value_benchmarks",
        "value_summary",
    )
    DISABLED: ClassVar = {"state": "disabled", "reason": "disabled by configuration"}

    def _prov(self, **kw):
        prov = hydrate.Provenance()
        prov["dataplane"] = {"available": True, "stale": False, "source": "own"}
        prov["label_inventory"] = kw
        return prov

    def test_fresh_disabled_publishes_and_enabled_unavailable_withholds(self):
        _, prov = hydrate.hydrate(
            "t3",
            {"dataplane": {"a": 1}},
            unavailable={"label_inventory": self.DISABLED},
            enabled=set(),
            now=NOW,
            loader=_loader(),
        )
        keep, withheld = hydrate.filter_views({v: [] for v in self.VIEWS}, prov)
        self.assertEqual(set(keep), set(self.VIEWS))
        self.assertEqual(withheld, {})
        _, prov = hydrate.hydrate(
            "t3", {"dataplane": {"a": 1}}, enabled={"label_inventory"}, now=NOW, loader=_loader()
        )  # enabled, owner scan unreadable
        keep, withheld = hydrate.filter_views({v: [] for v in self.VIEWS}, prov)
        self.assertEqual(set(withheld), set(self.VIEWS))

    def test_hydrated_disabled_owner_publishes_and_enabled_reader_withholds(self):
        name = "label_inventory"
        owner = _scan("t2", name, {})
        owner["meta"]["sources"] = {name: {"state": "disabled", "healthy": True}}
        for enabled, expect_keep in ((set(), True), ({name}, False)):
            with self.subTest(enabled=bool(enabled)):
                _, prov = hydrate.hydrate(
                    "t3",
                    {"dataplane": {"a": 1}},
                    enabled=enabled,
                    now=NOW,
                    loader=_loader(t2=owner),
                )
                self.assertEqual(prov[name]["state"], "unavailable" if enabled else "disabled")
                keep, _ = hydrate.filter_views({v: [] for v in self.VIEWS}, prov)
                self.assertEqual(set(keep), set(self.VIEWS) if expect_keep else set())

    def test_only_exact_disabled_is_skipped_and_other_views_still_withhold(self):
        for state in ("unavailable", "partial", "incompatible_schema", None):
            with self.subTest(state=state):
                keep, _ = hydrate.filter_views(
                    {v: [] for v in self.VIEWS}, self._prov(available=False, state=state)
                )
                self.assertEqual(keep, {})
        keep, withheld = hydrate.filter_views(
            {"maturity": [], "labelling_findings": []},
            self._prov(available=False, state="disabled"),
        )
        self.assertEqual(set(keep), {"maturity"})
        self.assertIn("labelling_findings", withheld)

    def test_scan_plumbing_marks_unselected_label_inventory_disabled_on_every_tier(self):
        from types import SimpleNamespace

        import scan

        for selected in (False, True):
            cfg = SimpleNamespace(label_inventory_enabled=selected)
            disabled = scan.disabled_inputs(cfg)
            self.assertEqual("label_inventory" in disabled, not selected)
            _, prov = hydrate.hydrate(
                "t3",
                {"dataplane": {"a": 1}},
                unavailable=disabled,
                enabled=set(hydrate.INPUT_OWNER) - disabled.keys(),
                now=NOW,
                loader=_loader(),
            )
            keep, _ = hydrate.filter_views({"maturity": []}, prov)
            self.assertEqual("maturity" in keep, not selected)

    def test_disabled_ok_never_widens_view_inputs(self):
        for view, inputs in hydrate.DISABLED_OK.items():
            self.assertLessEqual(inputs, hydrate.VIEW_INPUTS[view])


class AdaptiveSchemaCompatibilityTest(unittest.TestCase):
    """Exercise the public hydration/composition boundary, not just dict merging."""

    def test_nullable_qualified_adaptive_input_survives_hydration_and_composition(self):
        stacks = [{"slug": "example", "hmInstancePromUrl": "https://prom.example"}]
        coverage = Coverage(tier="t1", total=1)
        coverage.record_ok("example")
        # The newer qualified shape can have HTTP availability but no whole-stack counts.
        # Include known-unsegmented discovery to exercise the old float(None) consumer path too.
        for state in ("unsegmented", "segmented", "unknown"):
            with self.subTest(segment_coverage_state=state):
                payload = {
                    "example": {
                        "adaptive_metrics": {
                            "available": True,
                            "segment_coverage_state": state,
                            "rules_available": False,
                            "rules_applied": None,
                            "adopted": None,
                            "recommendations_pending": None,
                            "recommendations_available": False,
                            "series_counts_complete": False,
                            "remediable_series": None,
                            "remediable_series_unused": None,
                        }
                    }
                }
                inputs, prov = hydrate.hydrate(
                    "t1", {}, now=NOW, loader=_loader(t3=_scan("t3", "dataplane", payload))
                )
                metrics, views, view_coverage = compose.build_all(stacks, coverage, **inputs)
                keep, _ = hydrate.filter_views(views, prov)
                self.assertIsNone(keep["cost"][0]["Adaptive recs pending"])
                self.assertIsNone(keep["cost"][0]["Adaptive rules applied"])
                self.assertFalse(view_coverage["cost_summary"]["complete"])
                names = {name for name, _, _ in metrics}
                self.assertNotIn("gcinsight_adaptive_recommendations", names)
                self.assertFalse(any(name.startswith("gcinsight_value_savings_") for name in names))
                self.assertNotIn("cost_adaptive_headroom", keep)
                for row in keep["value_savings"]:
                    self.assertFalse(row[" Metric"].startswith("Remediable series"))


class LabelInventoryHydrationContract(unittest.TestCase):
    def test_thirtieth_input_owner_schema_windows_and_no_self_hydration(self):
        from collector.emit import budget
        from collector.sources import label_inventory as source
        from tests.test_label_inventory import STACK, SourceContracts

        contract = SourceContracts()
        contract.setUp()
        payload = {STACK["slug"]: contract.probe()}
        # D-VOL20/D-RULE20 add two independent T2 provenance inputs, no product series.
        self.assertEqual(len(hydrate.INPUT_OWNER), 33)
        self.assertEqual(budget.INPUT, 33)
        self.assertEqual(hydrate.INPUT_OWNER["label_inventory"], "t2")
        self.assertEqual(hydrate.INPUT_SCHEMA_VERSION["label_inventory"], 1)
        owner = _scan("t2", "label_inventory", payload)
        owner["meta"]["inputs"] = {"label_inventory": {"schema_version": 1}}
        for tier in ("t1", "t3", "t4"):
            with self.subTest(tier=tier):
                inputs, prov = hydrate.hydrate(tier, {}, now=NOW, loader=_loader(t2=owner))
                self.assertEqual(inputs["label_inventory"], payload)
                self.assertTrue(prov.satisfied("label_inventory"))
                self.assertEqual(prov["label_inventory"]["schema_version"], 1)
                self.assertEqual(
                    source.composition_inputs(inputs)["label_inventory"],
                    payload,
                    "shipping labelling consumer must receive the private hydrated input",
                )
                windows = {
                    s: p["window"]
                    for s, p in inputs["label_inventory"][STACK["slug"]]["signals"].items()
                }
                self.assertEqual(
                    windows, {"metrics": "head", "logs": "24h", "traces": "24h", "profiles": "24h"}
                )
        inputs, prov = hydrate.hydrate("t2", {}, now=NOW, loader=_loader(t2=owner))
        self.assertNotIn("label_inventory", inputs)
        self.assertFalse(
            prov.satisfied("label_inventory"), "a disabled or failed owner cannot revive last run"
        )
        inputs, prov = hydrate.hydrate(
            "t2", {"label_inventory": payload}, now=NOW, loader=_loader()
        )
        self.assertEqual(inputs["label_inventory"], payload)
        self.assertEqual(prov["label_inventory"]["source"], "own")
        self.assertEqual(prov["label_inventory"]["schema_version"], 1)
        provenance_metrics = hydrate.report_metrics(prov, "t2")
        self.assertEqual(
            len([m for m in provenance_metrics if m[1]["input"] == "label_inventory"]), 2
        )
        self.assertNotIn("request_id", json.dumps(provenance_metrics))


class LabelInventoryNonBlockingHydrationTest(unittest.TestCase):
    def test_rejected_owner_label_input_is_not_revived_while_peer_input_hydrates(self):
        import scan
        from collector.emit import s3
        from tests.test_label_inventory import STACK, SourceContracts

        contract = SourceContracts()
        contract.setUp()
        last_good_payload = {STACK["slug"]: contract.probe()}
        last_good_owner = _scan("t2", "label_inventory", last_good_payload)
        owner = _scan("t2", "insights", {"peer": {"available": True}})
        owner["meta"]["sources"] = {
            "label_inventory": {
                "expected": 20,
                "available": 15,
                "healthy": False,
                "state": "partial",
            },
            "insights": {"expected": 5, "available": 5, "healthy": True},
        }
        # Serialize the actual omitted-input owner envelope, not a loose provenance proxy.
        stored = {"scans/t2/last-good.json": last_good_owner}
        labelling_views = {
            name: ["last-good"] for name in hydrate.VIEW_INPUTS if name.startswith("labelling_")
        }
        for name, rows in labelling_views.items():
            stored[f"views/{name}.json"] = {"meta": {"generated_at": "last-good"}, "rows": rows}
        baseline = json.loads(json.dumps(stored))

        def put(path, key, bucket, dry_run):
            stored[key] = json.loads(path.read_text())
            return key

        with mock.patch.object(s3, "_put", side_effect=put):
            s3.write_scan(owner, bucket="offline")
            for tier in ("t1", "t3", "t4"):
                with self.subTest(tier=tier):
                    inputs, prov = hydrate.hydrate(
                        tier,
                        {},
                        enabled={"label_inventory"},
                        now=NOW,
                        loader=_loader(t2=stored["scans/t2/latest.json"]),
                    )
                    self.assertEqual(inputs["insights"], owner["data"]["insights"])
                    self.assertNotIn("label_inventory", inputs)
                    self.assertEqual(prov["label_inventory"]["state"], "partial")
                    self.assertFalse(prov.satisfied("label_inventory"))
                    keep, withheld = hydrate.filter_views(
                        {**labelling_views, "insights_summary": ["new-peer"]}, prov
                    )
                    self.assertEqual(keep, {"insights_summary": ["new-peer"]})
                    self.assertEqual(set(withheld), set(labelling_views))
                    s3.write_views(keep, {"tier": tier, "inputs": prov}, bucket="offline")
            for key, old in baseline.items():
                self.assertEqual(
                    stored[key], old, "last-good private input/history and views survive"
                )

        # An owner with a failed label input must not read even a good previous label payload.
        loader = mock.Mock(side_effect=_loader(t2=last_good_owner))
        inputs, prov = hydrate.hydrate(
            "t2",
            {},
            now=NOW,
            loader=loader,
            unavailable=scan.publication_inputs({"label_inventory": {}}, owner["meta"]["sources"])[
                1
            ],
        )
        self.assertNotIn("label_inventory", inputs)
        self.assertEqual(prov["label_inventory"]["state"], "partial")
        self.assertFalse(any(call.args[0] == "t2" for call in loader.call_args_list))

    def test_accepted_85_percent_report_hydrates_without_reapplying_shared_floor(self):
        from tests.test_label_inventory import STACK, SourceContracts

        contract = SourceContracts()
        contract.setUp()
        payload = {STACK["slug"]: contract.probe()}
        owner = _scan("t2", "label_inventory", payload)
        owner["meta"]["sources"] = {
            "label_inventory": {
                "expected": 20,
                "available": 17,
                "healthy": True,
                "state": "partial",
            }
        }
        for tier in ("t1", "t3", "t4"):
            with self.subTest(tier=tier):
                inputs, prov = hydrate.hydrate(tier, {}, now=NOW, loader=_loader(t2=owner))
                self.assertEqual(inputs["label_inventory"], payload)
                self.assertTrue(prov.satisfied("label_inventory"))
        inputs, prov = hydrate.hydrate("t2", {}, now=NOW, loader=_loader(t2=owner))
        self.assertNotIn("label_inventory", inputs)
        self.assertFalse(prov.satisfied("label_inventory"))


class InputSchemaVersionTest(unittest.TestCase):
    def test_every_own_input_has_an_integer_writer_version(self):
        self.assertEqual(set(hydrate.INPUT_SCHEMA_VERSION), set(hydrate.INPUT_OWNER))
        for name, owner in hydrate.INPUT_OWNER.items():
            with self.subTest(input=name):
                inputs, prov = hydrate.hydrate(
                    owner, {name: {"example": 1}}, now=NOW, loader=_loader()
                )
                self.assertIn(name, inputs)
                self.assertIs(type(prov[name]["schema_version"]), int)
                self.assertEqual(prov[name]["schema_version"], hydrate.INPUT_SCHEMA_VERSION[name])

    def test_supported_versions_and_unversioned_legacy_keep_their_origin_version(self):
        for name, owner in hydrate.INPUT_OWNER.items():
            for version in (None, 0, hydrate.INPUT_SCHEMA_VERSION[name]):
                with self.subTest(input=name, version=version):
                    source = _scan(owner, name, {"example": 1})
                    if version is not None:
                        source["meta"]["inputs"] = {name: {"schema_version": version}}
                    inputs, prov = hydrate.hydrate(
                        "t4", {}, now=NOW, loader=_loader(**{owner: source})
                    )
                    self.assertEqual(inputs[name], {"example": 1})
                    self.assertEqual(prov[name]["schema_version"], version or 0)
                    self.assertTrue(prov.satisfied(name))

    def test_newer_versions_withhold_each_inputs_dependent_views_before_composition(self):
        for name, owner in hydrate.INPUT_OWNER.items():
            with self.subTest(input=name):
                version = hydrate.INPUT_SCHEMA_VERSION[name] + 1
                # Deliberately opaque to this consumer. Must never reach a pillar.
                source = _scan(owner, name, "future incompatible payload")
                source["meta"]["inputs"] = {name: {"schema_version": version}}
                inputs, prov = hydrate.hydrate("t4", {}, now=NOW, loader=_loader(**{owner: source}))
                self.assertNotIn(name, inputs)
                self.assertFalse(prov.satisfied(name))
                self.assertEqual(prov[name]["schema_version"], version)
                self.assertEqual(prov[name]["state"], "incompatible_schema")
                dependent = {
                    view: [1] for view, needed in hydrate.VIEW_INPUTS.items() if name in needed
                }
                keep, withheld = hydrate.filter_views({"estate": [1], **dependent}, prov)
                self.assertEqual(keep, {"estate": [1]})
                self.assertEqual(set(withheld), set(dependent))
                self.assertTrue(all("newer than supported" in why for why in withheld.values()))
                names = {
                    (metric, labels["input"])
                    for metric, labels, _ in hydrate.report_metrics(prov, "t4")
                }
                self.assertNotIn(("gcinsight_input_age_seconds", name), names)

    def test_malformed_explicit_versions_are_not_legacy(self):
        for version in (None, True, False, "1", 1.0, -1, {}, []):
            with self.subTest(version=version):
                source = _scan("t3", "dataplane", "opaque")
                source["meta"]["inputs"] = {"dataplane": {"schema_version": version}}
                inputs, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t3=source))
                self.assertNotIn("dataplane", inputs)
                self.assertEqual(prov["dataplane"]["state"], "incompatible_schema")
                self.assertIn("non-negative integer", prov["dataplane"]["reason"])

    def test_malformed_version_metadata_is_not_legacy(self):
        for metadata in (None, [], "invalid", {"dataplane": None}, {"dataplane": 1}):
            with self.subTest(metadata=metadata):
                source = _scan("t3", "dataplane", "opaque")
                source["meta"]["inputs"] = metadata
                inputs, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t3=source))
                self.assertNotIn("dataplane", inputs)
                self.assertFalse(prov.satisfied("dataplane"))

    def test_older_version_aware_consumer_withholds_new_writer_but_accepts_retained_legacy(self):
        stacks = [{"slug": "example", "hmInstancePromUrl": "https://prom.example"}]
        coverage = Coverage(tier="t1", total=1)
        coverage.record_ok("example")
        future = _scan("t3", "dataplane", "new schema unknown to old consumer")
        future["meta"]["inputs"] = {"dataplane": {"schema_version": 1}}
        with mock.patch.dict(hydrate.INPUT_SCHEMA_VERSION, dataplane=0):
            inputs, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t3=future))
            metrics, views, _ = compose.build_all(stacks, coverage, **inputs)
            keep, withheld = hydrate.filter_views(views, prov)
            self.assertNotIn("cost_summary", keep)
            self.assertIn("cost_summary", withheld)
            self.assertIn("estate", keep)
            self.assertFalse(
                any(name.startswith("gcinsight_value_savings_") for name, _, _ in metrics)
            )
            retained = _scan(
                "t3",
                "dataplane",
                {
                    "example": {
                        "adaptive_metrics": {
                            "available": True,
                            "rules_applied": 0,
                            "adopted": False,
                            "recommendations_pending": 3,
                            "remediable_series": 10,
                        }
                    }
                },
            )
            inputs, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t3=retained))
            metrics, views, _ = compose.build_all(stacks, coverage, **inputs)
            keep, _ = hydrate.filter_views(views, prov)
            self.assertTrue(prov.satisfied("dataplane"))
            self.assertEqual(prov["dataplane"]["schema_version"], 0)
            self.assertIsNone(
                keep["cost"][0]["Adaptive recs pending"],
                "legacy without segmentation discovery cannot become whole-stack evidence",
            )
            self.assertFalse(
                any(name.startswith("gcinsight_value_savings_") for name, _, _ in metrics)
            )

    def test_actual_t3_scan_writer_serializes_versions_and_t1_reads_them_back(self):
        import scan
        from collector.emit import s3
        from tests.test_scan import FakeClient, cfg_for

        stacks = [{"slug": "example", "hmInstancePromUrl": "https://prom.example"}]
        payload = {
            "example": {
                "adaptive_metrics": {
                    "available": True,
                    "segment_coverage_state": "unknown",
                    "rules_applied": None,
                    "adopted": None,
                    "recommendations_pending": None,
                    "series_counts_complete": False,
                }
            }
        }
        published = {}

        def capture(path, key, bucket, dry_run):
            published[key] = json.loads(path.read_text())
            return key

        with (
            mock.patch.object(scan.gcom, "fetch_inventory", return_value=stacks),
            mock.patch.object(scan.dataplane, "probe_all", return_value=payload),
            mock.patch.object(scan, "load_ratecard", return_value=None),
            mock.patch.object(scan, "assistant_gaps", return_value={}),
            mock.patch.object(s3, "_put", side_effect=capture),
        ):
            # Patch the default-bound loader explicitly without replacing hydration itself.
            real_hydrate = hydrate.hydrate
            with mock.patch.object(
                hydrate,
                "hydrate",
                side_effect=lambda *a, **kw: real_hydrate(*a, loader=_loader(), **kw),
            ):
                client = FakeClient()
                client.attempts.by_status = {}
                produced = scan.run_t3(client, cfg_for("t3"))
            s3.write_scan(produced, bucket="offline")
        source = published["scans/t3/latest.json"]
        self.assertEqual(
            source["meta"]["inputs"]["dataplane"]["schema_version"],
            hydrate.INPUT_SCHEMA_VERSION["dataplane"],
        )
        inputs, prov = hydrate.hydrate(
            "t1",
            {},
            now=dt.datetime.fromisoformat(source["meta"]["generated_at"]),
            loader=_loader(t3=source),
        )
        self.assertEqual(inputs["dataplane"], payload)
        self.assertEqual(
            prov["dataplane"]["schema_version"],
            source["meta"]["inputs"]["dataplane"]["schema_version"],
        )


class FutureTimestampTest(unittest.TestCase):
    """Use hydrate, compose and the real view writer against an offline object store."""

    def test_future_skew_boundary_and_last_good_publication(self):
        from collector.emit import s3

        data = json.loads((FIXTURES / "compose_inputs.json").read_text())
        stacks = data["stacks"]
        coverage = Coverage(tier="t1", total=len(stacks))
        for stack in stacks:
            coverage.record_ok(stack["slug"])

        for seconds in (600, 300.000001, 300, 299, 1, 0):
            with self.subTest(future_seconds=seconds):
                stored = {}

                def capture(path, key, bucket, dry_run, *, stored=stored):
                    stored[key] = json.loads(path.read_text())
                    return key

                def publish(age):
                    inputs, prov = hydrate.hydrate(
                        "t1",
                        {},
                        now=NOW,
                        loader=_loader(t3=_scan("t3", "dataplane", data["dataplane"], age)),
                    )
                    _, views, view_coverage = compose.build_all(stacks, coverage, now=NOW, **inputs)
                    keep, withheld = hydrate.filter_views(views, prov)
                    s3.write_views(
                        keep,
                        {"tier": "t1", "generated_at": NOW.isoformat(), "inputs": prov},
                        bucket="offline",
                        view_coverage=view_coverage,
                    )
                    return inputs, prov, keep, withheld

                with mock.patch.object(s3, "_put", side_effect=capture):
                    publish(dt.timedelta(hours=1))
                    last_good = stored["views/cost_summary.json"]
                    inputs, prov, keep, withheld = publish(dt.timedelta(seconds=-seconds))

                entry = prov["dataplane"]
                metrics = {
                    (name, labels["input"]): value
                    for name, labels, value in hydrate.report_metrics(prov, "t1")
                }
                if seconds <= 300:
                    self.assertIn("dataplane", inputs)
                    self.assertIn("cost_summary", keep)
                    self.assertTrue(prov.satisfied("dataplane"))
                    self.assertEqual(entry["age_seconds"], 0)
                    self.assertEqual(metrics[("gcinsight_input_age_seconds", "dataplane")], 0)
                    self.assertEqual(
                        stored["views/cost_summary.json"]["meta"]["inputs"]["dataplane"][
                            "age_seconds"
                        ],
                        0,
                    )
                else:
                    self.assertNotIn(
                        "cost_summary", keep, "future owner scan must not replace last-good view"
                    )
                    self.assertNotIn("dataplane", inputs)
                    self.assertFalse(prov.satisfied("dataplane"))
                    self.assertFalse(entry["available"])
                    self.assertEqual(entry["state"], "future_timestamp")
                    self.assertIn("future", entry["reason"])
                    self.assertIn(entry["reason"], withheld["cost_summary"])
                    self.assertEqual(stored["views/cost_summary.json"], last_good)
                    self.assertEqual(metrics[("gcinsight_input_available", "dataplane")], 0)
                    self.assertNotIn(("gcinsight_input_age_seconds", "dataplane"), metrics)


class StalenessTest(unittest.TestCase):
    def test_an_input_past_the_cap_is_refused(self):
        _, prov = hydrate.hydrate(
            "t1",
            {},
            now=NOW,
            loader=_loader(
                t3=_scan(
                    "t3", "dataplane", {"d": 1}, hydrate.MAX_INPUT_AGE + dt.timedelta(seconds=1)
                )
            ),
        )
        self.assertFalse(prov.satisfied("dataplane"))
        self.assertEqual(prov["dataplane"]["source"], "stale")

    def test_an_input_just_inside_the_cap_is_accepted(self):
        inputs, prov = hydrate.hydrate(
            "t1",
            {},
            now=NOW,
            loader=_loader(
                t3=_scan(
                    "t3", "dataplane", {"d": 1}, hydrate.MAX_INPUT_AGE - dt.timedelta(minutes=1)
                )
            ),
        )
        self.assertIn("dataplane", inputs)
        self.assertTrue(prov.satisfied("dataplane"))

    def test_a_stale_input_still_reports_its_age(self):
        """Blank panels AND a queryable reason, same contract as carry-forward."""
        _, prov = hydrate.hydrate(
            "t1",
            {},
            now=NOW,
            loader=_loader(t3=_scan("t3", "dataplane", {"d": 1}, dt.timedelta(days=30))),
        )
        self.assertEqual(prov["dataplane"]["age_seconds"], 30 * 86400)

    def test_an_unparseable_timestamp_is_treated_as_infinitely_old(self):
        bad = {
            "meta": {"tier": "t3", "generated_at": "not-a-date"},
            "data": {"dataplane": {"d": 1}},
        }
        _, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t3=bad))
        self.assertFalse(prov.satisfied("dataplane"))
        self.assertIsNone(prov["dataplane"]["age_seconds"])

    def test_the_cap_matches_carry_forward_so_there_is_one_staleness_story(self):
        """Two caps that can drift apart would mean a view withheld while its metric is still carried,
        or the reverse - the dashboard and the metric disagreeing about whether data exists."""
        from collector.emit import carry

        self.assertEqual(hydrate.MAX_INPUT_AGE, carry.MAX_CARRY_AGE)


class WithholdingTest(unittest.TestCase):
    """The behaviour that actually stops the shipped defect."""

    def _prov(self, **satisfied):
        return hydrate.Provenance(
            {
                name: {
                    "available": ok,
                    "source": "own" if ok else "missing",
                    "stale": not ok,
                    "age_seconds": 0.0 if ok else None,
                    **({} if ok else {"reason": "gatherer failed"}),
                }
                for name, ok in satisfied.items()
            }
        )

    def test_a_view_needing_an_unsatisfied_input_is_withheld(self):
        views = {"cost_summary": [{"a": 1}], "estate": [{"b": 2}]}
        prov = self._prov(dataplane=False, stack_detail=True, access_policies=True)
        keep, withheld = hydrate.filter_views(views, prov)
        self.assertEqual(list(keep), ["estate"])
        self.assertIn("cost_summary", withheld)
        self.assertIn("gatherer failed", withheld["cost_summary"])

    def test_a_partial_input_preserves_the_last_good_view(self):
        prov = hydrate.Provenance(
            {
                "insights": {
                    "available": False,
                    "source": "own",
                    "tier": "t2",
                    "stale": False,
                    "age_seconds": None,
                    "state": "partial",
                    "reason": "partial: 1 of 269 stacks available",
                }
            }
        )
        keep, withheld = hydrate.filter_views(
            {"insights_summary": [{"Value": 99}], "estate": [{"Stacks": 269}]}, prov
        )
        self.assertEqual(keep, {"estate": [{"Stacks": 269}]})
        self.assertIn("1 of 269", withheld["insights_summary"])

    def test_an_inventory_only_view_always_publishes(self):
        prov = self._prov(dataplane=False, stack_detail=False, access_policies=False)
        keep, _ = hydrate.filter_views(
            {"estate": [1], "usage": [2], "cost_signal_usage": [3]}, prov
        )
        self.assertEqual(sorted(keep), ["cost_signal_usage", "estate", "usage"])

    def test_the_multi_input_views_need_every_one_of_their_inputs(self):
        """`risk_summary` is the view tier-ownership could not fix: it needs all three."""
        for missing in ("access_policies", "dataplane", "stack_detail"):
            with self.subTest(missing=missing):
                prov = self._prov(
                    **{n: (n != missing) for n in ("access_policies", "dataplane", "stack_detail")}
                )
                keep, withheld = hydrate.filter_views({"risk_summary": [1]}, prov)
                self.assertEqual(keep, {})
                self.assertIn("risk_summary", withheld)

    def test_maturity_owners_needs_two_tiers_inputs_together(self):
        """No production tier gathers both, which is why its published copy was a 2-row debug artifact."""
        self.assertEqual(
            hydrate.VIEW_INPUTS["maturity_owners"], frozenset({"dataplane", "stack_detail"})
        )
        prov = self._prov(dataplane=True, stack_detail=False, access_policies=True)
        keep, _ = hydrate.filter_views({"maturity_owners": [1]}, prov)
        self.assertEqual(keep, {})

    def test_service_account_inventory_has_independent_freshness(self):
        """A healthy user/plugin sweep must not mask a failed service-account inventory."""
        self.assertEqual(hydrate.INPUT_OWNER.get("service_accounts"), "t2")
        self.assertEqual(
            hydrate.VIEW_INPUTS.get("risk_service_accounts"), frozenset({"service_accounts"})
        )

    def test_alert_routing_views_are_withheld_without_their_own_input(self):
        self.assertEqual(hydrate.INPUT_OWNER.get("alert_routing"), "t2")
        self.assertEqual(
            hydrate.VIEW_INPUTS.get("risk_alert_routing"), frozenset({"alert_routing"})
        )
        self.assertEqual(
            hydrate.VIEW_INPUTS.get("risk_alert_routing_findings"), frozenset({"alert_routing"})
        )

    def test_signal_inventory_is_owned_by_t2(self):
        self.assertEqual(hydrate.INPUT_OWNER.get("signal_inventory"), "t2")

    def test_every_declared_view_input_is_a_real_hydratable_input(self):
        """A typo here would withhold a view for ever, since the name could never be satisfied."""
        for view, needed in hydrate.VIEW_INPUTS.items():
            with self.subTest(view=view):
                self.assertTrue(
                    needed <= set(hydrate.INPUT_OWNER),
                    f"{view} needs {needed - set(hydrate.INPUT_OWNER)}, which no tier gathers",
                )


class ProvenanceMetricsTest(unittest.TestCase):
    def test_availability_and_age_are_emitted(self):
        _, prov = hydrate.hydrate(
            "t1",
            {},
            now=NOW,
            loader=_loader(t3=_scan("t3", "dataplane", {"d": 1}, dt.timedelta(hours=3))),
        )
        by = {
            (name, labels["input"]): value
            for name, labels, value in hydrate.report_metrics(prov, "t1")
        }
        self.assertEqual(by[("gcinsight_input_available", "dataplane")], 1.0)
        self.assertEqual(by[("gcinsight_input_age_seconds", "dataplane")], 3 * 3600)
        self.assertEqual(by[("gcinsight_input_available", "stack_detail")], 0.0)

    def test_an_unavailable_input_emits_no_age(self):
        """A zero age would read as 'gathered just now' - the exact inversion of the truth."""
        _, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader())
        names = {
            (name, labels["input"]) for name, labels, _value in hydrate.report_metrics(prov, "t1")
        }
        self.assertNotIn(("gcinsight_input_age_seconds", "dataplane"), names)
        self.assertIn(("gcinsight_input_available", "dataplane"), names)

    def test_a_failed_owner_scan_does_not_publish_its_envelope_age_as_data_age(self):
        """A fresh failed scan is not fresh data.

        The owner envelope can be minutes old while carrying no input at all. Publishing that envelope
        age made an unavailable source look young on the dashboards.
        """
        failed = {
            "meta": {"tier": "t3", "generated_at": (NOW - dt.timedelta(minutes=10)).isoformat()},
            "data": {"something_else": {"x": 1}},
        }
        _, prov = hydrate.hydrate("t1", {}, now=NOW, loader=_loader(t3=failed))
        names = {
            (name, labels["input"]) for name, labels, _value in hydrate.report_metrics(prov, "t1")
        }
        self.assertEqual(prov["dataplane"]["age_seconds"], 10 * 60)
        self.assertNotIn(("gcinsight_input_age_seconds", "dataplane"), names)
        self.assertIn(("gcinsight_input_available", "dataplane"), names)

    def test_metrics_pass_the_label_guard_and_are_declared(self):
        from collector.emit.budget import CATALOGUE

        _, prov = hydrate.hydrate(
            "t1", {}, now=NOW, loader=_loader(t3=_scan("t3", "dataplane", {"d": 1}))
        )
        metrics = hydrate.report_metrics(prov, "t1")
        self.assertEqual(guard.check_all(metrics), len(metrics))
        declared = {(s.name, tuple(sorted(s.labels))) for s in CATALOGUE if s.store == "mimir"}
        for name, labels, _ in metrics:
            self.assertIn(
                (name, tuple(sorted(labels))), declared, f"{name} undeclared in the budget"
            )


class ViewInputsAreDerivedNotAssumed(unittest.TestCase):
    """Re-derive `VIEW_INPUTS` from the pillars and fail if the declaration has drifted.

    This is the test that keeps the fix working. `VIEW_INPUTS` is what decides whether a view is
    published or withheld, so a pillar quietly gaining a dependency on the data plane - with the
    declaration left alone - puts the platform straight back to publishing that view from a tier that
    cannot compute it. Rather than trusting a hand-maintained table, this checks a bounded proof for
    every view: its declared inputs reproduce the full-input output byte for byte, and removing any
    one declared input stops doing so.
    """

    @classmethod
    def setUpClass(cls):
        cls.fixture = FIXTURES / "compose_inputs.json"
        if not cls.fixture.exists():
            raise unittest.SkipTest(
                f"{cls.fixture} absent - regenerate with bin/make_compose_fixture.py"
            )
        cls.data = json.loads(cls.fixture.read_text())
        # The committed fixture includes ideal and incomplete synthetic private envelopes.
        # Keep it identical to offline dashboard composition, not an injected source-only proxy.
        if not cls.data.get("label_inventory"):
            raise AssertionError(
                "labelling dependency derivation needs its private synthetic fixture"
            )

    def _build(self, subset):
        stacks = self.data["stacks"]
        cov = Coverage(tier="tX", total=len(stacks))
        for i in range(self.data["scanned"]):
            cov.record_ok(f"s{i}")
        for i in range(len(stacks) - self.data["scannable"]):
            cov.record_skipped(f"p{i}", "paused")
        kw = {k: self.data[k] for k in subset}
        # Every subset must see one instant. Several views contain age/recency values, so allowing
        # each composition to call the wall clock can invent a dependency when the loop crosses a
        # bucket boundary.
        from collector.sources import label_inventory as source

        _, views, _ = compose.build_all(stacks, cov, now=NOW, **source.composition_inputs(kw))
        return {n: json.dumps(r, default=str, sort_keys=True) for n, r in views.items()}

    def test_derivation_does_not_depend_on_the_wall_clock(self):
        """The same fixture must derive the same dependencies on either side of an age boundary.

        User-recency buckets and several age columns are time-relative. If this harness lets each
        composition read the wall clock independently, one of its many subset builds can cross a
        boundary and make an unchanged view appear input-dependent.
        """

        class Before(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026, 8, 19, 19, 59, tzinfo=tz)

        class After(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2027, 8, 19, 20, 1, tzinfo=tz)

        inputs = sorted(hydrate.INPUT_OWNER)
        with mock.patch("collector.pillars.usage.dt.datetime", Before):
            before = self._build(inputs)
        with mock.patch("collector.pillars.usage.dt.datetime", After):
            after = self._build(inputs)
        self.assertEqual(before, after)

    def test_declaration_matches_what_the_pillars_really_need(self):
        names = sorted(hydrate.INPUT_OWNER)
        full = self._build(frozenset(names))
        actual = {v: n for v, n in hydrate.VIEW_INPUTS.items() if v in full}
        declared = {view: actual.get(view, frozenset()) for view in full}

        max_compositions = 8192
        largest_declaration = max(map(len, declared.values()), default=0)
        smaller_candidates = set(
            subsets_up_to(
                names,
                max_size=largest_declaration - 1,
                max_subsets=max_compositions,
            )
        )
        candidates = smaller_candidates | set(declared.values())
        self.assertLessEqual(len(candidates), max_compositions)

        for subset in candidates:
            candidate = self._build(subset)
            for view, needed in declared.items():
                if subset != needed and len(subset) >= len(needed):
                    continue
                with self.subTest(view=view, inputs=sorted(subset)):
                    reproduced = view in candidate and candidate[view] == full[view]
                    self.assertEqual(
                        reproduced,
                        subset == needed,
                        f"{view} dependency declaration is not globally minimal and sufficient",
                    )

    def test_every_declared_view_actually_exists(self):
        """A renamed view left in the declaration silently stops being guarded."""
        produced = set(self._build(sorted(hydrate.INPUT_OWNER)))
        for view in hydrate.VIEW_INPUTS:
            with self.subTest(view=view):
                self.assertIn(view, produced)


class LoadLatestBoundaryTest(unittest.TestCase):
    """A tier with no reachable `latest.json` is a normal fresh deployment, not an error."""

    def install(self, client):
        stack = mock.patch.object(hydrate.awsio, "_CLIENTS", {})
        stack.start()
        self.addCleanup(stack.stop)
        factory = mock.patch.object(
            hydrate.awsio, "_make_client", lambda service, region, *, single_attempt: client
        )
        factory.start()
        self.addCleanup(factory.stop)

    def test_a_missing_or_unreadable_object_is_none(self):
        for error in (
            aws_stub.client_error("NoSuchKey", "GetObject", 404),
            aws_stub.client_error("AccessDenied", "GetObject", 403),
        ):
            with self.subTest(error=str(error)):
                client = aws_stub.StubClient()
                client.fail("get_object", error)
                self.install(client)
                self.assertIsNone(hydrate._load_latest("t2", "bucket"))

    def test_a_present_object_is_parsed(self):
        client = aws_stub.StubClient()
        client.seed("scans/t2/latest.json", json.dumps({"meta": {"tier": "t2"}}), bucket="bucket")
        self.install(client)
        self.assertEqual(hydrate._load_latest("t2", "bucket"), {"meta": {"tier": "t2"}})


if __name__ == "__main__":
    unittest.main()
