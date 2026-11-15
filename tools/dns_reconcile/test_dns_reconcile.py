"""Tests for dns_reconcile. Run: python -m unittest discover -s tools/dns_reconcile"""

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import dns_reconcile as dr

NOW = datetime(2026, 10, 12, 12, 0, tzinfo=timezone.utc)
EXAMPLES = Path(__file__).parent / "examples"

ZONE = {
    "zone": "example.com",
    "exported_at": "2026-10-12T11:00:00Z",
    "records": [
        {"name": "www.example.com.", "type": "CNAME", "values": ["app.example.net."]},
        {"name": "api.example.com", "type": "A", "values": ["192.0.2.10"]},
    ],
}
OWNERSHIP = {
    "records": [
        {
            "name": "www.example.com", "type": "CNAME", "targets": ["APP.example.net"],
            "owning_service": "SVC-00387", "linked_asset": "KG-000942",
            "accountable_owner": "Platform Engineering", "change_reference": "CHG-1001",
            "lifecycle_state": "Active", "last_verified": "2026-10-12T06:00:00Z",
        },
        {
            "name": "api.example.com", "type": "A", "targets": ["192.0.2.10"],
            "owning_service": "SVC-00412", "linked_asset": "KG-000943",
            "accountable_owner": "Platform Engineering", "change_reference": "CHG-1002",
            "lifecycle_state": "Active", "last_verified": "2026-10-12T06:00:00Z",
        },
    ]
}
ASSETS = {"assets": [{"id": "KG-000942", "state": "active"}, {"id": "KG-000943", "state": "active"}]}


class Harness(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.zone, self.ownership, self.assets = (copy.deepcopy(d) for d in (ZONE, OWNERSHIP, ASSETS))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, name: str, payload: object) -> Path:
        path = self.dir / name
        path.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
        return path

    def run_tool(self, max_age: int = 24) -> tuple[int, dict]:
        return dr.run([self.write("zone.json", self.zone)], self.write("ownership.json", self.ownership),
                      self.write("assets.json", self.assets), max_age, now=NOW)

    def classes(self, evidence: dict) -> list[str]:
        return sorted(f["class"] for f in evidence["findings"])


class ReconciliationTests(Harness):
    def test_clean_run_normalizes_names_and_values(self) -> None:
        code, evidence = self.run_tool()
        self.assertEqual(code, dr.EXIT_CLEAN)
        self.assertEqual(evidence["run_status"], "complete")
        self.assertEqual(evidence["summary"]["records_evaluated"], 2)
        self.assertEqual(evidence["findings"], [])

    def test_orphaned_record(self) -> None:
        self.ownership["records"].pop(1)
        code, evidence = self.run_tool()
        self.assertEqual(code, dr.EXIT_FINDINGS)
        self.assertEqual(self.classes(evidence), ["orphaned"])
        self.assertIsNone(evidence["findings"][0]["owning_service"])

    def test_dangling_when_asset_retired_released_or_unregistered(self) -> None:
        for state in ("retired", "released"):
            with self.subTest(state=state):
                self.assets["assets"][1]["state"] = state
                _, evidence = self.run_tool()
                self.assertEqual(self.classes(evidence), ["dangling"])
                self.assertIn("Enterprise Cyber Command", evidence["findings"][0]["route"])
        self.assets["assets"].pop(1)
        _, evidence = self.run_tool()
        self.assertEqual(self.classes(evidence), ["dangling"])
        self.assertIn("not registered", evidence["findings"][0]["detail"])

    def test_drifted_target(self) -> None:
        self.zone["records"][1]["values"] = ["192.0.2.99"]
        _, evidence = self.run_tool()
        self.assertEqual(self.classes(evidence), ["drifted"])

    def test_still_published_after_retirement_is_drift(self) -> None:
        self.ownership["records"][1]["lifecycle_state"] = "Retired"
        _, evidence = self.run_tool()
        self.assertEqual(self.classes(evidence), ["drifted"])

    def test_stale_and_never_verified(self) -> None:
        self.ownership["records"][0]["last_verified"] = "2026-10-01T00:00:00+00:00"
        self.ownership["records"][1]["lifecycle_state"] = "Requested"
        self.ownership["records"][1]["last_verified"] = None
        _, evidence = self.run_tool()
        self.assertEqual(self.classes(evidence), ["stale_verification", "stale_verification"])

    def test_future_verification_is_not_fresh(self) -> None:
        self.ownership["records"][0]["last_verified"] = "2026-10-12T12:00:01Z"
        _, evidence = self.run_tool()
        self.assertEqual(self.classes(evidence), ["stale_verification"])
        self.assertIn("in the future", evidence["findings"][0]["detail"])

    def test_record_can_carry_multiple_findings(self) -> None:
        self.assets["assets"][1]["state"] = "released"
        self.zone["records"][1]["values"] = ["192.0.2.99"]
        _, evidence = self.run_tool()
        self.assertEqual(self.classes(evidence), ["dangling", "drifted"])
        self.assertEqual(evidence["summary"]["findings_by_class"]["dangling"], 1)

    def test_ipv6_and_mx_canonical_forms_do_not_false_positive(self) -> None:
        self.zone["records"] = [
            {"name": "v6.example.com", "type": "AAAA", "values": ["2001:DB8:0:0:0:0:0:1"]},
            {"name": "example.com", "type": "MX", "values": ["010 Mail.Example.com."]},
        ]
        base = self.ownership["records"][1]
        self.ownership["records"] = [
            {**base, "name": "v6.example.com", "type": "AAAA", "targets": ["2001:db8::1"]},
            {**base, "name": "example.com", "type": "MX", "targets": ["10 mail.example.com"]},
        ]
        code, evidence = self.run_tool()
        self.assertEqual(code, dr.EXIT_CLEAN, evidence["findings"])


