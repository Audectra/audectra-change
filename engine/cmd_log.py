"""log <event> [key=value ...]: one line of the log. It writes only what the
session decides, a gate the user answered or a fix-up; what next and done
decide, only they write. The plan's gate and an amendment's also copy the
records the yes approved."""

import os
import re

from approval import approve, approved_folder, approved_path
from core import Stop, join
from lock import engine_lock
from log import add_log_entry, read_log
from records import plan_task_ids
from repository import open_change, repository_root

# For each event the session logs: the keys it takes, and those it needs.
SESSION_EVENTS = {
    "gate": (["gate", "task", "choice"], ["gate"]),
    "fixup": (["what"], ["what"]),
}
ENGINE_EVENTS = {
    "run": "next", "returned": "next", "held": "next", "squashed": "next", "merged": "next",
    "restart": "next", "done-rule": "done",
}
ARGUMENT = re.compile(r"([a-z][a-z-]*)=(.*)")


def parse_arguments(args):
    fields = {}
    for argument in args:
        match = ARGUMENT.fullmatch(argument.removesuffix("\n"))
        if not match:
            raise Stop(f"'{argument}' is not key=value")
        key, value = match.group(1), match.group(2).strip()
        if not value:
            raise Stop(f"{key} has no value")
        if key in fields:
            raise Stop(f"{key} is given twice")
        if "\r" in value or "\n" in value or " | " in value:
            raise Stop(f"{key} holds a line break or ' | ', which the log cannot hold")
        fields[key] = value
    return fields


def check_fields(event, fields):
    allowed, required = SESSION_EVENTS[event]
    for key in fields:
        if key not in allowed:
            raise Stop(f"{event} takes no {key}")
    for key in required:
        if key not in fields:
            raise Stop(f"{event} needs {key}=<value>")
    for key, value in fields.items():
        if key != "what" and " " in value:
            raise Stop(f"{key} holds a space; only what may")


def log_cap(change, fields):
    task = fields.get("task")
    if not task:
        raise Stop("gate=cap needs task=<id>")
    if task not in plan_task_ids(approved_folder(change)) + ["fixup", "integration"]:
        raise Stop(f"task '{task}' is not a task of the plan")
    if fields.get("choice") not in ("round", "stop"):
        raise Stop("gate=cap needs choice=round or choice=stop")
    add_log_entry(change, "gate", task, {"gate": "cap", "choice": fields["choice"]})


def log_approval(change, gate):
    """The copies come before the line: a call cut off between them leaves
    a plan with no yes, or an amendment approved, never a yes without its
    copies."""
    planned = any(entry.event == "gate" and entry.fields.get("gate") == "plan" for entry in read_log(change.folder))
    if gate == "plan":
        for path in (approved_path(change, "spec.md"), join(change.folder, "plan.md")):
            if not os.path.isfile(path):
                raise Stop(f"there is no {path}; the plan's gate comes after the spec's approval and the plan")
    elif not planned:
        raise Stop("the plan's gate has no yes yet, so nothing is an amendment")
    approve(change)
    add_log_entry(change, "gate", fields={"gate": gate})


def run(args):
    if not args:
        raise Stop("usage: audectra-change log <event> [key=value ...]")
    event = args[0]
    if event in ENGINE_EVENTS:
        raise Stop(f"{event} is written by {ENGINE_EVENTS[event]}, never by log")
    if event not in SESSION_EVENTS:
        raise Stop(f"unknown event '{event}'; log writes {', '.join(sorted(SESSION_EVENTS))}")
    fields = parse_arguments(args[1:])
    check_fields(event, fields)
    root = repository_root()
    with engine_lock(root):
        change = open_change(root)
        if event == "fixup":
            add_log_entry(change, "fixup", fields={"what": fields["what"]})
        elif fields["gate"] == "cap":
            log_cap(change, fields)
        elif fields["gate"] not in ("plan", "amendment"):
            raise Stop(f"unknown gate '{fields['gate']}'; a gate is plan, amendment or cap")
        elif "task" in fields or "choice" in fields:
            raise Stop("only gate=cap takes a task and a choice")
        else:
            log_approval(change, fields["gate"])
        return [f"logged {event}"], 0
