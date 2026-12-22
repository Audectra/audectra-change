"""What the engine reads from a change's approved plan and its tasks."""

import os
import re
from dataclasses import dataclass, field

from approval import approved_path
from core import Stop, join
from records import (frontmatter_list, plan_task_ids, read_record, read_record_table, read_template,
                     table_cell)


@dataclass
class DoneStep:
    key: str
    step: str
    command: str


@dataclass
class Task:
    id: str
    tier: str = None
    after: list = field(default_factory=list)
    statements: list = field(default_factory=list)
    files: list = field(default_factory=list)


def done_rule(change):
    path = approved_path(change, "plan.md")
    if not os.path.isfile(path):
        raise Stop("the plan's gate has no yes, so there is no approved plan")
    table = read_record_table(read_record(path), read_template("plan.md"), "Done rule")
    if not table:
        raise Stop("plan.md has no done rule in its template's shape; run check on it")
    return [(table_cell(table, row, "Step"), table_cell(table, row, "Command")) for row in table.rows]


def done_steps(change):
    """The done rule's steps in the order done runs them, setups first, each
    with the key its exit code is logged under: setup-1, check-1, ..."""
    rule = done_rule(change)
    counts = {"setup": 0, "check": 0}
    steps = []
    for step, command in [item for item in rule if item[0] == "setup"] + [item for item in rule if item[0] == "check"]:
        counts[step] += 1
        steps.append(DoneStep(f"{step}-{counts[step]}", step, command))
    return steps


def plan_tasks(folder):
    """The tasks of the plan in a folder: the approved copies', or the
    change's own while it is being amended."""
    tasks = []
    for task in plan_task_ids(folder):
        path = join(folder, f"tasks/{task}/task.md")
        record = read_record(path) if os.path.isfile(path) else None
        if not record:
            tasks.append(Task(task))
            continue
        tasks.append(Task(task, record.frontmatter.get("tier"), frontmatter_list(record, "after"),
                          frontmatter_list(record, "statements"), frontmatter_list(record, "files")))
    return tasks


def stopped_tasks(tasks, entries):
    """The tasks a cap's stop took out, and every task that waits for one of
    them through after, which therefore never runs: (id, reason) pairs."""
    reason = {}
    for entry in entries:
        if entry.event == "gate" and entry.fields.get("gate") == "cap" and entry.fields.get("choice") == "stop":
            reason[entry.task] = "stopped"
    added = True
    while added:
        added = False
        for task in tasks:
            if task.id in reason:
                continue
            blocker = next((other for other in task.after if other in reason), None)
            if blocker:
                reason[task.id] = f"after {blocker}"
                added = True
    return list(reason.items())


def review_path(change, task, round):
    return join(change.folder, f"tasks/{task}/review-{round}.md")


def handoff_path(change, task, round):
    return join(change.folder, f"tasks/{task}/handoff-{round}.md")


def review_verdict(change, task, round):
    return read_record(review_path(change, task, round)).frontmatter.get("verdict")


def _last_round(change, task, record):
    folder = join(change.folder, f"tasks/{task}")
    if not os.path.isdir(folder):
        return None
    return max((int(match.group(1)) for name in os.listdir(folder)
                if (match := re.fullmatch(record + r"-([1-9][0-9]*)\.md", name))), default=None)


def last_review(change, task):
    """The round of a task's last review, or nothing."""
    return _last_round(change, task, "review")


def last_handoff(change, task):
    """The round of a task's last handoff, or nothing. A review started
    again after the cap has a later round than the handoff it reads."""
    return _last_round(change, task, "handoff")