class FailClosedTests(Harness):
    def assert_fails(self, fragment: str) -> None:
        code, evidence = self.run_tool()
        self.assertEqual(code, dr.EXIT_FAILED)
        self.assertEqual(evidence["run_status"], "failed")
        self.assertEqual(evidence["findings"], [])
        self.assertIn(fragment, evidence["errors"][0])
        self.assertTrue(dr.verify_evidence(evidence))

    def test_unknown_field(self) -> None:
        self.zone["records"][0]["ttl"] = 300
        self.assert_fails("unknown field")

    def test_record_type_not_allowlisted(self) -> None:
        self.zone["records"][0]["type"] = "PTR"
        self.assert_fails("allowlist")

    def test_record_outside_zone(self) -> None:
        self.zone["records"][0]["name"] = "www.example.org"
        self.assert_fails("outside zone")

    def test_bad_identifier_widths(self) -> None:
        self.ownership["records"][0]["owning_service"] = "SVC-387"
        self.assert_fails("SVC-nnnnn")

    def test_naive_timestamp(self) -> None:
        self.ownership["records"][0]["last_verified"] = "2026-10-13T06:00:00"
        self.assert_fails("timezone")

    def test_missing_verification_outside_requested(self) -> None:
        self.ownership["records"][0]["last_verified"] = None
        self.assert_fails("required unless")

    def test_duplicate_ownership(self) -> None:
        self.ownership["records"].append(copy.deepcopy(self.ownership["records"][0]))
        self.assert_fails("more than one ownership record")

    def test_address_family_mismatch(self) -> None:
        self.zone["records"][1]["values"] = ["2001:db8::1"]
        self.assert_fails("address family")

    def test_malformed_mx(self) -> None:
        self.zone["records"][1] = {"name": "example.com", "type": "MX", "values": ["mail.example.com"]}
        self.assert_fails("MX value")

    def test_control_characters(self) -> None:
        self.ownership["records"][0]["accountable_owner"] = "Ops\nInjected"
        self.assert_fails("control characters")

    def test_duplicate_json_keys_and_nan(self) -> None:
        for raw, fragment in (('{"assets": [], "assets": []}', "duplicate JSON key"),
                              ('{"assets": [{"id": "KG-000942", "state": NaN}]}', "non-finite")):
            with self.subTest(fragment=fragment):
                code, evidence = dr.run([self.write("zone.json", self.zone)],
                                        self.write("ownership.json", self.ownership),
                                        self.write("assets.json", raw), 24, now=NOW)
                self.assertEqual(code, dr.EXIT_FAILED)
                self.assertIn(fragment, evidence["errors"][0])

    def test_interval_bounds(self) -> None:
        for bad in (0, -1, dr.MAX_VERIFICATION_AGE_HOURS + 1):
            with self.subTest(hours=bad):
                code, _ = self.run_tool(max_age=bad)
                self.assertEqual(code, dr.EXIT_FAILED)


