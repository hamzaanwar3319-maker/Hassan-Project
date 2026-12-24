"""Reviewed, allowlisted tasks for the HAS local worker.

Uploaded content is treated as data, never as Python source code.
"""

try:
    from automation.selenium_demo import selenium_demo
except ImportError:
    import automation.selenium_demo as _selenium_demo_mod
    selenium_demo = getattr(_selenium_demo_mod, "selenium_demo", lambda *a, **kw: None)

TASKS = {
    "selenium_demo": selenium_demo,
}


def run_task(task_name, content):
    if not isinstance(task_name, str) or task_name not in TASKS:
        raise ValueError("This task is not approved by HAS Admin.")
    if not isinstance(content, str):
        raise ValueError("Task input must be text.")
    return TASKS[task_name](content)
