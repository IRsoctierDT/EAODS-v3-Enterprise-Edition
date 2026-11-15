"""Validate Engineering Control Register entries against the Volume 11 schema.

Every docs/controls/EAODS-CTRL-<6 digits>-<slug>.md entry must:
1. carry exactly one fenced YAML control definition holding exactly the
   Volume 11 canonical control fields, with allowlisted classification,
   domain and maturity values and non-empty text fields;
2. agree with itself: control_id matches the filename and the page title;
3. never collide with Volume 11: its number is above every control_id that
   Volume 11 publishes, and no two entries share an identifier;
4. be listed in docs/controls/index.md and appear in at least one
   STD-0002 relationship edge.

Invalid entries are reported, never repaired. Exit code 0 on success,
1 with a failure report otherwise.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REGISTER = Path("docs/controls")
INDEX = REGISTER / "index.md"
VOLUME_11 = Path("docs/frameworks/EAODS-v17.3/volume-11-control-catalog.md")
GRAPH = Path("standards/graph/relationships.yaml")

ENTRY_NAME = re.compile(r"^(EAODS-CTRL-\d{6})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
YAML_BLOCK = re.compile(r"^```yaml\n(.*?)^```$", re.MULTILINE | re.DOTALL)
MATURITY = re.compile(r"^Level[1-5]$")

# Volume 11 canonical control schema, field for field.
FIELDS = (
    "control_id",
    "control_name",
    "control_domain",
    "control_classification",
    "constitutional_authority",
    "architecture_reference",
    "objective",
    "implementation_guidance",
    "evidence_requirement",
    "owner",
    "maturity_target",
)
TEXT_FIELDS = tuple(f for f in FIELDS if f not in ("control_classification", "maturity_target"))
# Volume 11 control classification model and engineering control domains.
CLASSIFICATIONS = {"Preventive", "Detective", "Corrective", "Compensating", "Directive"}
DOMAINS = {
    "Architecture governance",
    "Identity and trust",
    "Security engineering",
    "DevSecOps",
    "Data engineering",
    "Automation",
    "Observability",
    "Resilience",
    "Operations",
    "Assurance",
}


def control_number(control_id: str) -> int:
    return int(control_id.rsplit("-", 1)[1])


def volume_11_ids() -> set[str]:
    ids: set[str] = set()
    for block in YAML_BLOCK.findall(VOLUME_11.read_text(encoding="utf-8")):
        data = yaml.safe_load(block)
        if isinstance(data, dict) and isinstance(data.get("control_id"), str):
            ids.add(data["control_id"])
    return ids


def graph_endpoints() -> set[str]:
    graph = yaml.safe_load(GRAPH.read_text(encoding="utf-8"))
    return {e[side] for e in graph["edges"] for side in ("subject", "object")}


def check_definition(path: Path, expected_id: str, text: str) -> list[str]:
    failures: list[str] = []
    blocks = YAML_BLOCK.findall(text)
    if len(blocks) != 1:
        return [f"{path}: expected exactly one ```yaml control definition, found {len(blocks)}"]
    data = yaml.safe_load(blocks[0])
    if not isinstance(data, dict):
        return [f"{path}: control definition is not a mapping"]

    missing = [f for f in FIELDS if f not in data]
    unknown = sorted(set(data) - set(FIELDS))
    if missing:
        failures.append(f"{path}: missing Volume 11 fields: {', '.join(missing)}")
    if unknown:
        failures.append(f"{path}: fields outside the Volume 11 schema: {', '.join(unknown)}")

    for field in TEXT_FIELDS:
        value = data.get(field)
        if field in data and (not isinstance(value, str) or not value.strip()):
            failures.append(f"{path}: '{field}' must be a non-empty string")

    if data.get("control_id") != expected_id:
        failures.append(f"{path}: control_id {data.get('control_id')!r} does not match filename {expected_id}")
    if data.get("control_domain") not in DOMAINS:
        failures.append(f"{path}: control_domain {data.get('control_domain')!r} is not a Volume 11 control domain")

    classes = data.get("control_classification")
    classes = [classes] if isinstance(classes, str) else classes
    if (not isinstance(classes, list) or not classes or len(set(map(str, classes))) != len(classes)
            or not all(isinstance(c, str) and c in CLASSIFICATIONS for c in classes)):
        failures.append(f"{path}: control_classification must be one or more distinct values of "
                        f"{', '.join(sorted(CLASSIFICATIONS))}")

    if not isinstance(data.get("maturity_target"), str) or not MATURITY.match(data["maturity_target"]):
        failures.append(f"{path}: maturity_target must be Level1 to Level5")

    if not text.startswith(f"# {expected_id} — "):
        failures.append(f"{path}: title must begin '# {expected_id} — '")
    return failures


def main() -> int:
    failures: list[str] = []
    try:
        canonical = volume_11_ids()
        endpoints = graph_endpoints()
        index_text = INDEX.read_text(encoding="utf-8")
        if not canonical:
            failures.append(f"{VOLUME_11}: no canonical control_id found")
        ceiling = max((control_number(c) for c in canonical), default=0)

        seen: dict[str, Path] = {}
        entries = sorted(p for p in REGISTER.glob("*.md") if p != INDEX)
        for path in entries:
            match = ENTRY_NAME.match(path.name)
            if not match:
                failures.append(f"{path}: entry filename must be EAODS-CTRL-<6 digits>-<slug>.md")
                continue
            control_id = match.group(1)
            if control_id in seen:
                failures.append(f"{path}: duplicates {control_id} already defined in {seen[control_id]}")
            seen[control_id] = path
            if control_id in canonical or control_number(control_id) <= ceiling:
                failures.append(f"{path}: {control_id} is not above the Volume 11 control numbers; "
                                "the register mints upward only")
            failures.extend(check_definition(path, control_id, path.read_text(encoding="utf-8")))
            if f"]({path.name})" not in index_text:
                failures.append(f"{path}: not listed in {INDEX}")
            if control_id not in endpoints:
                failures.append(f"{path}: {control_id} appears in no relationship edge in {GRAPH}")
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError) as exc:
        failures.append(f"control register could not be validated: {exc}")

    if failures:
        print("Control register validation failed:")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print(f"Control register validated: {len(seen)} register entries against the Volume 11 schema.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
