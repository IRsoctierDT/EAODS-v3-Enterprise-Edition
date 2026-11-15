"""Read-only third-party exposure reconciliation for EAODS-CTRL-000186 (THR-0004 F-2).

For every supplier on the scope baseline, this tool compares three sources:
the supplier's inventory declaration, enterprise-side discovery, and the
Knowledge Graph. It sorts every disagreement into the control's discrepancy
classes (R7) and coverage deviations (R10), and writes one integrity-hashed
evidence record per run for Continuous Assurance (PAT-0003).

Safety properties:
- Read-only and contact-free. No network access, no DNS queries, no
  subprocesses, and never any contact with supplier systems (R3). The only
  write is a single new evidence file, created exclusively (never
  overwritten), or stdout.
- Authorization-bounded input. Observations may come only from allowlisted
  enterprise-side sources. An observation from an active assessment without a
  v4.18 authorization reference fails the run, so unauthorized contact can
  never become evidence.
- Objective evidence only (R9). Supplier-provided data is never accepted as an
  observation, so it can never corroborate itself.
- Fail closed. Any invalid input produces a ``failed`` evidence record and a
  non-zero exit code; a run that cannot complete is never reported as clean.
- Strict input validation. Unknown fields, duplicate keys, non-finite numbers,
  booleans in numeric fields, timezone-naive timestamps, unregistered
  identifier shapes, malformed locators, and attribution claims outside the
  baseline's enterprise domains and networks are rejected, not repaired.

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

TOOL_NAME = "thirdparty_reconcile"
SCHEMA_VERSION = "1.0"
MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_RECORDS = 500_000
MAX_TEXT_LENGTH = 256
MAX_INTERVAL_HOURS = 24 * 366

EXIT_CLEAN = 0
EXIT_FINDINGS = 1
EXIT_FAILED = 2
EXIT_INTEGRITY = 3

# Attribution basis -> locator kind (EAODS-CTRL-000186 Scope).
BASIS_KIND = {"name": "hostname", "address": "address", "certificate": "certificate", "service": "hostname"}
KINDS = frozenset(BASIS_KIND.values())
RELATIONSHIP_STATES = frozenset({"active", "ended"})
OPERATORS = frozenset({"enterprise", "supplier"})
ASSET_STATES = frozenset({"active", "retired"})
COVERAGE_STATUSES = frozenset({"complete", "failed"})
# Enterprise-side sources only (R3, R9). Supplier declarations and notifications
# are deliberately absent: a supplier can never corroborate its own declaration.
OBSERVATION_SOURCES = frozenset({
    "enterprise_dns_zone",
    "enterprise_certificate_inventory",
    "enterprise_address_registry",
    "enterprise_service_registry",
    "authorized_assessment",
})
ASSESSMENT_SOURCE = "authorized_assessment"
PROVENANCE_FIELDS = frozenset({
    "originating_source", "ingested_at", "validation_status",
    "transformation_history", "approving_authority", "trust_score",
})

# Identifier widths follow standards/vocabulary/object-identifiers.yaml.
SVC_ID = re.compile(r"^SVC-[0-9]{5}$")
KG_ID = re.compile(r"^KG-[0-9]{6}$")
LABEL = re.compile(r"^(?!-)[a-z0-9_-]{1,63}(?<!-)$")
FINGERPRINT = re.compile(r"^[0-9a-fA-F]{64}$")

CLASS_ROUTES = {
    "undeclared": "RUN-0003 deviation",
    "unlinked": "RUN-0003 architecture deviation",
    "uncorroborated": "RUN-0003 deviation",
    "post_offboarding": "RUN-0003 trust-boundary exposure",
    "stale": "PAT-0003 expected-evidence deviation",
    "coverage_gap": "PAT-0003 expected-evidence deviation",
}
CLASS_REQUIREMENT = {cls: "R7" for cls in CLASS_ROUTES} | {"coverage_gap": "R10"}

Key = tuple[str, str]  # (locator kind, normalized locator value)


class InputError(ValueError):
    """Raised for any input that fails validation. Never repaired."""


@dataclass(frozen=True)
class Supplier:
    id: str
    state: str
    interval: timedelta


@dataclass(frozen=True)
class Baseline:
    domains: frozenset[str]
    # ip version -> prefix length -> networks. Membership tests only the prefix
    # lengths present, so cost per address does not grow with the baseline.
    networks: dict[int, dict[int, frozenset[Any]]]
    suppliers: dict[str, Supplier]

    def has_domain_for(self, name: str) -> bool:
        labels = name.split(".")
        return any(".".join(labels[i:]) in self.domains for i in range(len(labels)))

    def has_network_for(self, address: Any) -> bool:
        return any(ipaddress.ip_network(f"{address}/{length}", strict=False) in nets
                   for length, nets in self.networks.get(address.version, {}).items())


@dataclass(frozen=True)
class Declaration:
    supplier: str
    declared_at: datetime
    assets: frozenset[Key]


@dataclass(frozen=True)
class Coverage:
    status: str
    completed_at: datetime


@dataclass(frozen=True)
class Discovery:
    coverage: dict[str, Coverage]
    observed: dict[Key, frozenset[str]]  # key -> sources that observed it


@dataclass(frozen=True)
class Asset:
    id: str
    operator: str
    supplier: str | None
    accountable_owner: str | None
    service: str | None
    state: str


# --------------------------------------------------------------------------
# Strict JSON loading (mirrors tools/dns_reconcile so each tool stays a
# single, independently auditable file)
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


def _optional_text(value: Any, where: str) -> str | None:
    return None if value is None else _require_text(value, where)


def _require_enum(value: Any, where: str, allowed: frozenset[str]) -> str:
    text = _require_text(value, where, 64)
    if text not in allowed:
        raise InputError(f"{where}: {text!r} not in {sorted(allowed)}")
    return text


def _require_id(value: Any, where: str, pattern: re.Pattern[str], shape: str) -> str:
    text = _require_text(value, where, 16)
    if not pattern.match(text):
        raise InputError(f"{where}: expected {shape}")
    return text


def _require_int(value: Any, where: str, low: int, high: int) -> int:
    # bool is a subclass of int in Python; reject it explicitly.
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise InputError(f"{where}: expected an integer {low}..{high}")
    return value


def _require_score(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise InputError(f"{where}: expected a number 0..1")
    return float(value)


def normalize_hostname(value: Any, where: str) -> str:
    name = _require_text(value, where, 254).lower()
    if name.endswith("."):
        name = name[:-1]
    if not name or len(name) > 253:
        raise InputError(f"{where}: invalid DNS name length")
    for label in name.split("."):
        if not LABEL.match(label):
            # Wildcards are rejected too: an asset is a concrete locator.
            raise InputError(f"{where}: invalid DNS label {label!r}")
    return name


def parse_timestamp(value: Any, where: str) -> datetime:
    text = _require_text(value, where, 64)
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        raise InputError(f"{where}: not an ISO 8601 timestamp") from None
    if moment.tzinfo is None:
        raise InputError(f"{where}: timestamp must include a timezone")
    return moment.astimezone(timezone.utc)


def parse_locator(rec: dict[str, Any], where: str, baseline: Baseline) -> Key:
    """Validate kind, value and basis together; return the matching key."""
    basis = _require_enum(rec["basis"], f"{where}.basis", frozenset(BASIS_KIND))
    kind = _require_enum(rec["kind"], f"{where}.kind", KINDS)
    if BASIS_KIND[basis] != kind:
        raise InputError(f"{where}: basis {basis!r} requires kind {BASIS_KIND[basis]!r}")
    if kind == "hostname":
        value = normalize_hostname(rec["value"], f"{where}.value")
        if basis == "name" and not baseline.has_domain_for(value):
            raise InputError(f"{where}: {value!r} is not under an enterprise domain on the baseline")
    elif kind == "address":
        try:
            address = ipaddress.ip_address(_require_text(rec["value"], f"{where}.value", 64).strip())
        except ValueError:
            raise InputError(f"{where}.value: invalid IP address") from None
        if not baseline.has_network_for(address):
            raise InputError(f"{where}: {address} is not in an enterprise network on the baseline")
        value = str(address)
    else:
        text = _require_text(rec["value"], f"{where}.value", 64)
        if not FINGERPRINT.match(text):
            raise InputError(f"{where}.value: expected a SHA-256 certificate fingerprint (64 hex digits)")
        value = text.lower()
    return kind, value


# --------------------------------------------------------------------------
# Input documents
# --------------------------------------------------------------------------

def parse_baseline(doc: Any, source: str) -> Baseline:
    fields = {"enterprise_domains", "enterprise_networks", "suppliers"}
    top = _require_object(doc, source, fields, fields)
    domains = [normalize_hostname(d, f"{source}.enterprise_domains[{i}]")
               for i, d in enumerate(_require_list(top["enterprise_domains"], f"{source}.enterprise_domains",
                                                   min_len=1))]
    networks: dict[int, dict[int, set[Any]]] = {}
    for i, raw in enumerate(_require_list(top["enterprise_networks"], f"{source}.enterprise_networks")):
        where = f"{source}.enterprise_networks[{i}]"
        try:
            # strict=True rejects host bits set: the network is not repaired.
            net = ipaddress.ip_network(_require_text(raw, where, 64).strip(), strict=True)
        except ValueError:
            raise InputError(f"{where}: invalid network (host bits must be zero)") from None
        networks.setdefault(net.version, {}).setdefault(net.prefixlen, set()).add(net)
    suppliers: dict[str, Supplier] = {}
    sup_fields = {"supplier", "name", "relationship_state", "reconciliation_interval_hours"}
    for i, raw in enumerate(_require_list(top["suppliers"], f"{source}.suppliers", min_len=1)):
        where = f"{source}.suppliers[{i}]"
        rec = _require_object(raw, where, sup_fields, sup_fields)
        sid = _require_id(rec["supplier"], f"{where}.supplier", KG_ID, "KG-nnnnnn")
        _require_text(rec["name"], f"{where}.name")
        state = _require_enum(rec["relationship_state"], f"{where}.relationship_state", RELATIONSHIP_STATES)
        hours = _require_int(rec["reconciliation_interval_hours"], f"{where}.reconciliation_interval_hours",
                             1, MAX_INTERVAL_HOURS)
        if sid in suppliers:
            raise InputError(f"{where}: duplicate supplier {sid}")
        suppliers[sid] = Supplier(id=sid, state=state, interval=timedelta(hours=hours))
    return Baseline(domains=frozenset(domains),
                    networks={v: {p: frozenset(n) for p, n in by_len.items()} for v, by_len in networks.items()},
                    suppliers=suppliers)


def parse_declarations(doc: Any, source: str, baseline: Baseline) -> dict[str, Declaration]:
    top = _require_object(doc, source, {"declarations"}, {"declarations"})
    fields = {"supplier", "declared_at", "assets"}
    result: dict[str, Declaration] = {}
    for i, raw in enumerate(_require_list(top["declarations"], f"{source}.declarations")):
        where = f"{source}.declarations[{i}]"
        rec = _require_object(raw, where, fields, fields)
        sid = _require_id(rec["supplier"], f"{where}.supplier", KG_ID, "KG-nnnnnn")
        if sid not in baseline.suppliers:
            raise InputError(f"{where}: supplier {sid} is not on the scope baseline")
        if sid in result:
            raise InputError(f"{where}: more than one declaration for supplier {sid}")
        keys: set[Key] = set()
        for j, asset in enumerate(_require_list(rec["assets"], f"{where}.assets")):
            awhere = f"{where}.assets[{j}]"
            key = parse_locator(_require_object(asset, awhere, {"kind", "value", "basis"},
                                                {"kind", "value", "basis"}), awhere, baseline)
            if key in keys:
                raise InputError(f"{awhere}: duplicate asset {key[0]} {key[1]}")
            keys.add(key)
        result[sid] = Declaration(supplier=sid, declared_at=parse_timestamp(rec["declared_at"],
                                                                            f"{where}.declared_at"),
                                  assets=frozenset(keys))
    return result


def parse_discovery(doc: Any, source: str, baseline: Baseline) -> Discovery:
    fields = {"exported_at", "coverage", "observations"}
    top = _require_object(doc, source, fields, fields)
    parse_timestamp(top["exported_at"], f"{source}.exported_at")
    coverage: dict[str, Coverage] = {}
    cov_fields = {"supplier", "status", "completed_at"}
    for i, raw in enumerate(_require_list(top["coverage"], f"{source}.coverage")):
        where = f"{source}.coverage[{i}]"
        rec = _require_object(raw, where, cov_fields, cov_fields)
        sid = _require_id(rec["supplier"], f"{where}.supplier", KG_ID, "KG-nnnnnn")
        if sid not in baseline.suppliers:
            raise InputError(f"{where}: supplier {sid} is not on the scope baseline")
        if sid in coverage:
            raise InputError(f"{where}: more than one coverage entry for supplier {sid}")
        coverage[sid] = Coverage(status=_require_enum(rec["status"], f"{where}.status", COVERAGE_STATUSES),
                                 completed_at=parse_timestamp(rec["completed_at"], f"{where}.completed_at"))
    observed: dict[Key, set[str]] = {}
    obs_fields = {"kind", "value", "basis", "source", "observed_at", "authorization_ref"}
    for i, raw in enumerate(_require_list(top["observations"], f"{source}.observations")):
        where = f"{source}.observations[{i}]"
        rec = _require_object(raw, where, obs_fields, obs_fields)
        origin = _require_enum(rec["source"], f"{where}.source", OBSERVATION_SOURCES)
        ref = _optional_text(rec["authorization_ref"], f"{where}.authorization_ref")
        if origin == ASSESSMENT_SOURCE and ref is None:
            # v4.18: no scan without documented authorization. Fail the run
            # rather than let unauthorized contact become evidence.
            raise InputError(f"{where}: {ASSESSMENT_SOURCE} observation has no authorization_ref (EAODS v4.18)")
        if origin != ASSESSMENT_SOURCE and ref is not None:
            raise InputError(f"{where}: authorization_ref is only valid for {ASSESSMENT_SOURCE} observations")
        parse_timestamp(rec["observed_at"], f"{where}.observed_at")
        observed.setdefault(parse_locator(rec, where, baseline), set()).add(origin)
    return Discovery(coverage=coverage, observed={k: frozenset(v) for k, v in observed.items()})


def parse_assets(doc: Any, source: str, baseline: Baseline) -> dict[Key, Asset]:
    top = _require_object(doc, source, {"assets"}, {"assets"})
    fields = {"id", "kind", "value", "basis", "operator", "supplier", "accountable_owner",
              "service", "state", "provenance"}
    result: dict[Key, Asset] = {}
    ids: set[str] = set()
    for i, raw in enumerate(_require_list(top["assets"], f"{source}.assets")):
        where = f"{source}.assets[{i}]"
        rec = _require_object(raw, where, fields, fields)
        aid = _require_id(rec["id"], f"{where}.id", KG_ID, "KG-nnnnnn")
        key = parse_locator(rec, where, baseline)
        operator = _require_enum(rec["operator"], f"{where}.operator", OPERATORS)
        state = _require_enum(rec["state"], f"{where}.state", ASSET_STATES)
        supplier = None if rec["supplier"] is None else _require_id(rec["supplier"], f"{where}.supplier",
                                                                    KG_ID, "KG-nnnnnn")
        if (operator == "supplier") != (supplier is not None):
            raise InputError(f"{where}: supplier is required when operator is 'supplier' and forbidden otherwise")
        if supplier is not None and supplier not in baseline.suppliers and state == "active":
            raise InputError(f"{where}: active asset references supplier {supplier}, which is not on the "
                             "scope baseline; keep ended suppliers on the baseline as 'ended'")
        service = None if rec["service"] is None else _require_id(rec["service"], f"{where}.service",
                                                                  SVC_ID, "SVC-nnnnn")
        prov = _require_object(rec["provenance"], f"{where}.provenance", set(PROVENANCE_FIELDS),
                               set(PROVENANCE_FIELDS))
        for name in ("originating_source", "validation_status", "approving_authority"):
            _require_text(prov[name], f"{where}.provenance.{name}")
        parse_timestamp(prov["ingested_at"], f"{where}.provenance.ingested_at")
        for j, step in enumerate(_require_list(prov["transformation_history"],
                                               f"{where}.provenance.transformation_history")):
            _require_text(step, f"{where}.provenance.transformation_history[{j}]")
        _require_score(prov["trust_score"], f"{where}.provenance.trust_score")
        if aid in ids:
            raise InputError(f"{where}: duplicate asset id {aid}")
        if key in result:
            raise InputError(f"{where}: more than one asset record for {key[0]} {key[1]}")
        ids.add(aid)
        result[key] = Asset(id=aid, operator=operator, supplier=supplier,
                            accountable_owner=_optional_text(rec["accountable_owner"], f"{where}.accountable_owner"),
                            service=service, state=state)
    return result


# --------------------------------------------------------------------------
# Reconciliation
# --------------------------------------------------------------------------

def _finding(cls: str, supplier: str | None, detail: str, *, key: Key | None = None,
             asset: Asset | None = None, escalate: bool = False) -> dict[str, Any]:
    return {
        "class": cls,
        "requirement": CLASS_REQUIREMENT[cls],
        "route": CLASS_ROUTES[cls],
        # Immediate Enterprise Cyber Command escalation (RUN-0003 step 3).
        "escalation": "immediate" if escalate else "none",
        "supplier": supplier,
        "asset": None if key is None else {"kind": key[0], "value": key[1]},
        "kg_asset": asset.id if asset else None,
        "service": asset.service if asset else None,
        "detail": detail,
    }


def _age_findings(supplier: str, label: str, moment: datetime, now: datetime,
                  interval: timedelta) -> list[dict[str, Any]]:
    if moment > now:
        # No tolerance window is assumed: a timestamp from the future is clock
        # skew or a forged record, and never counts as fresh.
        return [_finding("stale", supplier, f"{label} {moment.isoformat()} is in the future")]
    if now - moment > interval:
        return [_finding("stale", supplier, f"{label} {moment.isoformat()} is older than the "
                                            f"{int(interval.total_seconds() // 3600)}-hour interval")]
    return []


def reconcile(baseline: Baseline, declarations: dict[str, Declaration], discovery: Discovery,
              assets: dict[Key, Asset], now: datetime) -> tuple[list[dict[str, Any]], int]:
    """Return (findings, number of assets evaluated). An asset may carry several findings."""
    suppliers = baseline.suppliers
    findings: list[dict[str, Any]] = []

    def state_of(sid: str) -> str:
        # Only retired assets may name a supplier absent from the baseline
        # (parse_assets enforces this); such a supplier is treated as ended.
        return suppliers[sid].state if sid in suppliers else "ended"

    # R6 / R10: per-supplier evidence freshness and coverage.
    for sid, sup in sorted(suppliers.items()):
        cov = discovery.coverage.get(sid)
        if cov is None:
            findings.append(_finding("coverage_gap", sid, "enterprise-side discovery did not cover this supplier"))
        elif cov.status == "failed":
            findings.append(_finding("coverage_gap", sid, "enterprise-side discovery failed for this supplier"))
        else:
            findings += _age_findings(sid, "discovery coverage completed", cov.completed_at, now, sup.interval)
        if sup.state == "active":
            decl = declarations.get(sid)
            if decl is None:
                findings.append(_finding("coverage_gap", sid, "no inventory declaration from this supplier"))
            else:
                findings += _age_findings(sid, "declaration", decl.declared_at, now, sup.interval)

    # R7: per-asset discrepancy classes.
    declared_by: dict[Key, set[str]] = {}
    for decl in declarations.values():
        for key in decl.assets:
            declared_by.setdefault(key, set()).add(decl.supplier)
    keys = set(declared_by) | set(discovery.observed) | {k for k, a in assets.items() if a.operator == "supplier"}

    for key in sorted(keys):
        asset = assets.get(key)
        declarers = sorted(declared_by.get(key, ()))
        observed = key in discovery.observed

        if asset is not None and asset.operator == "enterprise":
            # Enterprise-operated assets are outside this control, unless a supplier claims one.
            for sid in declarers:
                findings.append(_finding("unlinked", sid, "declared asset is registered in the Knowledge Graph "
                                         "as enterprise-operated", key=key, asset=asset))
            continue

        owner = asset.supplier if asset else None
        retired = asset is not None and asset.state == "retired"

        # Post-offboarding: still enterprise-attributable after the relationship
        # ended, or after the asset was withdrawn from scope (retired).
        flagged: set[str] = set()
        for sid in sorted(set(declarers) | ({owner} if owner else set())):
            if state_of(sid) != "ended":
                continue
            reasons = [r for r, hit in (
                ("still observed by enterprise-side discovery", observed),
                ("still declared", sid in declarers),
                ("still registered as active", asset is not None and owner == sid and not retired),
            ) if hit]
            if reasons:
                findings.append(_finding("post_offboarding", sid, "supplier relationship has ended; asset "
                                         + " and ".join(reasons), key=key, asset=asset, escalate=True))
                flagged.add(sid)
        if retired:
            reasons = [r for r, hit in (("still observed by enterprise-side discovery", observed),
                                        ("still declared", bool(declarers))) if hit]
            if reasons and owner not in flagged:
                findings.append(_finding("post_offboarding", owner, "asset is retired (withdrawn from scope) "
                                         "but " + " and ".join(reasons), key=key, asset=asset, escalate=True))
            continue

        active_declarers = [sid for sid in declarers if state_of(sid) == "active"]
        for sid in active_declarers:
            if asset is None:
                findings.append(_finding("unlinked", sid, "declared asset is not registered in the "
                                         "Knowledge Graph", key=key))
            elif owner != sid:
                findings.append(_finding("unlinked", sid, f"declared asset is registered to supplier {owner}",
                                         key=key, asset=asset))
            else:
                missing = [n for n, v in (("an accountable owner", asset.accountable_owner),
                                          ("a business service", asset.service)) if v is None]
                if missing:
                    findings.append(_finding("unlinked", sid, "registered asset lacks " + " and ".join(missing),
                                             key=key, asset=asset))
            if not observed:
                findings.append(_finding("uncorroborated", sid, "declared asset is not observed by "
                                         "enterprise-side discovery", key=key, asset=asset))

        if active_declarers:
            continue
        # Only active suppliers' declarations count from here: an ended supplier
        # still declaring an asset never excuses the registered owner's omission.
        if asset is None:
            if observed and not declarers:
                # Nobody claims it: a potential security event (RUN-0003 step 3).
                findings.append(_finding("undeclared", None, "observed enterprise-attributable asset is declared "
                                         "by no supplier and not registered in the Knowledge Graph; escalate "
                                         "unless a supplier confirms operating it", key=key, escalate=True))
        elif state_of(owner) == "active" and owner in declarations:
            # A supplier without any declaration is already a coverage gap (R10).
            if observed:
                findings.append(_finding("undeclared", owner, "registered to this supplier but missing from its "
                                         "declaration", key=key, asset=asset))
            else:
                findings.append(_finding("uncorroborated", owner, "registered to this supplier but neither "
                                         "declared nor observed", key=key, asset=asset))
    return findings, len(keys)


# --------------------------------------------------------------------------
# Evidence (format mirrors tools/dns_reconcile)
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


def build_evidence(*, status: str, now: datetime, intervals: dict[str, int],
                   inputs: list[dict[str, str]], findings: list[dict[str, Any]],
                   suppliers_evaluated: int, assets_evaluated: int, errors: Iterable[str]) -> dict[str, Any]:
    counts = {cls: 0 for cls in CLASS_ROUTES}
    for item in findings:
        counts[item["class"]] += 1
    related = sorted({x for f in findings for x in (f["supplier"], f["kg_asset"], f["service"]) if x})
    return seal({
        "schema_version": SCHEMA_VERSION,
        "evidence_id": str(uuid.uuid4()),
        "event_type": "third_party_reconciliation_run",
        "source_system": TOOL_NAME,
        "collection_method": "automated",
        "generated_at": now.isoformat(),
        "run_status": status,
        # RUN-0003 step 1 correlates each deviation to its EAODS-CTRL- control.
        "governing_objects": ["EAODS-CTRL-000186", "THR-0004"],
        "related_entities": related,
        "parameters": {"reconciliation_interval_hours": intervals},
        "inputs": inputs,
        "summary": {
            "suppliers_evaluated": suppliers_evaluated,
            "assets_evaluated": assets_evaluated,
            "findings_by_class": counts,
            "immediate_escalations": sum(1 for f in findings if f["escalation"] == "immediate"),
        },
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

def run(baseline_path: Path, declarations_path: Path, discovery_path: Path, assets_path: Path,
        now: datetime | None = None) -> tuple[int, dict[str, Any]]:
    """Run one reconciliation. Returns (exit code, sealed evidence record)."""
    moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    inputs: list[dict[str, str]] = []
    intervals: dict[str, int] = {}

    def load(role: str, path: Path) -> Any:
        doc, digest = load_json(path)
        inputs.append({"role": role, "file": path.name, "sha256": digest})
        return doc

    try:
        baseline = parse_baseline(load("baseline", baseline_path), baseline_path.name)
        intervals = {sid: int(s.interval.total_seconds() // 3600) for sid, s in sorted(baseline.suppliers.items())}
        declarations = parse_declarations(load("declarations", declarations_path), declarations_path.name, baseline)
        discovery = parse_discovery(load("discovery", discovery_path), discovery_path.name, baseline)
        assets = parse_assets(load("assets", assets_path), assets_path.name, baseline)
    except InputError as exc:
        evidence = build_evidence(status="failed", now=moment, intervals=intervals, inputs=inputs, findings=[],
                                  suppliers_evaluated=0, assets_evaluated=0, errors=[str(exc)])
        return EXIT_FAILED, evidence
    findings, evaluated = reconcile(baseline, declarations, discovery, assets, moment)
    evidence = build_evidence(status="complete", now=moment, intervals=intervals, inputs=inputs,
                              findings=findings, suppliers_evaluated=len(baseline.suppliers),
                              assets_evaluated=evaluated, errors=[])
    return (EXIT_FINDINGS if findings else EXIT_CLEAN), evidence


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=TOOL_NAME, description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("reconcile", help="reconcile supplier declarations, discovery and the Knowledge Graph")
    rec.add_argument("--baseline", required=True, type=Path,
                     help="supplier scope baseline JSON (V1); per-supplier intervals, no defaults")
    rec.add_argument("--declarations", required=True, type=Path, help="supplier inventory declarations JSON")
    rec.add_argument("--discovery", required=True, type=Path, help="enterprise-side discovery export JSON")
    rec.add_argument("--assets", required=True, type=Path, help="Knowledge Graph asset records JSON")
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

    code, evidence = run(args.baseline, args.declarations, args.discovery, args.assets)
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
        summary = evidence["summary"]
        print(f"{TOOL_NAME}: {summary['suppliers_evaluated']} suppliers, {summary['assets_evaluated']} assets "
              f"evaluated; {summary['immediate_escalations']} immediate escalations; "
              + ", ".join(f"{k}={v}" for k, v in summary["findings_by_class"].items()), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
