"""Tests for thirdparty_reconcile. Run: python -m unittest discover -s tools/thirdparty_reconcile"""

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import thirdparty_reconcile as tr

NOW = datetime(2026, 11, 15, 12, 0, tzinfo=timezone.utc)
EXAMPLES = Path(__file__).parent / "examples"
FINGERPRINT = "ab" * 32
PROVENANCE = {
    "originating_source": "supplier_declaration",
    "ingested_at": "2026-11-14T10:00:00Z",
    "validation_status": "corroborated",
    "transformation_history": ["normalized hostname"],
    "approving_authority": "Platform Engineering",
    "trust_score": 0.9,
}

BASELINE = {
    "enterprise_domains": ["example.com"],
    "enterprise_networks": ["192.0.2.0/24", "2001:db8::/32"],
    "suppliers": [
        {"supplier": "KG-000950", "name": "Example Status Pages", "relationship_state": "active",
         "reconciliation_interval_hours": 168},
    ],
}
DECLARATIONS = {
    "declarations": [
        {"supplier": "KG-000950", "declared_at": "2026-11-15T11:00:00Z",
         "assets": [{"kind": "hostname", "value": "STATUS.Example.com.", "basis": "name"}]},
    ]
}
DISCOVERY = {
    "exported_at": "2026-11-15T11:00:00Z",
    "coverage": [{"supplier": "KG-000950", "status": "complete", "completed_at": "2026-11-15T10:00:00Z"}],
    "observations": [
        {"kind": "hostname", "value": "status.example.com", "basis": "name", "source": "enterprise_dns_zone",
         "observed_at": "2026-11-15T10:00:00Z", "authorization_ref": None},
    ],
}


def asset(aid: str, kind: str, value: str, basis: str = "name", *, operator: str = "supplier",
          supplier: str | None = "KG-000950", owner: str | None = "Platform Engineering",
          service: str | None = "SVC-00387", state: str = "active") -> dict:
    return {"id": aid, "kind": kind, "value": value, "basis": basis, "operator": operator,
            "supplier": supplier, "accountable_owner": owner, "service": service, "state": state,
            "provenance": copy.deepcopy(PROVENANCE)}


def observation(kind: str, value: str, basis: str = "name", source: str = "enterprise_dns_zone",
                ref: str | None = None) -> dict:
    return {"kind": kind, "value": value, "basis": basis, "source": source,
            "observed_at": "2026-11-15T10:00:00Z", "authorization_ref": ref}


ASSETS = {"assets": [asset("KG-000960", "hostname", "status.example.com")]}


class Harness(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.baseline, self.declarations, self.discovery, self.assets = (
            copy.deepcopy(d) for d in (BASELINE, DECLARATIONS, DISCOVERY, ASSETS))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, name: str, payload: object) -> Path:
        path = self.dir / name
        path.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
        return path

    def paths(self) -> list[Path]:
        return [self.write("baseline.json", self.baseline), self.write("declarations.json", self.declarations),
                self.write("discovery.json", self.discovery), self.write("assets.json", self.assets)]

    def run_tool(self) -> tuple[int, dict]:
        return tr.run(*self.paths(), now=NOW)

    def findings(self, evidence: dict) -> list[tuple[str, str | None, str]]:
        return sorted((f["class"], f["supplier"], f["escalation"]) for f in evidence["findings"])

    def declare(self, *assets: dict) -> None:
        self.declarations["declarations"][0]["assets"].extend(assets)

    def observe(self, *items: dict) -> None:
        self.discovery["observations"].extend(items)


