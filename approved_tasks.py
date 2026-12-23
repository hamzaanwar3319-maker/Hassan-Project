"""Reviewed, allowlisted tasks for the HAS local worker.

Add new safe task functions here and register them in TASKS.
Uploaded content is treated as data, never as Python source code.
"""

def csv_summary(content):
    rows = [line.strip() for line in content.splitlines() if line.strip()]
    seen = set()
    duplicates = 0
    for row in rows:
        key = row.casefold()
        if key in seen:
            duplicates += 1
        seen.add(key)
    return {
        "task": "csv_summary",
        "lines": len(rows),
        "unique": len(seen),
        "duplicates": duplicates,
    }

TASKS = {
    "csv_summary": csv_summary,
}

def run_task(task_name, content):
    if not isinstance(task_name, str) or task_name not in TASKS:
        raise ValueError("This task is not approved by HAS Admin.")
    if not isinstance(content, str):
        raise ValueError("Task input must be text.")
    return TASKS[task_name](content)
