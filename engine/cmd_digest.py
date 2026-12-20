"""digest <gate> [<task>]: what a gate's yes covers. The full list for the
session's message, then a summary of at most three lines for the question's
options, so the question cannot be asked without it. It changes nothing."""

import os
import re

from core import Stop, join
from git import check_git
from log import read_log
from plan import done_rule, last_review, plan_tasks, stopped_tasks
from records import (fact_unverified, get_section, plan_task_ids, read_record, read_record_table, read_template,
                     statement_slugs, table_cell)
from repository import open_change, repository_root
from state import amendment, amendment_gate, amendment_paths, fixup_cycle, task_states

REVIEW = re.compile(r"review-[1-9][0-9]*\.md")


def change_record(change, name="change.md"):
    path = join(change.folder, name)
    if not os.path.isfile(path):
        raise Stop(f"the change has no {name} yet")
    return read_record(path)


def section_lines(record, heading):
    """A section's lines, without the blank lines around them."""
    section = get_section(record, heading)
    if not section:
        return []
    lines = [entry.text for entry in section.body]
    first = 0
    while first < len(lines) and not lines[first].strip():
        first += 1
    last = len(lines) - 1
    while last >= first and not lines[last].strip():
        last -= 1
    return lines[first:last + 1]


def summary_lines(lines, count=3):
    """At most count lines of text; when it does not fit, the last says how
    much more the message holds, so a summary never cuts without a word."""
    text = [line.strip() for line in lines if line and line.strip()]
    if len(text) <= count:
        return text
    return text[:count - 1] + [f"... and {len(text) - count + 1} more lines in the message"]


def count_entries(record, heading):
    """How many entries a section holds: none, or its lines with text."""
    lines = [line for line in section_lines(record, heading) if line.strip()]
    if len(lines) == 1 and lines[0].strip().lower() == "none":
        return 0
    return len(lines)


def indented(lines):
    if not lines or (len(lines) == 1 and not lines[0]):
        return ["  none"]
    return [f"  {line}" for line in lines]


def goal_digest(change):
    goal = section_lines(change_record(change), "Goal")
    return ["goal:", *indented(goal)], summary_lines(goal)


def design_digest(change):
    record = change_record(change)
    full = []
    for heading in ("Target design", "Gaps", "Views"):
        full += [f"{heading.lower()}:", *indented(section_lines(record, heading))]
    summary = summary_lines(section_lines(record, "Target design"), 2)
    summary.append(f"gap lines: {count_entries(record, 'Gaps')}; view lines: {count_entries(record, 'Views')}")
    return full, summary


def plan_digest(change):
    tasks = plan_tasks(change)
    rule = done_rule(change)
    plan = change_record(change, "plan.md")
    facts = read_record_table(plan, read_template("plan.md"), "Facts")
    unverified = [table_cell(facts, row, "Fact") for row in (facts.rows if facts else [])
                  if fact_unverified(table_cell(facts, row, "Evidence"))]
    # Without rework: one implementer run per task at its tier, one review
    # per task, and the integration review where there is more than one.
    forecast = {}
    for tier in ("standard", "high"):
        count = sum(1 for task in tasks if task.tier == tier)
        if count:
            forecast[tier] = count
    forecast["reviewer"] = len(tasks) + (1 if len(tasks) > 1 else 0)
    forecast_text = ", ".join(f"{key} {value}" for key, value in forecast.items())

    full = ["tasks:"]
    for task in tasks:
        statements = ", ".join(task.statements) if task.statements else "none"
        after = ", ".join(task.after) if task.after else "none"
        full.append(f"  {task.id}: {task.tier or ''}; statements {statements}; after {after}")
    full.append("done rule:")
    full += [f"  {step}: {command}" for step, command in rule]
    full += ["unverified facts:", *indented(unverified), f"forecast, without rework: {forecast_text}"]

    checks = "; ".join(command for step, command in rule if step == "check")
    summary = [f"{len(tasks)} task{'' if len(tasks) == 1 else 's'}; done rule: {checks}",
               f"unverified facts: {len(unverified)}",
               f"forecast, without rework: {forecast_text}"]
    return full, summary


def amendment_digest(change, entries):
    gate = amendment_gate(entries)
    if not gate:
        raise Stop("there is no plan gate yet, so nothing is an amendment")
    diff = check_git(change.root, "diff", gate.fields.get("commit", ""), "--", *amendment_paths(change)).output
    if not diff:
        raise Stop("nothing differs from the last plan or amendment gate")
    stat = [line.strip() for line in amendment(change, entries)]
    summary = stat if len(stat) <= 3 else [stat[0], f"... and {len(stat) - 2} more files", stat[-1]]
    return diff, summary


