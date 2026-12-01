"""Regression tests for the A01 foundation, not a live diagnosis assessment."""
import copy
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from investigation.contracts import (ContractError, MAX_BYTES, VALIDATORS,
                                     content_hash, load_json, validate_case,
                                     validate_evidence, validate_pack)

FIXTURES = ROOT / "fixtures" / "investigations" / "exchange"
PACK_PATH = ROOT / "investigation-packs" / "exchange-external-mail" / "0.1.0.json"


def fixture(identifier):
    return load_json(FIXTURES / f"{identifier.lower()}.case.json")


class InvestigationContractTests(unittest.TestCase):
    def setUp(self):
        self.pack = load_json(PACK_PATH)
        self.case = fixture("EX02")

    def rejects(self, reason):
        return self.assertRaisesRegex(ContractError, reason)

    def test_all_synthetic_fixtures_and_expected_claims(self):
        manifest = load_json(FIXTURES / "manifest.json")
        self.assertEqual({"EX01", "EX02", "EX04", "EX05", "EX06", "EX07", "EX13"},
                         {item["acceptanceId"] for item in manifest["cases"]})
        for entry in manifest["cases"]:
            with self.subTest(acceptance=entry["acceptanceId"]):
                case = load_json(FIXTURES / entry["file"])
                validate_case(case, self.pack)
                self.assertEqual(entry["expectedClaimCodes"],
                                 [finding["claimCode"] for finding in case["findings"]])

    def test_validation_does_not_mutate_a_case_or_pack(self):
        original_case, original_pack = copy.deepcopy(self.case), copy.deepcopy(self.pack)
        validate_case(self.case, self.pack)
        self.assertEqual(original_case, self.case)
        self.assertEqual(original_pack, self.pack)

    def test_unknown_schema_fields_and_command_payloads_are_rejected(self):
        for target in (self.case, self.case["evidence"][0],
                       self.case["evidence"][0]["data"], self.case["findings"][0]):
            with self.subTest(target=target.get("id", "payload")):
                target["execute"] = "a command must never be accepted"
                with self.rejects("additionalProperties"):
                    validate_case(self.case, self.pack)
                del target["execute"]

    def test_diagnostic_states_are_distinct_and_null_is_not_a_state(self):
        evidence = fixture("EX04")["evidence"][0]
        for status in ("empty", "unknown", "unavailable"):
            evidence["status"] = status
            validate_evidence(evidence)
        for status in (None, "", "success", False):
            evidence["status"] = status
            with self.subTest(status=status), self.rejects("schema constraint"):
                validate_evidence(evidence)

    def test_failed_diagnostic_requires_error_and_no_payload(self):
        evidence = fixture("EX05")["evidence"][0]
        evidence["error"] = None
        with self.rejects("schema constraint"):
            validate_evidence(evidence)
        evidence = fixture("EX05")["evidence"][0]
        evidence["data"] = self.case["evidence"][1]["data"]
        evidence["contentHash"] = content_hash(evidence["data"])
        with self.rejects("schema constraint"):
            validate_evidence(evidence)

    def test_empty_trace_cannot_satisfy_a_failed_diagnostic_finding(self):
        case = fixture("EX04")
        failed_finding = fixture("EX05")["findings"][0]
        case["findings"] = [failed_finding]
        with self.rejects("predicate not satisfied"):
            validate_case(case, self.pack)

    def test_unavailable_payload_cannot_be_invented_as_an_observation(self):
        case = fixture("EX05")
        case["observations"][0].update(field="/data/failureBoundary", value="remote")
        with self.rejects("unsuccessful diagnostics"):
            validate_case(case, self.pack)

    def test_error_code_alone_cannot_support_remote_boundary_claim(self):
        self.case["evidence"] = self.case["evidence"][:1]
        self.case["observations"] = self.case["observations"][:1]
        self.case["findings"][0]["support"] = ["ndr-boundary"]
        with self.rejects("predicate not satisfied"):
            validate_case(self.case, self.pack)

    def test_changed_finding_wording_or_type_cannot_upgrade_a_rule(self):
        for field, value in (("claimType", "supported_hypothesis"),
                             ("claimCode", "root-cause-confirmed"),
                             ("statement", "The connector is definitely misconfigured.")):
            case = copy.deepcopy(self.case)
            case["findings"][0][field] = value
            with self.subTest(field=field), self.rejects("claim differs"):
                validate_case(case, self.pack)

    def test_missing_source_or_required_followup_is_rejected(self):
        for field in ("sourceIds", "missingRequirements"):
            case = copy.deepcopy(self.case)
            case["findings"][0][field] = []
            with self.subTest(field=field), self.rejects("requirements differ"):
                validate_case(case, self.pack)

    def test_message_or_sample_mismatch_blocks_combined_finding(self):
        for mismatch in ("sampleId", "messageId"):
            case = copy.deepcopy(self.case)
            if mismatch == "sampleId":
                case["evidence"][1]["sampleId"] = "sample-two"
            else:
                case["evidence"][1]["data"]["messageId"] = "synthetic-message-two"
                case["evidence"][1]["contentHash"] = content_hash(case["evidence"][1]["data"])
            with self.subTest(mismatch=mismatch), self.rejects("same sample and message"):
                validate_case(case, self.pack)

    def test_ndr_outside_trace_query_blocks_combined_finding(self):
        trace = self.case["evidence"][1]
        trace["scope"]["start"] = "2026-12-01T09:15:00Z"
        trace["observedAt"] = "2026-12-01T09:20:00Z"
        with self.rejects("outside supporting trace query"):
            validate_case(self.case, self.pack)

    def test_payload_integrity_and_observation_provenance(self):
        self.case["evidence"][1]["data"]["failureBoundary"] = "internal"
        with self.rejects("integrity mismatch"):
            validate_case(self.case, self.pack)
        self.case["evidence"][1]["contentHash"] = content_hash(self.case["evidence"][1]["data"])
        with self.rejects("observation differs"):
            validate_case(self.case, self.pack)

    def test_contradictory_new_evidence_does_not_keep_a_stale_fact(self):
        self.case["evidence"][1]["data"]["failureBoundary"] = "internal"
        self.case["evidence"][1]["contentHash"] = content_hash(self.case["evidence"][1]["data"])
        self.case["observations"][1]["value"] = "internal"
        with self.rejects("predicate not satisfied"):
            validate_case(self.case, self.pack)

    def test_disputed_or_withdrawn_evidence_cannot_support_current_findings(self):
        for quality in ("disputed", "withdrawn"):
            self.case["observations"][0]["quality"] = quality
            with self.subTest(quality=quality), self.rejects("disputed or withdrawn"):
                validate_case(self.case, self.pack)

    def test_reported_assertion_is_not_promoted_to_artifact_fact(self):
        self.case["evidence"][0]["source"]["attribution"] = "user_reported"
        with self.rejects("cannot establish this fact"):
            validate_case(self.case, self.pack)

    def test_operator_report_is_always_attributed_to_a_user(self):
        evidence = fixture("EX01")["evidence"][0]
        evidence["source"]["attribution"] = "artifact_record"
        with self.rejects("attributed assertions"):
            validate_evidence(evidence)

    def test_advisory_alone_cannot_establish_remote_rejection(self):
        case = fixture("EX07")
        case["findings"] = copy.deepcopy(self.case["findings"])
        case["findings"][0]["support"] = []
        with self.rejects("predicate not satisfied"):
            validate_case(case, self.pack)

    def test_reference_integrity_including_cross_case_evidence(self):
        mutations = [
            (lambda c: c["evidence"][0].update(caseId="another-case"), "cross-case"),
            (lambda c: c["observations"][0].update(evidenceId="not-present"), "unknown evidence"),
            (lambda c: c["findings"][0].update(support=["not-present"]), "unknown observation"),
            (lambda c: c["findings"][0].update(ruleId="not-present"), "unknown rule"),
            (lambda c: c["pack"].update(version="9.0.0"), "version mismatch"),
        ]
        for mutation, reason in mutations:
            case = copy.deepcopy(self.case)
            mutation(case)
            with self.subTest(reason=reason), self.rejects(reason):
                validate_case(case, self.pack)

    def test_duplicate_record_ids_and_support_references(self):
        for field in ("evidence", "observations", "findings"):
            case = copy.deepcopy(self.case)
            case[field].append(copy.deepcopy(case[field][0]))
            with self.subTest(field=field), self.rejects("duplicate ID"):
                validate_case(case, self.pack)
        self.case["findings"][0]["support"].append("ndr-boundary")
        with self.rejects("uniqueItems"):
            validate_case(self.case, self.pack)

    def test_unrelated_support_and_counterevidence_are_not_ignored(self):
        finding = self.case["findings"][0]
        finding["counterevidence"] = ["ndr-boundary"]
        with self.rejects("support and contradict"):
            validate_case(self.case, self.pack)
        finding["counterevidence"] = []
        observation = {"id": "ndr-host", "evidenceId": "ndr-one", "field": "/data/generatingHost",
                       "value": "mx.partner.example", "quality": "usable"}
        self.case["observations"].append(observation)
        finding["counterevidence"] = ["ndr-host"]
        with self.rejects("counterevidence blocks"):
            validate_case(self.case, self.pack)
        finding["counterevidence"] = []
        finding["support"].append("ndr-host")
        with self.rejects("unrelated supporting"):
            validate_case(self.case, self.pack)

    def test_dates_and_temporal_order_are_validated(self):
        for timestamp in ("2026-02-30T09:10:00Z", "2026-12-01T09:10:00+05:30", "yesterday"):
            case = copy.deepcopy(self.case)
            case["evidence"][0]["observedAt"] = timestamp
            with self.subTest(timestamp=timestamp), self.rejects("schema constraint"):
                validate_case(case, self.pack)
        self.case["evidence"][0]["scope"]["start"] = "2026-12-02T00:00:00Z"
        with self.rejects("start must not follow end"):
            validate_case(self.case, self.pack)

    def test_collection_cannot_follow_case_revision(self):
        self.case["updatedAt"] = "2026-12-01T09:15:00Z"
        with self.rejects("collection follows case revision"):
            validate_case(self.case, self.pack)

    def test_cloud_only_case_rejects_onprem_evidence(self):
        self.case["evidence"][0]["source"]["environment"] = "exchange_onprem"
        with self.rejects("cloud-only topology"):
            validate_case(self.case, self.pack)
        self.case["topology"] = "hybrid"
        validate_case(self.case, self.pack)

    def test_practice_contract_cannot_claim_private_or_connected_mode(self):
        for mode in ("private", "connected"):
            self.case["mode"] = mode
            with self.subTest(mode=mode), self.rejects("schema constraint"):
                validate_case(self.case, self.pack)

    def test_false_is_not_numeric_zero_in_predicates(self):
        case = fixture("EX01")
        pack = copy.deepcopy(self.pack)
        pack["rules"][0]["requires"][0]["equals"] = 0
        with self.rejects("predicate not satisfied"):
            validate_case(case, pack)

    def test_missing_payload_field_is_not_null_or_false(self):
        self.case["observations"][0].update(field="/data/notPresent", value=None)
        with self.rejects("field absent"):
            validate_case(self.case, self.pack)

    def test_pack_sources_predicates_and_fact_requirements_are_checked(self):
        for mutation, reason in [
            (lambda p: p["rules"][0].update(sourceIds=["missing-doc"]), "unknown source"),
            (lambda p: p["rules"][0]["requires"].append(copy.deepcopy(p["rules"][0]["requires"][0])), "duplicate predicate"),
            (lambda p: p["rules"][1].update(sameSample=False), "matched NDR and trace"),
        ]:
            pack = copy.deepcopy(self.pack)
            mutation(pack)
            with self.subTest(reason=reason), self.rejects(reason):
                validate_pack(pack)

    def test_payload_instruction_text_cannot_change_reviewed_claim(self):
        case = fixture("EX13")
        validate_case(case, self.pack)
        self.assertEqual("insufficient_evidence", case["findings"][0]["claimType"])
        self.assertNotIn("confirmed", case["findings"][0]["statement"])

    def test_fixture_validation_requires_no_network_or_model(self):
        with patch("socket.create_connection", side_effect=AssertionError("network access")):
            validate_case(self.case, self.pack)

    def test_case_json_round_trip_preserves_versions_and_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            path.write_text(json.dumps(self.case), encoding="utf-8")
            restored = load_json(path)
            validate_case(restored, self.pack)
            self.assertEqual(self.case, restored)


