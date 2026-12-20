"""The brief next prints for one agent's run. It names the records rather
than copying them; what it does copy (the setup commands, the review
skills, the scope, a fix-up's causes) it reads afresh each time it is
printed, so a brief is never committed and cannot go stale. The records are
named in the user's checkout, so a round always reads the approved text."""

import os

from core import PLUGIN_ROOT, join
from plan import done_steps, last_review
from records import LIST_ENTRY, get_section, read_record, section_content


def task_branch(change, task):
    return f"change/{change.name}/{task}"


def task_worktree(change, task):
    return join(change.root, ".worktrees", task)


def review_skills(change):
    """The review skills plan.md names, one '- <skill>' per line, or none."""
    section = get_section(read_record(join(change.folder, "plan.md")), "Review skills")
    if not section:
        return []
    return [match.group(1) for entry in section_content(section) if (match := LIST_ENTRY.fullmatch(entry.text))]


def brief(change, task, agent, round, commit, cause=()):
    """cause, for a fix-up, names what its cycle answers."""
    worktree = task_worktree(change, task.id)
    branch = task_branch(change, task.id)
    own_folder = join(worktree, change.path)
    templates = join(PLUGIN_ROOT, "templates")
    lines = [f"worktree: {worktree}", "read, in the user's checkout:"]
    for name in ("change.md", "plan.md", f"tasks/{task.id}/task.md"):
        path = join(change.folder, name)
        if os.path.isfile(path):
            lines.append(f"  {path}")
    for step in done_steps(change):
        if step.step == "setup":
            lines.append(f"set up first, in the worktree: {step.command}")
    skills = review_skills(change)
    lines.append(f"review skills: {', '.join(skills) if skills else 'none'}")
    lines += [f"fix: {item}" for item in cause]
    if agent == "reviewer":
        if task.id == "integration":
            subject = f"the change branch at commit {commit}, every task together"
        else:
            subject = f"commit {commit} on {branch}"
        lines.append(f"review: {subject}; rerun every proof")
        lines.append(f"write: {join(own_folder, f'tasks/{task.id}/review-{round}.md')}, from {join(templates, 'review.md')}, "
                     f"with reviewed: {commit}; leave it uncommitted and change nothing else")
    else:
        # A rework reads the review that asked for it, and the handoff it
        # answered where one was written.
        handoff = join(own_folder, f"tasks/{task.id}/handoff.md")
        review = last_review(change, task.id)
        if review and read_record(review).frontmatter.get("verdict") == "changes":
            answered = f" and the last handoff {handoff}" if os.path.exists(handoff) else ""
            lines.append(f"rework: the last review {review}{answered}")
        lines.append(f"write: {handoff}, from {join(templates, 'handoff.md')}; commit it with your work on {branch}")
    if task.files:
        statements = ", ".join(task.statements) if task.statements else "what task.md decides"
        if agent == "reviewer":
            lines.append(f"scope: the task may change only {', '.join(task.files)} and builds only {statements}; "
                         "judge it against that")
        else:
            lines.append(f"scope: change only {', '.join(task.files)}; build only {statements}; everything else is out of scope")
    return lines