def cap_digest(change, entries, task):
    if task not in plan_task_ids(change.folder) + ["fixup", "integration"]:
        raise Stop(f"task '{task}' is not a task of the plan")
    own = [entry for entry in entries if entry.task == task]
    # The integration review has only reviewer runs.
    rounds = max((int(entry.fields.get("round", 0)) for entry in own if entry.event == "run"), default=0)
    restarts = sum(1 for entry in own if entry.event == "restart")
    holds = [entry for entry in own if entry.event == "held"]
    held = holds[-1] if holds else None
    full = [f"task {task}: {rounds} counted rounds, {restarts} restarts"]
    if held:
        full.append(f"held: {held.fields.get('why', '')}")
    findings = []
    review = last_review(change, task)
    if review:
        record = read_record(review)
        table = read_record_table(record, read_template("review.md"), "Findings")
        for row in table.rows if table else []:
            severity = table_cell(table, row, "Severity")
            if severity in ("blocker", "major"):
                findings.append(f"{severity} at {table_cell(table, row, 'Where')}: {table_cell(table, row, 'Finding')}; "
                                f"satisfied when {table_cell(table, row, 'Satisfied when')}")
        full.append(f"last review: tasks/{task}/{os.path.basename(review)}, "
                    f"verdict {record.frontmatter.get('verdict') or ''}")
    full += ["open findings:", *indented(findings)]
    finding_line = f"open findings: {len(findings)}" + (f"; first: {findings[0]}" if findings else "")
    if task == "fixup":
        # What a further round would answer.
        causes = fixup_cycle(change, entries).cause
        full += ["causes:", *indented(causes)]
        finding_line += f"; causes: {len(causes)}" + (f"; first: {causes[0]}" if causes else "")
    summary = [f"{task}: {rounds} counted rounds, {restarts} restarts"]
    if held:
        summary.append(f"held: {held.fields.get('why', '')}")
    summary.append(finding_line)
    return full, summary


def last_digest(change, entries):
    tasks = plan_tasks(change)
    states = task_states(entries, [task.id for task in tasks])
    stopped = stopped_tasks(tasks, entries)
    stop_reason = dict(stopped)
    slugs = statement_slugs(change_record(change))

    # A statement is built when every task that carries it is merged.
    full = ["statements:"]
    built = 0
    for slug in slugs:
        carriers = [task for task in tasks if slug in task.statements]
        if not carriers:
            full.append(f"  {slug}: carried by no task")
            continue
        parts = []
        for carrier in carriers:
            if carrier.id in stop_reason:
                state = stop_reason[carrier.id]
            else:
                state = next((item.state for item in states if item.task == carrier.id), "")
            said = None
            handoff = join(change.folder, f"tasks/{carrier.id}/handoff.md")
            if os.path.isfile(handoff):
                pattern = re.compile(rf"(?<![a-z0-9-]){re.escape(slug)}(?![a-z0-9-])")
                said = next((line for line in section_lines(read_record(handoff), "Statements") if pattern.search(line)), None)
            parts.append((carrier.id, state, said))
        if all(state == "merged" for _, state, _ in parts):
            built += 1
        full.append(f"  {slug} ({'; '.join(f'{task} {state}' for task, state, _ in parts)})")
        full += [f"    {task}: {said.strip()}" for task, _, said in parts if said]

    full.append("for the user:")
    reviews = []
    tasks_folder = join(change.folder, "tasks")
    for directory, _, files in os.walk(tasks_folder):
        reviews += [(os.path.basename(directory), name, join(directory, name)) for name in files if REVIEW.fullmatch(name)]
    reviews.sort(key=lambda item: f"{item[0]}/{item[1]}")
    for_user = 0
    for task, name, path in reviews:
        record = read_record(path)
        if not count_entries(record, "For the user"):
            continue
        for_user += 1
        full.append(f"  {task}/{os.path.splitext(name)[0]}:")
        full += [f"    {line}" if line.strip() else "" for line in section_lines(record, "For the user")]
    if not for_user:
        full.append("  none")
    full += ["stopped:", *indented([f"{task} ({reason})" for task, reason in stopped])]
    unanswered = fixup_cycle(change, entries).unanswered
    if unanswered:
        full += ["fix-ups left unanswered:", *indented(unanswered)]

    done_lines = [entry for entry in entries if entry.event == "done-rule"]
    done = done_lines[-1] if done_lines else None
    result = done.fields.get("result", "") if done else "not run"
    codes = " ".join(f"{key}={value}" for key, value in done.fields.items() if key != "result") if done else ""
    full.append(f"done rule: {result}" + (f" ({codes})" if codes else ""))
    # Each run line is one run, a restarted round's included, counted by its
    # tier as the plan's forecast is, and the critic's by its agent.
    taken = []
    for key in ("standard", "high", "reviewer", "critic"):
        count = sum(1 for entry in entries if entry.event == "run"
                    and (entry.fields.get("tier") == key or entry.fields.get("agent") == key))
        if count:
            taken.append(f"{key} {count}")
    full.append(f"runs taken: {', '.join(taken) if taken else 'none'}")

    summary = [f"statements: {built} of {len(slugs)} built",
               f"stopped: {', '.join(task for task, _ in stopped) if stopped else 'none'}",
               f"done rule: {result}; reviews with something for you: {for_user}"]
    return full, summary


def run(args):
    gate = args[0] if args else None
    usage = "usage: audectra-change digest <goal|design|plan|amendment|last> or digest cap <task>"
    if gate not in ("goal", "design", "plan", "amendment", "cap", "last"):
        raise Stop(usage)
    if (gate == "cap") != (len(args) == 2) or len(args) > 2:
        raise Stop(usage)
    root = repository_root()
    change = open_change(root)
    entries = read_log(change.folder)
    if gate == "goal":
        full, summary = goal_digest(change)
    elif gate == "design":
        full, summary = design_digest(change)
    elif gate == "plan":
        full, summary = plan_digest(change)
    elif gate == "amendment":
        full, summary = amendment_digest(change, entries)
    elif gate == "cap":
        full, summary = cap_digest(change, entries, args[1])
    else:
        full, summary = last_digest(change, entries)
    return [*full, "", "summary:", *summary], 0