class ReconciliationTests(Harness):
    def test_clean_run_normalizes_locators(self) -> None:
        code, evidence = self.run_tool()
        self.assertEqual((code, evidence["findings"]), (tr.EXIT_CLEAN, []))
        self.assertEqual(evidence["summary"]["assets_evaluated"], 1)

    def test_unclaimed_observation_is_undeclared_and_escalated(self) -> None:
        self.observe(observation("hostname", "unknown.example.com"))
        code, evidence = self.run_tool()
        self.assertEqual(code, tr.EXIT_FINDINGS)
        self.assertEqual(self.findings(evidence), [("undeclared", None, "immediate")])
        self.assertEqual(evidence["summary"]["immediate_escalations"], 1)

    def test_registered_but_undeclared_asset_is_not_escalated(self) -> None:
        self.assets["assets"].append(asset("KG-000961", "hostname", "portal.example.com"))
        self.observe(observation("hostname", "portal.example.com"))
        _, evidence = self.run_tool()
        self.assertEqual(self.findings(evidence), [("undeclared", "KG-000950", "none")])

    def test_unlinked_variants(self) -> None:
        self.baseline["suppliers"].append({"supplier": "KG-000951", "name": "Other", "relationship_state": "active",
                                           "reconciliation_interval_hours": 168})
        self.discovery["coverage"].append({"supplier": "KG-000951", "status": "complete",
                                           "completed_at": "2026-11-15T10:00:00Z"})
        self.declarations["declarations"].append({"supplier": "KG-000951", "declared_at": "2026-11-15T11:00:00Z",
                                                  "assets": []})
        self.declare({"kind": "hostname", "value": "unregistered.example.com", "basis": "name"},
                     {"kind": "hostname", "value": "other.example.com", "basis": "name"},
                     {"kind": "hostname", "value": "ownerless.example.com", "basis": "name"},
                     {"kind": "hostname", "value": "inhouse.example.com", "basis": "name"})
        self.assets["assets"] += [
            asset("KG-000962", "hostname", "other.example.com", supplier="KG-000951"),
            asset("KG-000963", "hostname", "ownerless.example.com", owner=None, service=None),
            asset("KG-000964", "hostname", "inhouse.example.com", operator="enterprise", supplier=None),
        ]
        for name in ("unregistered", "other", "ownerless", "inhouse"):
            self.observe(observation("hostname", f"{name}.example.com"))
        _, evidence = self.run_tool()
        unlinked = sorted(f["detail"] for f in evidence["findings"] if f["class"] == "unlinked")
        self.assertEqual(len(unlinked), 4, unlinked)
        self.assertTrue(any("not registered" in d for d in unlinked))
        self.assertTrue(any("registered to supplier KG-000951" in d for d in unlinked))
        self.assertTrue(any("accountable owner and a business service" in d for d in unlinked))
        self.assertTrue(any("enterprise-operated" in d for d in unlinked))

    def test_uncorroborated_declared_and_registered_assets(self) -> None:
        self.declare({"kind": "hostname", "value": "quiet.example.com", "basis": "name"})
        self.assets["assets"] += [asset("KG-000961", "hostname", "quiet.example.com"),
                                  asset("KG-000962", "hostname", "forgotten.example.com")]
        _, evidence = self.run_tool()
        self.assertEqual(self.findings(evidence), [("uncorroborated", "KG-000950", "none")] * 2)

    def test_ended_supplier_assets_are_post_offboarding_and_escalated(self) -> None:
        self.baseline["suppliers"][0]["relationship_state"] = "ended"
        _, evidence = self.run_tool()
        # Still declared, still observed, still registered as active: one finding, escalated.
        self.assertEqual(self.findings(evidence), [("post_offboarding", "KG-000950", "immediate")])
        detail = evidence["findings"][0]["detail"]
        for reason in ("observed", "declared", "registered as active"):
            self.assertIn(reason, detail)

    def test_retired_asset_still_observed_is_post_offboarding(self) -> None:
        self.assets["assets"][0]["state"] = "retired"
        self.declarations["declarations"][0]["assets"] = []
        _, evidence = self.run_tool()
        self.assertEqual(self.findings(evidence), [("post_offboarding", "KG-000950", "immediate")])

    def test_retired_asset_of_removed_supplier_is_accepted(self) -> None:
        self.assets["assets"].append(asset("KG-000961", "hostname", "gone.example.com", supplier="KG-000999",
                                           state="retired"))
        code, evidence = self.run_tool()
        self.assertEqual((code, evidence["findings"]), (tr.EXIT_CLEAN, []))
        self.observe(observation("hostname", "gone.example.com"))
        _, evidence = self.run_tool()
        self.assertEqual(self.findings(evidence), [("post_offboarding", "KG-000999", "immediate")])

    def test_ended_declarer_does_not_excuse_registered_owner(self) -> None:
        # An ended supplier still declares an asset now registered to an active one.
        self.baseline["suppliers"].append({"supplier": "KG-000951", "name": "Former", "relationship_state": "ended",
                                           "reconciliation_interval_hours": 168})
        self.discovery["coverage"].append({"supplier": "KG-000951", "status": "complete",
                                           "completed_at": "2026-11-15T10:00:00Z"})
        self.declarations["declarations"].append({"supplier": "KG-000951", "declared_at": "2026-11-15T11:00:00Z",
                                                  "assets": [{"kind": "hostname", "value": "moved.example.com",
                                                              "basis": "name"}]})
        self.assets["assets"].append(asset("KG-000961", "hostname", "moved.example.com"))
        self.observe(observation("hostname", "moved.example.com"))
        _, evidence = self.run_tool()
        self.assertEqual(self.findings(evidence), [("post_offboarding", "KG-000951", "immediate"),
                                                   ("undeclared", "KG-000950", "none")])

    def test_domain_and_network_membership(self) -> None:
        self.baseline["enterprise_networks"].append("198.51.100.16/28")
        self.observe(observation("hostname", "example.com"),          # apex counts
                     observation("hostname", "a.b.example.com"),      # any depth counts
                     observation("address", "198.51.100.20", "address", "enterprise_address_registry"))
        _, evidence = self.run_tool()
        self.assertEqual([f["class"] for f in evidence["findings"]], ["undeclared"] * 3)
        for lookalike in ("notexample.com", "example.com.evil.test"):
            with self.subTest(lookalike=lookalike):
                self.discovery["observations"][-1] = observation("hostname", lookalike)
                code, evidence = self.run_tool()
                self.assertEqual(code, tr.EXIT_FAILED)
                self.assertIn("not under an enterprise domain", evidence["errors"][0])
        self.discovery["observations"][-1] = observation("address", "198.51.100.32", "address",
                                                         "enterprise_address_registry")
        code, evidence = self.run_tool()
        self.assertIn("not in an enterprise network", evidence["errors"][0])

    def test_enterprise_operated_assets_are_out_of_scope(self) -> None:
        self.assets["assets"].append(asset("KG-000961", "certificate", FINGERPRINT, "certificate",
                                           operator="enterprise", supplier=None))
        self.observe(observation("certificate", FINGERPRINT.upper(), "certificate",
                                 "enterprise_certificate_inventory"))
        code, evidence = self.run_tool()
        self.assertEqual((code, evidence["findings"]), (tr.EXIT_CLEAN, []))

    def test_stale_and_future_evidence(self) -> None:
        self.declarations["declarations"][0]["declared_at"] = "2026-11-01T00:00:00Z"
        self.discovery["coverage"][0]["completed_at"] = "2026-11-15T13:00:00Z"
        _, evidence = self.run_tool()
        details = sorted(f["detail"] for f in evidence["findings"] if f["class"] == "stale")
        self.assertEqual(len(details), 2)
        self.assertTrue(details[0].startswith("declaration") and "older than the 168-hour interval" in details[0])
        self.assertTrue(details[1].startswith("discovery coverage") and "in the future" in details[1])

    def test_coverage_gaps(self) -> None:
        self.discovery["coverage"][0]["status"] = "failed"
        _, evidence = self.run_tool()
        self.assertEqual(self.findings(evidence), [("coverage_gap", "KG-000950", "none")])
        self.discovery["coverage"] = []
        self.declarations["declarations"] = []
        _, evidence = self.run_tool()
        self.assertEqual(self.findings(evidence), [("coverage_gap", "KG-000950", "none")] * 2)
        self.assertTrue(all(f["requirement"] == "R10" for f in evidence["findings"]))

    def test_supplier_without_declaration_is_not_double_reported(self) -> None:
        self.declarations["declarations"] = []
        _, evidence = self.run_tool()
        self.assertEqual([f["class"] for f in evidence["findings"]], ["coverage_gap"])

    def test_ipv6_and_certificate_canonical_forms_match(self) -> None:
        self.declare({"kind": "address", "value": "2001:DB8:0:0::25", "basis": "address"},
                     {"kind": "certificate", "value": FINGERPRINT.upper(), "basis": "certificate"})
        self.assets["assets"] += [asset("KG-000961", "address", "2001:db8::25", "address"),
                                  asset("KG-000962", "certificate", FINGERPRINT, "certificate")]
        self.observe(observation("address", "2001:db8::25", "address", "authorized_assessment",
                                 ref="assessment-authorization-1"),
                     observation("certificate", FINGERPRINT, "certificate", "enterprise_certificate_inventory"))
        code, evidence = self.run_tool()
        self.assertEqual((code, evidence["findings"]), (tr.EXIT_CLEAN, []))


