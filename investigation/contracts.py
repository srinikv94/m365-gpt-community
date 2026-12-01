"""Validate versioned practice records and evidence-backed finding contracts.

This module checks proposed findings. It does not generate diagnoses, execute
pack code, fetch sources, run commands, persist cases or collect tenant data.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date, datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "contracts" / "investigation" / "v1"
MAX_BYTES = 1_048_576


class ContractError(ValueError):
    """A bounded, field-oriented error that does not echo input evidence."""


def _require(condition, path, reason):
    if not condition:
        raise ContractError(f"{path}: {reason}")


def _unique(records, path):
    result = {}
    for index, record in enumerate(records):
        _require(record["id"] not in result, f"{path}/{index}/id", "duplicate ID")
        result[record["id"]] = record
    return result


def _reject_constant(_):
    raise ContractError("/: non-finite JSON numbers are not allowed")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "/", "duplicate JSON property")
        result[key] = value
    return result


def load_json(path):
    """Read bounded UTF-8 JSON without duplicate keys or non-finite numbers."""
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    _require(len(raw) <= MAX_BYTES, "/", "JSON file exceeds 1 MiB")
    try:
        result = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                            parse_constant=_reject_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ContractError("/: invalid or excessively nested UTF-8 JSON") from None
    _bounded_tree(result)
    return result


def _bounded_tree(value):
    pending = [(value, 0)]
    count = 0
    while pending:
        current, depth = pending.pop()
        count += 1
        _require(depth <= 20 and count <= 20000, "/", "JSON structure exceeds limits")
        if isinstance(current, float):
            _require(math.isfinite(current), "/", "non-finite JSON numbers are not allowed")
        if isinstance(current, dict):
            pending.extend((item, depth + 1) for item in current.values())
        elif isinstance(current, list):
            pending.extend((item, depth + 1) for item in current)


def canonical_bytes(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise ContractError("/: value is not bounded JSON data") from None


def content_hash(data):
    """Integrity of canonical payload bytes, not proof of source authenticity."""
    return hashlib.sha256(canonical_bytes(data)).hexdigest()


def _utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


FORMATS = FormatChecker()


@FORMATS.checks("utc-date-time", raises=(ValueError, TypeError))
def _check_timestamp(value):
    return (isinstance(value, str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value) is not None
            and _utc(value).utcoffset().total_seconds() == 0)


@FORMATS.checks("calendar-date", raises=(ValueError, TypeError))
def _check_date(value):
    return (isinstance(value, str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is not None
            and date.fromisoformat(value) is not None)


def _no_retrieval(uri):
    raise NoSuchResource(ref=uri)


def schema_validators():
    """Resolve only the four bundled schema resources; never fetch a URL."""
    schemas = {path.stem.removesuffix(".schema"): load_json(path)
               for path in sorted(SCHEMA_DIR.glob("*.schema.json"))}
    registry = Registry(retrieve=_no_retrieval)
    for schema in schemas.values():
        Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema))
    return {name: Draft202012Validator(schema, registry=registry,
                                       format_checker=FORMATS)
            for name, schema in schemas.items()}


VALIDATORS = schema_validators()


def _validate(name, value):
    _bounded_tree(value)
    _require(len(canonical_bytes(value)) <= MAX_BYTES, "/", "record exceeds 1 MiB")
    error = next(VALIDATORS[name].iter_errors(value), None)
    if error is not None:
        path = "/" + "/".join(str(part) for part in error.absolute_path)
        # Validator messages can contain input payloads, so expose only the path
        # and violated keyword to callers and CLI logs.
        raise ContractError(f"{path}: schema constraint {error.validator} failed")


def validate_pack(pack):
    _validate("pack", pack)
    sources = _unique(pack["sources"], "/sources")
    _unique(pack["rules"], "/rules")
    for index, rule in enumerate(pack["rules"]):
        path = f"/rules/{index}"
        _require(bool(rule["sourceIds"]), path + "/sourceIds", "source required")
        _require(set(rule["sourceIds"]) <= sources.keys(), path + "/sourceIds", "unknown source ID")
        predicates = [canonical_bytes(item) for item in rule["requires"]]
        _require(len(predicates) == len(set(predicates)), path + "/requires", "duplicate predicate")
        if rule["claim"]["type"] == "observed_fact":
            kinds = {item["kind"] for item in rule["requires"]}
            _require(rule["sameSample"] and {"ndr", "message_trace"} <= kinds,
                     path, "Exchange fact rules require matched NDR and trace")
            _require(all(item["field"].startswith("/data/") for item in rule["requires"]),
                     path, "Exchange fact rules require payload observations")
    return pack


def validate_evidence(evidence):
    _validate("evidence", evidence)
    _require(evidence["contentHash"] == content_hash(evidence["data"]),
             "/contentHash", "payload integrity mismatch")
    start, end = _utc(evidence["scope"]["start"]), _utc(evidence["scope"]["end"])
    _require(start <= end, "/scope", "start must not follow end")
    observed, collected = _utc(evidence["observedAt"]), _utc(evidence["collectedAt"])
    _require(observed <= collected, "/collectedAt", "collection precedes observation")
    if evidence["status"] == "available":
        _require(start <= observed <= end, "/observedAt", "observation outside recorded scope")
    if evidence["kind"] == "operator_report":
        _require(evidence["source"]["attribution"] == "user_reported",
                 "/source/attribution", "operator reports remain attributed assertions")
    return evidence


def _field(evidence, pointer):
    current = evidence
    for segment in pointer.split("/")[1:]:
        _require(isinstance(current, dict) and segment in current,
                 "/observations/field", "field absent in referenced evidence")
        current = current[segment]
    return current


def _same_value(left, right):
    # Python bool is an int subclass; JSON true must not satisfy equals: 1.
    return canonical_bytes(left) == canonical_bytes(right)


def validate_case(case, pack):
    """Check a synthetic case and any proposed findings against a pinned pack."""
    validate_pack(pack)
    _validate("case", case)
    _require(case["pack"] == {"id": pack["id"], "version": pack["version"]},
             "/pack", "pack identity or version mismatch")
    _require(_utc(case["createdAt"]) <= _utc(case["updatedAt"]),
             "/updatedAt", "update precedes creation")
    evidence = _unique(case["evidence"], "/evidence")
    for index, item in enumerate(case["evidence"]):
        validate_evidence(item)
        _require(item["caseId"] == case["id"], f"/evidence/{index}/caseId", "cross-case evidence")
        _require(_utc(item["collectedAt"]) <= _utc(case["updatedAt"]),
                 f"/evidence/{index}/collectedAt", "collection follows case revision")
        _require(case["topology"] != "cloud_only" or item["source"]["environment"] != "exchange_onprem",
                 f"/evidence/{index}/source/environment", "on-premises evidence conflicts with cloud-only topology")
    observations = _unique(case["observations"], "/observations")
    for index, observation in enumerate(case["observations"]):
        path = f"/observations/{index}"
        _require(observation["evidenceId"] in evidence, path + "/evidenceId", "unknown evidence ID")
        item = evidence[observation["evidenceId"]]
        if observation["field"].startswith("/data/"):
            _require(item["status"] == "available", path + "/field", "no payload observations from unsuccessful diagnostics")
        _require(_same_value(observation["value"], _field(item, observation["field"])),
                 path + "/value", "observation differs from evidence field")
    rules = {rule["id"]: rule for rule in pack["rules"]}
    _unique(case["findings"], "/findings")
    for index, finding in enumerate(case["findings"]):
        path = f"/findings/{index}"
        _require(finding["ruleId"] in rules, path + "/ruleId", "unknown rule ID")
        rule = rules[finding["ruleId"]]
        for key, claim_key in (("claimCode", "code"), ("claimType", "type"), ("statement", "statement")):
            _require(finding[key] == rule["claim"][claim_key], path + "/" + key, "claim differs from reviewed rule")
        for key in ("sourceIds", "missingRequirements"):
            _require(finding[key] == rule[key], path + "/" + key, "requirements differ from reviewed rule")
        _require(not set(finding["support"]) & set(finding["counterevidence"]), path, "evidence cannot support and contradict the same finding")
        for identifier in finding["support"] + finding["counterevidence"]:
            _require(identifier in observations, path, "unknown observation ID")
            _require(observations[identifier]["quality"] == "usable", path, "disputed or withdrawn observation cannot support a current finding")
        support = [observations[key] for key in finding["support"]]
        used = set()
        for predicate in rule["requires"]:
            matched = [obs for obs in support
                       if evidence[obs["evidenceId"]]["kind"] == predicate["kind"]
                       and obs["field"] == predicate["field"]
                       and _same_value(obs["value"], predicate["equals"])]
            _require(bool(matched), path + "/support", "required evidence predicate not satisfied")
            used.update(obs["id"] for obs in matched)
        _require(used == set(finding["support"]), path + "/support", "unrelated supporting observations")
        supporting_artifacts = {obs["evidenceId"]: evidence[obs["evidenceId"]] for obs in support}
        if finding["claimType"] == "observed_fact":
            _require(not finding["counterevidence"], path, "counterevidence blocks an observed fact")
            _require(all(item["source"]["attribution"] == "artifact_record"
                         and item["status"] == "available" for item in supporting_artifacts.values()),
                     path, "reported or unavailable evidence cannot establish this fact")
        if rule["sameSample"]:
            artifacts = list(supporting_artifacts.values())
            samples = {item["sampleId"] for item in artifacts}
            messages = {item["data"].get("messageId") for item in artifacts if item["data"]}
            _require(len(samples) == 1 and None not in samples and len(messages) == 1 and None not in messages,
                     path, "support must refer to the same sample and message")
            for trace in (item for item in artifacts if item["kind"] == "message_trace"):
                for ndr in (item for item in artifacts if item["kind"] == "ndr"):
                    _require(_utc(trace["scope"]["start"]) <= _utc(ndr["observedAt"]) <= _utc(trace["scope"]["end"]),
                             path, "NDR event falls outside supporting trace query")
    return case
