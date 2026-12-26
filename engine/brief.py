"""The brief next prints for one agent's run. It names the records rather
than copying them; what it does copy (the setup commands, the review
skills, the scope, a fix-up's causes) it reads afresh each time it is
printed. The agent reads the approved copies and writes its one record
straight into the change's folder in the user's checkout, so no branch ever
carries one."""

import os

from approval import approved_path
from core import PLUGIN_ROOT, join
from git import check_git
from plan import done_steps, handoff_path, last_handoff, last_review, review_path, review_verdict
from records import LIST_ENTRY, get_section, read_record, section_content
from worktree import worktree_path


def task_branch(change, task):
    return f"change/{change.name}/{task}"


def review_skills(change):
    """The review skills plan.md names, one '- <skill>' per line, or none."""
    section = get_section(read_record(approved_path(change, "plan.md")), "Review skills")
    if not section:
        return []
    return [match.group(1) for entry in section_content(section) if (match := LIST_ENTRY.fullmatch(entry.text))]


def written_file(change, task, agent, round):
    """The one record a round leaves."""
    return (review_path if agent == "reviewer" else handoff_path)(change, task, round)


def review_subject(change, task, commit):
    if task == "integration":
        base = read_record(approved_path(change, "spec.md")).frontmatter.get("base")
        return f"the change branch at commit {commit}, every task together, against its base {base}"
    start = check_git(change.root, "merge-base", f"refs/heads/{change.branch}", commit).output[0]
    return f"commit {commit} on {task_branch(change, task)}, against its start commit {start}"


def brief(change, task, agent, round, commit, cause=()):
    """cause, for a fix-up, names what its cycle answers."""
    templates = join(PLUGIN_ROOT, "templates")
    reviews = agent == "reviewer"
    read = [approved_path(change, name) for name in ("spec.md", "plan.md", f"tasks/{task.id}/task.md")]
    last = last_review(change, task.id)
    rework = last and review_verdict(change, task.id, last) == "changes"
    # A new fix-up answers none of the earlier ones, whose handoffs lie there.
    handoff = last_handoff(change, task.id) if reviews or rework else None
    if handoff:
        read.append(handoff_path(change, task.id, handoff))
    lines = [f"worktree: {worktree_path(change, task.id)}", "read, in the user's checkout:"]
    lines += [f"  {path}" for path in read if os.path.isfile(path)]
    for step in done_steps(change):
        if step.step == "setup":
            lines.append(f"set up first, in the worktree: {step.command}")
    skills = review_skills(change)
    lines.append(f"review skills: {', '.join(skills) if skills else 'none'}")
    lines += [f"fix: {item}" for item in cause]
    if rework:
        lines.append(f"rework: the last review {review_path(change, task.id, last)}")
    written = written_file(change, task.id, agent, round)
    if reviews:
        lines.append(f"review: {review_subject(change, task.id, commit)}")
        lines.append(f"write: {written}, from {join(templates, 'review.md')}, with reviewed: {commit}; "
                     "change nothing else")
    else:
        lines.append(f"commit: your work, on {task_branch(change, task.id)}")
        lines.append(f"write: {written}, from {join(templates, 'handoff.md')}")
    if task.files:
        statements = f"statements {', '.join(task.statements)}" if task.statements else "what task.md decides"
        if reviews:
            lines.append(f"scope: the task may change only {', '.join(task.files)} and builds only {statements}; "
                         "judge it against that")
        else:
            lines.append(f"scope: change only {', '.join(task.files)}; build only {statements}; everything else is out of scope")
    return lines
