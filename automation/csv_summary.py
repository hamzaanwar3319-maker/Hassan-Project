"""Safe CSV/text summary task for HAS.

This module reads uploaded text as data only; it never executes uploaded code.
"""


def csv_summary(content: str) -> dict:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    unique_lines = {line.casefold() for line in lines}
    return {
        "task": "csv_summary",
        "non_empty_lines": len(lines),
        "unique_lines": len(unique_lines),
        "duplicate_lines": len(lines) - len(unique_lines),
    }