class FailClosedTests(Harness):
    def assert_fails(self, fragment: str) -> None:
        code, evidence = self.run_tool()
        self.assertEqual(code, tr.EXIT_FAILED)
        self.assertEqual(evidence["run_status"], "failed")
        self.assertEqual(evidence["findings"], [])
        self.assertIn(fragment, evidence["errors"][0])
        self.assertTrue(tr.verify_evidence(evidence))

    def test_unknown_field(self) -> None:
        self.baseline["suppliers"][0]["tier"] = "critical"
        self.assert_fails("unknown field")

    def test_interval_must_be_a_real_integer_in_range(self) -> None:
        for bad in (True, 0, 8785, 24.0, None):
            with self.subTest(bad=bad):
                self.baseline["suppliers"][0]["reconciliation_interval_hours"] = bad
                self.assert_fails("expected an integer 1..8784")

    def test_supplier_must_be_on_baseline(self) -> None:
        self.declarations["declarations"][0]["supplier"] = "KG-000999"
        self.assert_fails("not on the scope baseline")

    def test_duplicate_declaration(self) -> None:
        self.declarations["declarations"].append(copy.deepcopy(self.declarations["declarations"][0]))
        self.assert_fails("more than one declaration")

    def test_assessment_without_authorization_fails_the_run(self) -> None:
        self.observe(observation("hostname", "status.example.com", source="authorized_assessment"))
        self.assert_fails("no authorization_ref (EAODS v4.18)")

    def test_authorization_ref_only_on_assessments(self) -> None:
        self.discovery["observations"][0]["authorization_ref"] = "assessment-authorization-1"
        self.assert_fails("only valid for authorized_assessment")

    def test_supplier_supplied_sources_cannot_corroborate(self) -> None:
        for source in ("supplier_declaration", "supplier_notification", "active_scan"):
            with self.subTest(source=source):
                self.discovery["observations"][0]["source"] = source
                self.assert_fails("not in")

    def test_name_basis_outside_enterprise_domains(self) -> None:
        self.discovery["observations"][0]["value"] = "status.example.net"
        self.assert_fails("not under an enterprise domain")

    def test_address_basis_outside_enterprise_networks(self) -> None:
        self.observe(observation("address", "198.51.100.7", "address", "enterprise_address_registry"))
        self.assert_fails("not in an enterprise network")

    def test_network_with_host_bits_is_not_repaired(self) -> None:
        self.baseline["enterprise_networks"][0] = "192.0.2.1/24"
        self.assert_fails("host bits must be zero")

    def test_basis_and_kind_must_agree(self) -> None:
        self.discovery["observations"][0]["basis"] = "address"
        self.assert_fails("requires kind 'address'")

    def test_wildcard_and_malformed_locators(self) -> None:
        self.discovery["observations"][0]["value"] = "*.example.com"
        self.assert_fails("invalid DNS label")
        self.discovery["observations"][0].update(kind="certificate", basis="certificate", value="ab:cd")
        self.assert_fails("SHA-256 certificate fingerprint")

    def test_active_asset_of_unknown_supplier(self) -> None:
        self.assets["assets"][0]["supplier"] = "KG-000999"
        self.assert_fails("keep ended suppliers on the baseline")

    def test_operator_and_supplier_must_agree(self) -> None:
        self.assets["assets"][0]["operator"] = "enterprise"
        self.assert_fails("supplier is required when operator is 'supplier'")

    def test_provenance_is_required_and_validated(self) -> None:
        self.assets["assets"][0]["provenance"]["trust_score"] = True
        self.assert_fails("expected a number 0..1")
        self.assets["assets"][0]["provenance"]["trust_score"] = 1.5
        self.assert_fails("expected a number 0..1")
        del self.assets["assets"][0]["provenance"]["approving_authority"]
        self.assert_fails("missing field(s) ['approving_authority']")

    def test_naive_timestamp(self) -> None:
        self.declarations["declarations"][0]["declared_at"] = "2026-11-15T11:00:00"
        self.assert_fails("timezone")

    def test_duplicate_locator_in_knowledge_graph(self) -> None:
        self.assets["assets"].append(asset("KG-000961", "hostname", "Status.Example.com"))
        self.assert_fails("more than one asset record")

    def test_duplicate_json_keys_and_nan(self) -> None:
        paths = self.paths()
        paths[0].write_text('{"suppliers": [], "suppliers": []}', encoding="utf-8")
        _, evidence = tr.run(*paths, now=NOW)
        self.assertIn("duplicate JSON key", evidence["errors"][0])
        paths[0].write_text('{"x": NaN}', encoding="utf-8")
        _, evidence = tr.run(*paths, now=NOW)
        self.assertIn("non-finite", evidence["errors"][0])


