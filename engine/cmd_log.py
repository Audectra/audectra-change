"""log <event> [key=value ...]: one line of the log, committed. It writes
only the events the session decides; what next and done decide, only they
write. opened also creates the change: its branch from HEAD and its folder
with log.md."""

import os
import re
import shutil
from datetime import datetime, timezone

from core import Stop, join
from git import check_git, run_git
from lock import engine_lock
from log import add_log_entry, read_log
from records import plan_task_ids
from repository import (KEBAB, Change, current_branch, folders_named, head_commit, open_change,
                        repository_root)

# For each event the session logs: the keys it takes, and those it needs.
SESSION_EVENTS = {
    "opened": (["name"], ["name"]),
    "stage": (["stage"], ["stage"]),
    "gate": (["gate", "task", "choice"], ["gate"]),
    "run": (["agent"], ["agent"]),
    "fixup": (["what"], ["what"]),
    "closed": ([], []),
}
ENGINE_EVENTS = {
    "returned": "next", "held": "next", "merged": "next", "restart": "next", "finished": "next", "done-rule": "done",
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


def open_new_change(root, fields):
    name = fields["name"]
    if not KEBAB.fullmatch(name):
        raise Stop(f"name '{name}' is not lowercase-kebab")
    current_branch(root)
    if not run_git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}").code:
        raise Stop(f"branch {name} exists; a change opens on a new branch")
    # A change merged earlier keeps its folder after its branch is gone, and
    # a second folder of one name leaves neither findable.
    taken = folders_named(root, name)
    if taken:
        raise Stop(f"docs/changes/{taken[0]} already carries the name {name}; choose another")
    origin = current_branch(root)
    check_git(root, "switch", "-q", "-c", name)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    folder = join(root, f"docs/changes/{date}-{name}")
    os.makedirs(folder, exist_ok=True)
    change = Change(root, name, folder)
    try:
        add_log_entry(change, "opened", fields={"name": name})
    except BaseException:
        # Back to where the call started: the new branch holds nothing yet.
        shutil.rmtree(folder, ignore_errors=True)
        run_git(root, "switch", "-q", origin)
        run_git(root, "branch", "-q", "-D", name)
        raise
    return [f"opened {name} on its branch, in {change.path}"], 0


def session_entry(change, event, fields):
    """The line one session event adds: its task column and its fields, the
    commit and the critic's round filled in by the engine."""
    task = "-"
    line = {}
    if event == "stage":
        if fields["stage"] not in ("shape", "plan", "build", "close"):
            raise Stop(f"unknown stage '{fields['stage']}'; a stage is shape, plan, build or close")
        line["stage"] = fields["stage"]
    elif event == "gate":
        gate = fields["gate"]
        if gate not in ("goal", "design", "plan", "amendment", "cap", "last"):
            raise Stop(f"unknown gate '{gate}'; a gate is goal, design, plan, amendment, cap or last")
        if gate == "cap":
            task = fields.get("task")
            if not task:
                raise Stop("gate=cap needs task=<id>")
            if task not in plan_task_ids(change.folder) + ["fixup", "integration"]:
                raise Stop(f"task '{task}' is not a task of the plan")
            if fields.get("choice") not in ("round", "stop"):
                raise Stop("gate=cap needs choice=round or choice=stop")
        elif "task" in fields or "choice" in fields:
            raise Stop("only gate=cap takes a task and a choice")
        pending = check_git(change.root, "status", "--porcelain", "--untracked-files=all", "--", change.folder)
        if pending.output:
            raise Stop("the change folder has uncommitted changes, and a yes approves committed files; "
                       "commit them, then log the gate", 1)
        line["gate"] = gate
        if gate == "cap":
            line["choice"] = fields["choice"]
        line["commit"] = head_commit(change.root)
    elif event == "run":
        if fields["agent"] != "critic":
            raise Stop("log writes a run only for the critic; next logs the implementers and the reviewer")
        critics = [entry for entry in read_log(change.folder)
                   if entry.event == "run" and entry.fields.get("agent") == "critic"]
        line["agent"] = "critic"
        line["round"] = len(critics) + 1
        line["commit"] = head_commit(change.root)
    elif event == "fixup":
        line["what"] = fields["what"]
    elif event == "closed":
        line["commit"] = head_commit(change.root)
    return task, line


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
        if event == "opened":
            return open_new_change(root, fields)
        change = open_change(root)
        task, line = session_entry(change, event, fields)
        add_log_entry(change, event, task, line)
        return [f"logged {event}" + (f" {task}" if task != "-" else "")], 0
