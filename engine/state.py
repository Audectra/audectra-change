"""Where a change stands, read from its log and from git, never from what a
session remembers."""

import os
from dataclasses import dataclass

from core import join
from git import check_git
from plan import done_steps, review_verdict


@dataclass
class TaskState:
    task: str
    state: str
    hold: str
    hold_kind: str
    open_run: object
    last_run: object
    returned: bool
    merged: bool
    stopped: bool


def task_states(entries, task_ids):
    """Each task's state from the log: the plan's tasks first, then any
    other task the log names (fixup, integration). A run is open until its
    task logs returned or held; an open run nothing is running is a cut-off
    round. A hold is open until the task logs anything else."""
    ids = []
    for task in list(task_ids) + [entry.task for entry in entries if entry.task != "-"]:
        if task and task not in ids:
            ids.append(task)
    states = []
    for task in ids:
        state = "waiting"
        open_run = last_run = hold = hold_kind = None
        merged = stopped = returned = False
        for entry in entries:
            if entry.task != task:
                continue
            if entry.event != "held":
                hold = hold_kind = None
            last = last_run.fields if last_run else {}
            if entry.event == "run":
                # A fix-up is merged after each of its cycles, and runs again.
                merged = returned = False
                open_run = last_run = entry
                state = f"{entry.fields.get('agent', '')} running, round {entry.fields.get('round', '')}"
            elif entry.event == "returned":
                returned = True
                open_run = None
                state = f"{last.get('agent', '')} returned, round {last.get('round', '')}"
            elif entry.event == "held":
                open_run = None
                hold = entry.fields.get("why")
                hold_kind = entry.fields.get("hold")
                state = f"held: {hold or ''}"
            elif entry.event == "restart":
                state = f"round {last.get('round', '')} restarting"
            elif entry.event == "merged":
                merged = True
                state = "merged"
            elif entry.event == "gate":
                if entry.fields.get("choice") == "stop":
                    stopped = True
                    state = "stopped"
                else:
                    state = "one more round granted"
        states.append(TaskState(task, state, hold, hold_kind, open_run, last_run, returned, merged, stopped))
    return states


@dataclass
class FixupCycle:
    open: bool
    cause: list
    unanswered: list


def fixup_cycle(change, entries):
    """The task fixup's cycles, read from the log. A cycle runs from the
    first implementer run of fixup after its last merge; its causes are the
    red done rules, the integration reviews asking for changes and the fixup
    lines logged since the cycle before it began, so one logged during a
    cycle opens the next. A stop on fixup ends the fix-ups for good. cause
    holds the open cycle's causes, or else those waiting for the next;
    unanswered, those a stop left and every one logged after it."""
    steps = done_steps(change)
    waiting = []
    unanswered = []
    current = []
    is_open = stopped = False
    for entry in entries:
        fixup = entry.task == "fixup"
        cause = None
        if entry.event == "done-rule":
            if entry.fields.get("result") == "failed":
                failing = [f"{step.key} {step.command} exited {entry.fields[step.key]}" for step in steps
                           if entry.fields.get(step.key) and entry.fields[step.key] != "0"]
                cause = f"the done rule failed: {'; '.join(failing)}"
        elif entry.event == "returned":
            file = entry.fields.get("file") or ""
            if entry.task == "integration" and file.startswith("review-") and file.endswith(".md") \
                    and file[len("review-"):-len(".md")].isdigit() \
                    and review_verdict(change, "integration", int(file[len("review-"):-len(".md")])) == "changes":
                cause = f"the integration review {join(change.folder, 'tasks/integration', file)} asks for changes"
        elif entry.event == "fixup":
            cause = f"the session's finding: {entry.fields.get('what', '')}"
        elif entry.event == "run":
            if fixup and not is_open and entry.fields.get("agent") != "reviewer":
                is_open = True
                current = list(waiting)
                waiting.clear()
        elif entry.event == "merged":
            if fixup:
                is_open = False
        elif entry.event == "gate":
            if fixup and entry.fields.get("choice") == "stop":
                if is_open:
                    unanswered += current
                unanswered += waiting
                waiting.clear()
                is_open = False
                stopped = True
        if cause and stopped:
            unanswered.append(cause)
        elif cause:
            waiting.append(cause)
    return FixupCycle(is_open, current if is_open else list(waiting), unanswered)


def amendment_gate(entries):
    """The last plan or amendment gate, whose commit an amendment differs
    from."""
    gates = [entry for entry in entries
             if entry.event == "gate" and entry.fields.get("gate") in ("plan", "amendment")]
    return gates[-1] if gates else None


def amendment_paths(change):
    return [f"{change.path}/change.md", f"{change.path}/plan.md", f"{change.path}/tasks/*/task.md"]


def amendment(change, entries):
    """change.md, plan.md and each task.md against the commit of the last
    plan or amendment gate, as a diff stat; nothing before the plan's gate."""
    gate = amendment_gate(entries)
    if not gate:
        return []
    return check_git(change.root, "diff", "--stat", gate.fields.get("commit", ""), "--", *amendment_paths(change)).output


def left_worktrees(root, states):
    """The directories under .worktrees/ that nothing will use again: a
    task's merged or stopped since its last run, the done rule's, and the
    integration review's when it has no open run or hold. Read from the
    disk, not from git's list: a removal that fails on Windows leaves the
    directory and drops it from the list."""
    base = join(root, ".worktrees")
    if not os.path.isdir(base):
        return []
    left = []
    for name in sorted(os.listdir(base)):
        if not os.path.isdir(join(base, name)):
            continue
        state = next((item for item in states if item.task == name), None)
        done = state and (state.merged or state.stopped)
        if name == "done" or done or (name == "integration" and not (state and (state.open_run or state.hold))):
            left.append(f".worktrees/{name}")
    return left
