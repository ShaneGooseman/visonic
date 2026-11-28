#!/usr/bin/env python3
"""Static-analysis gate for the Visonic integration.

The integration carries documented technical debt (see the "Development and
Testing" wiki page), so the gate does not require the codebase to be clean
today. It requires it to *not get worse*:

* ``scripts/quality_baseline.json`` records, per rule code and file, how many
  findings Ruff and Mypy produce right now.
* Every run compares the current output against that record and fails when a
  file gains findings, when a new file starts reporting, or when a rule code
  that used to be clean starts firing.
* Improvements are reported but never fail, so the baseline can be tightened
  later with ``--update``.

Usage::

    python scripts/quality_gate.py            # check (exit 1 on regression)
    python scripts/quality_gate.py --update   # rewrite the baseline
    python scripts/quality_gate.py --verbose  # list every fingerprint

Ruff and Mypy are configured in ``pyproject.toml``; their versions must match
the ones used to record the baseline (they are pinned in the CI workflow).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BASELINE_PATH = REPO_ROOT / "scripts" / "quality_baseline.json"
# The whole repository is guarded, not only the integration: new test helpers and
# tooling are code too. ``examples/`` is exempt through pyproject.toml.
RUFF_TARGET = "."

# Zero-tolerance tier: these must report nothing at all. They are the rules that
# produce code which cannot run (syntax errors, undefined names, broken awaits).
BLOCKING_RUFF_SELECT = "E9,F63,F7,F82,F821"

_MYPY_LINE = re.compile(
    r"^(?P<path>.+?):(?P<line>\d+): (?P<severity>error|warning): (?P<message>.*)$"
)
_ERROR_CODE = re.compile(r"\[(?P<code>[a-z-]+)\]$")


def _relative(path: str) -> str:
    """Normalise a tool path to a POSIX path relative to the repository root."""
    candidate = Path(path.replace("\\", "/"))
    try:
        candidate = candidate.resolve().relative_to(REPO_ROOT)
    except (ValueError, OSError):
        pass
    return candidate.as_posix()


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _tool_version(module: str) -> str:
    result = _run([sys.executable, "-m", module, "--version"])
    if result.returncode != 0:
        raise SystemExit(
            f"{module} is not available. Install the pinned versions with:\n"
            f"    pip install ruff==0.17.6 mypy==2.4.1\n"
            f"stderr: {result.stderr.strip()}"
        )
    # "ruff 0.17.6" / "mypy 2.4.1 (compiled: yes)" -> "0.17.6" / "2.4.1"
    first_line = result.stdout.strip().splitlines()[0].split()
    return first_line[1] if len(first_line) > 1 else first_line[0]


def collect_ruff() -> Counter[str]:
    """Return a Counter of 'CODE:path' for every Ruff finding."""
    result = _run(
        [sys.executable, "-m", "ruff", "check", "--output-format", "json", RUFF_TARGET]
    )
    try:
        diagnostics = json.loads(result.stdout or "[]")
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive
        raise SystemExit(f"could not parse Ruff output: {exc}\n{result.stderr}") from exc

    findings: Counter[str] = Counter()
    for diagnostic in diagnostics:
        code = diagnostic.get("code") or diagnostic.get("noqa_code") or "unknown"
        findings[f"{code}:{_relative(diagnostic['filename'])}"] += 1
    return findings


def collect_ruff_blocking() -> list[str]:
    """Return the zero-tolerance findings; any entry is a hard failure."""
    result = _run(
        [
            sys.executable, "-m", "ruff", "check",
            "--select", BLOCKING_RUFF_SELECT,
            "--output-format", "concise",
            RUFF_TARGET,
        ]
    )
    if result.returncode == 0:
        return []
    return [
        line
        for line in result.stdout.splitlines()
        if re.match(r"^.+:\d+:\d+: ", line)
    ]


def collect_mypy() -> Counter[str]:
    """Return a Counter of 'code:path' for every Mypy error."""
    result = _run([sys.executable, "-m", "mypy", "--no-error-summary"])
    findings: Counter[str] = Counter()
    for line in result.stdout.splitlines():
        match = _MYPY_LINE.match(line.strip())
        if not match or match.group("severity") != "error":
            continue
        message = match.group("message")
        code_match = _ERROR_CODE.search(message)
        code = code_match.group("code") if code_match else "no-code"
        findings[f"{code}:{_relative(match.group('path'))}"] += 1
    return findings


def _group(findings: Counter[str]) -> dict[str, dict[str, int]]:
    """Split 'CODE:path' counters into {path: {code: count}} for a readable file."""
    grouped: dict[str, dict[str, int]] = {}
    for fingerprint, count in sorted(findings.items()):
        code, _, path = fingerprint.partition(":")
        grouped.setdefault(path, {})[code] = count
    return grouped


def _flatten(grouped: dict[str, dict[str, int]]) -> Counter[str]:
    flat: Counter[str] = Counter()
    for path, codes in grouped.items():
        for code, count in codes.items():
            flat[f"{code}:{path}"] = count
    return flat


def compare(name: str, baseline: Counter[str], current: Counter[str], verbose: bool) -> list[str]:
    """Return a list of human readable regressions."""
    regressions: list[str] = []
    for fingerprint, count in sorted(current.items()):
        previous = baseline.get(fingerprint, 0)
        if previous == 0:
            regressions.append(f"  NEW   {fingerprint}  ({count} finding(s))")
        elif count > previous:
            regressions.append(f"  WORSE {fingerprint}  {previous} -> {count}")

    improved = [
        fingerprint
        for fingerprint, count in sorted(baseline.items())
        if current.get(fingerprint, 0) < count
    ]

    total_before = sum(baseline.values())
    total_after = sum(current.values())
    delta = total_after - total_before
    delta_text = f"+{delta}" if delta > 0 else str(delta)
    print(f"{name:<6} {total_before:>5} -> {total_after:<5} ({delta_text})")

    if verbose:
        for fingerprint, count in sorted(current.items()):
            print(f"       {fingerprint} = {count}")
    if improved:
        print(f"       improved: {len(improved)} fingerprint(s) below baseline "
              f"(run --update to lock the gain in)")
        for fingerprint in improved[:5]:
            print(f"         {fingerprint}: {baseline[fingerprint]} -> {current.get(fingerprint, 0)}")
    return regressions


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true", help="rewrite the baseline")
    parser.add_argument("--verbose", action="store_true", help="list every fingerprint")
    args = parser.parse_args()

    ruff_version = _tool_version("ruff")
    mypy_version = _tool_version("mypy")

    blocking = collect_ruff_blocking()
    ruff_findings = collect_ruff()
    mypy_findings = collect_mypy()

    if blocking:
        print(f"BLOCKING  {len(blocking)} zero-tolerance Ruff finding(s) "
              f"({BLOCKING_RUFF_SELECT}):")
        for line in blocking:
            print(f"  {line}")
    else:
        print(f"BLOCKING  clean ({BLOCKING_RUFF_SELECT})")

    if args.update:
        BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
        BASELINE_PATH.write_text(
            json.dumps(
                {
                    "note": "Recorded with scripts/quality_gate.py --update. "
                            "Do not edit by hand; the gate fails when these numbers grow.",
                    "ruff": ruff_version,
                    "mypy": mypy_version,
                    "ruff_findings": _group(ruff_findings),
                    "mypy_findings": _group(mypy_findings),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"baseline written to {BASELINE_PATH.relative_to(REPO_ROOT)} "
              f"(ruff {ruff_version}, mypy {mypy_version})")
        return 1 if blocking else 0

    if not BASELINE_PATH.exists():
        print(f"no baseline at {BASELINE_PATH}; run with --update first", file=sys.stderr)
        return 2

    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    recorded = (baseline.get("ruff"), baseline.get("mypy"))
    if recorded != (ruff_version, mypy_version):
        print(
            f"tool version mismatch: baseline was recorded with {recorded}, "
            f"running {ruff_version} / {mypy_version}.\n"
            f"Install the pinned versions or re-record with --update.",
            file=sys.stderr,
        )
        return 2

    regressions = compare(
        "Ruff", _flatten(baseline.get("ruff_findings", {})), ruff_findings, args.verbose
    )
    regressions += compare(
        "Mypy", _flatten(baseline.get("mypy_findings", {})), mypy_findings, args.verbose
    )

    if blocking or regressions:
        print()
        print("RESULT   FAIL")
        for line in regressions:
            print(line)
        if regressions:
            print("\nFix the new findings, or record the debt deliberately with --update.")
        return 1

    print()
    print("RESULT   PASS (no regressions against the recorded baseline)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
