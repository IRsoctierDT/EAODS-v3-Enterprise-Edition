"""Read-only DNS record reconciliation for PAT-0005 (THR-0004 finding F-1).

Compares exported authoritative zone contents against DNS ownership records
and Knowledge Graph asset state, classifies every disagreement into the four
PAT-0005 section 4 classes, and writes one integrity-hashed evidence record
per run for Continuous Assurance (PAT-0003).

Safety properties:
- Read-only. No network access, no DNS queries, no subprocesses. The only
  write is a single new evidence file, created exclusively (never
  overwritten), or stdout.
- Fail closed. Any invalid input produces a ``failed`` evidence record and a
  non-zero exit code; a run that cannot complete is never reported as clean.
- Strict input validation. Inputs are JSON with an allowlisted schema:
  unknown fields, duplicate keys, non-finite numbers, timezone-naive
  timestamps, unregistered identifier shapes and malformed names are
  rejected, not repaired.

Exit codes: 0 = complete, no findings; 1 = complete, findings present;
2 = failed (invalid input or arguments); 3 = evidence integrity check failed
(``verify`` subcommand only).
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import re
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

TOOL_NAME = "dns_reconcile"
SCHEMA_VERSION = "1.0"
MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_RECORDS = 500_000
MAX_VALUE_LENGTH = 4096
MAX_TEXT_LENGTH = 256
MAX_VERIFICATION_AGE_HOURS = 24 * 366

EXIT_CLEAN = 0
EXIT_FINDINGS = 1
EXIT_FAILED = 2
EXIT_INTEGRITY = 3

RECORD_TYPES = frozenset({"A", "AAAA", "CNAME", "ALIAS", "MX", "NS", "TXT", "SRV", "CAA"})
HOSTNAME_VALUE_TYPES = frozenset({"CNAME", "ALIAS", "NS"})
LIFECYCLE_STATES = frozenset({"Requested", "Active", "Retiring", "Retired", "Archived"})
REMOVED_STATES = frozenset({"Retired", "Archived"})
ASSET_STATES = frozenset({"active", "retired", "released"})

# Identifier widths follow standards/vocabulary/object-identifiers.yaml.
SVC_ID = re.compile(r"^SVC-[0-9]{5}$")
KG_ID = re.compile(r"^KG-[0-9]{6}$")
LABEL = re.compile(r"^(?!-)[a-z0-9_-]{1,63}(?<!-)$")

CLASS_ROUTES = {
    "orphaned": "RUN-0003 architecture deviation",
    "dangling": "RUN-0003 with immediate Enterprise Cyber Command escalation",
    "drifted": "RUN-0003 architecture deviation",
    "stale_verification": "PAT-0003 expected-evidence deviation",
}


class InputError(ValueError):
    """Raised for any input that fails validation. Never repaired."""


@dataclass(frozen=True)
class Ownership:
    name: str
    rtype: str
    targets: frozenset[str]
    owning_service: str
    linked_asset: str
    lifecycle_state: str
    last_verified: datetime | None


# --------------------------------------------------------------------------
# Strict JSON loading
# --------------------------------------------------------------------------

def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_constant(token: str) -> Any:
    raise InputError(f"non-finite number not permitted: {token}")


def load_json(path: Path) -> tuple[Any, str]:
    """Read a file once; return (parsed JSON, SHA-256 of exactly the bytes parsed)."""
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise InputError(f"cannot read input {path.name}: {exc.strerror}") from None
    if len(raw) > MAX_INPUT_BYTES:
        raise InputError(f"input {path.name} exceeds {MAX_INPUT_BYTES} bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicates,
                          parse_constant=_reject_constant)
    except UnicodeDecodeError:
        raise InputError(f"input {path.name} is not valid UTF-8") from None
    except json.JSONDecodeError as exc:
        raise InputError(f"input {path.name} is not valid JSON (line {exc.lineno})") from None
    return data, hashlib.sha256(raw).hexdigest()


# --------------------------------------------------------------------------
# Field validation
# --------------------------------------------------------------------------

def _require_object(value: Any, where: str, allowed: set[str], required: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"{where}: expected an object")
    unknown = set(value) - allowed
    if unknown:
        raise InputError(f"{where}: unknown field(s) {sorted(unknown)}")
    missing = required - set(value)
    if missing:
        raise InputError(f"{where}: missing field(s) {sorted(missing)}")
    return value


def _require_list(value: Any, where: str, *, min_len: int = 0) -> list[Any]:
    if not isinstance(value, list):
        raise InputError(f"{where}: expected a list")
    if len(value) < min_len:
        raise InputError(f"{where}: expected at least {min_len} item(s)")
    if len(value) > MAX_RECORDS:
        raise InputError(f"{where}: more than {MAX_RECORDS} items")
    return value


def _require_text(value: Any, where: str, max_len: int = MAX_TEXT_LENGTH) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{where}: expected a non-empty string")
    if len(value) > max_len:
        raise InputError(f"{where}: longer than {max_len} characters")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        raise InputError(f"{where}: control characters not permitted")
    return value


def normalize_name(value: Any, where: str) -> str:
    name = _require_text(value, where, 254).lower()
    if name.endswith("."):
        name = name[:-1]
    if not name or len(name) > 253:
        raise InputError(f"{where}: invalid DNS name length")
    labels = name.split(".")
    for index, label in enumerate(labels):
        if label == "*" and index == 0:
            continue
        if not LABEL.match(label):
            raise InputError(f"{where}: invalid DNS label {label!r}")
    return name


def normalize_type(value: Any, where: str) -> str:
    rtype = _require_text(value, where, 16).upper()
    if rtype not in RECORD_TYPES:
        raise InputError(f"{where}: record type {rtype!r} not in allowlist {sorted(RECORD_TYPES)}")
    return rtype


def normalize_value(rtype: str, value: Any, where: str) -> str:
    text = _require_text(value, where, MAX_VALUE_LENGTH)
    if rtype in ("A", "AAAA"):
        try:
            address = ipaddress.ip_address(text.strip())
        except ValueError:
            raise InputError(f"{where}: invalid IP address") from None
        if (rtype == "A") != (address.version == 4):
            raise InputError(f"{where}: address family does not match record type {rtype}")
        return str(address)
    if rtype in HOSTNAME_VALUE_TYPES:
        return normalize_name(text, where)
    if rtype in ("MX", "SRV"):
        # MX: "priority host"; SRV: "priority weight port host". Numeric fields are
        # 16-bit unsigned; the host is compared as a normalized DNS name ("." = null).
        tokens = text.split()
        expected = 2 if rtype == "MX" else 4
        if len(tokens) != expected:
            raise InputError(f"{where}: {rtype} value must have {expected} fields")
        for token in tokens[:-1]:
            if not token.isdigit() or int(token) > 65535:
                raise InputError(f"{where}: {rtype} numeric field out of range")
        host = "." if tokens[-1] == "." else normalize_name(tokens[-1], where)
        return " ".join([*(str(int(t)) for t in tokens[:-1]), host])
    return text  # TXT and CAA are compared exactly.


def parse_timestamp(value: Any, where: str) -> datetime:
    text = _require_text(value, where, 64)
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        raise InputError(f"{where}: not an ISO 8601 timestamp") from None
    if moment.tzinfo is None:
        raise InputError(f"{where}: timestamp must include a timezone")
    return moment.astimezone(timezone.utc)


def _values(rtype: str, raw: Any, where: str) -> frozenset[str]:
    items = _require_list(raw, where, min_len=1)
    values = [normalize_value(rtype, item, f"{where}[{i}]") for i, item in enumerate(items)]
    if len(set(values)) != len(values):
        raise InputError(f"{where}: duplicate values")
    return frozenset(values)


# --------------------------------------------------------------------------
# Input documents
# --------------------------------------------------------------------------

def parse_zone(doc: Any, source: str) -> dict[tuple[str, str], frozenset[str]]:
    top = _require_object(doc, source, {"zone", "exported_at", "records"}, {"zone", "exported_at", "records"})
    zone = normalize_name(top["zone"], f"{source}.zone")
    parse_timestamp(top["exported_at"], f"{source}.exported_at")
    published: dict[tuple[str, str], frozenset[str]] = {}
    for i, raw in enumerate(_require_list(top["records"], f"{source}.records")):
        where = f"{source}.records[{i}]"
        rec = _require_object(raw, where, {"name", "type", "values"}, {"name", "type", "values"})
        name = normalize_name(rec["name"], f"{where}.name")
        if name != zone and not name.endswith("." + zone):
            raise InputError(f"{where}.name: {name!r} is outside zone {zone!r}")
        rtype = normalize_type(rec["type"], f"{where}.type")
        key = (name, rtype)
        if key in published:
            raise InputError(f"{where}: duplicate record {name} {rtype}")
        published[key] = _values(rtype, rec["values"], f"{where}.values")
    return published


def parse_ownership(doc: Any, source: str) -> dict[tuple[str, str], Ownership]:
    top = _require_object(doc, source, {"records"}, {"records"})
    fields = {
        "name", "type", "targets", "owning_service", "linked_asset",
        "accountable_owner", "change_reference", "lifecycle_state", "last_verified",
    }
    owned: dict[tuple[str, str], Ownership] = {}
    for i, raw in enumerate(_require_list(top["records"], f"{source}.records")):
        where = f"{source}.records[{i}]"
        rec = _require_object(raw, where, fields, fields)
        name = normalize_name(rec["name"], f"{where}.name")
        rtype = normalize_type(rec["type"], f"{where}.type")
        service = _require_text(rec["owning_service"], f"{where}.owning_service", 16)
        if not SVC_ID.match(service):
            raise InputError(f"{where}.owning_service: expected SVC-nnnnn")
        asset = _require_text(rec["linked_asset"], f"{where}.linked_asset", 16)
        if not KG_ID.match(asset):
            raise InputError(f"{where}.linked_asset: expected KG-nnnnnn")
        _require_text(rec["accountable_owner"], f"{where}.accountable_owner")
        _require_text(rec["change_reference"], f"{where}.change_reference")
        state = _require_text(rec["lifecycle_state"], f"{where}.lifecycle_state", 16)
        if state not in LIFECYCLE_STATES:
            raise InputError(f"{where}.lifecycle_state: {state!r} not in {sorted(LIFECYCLE_STATES)}")
        verified_raw = rec["last_verified"]
        if verified_raw is None:
            if state != "Requested":
                raise InputError(f"{where}.last_verified: required unless lifecycle_state is Requested")
            verified = None
        else:
            verified = parse_timestamp(verified_raw, f"{where}.last_verified")
        key = (name, rtype)
        if key in owned:
            raise InputError(f"{where}: more than one ownership record for {name} {rtype}")
        owned[key] = Ownership(
            name=name,
            rtype=rtype,
            targets=_values(rtype, rec["targets"], f"{where}.targets"),
            owning_service=service,
            linked_asset=asset,
            lifecycle_state=state,
            last_verified=verified,
        )
    return owned


def parse_assets(doc: Any, source: str) -> dict[str, str]:
    top = _require_object(doc, source, {"assets"}, {"assets"})
    states: dict[str, str] = {}
    for i, raw in enumerate(_require_list(top["assets"], f"{source}.assets")):
        where = f"{source}.assets[{i}]"
        rec = _require_object(raw, where, {"id", "state"}, {"id", "state"})
        asset = _require_text(rec["id"], f"{where}.id", 16)
        if not KG_ID.match(asset):
            raise InputError(f"{where}.id: expected KG-nnnnnn")
        state = _require_text(rec["state"], f"{where}.state", 16)
        if state not in ASSET_STATES:
            raise InputError(f"{where}.state: {state!r} not in {sorted(ASSET_STATES)}")
        if asset in states:
            raise InputError(f"{where}: duplicate asset {asset}")
        states[asset] = state
    return states


# --------------------------------------------------------------------------
# Reconciliation
# --------------------------------------------------------------------------

def _finding(cls: str, name: str, rtype: str, published: frozenset[str],
             owner: Ownership | None, detail: str) -> dict[str, Any]:
    return {
        "class": cls,
        "route": CLASS_ROUTES[cls],
        "record": {"name": name, "type": rtype, "published_values": sorted(published)},
        "owning_service": owner.owning_service if owner else None,
        "linked_asset": owner.linked_asset if owner else None,
        "detail": detail,
    }


def reconcile(published: dict[tuple[str, str], frozenset[str]],
              owned: dict[tuple[str, str], Ownership],
              assets: dict[str, str],
              now: datetime,
              max_age: timedelta) -> list[dict[str, Any]]:
    """Classify every published record. A record may carry several findings."""
    findings: list[dict[str, Any]] = []
    for (name, rtype), values in sorted(published.items()):
        owner = owned.get((name, rtype))
        if owner is None:
            findings.append(_finding("orphaned", name, rtype, values, None,
                                     "published record has no ownership record"))
            continue
        asset_state = assets.get(owner.linked_asset)
        if asset_state is None:
            findings.append(_finding("dangling", name, rtype, values, owner,
                                     f"linked asset {owner.linked_asset} is not registered"))
        elif asset_state != "active":
            findings.append(_finding("dangling", name, rtype, values, owner,
                                     f"linked asset {owner.linked_asset} is {asset_state}"))
        if values != owner.targets:
            findings.append(_finding("drifted", name, rtype, values, owner,
                                     f"published values differ from recorded targets {sorted(owner.targets)}"))
        if owner.lifecycle_state in REMOVED_STATES:
            findings.append(_finding("drifted", name, rtype, values, owner,
                                     f"record is still published but its lifecycle state is {owner.lifecycle_state}"))
        if owner.last_verified is None:
            findings.append(_finding("stale_verification", name, rtype, values, owner,
                                     "published record has never been verified"))
        elif owner.last_verified > now:
            # No tolerance window is assumed: a verification from the future is
            # clock skew or a forged record, and never counts as fresh.
            findings.append(_finding("stale_verification", name, rtype, values, owner,
                                     f"last verified {owner.last_verified.isoformat()} is in the future"))
        elif now - owner.last_verified > max_age:
            findings.append(_finding("stale_verification", name, rtype, values, owner,
                                     f"last verified {owner.last_verified.isoformat()}"))
    return findings


# --------------------------------------------------------------------------
# Evidence
# --------------------------------------------------------------------------

def canonical_bytes(body: dict[str, Any]) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def seal(body: dict[str, Any]) -> dict[str, Any]:
    return {
        **body,
        "integrity": {
            "algorithm": "sha256",
            "canonicalization": "JSON, sorted keys, compact separators, UTF-8, integrity field excluded",
            "digest": hashlib.sha256(canonical_bytes(body)).hexdigest(),
        },
    }


def verify_evidence(record: Any) -> bool:
    if not isinstance(record, dict) or not isinstance(record.get("integrity"), dict):
        return False
    body = {k: v for k, v in record.items() if k != "integrity"}
    return record["integrity"].get("digest") == hashlib.sha256(canonical_bytes(body)).hexdigest()


def build_evidence(*, status: str, now: datetime, max_age_hours: int | None,
                   inputs: list[dict[str, str]], findings: list[dict[str, Any]],
                   records_evaluated: int, errors: Iterable[str]) -> dict[str, Any]:
    counts = {cls: 0 for cls in CLASS_ROUTES}
    for item in findings:
        counts[item["class"]] += 1
    related = sorted({x for f in findings for x in (f["owning_service"], f["linked_asset"]) if x})
    return seal({
        "schema_version": SCHEMA_VERSION,
        "evidence_id": str(uuid.uuid4()),
        "event_type": "dns_reconciliation_run",
        "source_system": TOOL_NAME,
        "collection_method": "automated",
        "generated_at": now.isoformat(),
        "run_status": status,
        # RUN-0003 step 1 correlates each deviation to its EAODS-CTRL- control.
        "governing_objects": ["EAODS-CTRL-000185", "PAT-0005", "THR-0004"],
        "related_entities": related,
        "parameters": {"max_verification_age_hours": max_age_hours},
        "inputs": inputs,
        "summary": {"records_evaluated": records_evaluated, "findings_by_class": counts},
        "findings": findings,
        "errors": list(errors),
    })


def write_evidence(record: dict[str, Any], output: str) -> None:
    text = json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if output == "-":
        sys.stdout.write(text)
        return
    # Exclusive create: evidence is append-only and never overwritten.
    with open(output, "x", encoding="utf-8") as handle:
        handle.write(text)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def run(zone_paths: list[Path], ownership_path: Path, assets_path: Path,
        max_age_hours: int, now: datetime | None = None) -> tuple[int, dict[str, Any]]:
    """Run one reconciliation. Returns (exit code, sealed evidence record)."""
    moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    inputs: list[dict[str, str]] = []
    try:
        if not 1 <= max_age_hours <= MAX_VERIFICATION_AGE_HOURS:
            raise InputError(f"--max-verification-age-hours must be 1..{MAX_VERIFICATION_AGE_HOURS}")
        published: dict[tuple[str, str], frozenset[str]] = {}
        for path in zone_paths:
            doc, digest = load_json(path)
            zone = parse_zone(doc, path.name)
            overlap = published.keys() & zone.keys()
            if overlap:
                name, rtype = sorted(overlap)[0]
                raise InputError(f"{path.name}: record {name} {rtype} appears in more than one zone export")
            published.update(zone)
            inputs.append({"role": "zone", "file": path.name, "sha256": digest})
        doc, digest = load_json(ownership_path)
        owned = parse_ownership(doc, ownership_path.name)
        inputs.append({"role": "ownership", "file": ownership_path.name, "sha256": digest})
        doc, digest = load_json(assets_path)
        assets = parse_assets(doc, assets_path.name)
        inputs.append({"role": "assets", "file": assets_path.name, "sha256": digest})
    except InputError as exc:
        evidence = build_evidence(status="failed", now=moment, max_age_hours=max_age_hours,
                                  inputs=inputs, findings=[], records_evaluated=0, errors=[str(exc)])
        return EXIT_FAILED, evidence
    findings = reconcile(published, owned, assets, moment, timedelta(hours=max_age_hours))
    evidence = build_evidence(status="complete", now=moment, max_age_hours=max_age_hours,
                              inputs=inputs, findings=findings,
                              records_evaluated=len(published), errors=[])
    return (EXIT_FINDINGS if findings else EXIT_CLEAN), evidence


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=TOOL_NAME, description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("reconcile", help="reconcile zone exports against ownership and asset state")
    rec.add_argument("--zone", action="append", required=True, type=Path,
                     help="zone export JSON (repeat for each authoritative zone)")
    rec.add_argument("--ownership", required=True, type=Path, help="ownership records JSON")
    rec.add_argument("--assets", required=True, type=Path, help="Knowledge Graph asset state JSON")
    rec.add_argument("--max-verification-age-hours", required=True, type=int,
                     help="reconciliation interval; no default is assumed")
    rec.add_argument("--output", required=True,
                     help="new evidence file to create (refuses to overwrite), or - for stdout")
    ver = sub.add_parser("verify", help="recompute and check an evidence record's integrity digest")
    ver.add_argument("evidence", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "verify":
        try:
            record, _ = load_json(args.evidence)
        except InputError as exc:
            print(f"{TOOL_NAME}: {exc}", file=sys.stderr)
            return EXIT_FAILED
        if verify_evidence(record):
            print(f"{TOOL_NAME}: integrity verified")
            return EXIT_CLEAN
        print(f"{TOOL_NAME}: integrity check FAILED", file=sys.stderr)
        return EXIT_INTEGRITY

    code, evidence = run(args.zone, args.ownership, args.assets, args.max_verification_age_hours)
    try:
        write_evidence(evidence, args.output)
    except FileExistsError:
        print(f"{TOOL_NAME}: refusing to overwrite existing evidence file {args.output}", file=sys.stderr)
        return EXIT_FAILED
    except OSError as exc:
        print(f"{TOOL_NAME}: cannot write evidence: {exc.strerror}", file=sys.stderr)
        return EXIT_FAILED
    if code == EXIT_FAILED:
        print(f"{TOOL_NAME}: run FAILED: {evidence['errors'][0]}", file=sys.stderr)
    else:
        counts = evidence["summary"]["findings_by_class"]
        print(f"{TOOL_NAME}: {evidence['summary']['records_evaluated']} records evaluated; "
              + ", ".join(f"{k}={v}" for k, v in counts.items()), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
