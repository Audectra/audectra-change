"""status: where the change stands; it changes nothing. The entry runs it
in a load-time line, so every session starts from what it prints."""

import re

from core import Stop
from git import check_git, run_git
from log import parse_log_line, read_log
from records import plan_task_ids
from repository import KEBAB, change_value, current_branch, find_open_change, repository_root
from state import amendment, left_worktrees, task_states


def open_change_list(root):
    output = [f"no change on branch {current_branch(root)}"]
    branches = check_git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").output
    found = []
    for name in branches:
        if not KEBAB.fullmatch(name):
            continue
        pattern = re.compile(r"docs/changes/\d{4}-\d{2}-\d{2}-" + re.escape(name))
        tree = run_git(root, "ls-tree", "--name-only", name, "--", "docs/changes/")
        folder = next((path for path in tree.output if pattern.fullmatch(path)), None)
        if not folder:
            continue
        log = run_git(root, "show", f"{name}:{folder}/log.md")
        if log.code or any((entry := parse_log_line(line)) and entry.event == "closed" for line in log.output):
            continue
        found.append(f"  {name} ({folder})")
    return output + (["open changes:", *found] if found else ["open changes: none"])


def run(args):
    if args:
        raise Stop("usage: audectra-change status")
    root = repository_root()
    change = find_open_change(root)
    if not change:
        return open_change_list(root), 0

    entries = read_log(change.folder)
    kind = change_value(change, "kind")
    stages = [entry for entry in entries if entry.event == "stage"]
    states = task_states(entries, plan_task_ids(change.folder))
    output = [f"change: {change.name}, {kind or 'kind not yet written'}, in {change.path}",
              f"stage: {stages[-1].fields.get('stage', '') if stages else 'none logged'}"]
    # A closed change's stage stays close, so only its closed line tells it
    # from one still closing.
    closed = [entry for entry in entries if entry.event == "closed"]
    output.append(f"closed: {'at ' + closed[-1].fields.get('commit', '') if closed else 'no'}")

    output.append("tasks:" + ("" if states else " none yet"))
    output += [f"  {state.task}: {state.state}" for state in states]

    holds = [state for state in states if state.hold]
    output.append("holds:" + ("" if holds else " none"))
    output += [f"  {state.task}: {state.hold}" for state in holds]

    lines = amendment(change, entries)
    output.append("amendment:" + ("" if lines else " none"))
    output += [f"  {line.strip()}" for line in lines]

    cut_off = [state for state in states if state.open_run]
    output.append("cut off:" + ("" if cut_off else " none"))
    for state in cut_off:
        run_fields = state.open_run.fields
        output.append(f"  {state.task}: {run_fields.get('agent', '')}, round {run_fields.get('round', '')}, "
                      f"started from {run_fields.get('commit', '')}")

    left = left_worktrees(root, states)
    output.append("worktrees left behind:" + ("" if left else " none"))
    output += [f"  {path}" for path in left]
    return output, 0
