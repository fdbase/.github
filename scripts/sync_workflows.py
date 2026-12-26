#!/usr/bin/env python3
"""Synchronize and verify canonical hygiene patterns and Approved Action SHAs.

Usage:
    python3 scripts/sync_workflows.py --check   # default: verify sync & SHA table
    python3 scripts/sync_workflows.py --apply   # sync pattern block into reusable workflows
"""
from __future__ import annotations

import argparse
import difflib
from pathlib import Path
import re
import sys
import textwrap

BEGIN_MARKER = "# BEGIN_HYGIENE_PATTERNS"
END_MARKER = "# END_HYGIENE_PATTERNS"

CANONICAL_REL = Path("scripts/org_hygiene.py")
TARGET_WORKFLOWS = (
    Path(".github/workflows/reusable-hygiene.yml"),
    Path(".github/workflows/reusable-fitout-ci.yml"),
)
STANDARD_DOC_REL = Path("CI_CD_STANDARD.md")

ACTION_SHA_REF_RE = re.compile(
    r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40})"
)
WORKFLOW_USES_RE = re.compile(
    r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"#\s]+)['\"]?"
)


def extract_marker_block(path: Path) -> tuple[str, str, int, int]:
    """Return (dedented_inner_block, indent, begin_idx, end_idx) for marker lines."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    begin_idx: int | None = None
    end_idx: int | None = None
    indent = ""

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped == BEGIN_MARKER:
            if begin_idx is not None:
                raise ValueError(f"{path}: duplicate {BEGIN_MARKER} marker")
            begin_idx = idx
            indent = line[: len(line) - len(line.lstrip(" \t"))]
        elif stripped == END_MARKER:
            if begin_idx is None:
                raise ValueError(f"{path}: {END_MARKER} appeared before {BEGIN_MARKER}")
            end_idx = idx
            break

    if begin_idx is None or end_idx is None:
        raise ValueError(f"{path}: missing {BEGIN_MARKER} .. {END_MARKER} markers")

    inner = "".join(lines[begin_idx + 1 : end_idx])
    dedented = textwrap.dedent(inner)
    return dedented, indent, begin_idx, end_idx


def rewrite_marker_block(path: Path, canonical_block: str) -> bool:
    """Rewrite the marker block in `path` preserving its indentation. Return True if modified."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    _, indent, begin_idx, end_idx = extract_marker_block(path)

    reindented_lines: list[str] = []
    for line in canonical_block.splitlines(keepends=True):
        if line in ("\n", "\r\n"):
            reindented_lines.append(line)
        else:
            reindented_lines.append(f"{indent}{line}")

    updated = "".join(lines[: begin_idx + 1] + reindented_lines + lines[end_idx:])
    original = "".join(lines)
    if updated == original:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def parse_approved_action_shas(standard_doc: Path) -> set[str]:
    """Extract all `owner/repo@<40-hex>` refs from §3 Approved Action SHAs table."""
    text = standard_doc.read_text(encoding="utf-8")
    in_section_3 = False
    approved: set[str] = set()
    for line in text.splitlines():
        if re.match(r"^##\s+3\.\s+", line):
            in_section_3 = True
            continue
        if in_section_3 and re.match(r"^##\s+\d+\.\s+", line):
            break
        if in_section_3 and line.lstrip().startswith("|"):
            for match in ACTION_SHA_REF_RE.finditer(line):
                approved.add(match.group(1))
    if not approved:
        raise ValueError(f"{standard_doc}: no Approved Action SHAs found in §3 table")
    return approved


def check_workflow_action_shas(repo_root: Path) -> list[str]:
    """Verify every 40-char Action SHA in `.github/workflows/*.yml` is listed in CI_CD_STANDARD.md §3."""
    approved = parse_approved_action_shas(repo_root / STANDARD_DOC_REL)
    errors: list[str] = []
    workflows_dir = repo_root / ".github" / "workflows"

    for wf in sorted(workflows_dir.glob("*.yml")):
        rel = wf.relative_to(repo_root).as_posix()
        for lineno, line in enumerate(wf.read_text(encoding="utf-8").splitlines(), start=1):
            m_uses = WORKFLOW_USES_RE.match(line)
            if not m_uses:
                continue
            ref = m_uses.group(1)
            if ref.startswith("./") or ref.startswith("fdbase/.github/"):
                continue
            m_sha = ACTION_SHA_REF_RE.fullmatch(ref)
            if m_sha and ref not in approved:
                errors.append(
                    f"unapproved-action-sha: {rel}:{lineno} uses '{ref}' not listed in {STANDARD_DOC_REL} §3"
                )
    return errors


def run_check(repo_root: Path) -> int:
    canonical_path = repo_root / CANONICAL_REL
    canonical_block, _, _, _ = extract_marker_block(canonical_path)

    errors: list[str] = []
    for target_rel in TARGET_WORKFLOWS:
        target_path = repo_root / target_rel
        target_block, _, _, _ = extract_marker_block(target_path)
        if target_block != canonical_block:
            diff = "".join(
                difflib.unified_diff(
                    canonical_block.splitlines(keepends=True),
                    target_block.splitlines(keepends=True),
                    fromfile=CANONICAL_REL.as_posix(),
                    tofile=target_rel.as_posix(),
                )
            )
            errors.append(f"pattern-drift: {target_rel.as_posix()} differs from {CANONICAL_REL.as_posix()}:\n{diff}")

    errors.extend(check_workflow_action_shas(repo_root))

    if errors:
        print("FAIL: workflow sync & SHA check failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"PASS: hygiene patterns synced across {len(TARGET_WORKFLOWS) + 1} files "
        f"and all workflow Action SHAs verified against {STANDARD_DOC_REL} §3"
    )
    return 0


def run_apply(repo_root: Path) -> int:
    canonical_path = repo_root / CANONICAL_REL
    canonical_block, _, _, _ = extract_marker_block(canonical_path)

    changed = 0
    for target_rel in TARGET_WORKFLOWS:
        target_path = repo_root / target_rel
        if rewrite_marker_block(target_path, canonical_block):
            changed += 1
            print(f"UPDATED: {target_rel.as_posix()}")
        else:
            print(f"UNCHANGED: {target_rel.as_posix()}")

    print(f"DONE: synced {len(TARGET_WORKFLOWS)} workflow(s) ({changed} modified)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sync canonical hygiene pattern block and verify Approved Action SHAs."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify sync and SHA table (default)")
    mode.add_argument("--apply", action="store_true", help="Rewrite target workflows from scripts/org_hygiene.py")
    parser.add_argument("--repo", default=".", help="Repository root (default: .)")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo).resolve()
    if args.apply:
        return run_apply(repo_root)
    return run_check(repo_root)


if __name__ == "__main__":
    raise SystemExit(main())
