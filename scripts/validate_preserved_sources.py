"""Verify preserved historical sources against their registered SHA-256 digests.

history/migration/checksums.sha256 registers a digest for every preserved
file under history/original-sources/ and history/source-archives/. Corpus
rules forbid rewriting preserved sources, so every registered file that is
present must still match its digest.

A registered file may be absent only if it is one of the kinds the repository
deliberately does not track (source archives, .DS_Store, Python bytecode).
Any other absence, any mismatch and any malformed registry line fails the
check. Nothing is repaired. Exit code 0 on success, 1 with a report otherwise.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path, PurePosixPath

REGISTRY = Path("history/migration/checksums.sha256")
PRESERVED_ROOTS = ("history/original-sources/", "history/source-archives/")
LINE = re.compile(r"^([0-9a-f]{64})  (\S.*)$")
CHUNK = 1 << 20


def untracked_by_design(path: PurePosixPath) -> bool:
    """Kinds excluded by .gitignore; their absence is expected."""
    if path.name == ".DS_Store":
        return True
    if path.suffix == ".pyc" and "__pycache__" in path.parts:
        return True
    return path.suffix == ".zip" and path.parent == PurePosixPath(
        "history/source-archives"
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    try:
        lines = REGISTRY.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        print(f"Cannot read {REGISTRY}: {error}", file=sys.stderr)
        return 1

    failures: list[str] = []
    seen: set[str] = set()
    verified = 0
    absent_by_design = 0

    for number, line in enumerate(lines, start=1):
        match = LINE.match(line)
        if match is None:
            failures.append(f"{REGISTRY}:{number}: malformed registry line")
            continue
        expected, name = match.groups()
        if not name.startswith(PRESERVED_ROOTS):
            continue
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts:
            failures.append(f"{REGISTRY}:{number}: unsafe path")
            continue
        if name in seen:
            failures.append(f"{REGISTRY}:{number}: duplicate entry for {name}")
            continue
        seen.add(name)

        target = Path(*relative.parts)
        if target.is_symlink() or not target.is_file():
            if untracked_by_design(relative) and not target.exists():
                absent_by_design += 1
            else:
                failures.append(f"{name}: registered but missing")
            continue
        try:
            actual = sha256(target)
        except OSError as error:
            failures.append(f"{name}: unreadable ({error})")
            continue
        if actual != expected:
            failures.append(
                f"{name}: digest mismatch (registered {expected}, found {actual})"
            )
            continue
        verified += 1

    if not seen:
        failures.append(f"{REGISTRY}: no preserved-source entries found")

    if failures:
        print("Preserved-source integrity check FAILED:", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1

    print(
        f"Preserved sources verified: {verified} files match their registered "
        f"digests; {absent_by_design} registered files are untracked by design."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
