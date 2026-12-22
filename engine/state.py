"""Where a change stands, read from its log and from git, never from what a
session remembers."""

from dataclasses import dataclass

from plan import done_steps, review_path, review_verdict


DONE_RULE_FAILED = "the done rule failed"


@dataclass
class TaskState:
    task: str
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
        open_run = last_run = hold = hold_kind = None
        merged = stopped = returned = False
        for entry in entries:
            if entry.task != task:
                continue
            if entry.event != "held":
                hold = hold_kind = None
            if entry.event == "run":
                # A fix-up is merged after each of its cycles, and runs again.
                merged = returned = False
                open_run = last_run = entry
            elif entry.event == "returned":
                returned = True
                open_run = None
            elif entry.event == "held":
                open_run = None
                hold = entry.fields.get("why")
                hold_kind = entry.fields.get("hold")
            elif entry.event == "merged":
                merged = True
            elif entry.event == "gate":
                stopped = stopped or entry.fields.get("choice") == "stop"
        states.append(TaskState(task, hold, hold_kind, open_run, last_run, returned, merged, stopped))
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
    reviewed = None
    for entry in entries:
        fixup = entry.task == "fixup"
        cause = None
        if entry.event == "done-rule":
            if entry.fields.get("result") == "failed":
                failing = [f"{step.key} {step.command} exited {entry.fields[step.key]}" for step in steps
                           if entry.fields.get(step.key) and entry.fields[step.key] != "0"]
                cause = f"{DONE_RULE_FAILED}: {'; '.join(failing)}"
        elif entry.event == "returned":
            if entry.task == "integration" and review_verdict(change, "integration", reviewed) == "changes":
                cause = f"the integration review {review_path(change, 'integration', reviewed)} asks for changes"
        elif entry.event == "fixup":
            cause = entry.fields.get("what", "")
        elif entry.event == "run":
            if entry.task == "integration":
                reviewed = entry.fields.get("round")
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
            elif entry.fields.get("gate") == "amendment":
                # The done rule runs again, by its text as it is now.
                waiting = [item for item in waiting if not item.startswith(DONE_RULE_FAILED)]
        if cause and stopped:
            unanswered.append(cause)
        elif cause:
            waiting.append(cause)
    return FixupCycle(is_open, current if is_open else list(waiting), unanswered)

