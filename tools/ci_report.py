"""Turn pytest JUnit XML or mypy output into GitHub annotations and a job summary.

Usage: python tools/ci_report.py junit <results.xml> <label>
       python tools/ci_report.py mypy <output.txt> <label> [path-prefix]

Always exits 0; the step that ran the tool decides whether the job fails.
"""

from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# GitHub shows at most ten annotations per step; the summary lists everything.
MAX_ANNOTATIONS = 10
MAX_DETAIL = 3000
_MYPY_LINE = re.compile(
    r"^(?P<file>.+?):(?P<line>\d+):(?:(?P<col>\d+):)? (?P<kind>error|note|warning): (?P<message>.*)$"
)


def _escape(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _annotate(
    title: str, message: str, file: str | None = None, line: str | None = None, col: str | None = None
) -> None:
    where = ""
    if file:
        where += f"file={file},"
        if line:
            where += f"line={line},"
        if col:
            where += f"col={col},"
    print(f"::error {where}title={_escape(title)}::{_escape(message)}")


def _write_summary(text: str) -> None:
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as stream:
            stream.write(text + "\n")
    else:
        print(text)


def report_junit(path: Path, label: str) -> None:
    if not path.is_file():
        _write_summary(
            f"### {label}\n\nNo test results were written. "
            "The run likely crashed before pytest finished; see the step log."
        )
        return
    cases = ET.parse(path).getroot().iter("testcase")
    total = skipped = 0
    failures: list[tuple[str, str, str]] = []
    for case in cases:
        total += 1
        test_id = f"{case.get('classname', '')}::{case.get('name', '')}".strip(":")
        if case.find("skipped") is not None:
            skipped += 1
        for tag in ("failure", "error"):
            node = case.find(tag)
            if node is not None:
                failures.append((test_id, node.get("message") or tag, (node.text or "").strip()))
    passed = total - skipped - len(failures)
    lines = [f"### {label}", "", f"{passed} passed, {len(failures)} failed, {skipped} skipped."]
    for test_id, message, detail in failures:
        lines += [
            "",
            f"<details><summary><code>{test_id}</code></summary>",
            "",
            "```text",
            detail[:MAX_DETAIL] or message,
            "```",
            "",
            "</details>",
        ]
    _write_summary("\n".join(lines))
    for test_id, message, _ in failures[:MAX_ANNOTATIONS]:
        _annotate(f"Test failed: {test_id}", message.splitlines()[0] if message else "failed")


def report_mypy(path: Path, label: str, prefix: str) -> None:
    if not path.is_file():
        _write_summary(f"### {label}\n\nNo mypy output was written; see the step log.")
        return
    errors = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = _MYPY_LINE.match(raw)
        if match and match["kind"] == "error":
            errors.append(match)
    lines = [f"### {label}", "", f"{len(errors)} type error(s)."]
    if errors:
        lines += ["", "| Location | Message |", "|---|---|"]
        for match in errors:
            message = match["message"].replace("|", "\\|")
            lines.append(f"| `{match['file']}:{match['line']}` | {message} |")
    _write_summary("\n".join(lines))
    for match in errors[:MAX_ANNOTATIONS]:
        _annotate("mypy", match["message"], prefix + match["file"].replace("\\", "/"), match["line"], match["col"])


def main(argv: list[str]) -> int:
    if len(argv) < 4 or argv[1] not in ("junit", "mypy"):
        print(__doc__)
        return 2
    path, label = Path(argv[2]), argv[3]
    if argv[1] == "junit":
        report_junit(path, label)
    else:
        report_mypy(path, label, argv[4] if len(argv) > 4 else "")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