class EvidenceTests(Harness):
    def test_integrity_detects_tampering(self) -> None:
        _, evidence = self.run_tool()
        self.assertTrue(dr.verify_evidence(evidence))
        evidence["run_status"] = "complete-but-edited"
        self.assertFalse(dr.verify_evidence(evidence))

    def test_inputs_hashed_by_basename_only(self) -> None:
        _, evidence = self.run_tool()
        self.assertEqual([i["role"] for i in evidence["inputs"]], ["zone", "ownership", "assets"])
        for item in evidence["inputs"]:
            self.assertNotIn("/", item["file"])
            expected = hashlib.sha256((self.dir / item["file"]).read_bytes()).hexdigest()
            self.assertEqual(item["sha256"], expected)

    def test_oversized_input_rejected(self) -> None:
        big = self.write("assets.json", " " * (dr.MAX_INPUT_BYTES + 1))
        with self.assertRaisesRegex(dr.InputError, "exceeds"):
            dr.load_json(big)

    def test_cli_refuses_to_overwrite_and_verify_round_trips(self) -> None:
        args = ["reconcile", "--zone", str(self.write("zone.json", self.zone)),
                "--ownership", str(self.write("ownership.json", self.ownership)),
                "--assets", str(self.write("assets.json", self.assets)),
                "--max-verification-age-hours", "1000000"]
        out = self.dir / "evidence.json"
        self.assertEqual(dr.main([*args, "--output", str(out)]), dr.EXIT_FAILED)  # out-of-range interval
        self.assertEqual(json.loads(out.read_text())["run_status"], "failed")
        args[-1] = "8784"
        self.assertEqual(dr.main([*args, "--output", str(out)]), dr.EXIT_FAILED)  # refuses overwrite
        good = self.dir / "evidence-2.json"
        self.assertEqual(dr.main([*args, "--output", str(good)]), dr.EXIT_CLEAN)
        self.assertEqual(dr.main(["verify", str(good)]), dr.EXIT_CLEAN)
        tampered = json.loads(good.read_text())
        tampered["findings"] = []
        tampered["summary"]["records_evaluated"] = 0
        self.assertEqual(dr.main(["verify", str(self.write("tampered.json", tampered))]), dr.EXIT_INTEGRITY)

    def test_complete_and_failed_runs_name_governing_control(self) -> None:
        # RUN-0003 step 1 needs the EAODS-CTRL- control on every record, failed runs included.
        _, complete = self.run_tool()
        self.zone["records"][0]["ttl"] = 300
        code, failed = self.run_tool()
        self.assertEqual(code, dr.EXIT_FAILED)
        for evidence in (complete, failed):
            self.assertEqual(evidence["governing_objects"], ["EAODS-CTRL-000185", "PAT-0005", "THR-0004"])
            self.assertTrue(dr.verify_evidence(evidence))

    def test_shipped_examples_exercise_every_class(self) -> None:
        code, evidence = dr.run([EXAMPLES / "zone-example.com.json"], EXAMPLES / "ownership.json",
                                EXAMPLES / "assets.json", 24, now=NOW)
        self.assertEqual(code, dr.EXIT_FINDINGS)
        counts = evidence["summary"]["findings_by_class"]
        self.assertTrue(all(counts[cls] >= 1 for cls in dr.CLASS_ROUTES), counts)


if __name__ == "__main__":
    unittest.main()