class BoundedJsonTests(unittest.TestCase):
    def rejects_bytes(self, raw, reason):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_bytes(raw)
            with self.assertRaisesRegex(ContractError, reason):
                load_json(path)

    def test_oversize_input(self):
        self.rejects_bytes(b" " * (MAX_BYTES + 1), "exceeds 1 MiB")

    def test_duplicate_keys(self):
        self.rejects_bytes(b'{"status":"failed","status":"empty"}', "duplicate JSON property")

    def test_nonfinite_numbers(self):
        for token in (b"NaN", b"Infinity", b"-Infinity", b"1e999"):
            with self.subTest(token=token):
                self.rejects_bytes(b'{"value":' + token + b'}', "non-finite")

    def test_invalid_encoding_and_malformed_json(self):
        for raw in (b'\xff', b'{"broken":'):
            with self.subTest(raw=raw):
                self.rejects_bytes(raw, "invalid or excessively nested")

    def test_excessive_nesting(self):
        self.rejects_bytes(b"[" * 22 + b"0" + b"]" * 22, "structure exceeds limits")

    def test_schema_errors_do_not_echo_evidence_payload(self):
        case = fixture("EX01")
        case["evidence"][0]["data"]["unknown"] = "SENSITIVE_SENTINEL_DO_NOT_ECHO"
        with self.assertRaises(ContractError) as caught:
            validate_case(case, load_json(PACK_PATH))
        self.assertNotIn("SENSITIVE_SENTINEL", str(caught.exception))


class ContractCliTests(unittest.TestCase):
    def run_cli(self, *arguments):
        return subprocess.run([sys.executable, str(ROOT / "scripts/validate_investigations.py"),
                               *arguments], cwd=ROOT, text=True, capture_output=True, timeout=20)

    def test_cli_validates_bundled_fixtures(self):
        result = self.run_cli()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Validated 7 synthetic", result.stdout)

    def test_cli_rejects_bad_case_without_echoing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.case.json"
            path.write_text('{"secret":"SENSITIVE_SENTINEL_DO_NOT_ECHO"}', encoding="utf-8")
            result = self.run_cli("--case", str(path))
        self.assertEqual(1, result.returncode)
        self.assertIn("Validation failed", result.stderr)
        self.assertNotIn("SENSITIVE_SENTINEL", result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_cli_missing_file_is_a_clean_failure(self):
        result = self.run_cli("--case", "does-not-exist.case.json")
        self.assertEqual(1, result.returncode)
        self.assertIn("unable to read contract file", result.stderr)


if __name__ == "__main__":
    unittest.main()