class EvidenceTests(Harness):
    def test_integrity_detects_tampering(self) -> None:
        _, evidence = self.run_tool()
        self.assertTrue(tr.verify_evidence(evidence))
        evidence["run_status"] = "complete-but-edited"
        self.assertFalse(tr.verify_evidence(evidence))

    def test_inputs_hashed_by_basename_only(self) -> None:
        _, evidence = self.run_tool()
        self.assertEqual([i["role"] for i in evidence["inputs"]], ["baseline", "declarations", "discovery", "assets"])
        for item in evidence["inputs"]:
            self.assertNotIn("/", item["file"])
            self.assertEqual(item["sha256"], hashlib.sha256((self.dir / item["file"]).read_bytes()).hexdigest())

    def test_complete_and_failed_runs_name_governing_control(self) -> None:
        _, complete = self.run_tool()
        self.baseline["suppliers"][0]["tier"] = "critical"
        code, failed = self.run_tool()
        self.assertEqual(code, tr.EXIT_FAILED)
        for evidence in (complete, failed):
            self.assertEqual(evidence["governing_objects"], ["EAODS-CTRL-000186", "THR-0004"])
            self.assertTrue(tr.verify_evidence(evidence))

    def test_cli_refuses_to_overwrite_and_verify_round_trips(self) -> None:
        baseline, declarations, discovery, assets = self.paths()
        args = ["reconcile", "--baseline", str(baseline), "--declarations", str(declarations),
                "--discovery", str(discovery), "--assets", str(assets)]
        out = self.dir / "evidence.json"
        out.write_text("{}", encoding="utf-8")
        self.assertEqual(tr.main([*args, "--output", str(out)]), tr.EXIT_FAILED)  # refuses overwrite
        self.assertEqual(out.read_text(encoding="utf-8"), "{}")
        good = self.dir / "evidence-2.json"
        # Clean against the real clock only if the fixture is fresh, so assert on verify, not the run code.
        self.assertIn(tr.main([*args, "--output", str(good)]), (tr.EXIT_CLEAN, tr.EXIT_FINDINGS))
        self.assertEqual(tr.main(["verify", str(good)]), tr.EXIT_CLEAN)
        tampered = json.loads(good.read_text())
        tampered["summary"]["assets_evaluated"] += 1  # always a real change, whatever the run found
        self.assertEqual(tr.main(["verify", str(self.write("tampered.json", tampered))]), tr.EXIT_INTEGRITY)

    def test_shipped_examples_exercise_every_class(self) -> None:
        code, evidence = tr.run(EXAMPLES / "baseline.json", EXAMPLES / "declarations.json",
                                EXAMPLES / "discovery.json", EXAMPLES / "assets.json", now=NOW)
        self.assertEqual(code, tr.EXIT_FINDINGS)
        counts = evidence["summary"]["findings_by_class"]
        self.assertTrue(all(counts[cls] >= 1 for cls in tr.CLASS_ROUTES), counts)
        self.assertGreaterEqual(evidence["summary"]["immediate_escalations"], 2)


if __name__ == "__main__":
    unittest.main()
