"""next [<task>] [--resume]: drives the build. The session runs next
--resume as the first call of a session that takes up a build, next <task> when an
agent returns or once the user has resolved its task's hold, and bare next
after each yes the build asks for and after done; --resume also prints
again every hold an earlier call left open. Each call takes the steps that
are due and prints one block per action, opening with a line the build
skill reads: start <agent> <task> round <n>, send back <agent> <task>, hold
<task>: <why>, wait: <why>, run done, or close. It also reports what it
did (merged <task>, left: <worktree>, restarted <agent> <task> round <n>)
and the agents still running (running: <agent> <task> round <n>)."""

import os
import tempfile

from approval import approved_folder, approved_path, unapproved
from brief import brief, task_branch, written_file
from core import Stop, display_path, join
from git import check_git, run_git
from lock import engine_lock
from log import add_log_entry, read_log
from plan import Task, handoff_path, last_handoff, last_review, plan_tasks, review_path, review_verdict, stopped_tasks
from records import RecordError, commit_message, read_record, record_errors
from repository import open_change, repository_root
from state import fixup_cycle, task_states
from worktree import remove_worktree, worktree_path

IMPLEMENTER_BY_TIER = {"standard": "implementer", "high": "senior-implementer"}
# Two reworks, then the user: the first round and two reworks are counted.
COUNTED_ROUNDS = 3


class Build:
    def __init__(self, change):
        self.change = change
        self.tasks = plan_tasks(approved_folder(change))
        self.entries = []
        self.states = []
        self.output = []
        self.started = set()
        self.retry = None
        self.waiting = False
        self.update()

    def update(self):
        self.entries = read_log(self.change.folder)
        # A task an amendment dropped is no longer part of the build.
        names = [task.id for task in self.tasks]
        self.states = [state for state in task_states(self.entries, names)
                       if state.task in (*names, "fixup", "integration")]

    def task(self, task):
        """A plan task, or one of the two reserved ones: the integration
        review, and the fix-ups after the last merge, on the high tier
        where a task of the plan is, since a fix-up may rewrite that
        task's guideline."""
        found = next((item for item in self.tasks if item.id == task), None)
        if found:
            return found
        if task == "fixup":
            return Task(task, "high" if any(item.tier == "high" for item in self.tasks) else "standard")
        if task == "integration":
            return Task(task, None)
        return None

    def state(self, task):
        return next((item for item in self.states if item.task == task), None)

    def log(self, event, task, fields=None):
        add_log_entry(self.change, event, task, fields)
        self.update()

    def worktree(self, task):
        """A task's worktree as a hold names it."""
        return display_path(self.change.root, worktree_path(self.change, task))


def git_changes(path):
    return check_git(path, "status", "--porcelain", "--untracked-files=all").output


def is_ancestor(root, commit):
    return not run_git(root, "merge-base", "--is-ancestor", commit, "HEAD").code


def cap_todo(build, task, round):
    """What a hold that asks the cap tells the session, with what stop does
    to the task."""
    review = last_review(build.change, task)
    shown = f"show the user {review_path(build.change, task, review)} and ask" if review else "ask the user"
    stop = {"fixup": "stop ends the fix-ups", "integration": "stop skips it"}.get(task, "stop ends the task")
    return (f"{shown}: {round}; {stop}. Then log gate gate=cap task={task} choice=round or choice=stop, "
            "and run next")


# Each hold by its kind, which its held line names: the line that tells the
# session what to do, built from the task and the log, so a later call
# prints it again as the call that held the task did.
HOLD_TODO = {
    "cap": lambda build, task: cap_todo(build, task, "round starts one more, counted"),
    "cap-cut-off": lambda build, task: cap_todo(build, task, "round starts it again, counted"),
    "checkout": lambda build, task: f"commit them or put them away, then run next {task}",
    "worktree-dirty": lambda build, task: f"have them committed on the task branch or removed, then run next {task}",
    "branch-moved": lambda build, task: (
        f"in {build.worktree(task)} reset the branch to {build.state(task).last_run.fields.get('commit', '')}, "
        f"then run next {task}"),
    "conflict": lambda build, task: (
        f"in {build.worktree(task)} merge {build.change.branch} into {task_branch(build.change, task)}, "
        f"resolve it and commit there, then run next {task}"),
    "commit-refused": lambda build, task: (
        f"correct the message in {handoff_path(build.change, task, last_handoff(build.change, task))}, or commit a fix on "
        f"{task_branch(build.change, task)} in {build.worktree(task)}, then run next {task}"),
    "checkout-refused": lambda build, task: f"move what it names out of the way, then run next {task}",
    "worktree-unmade": lambda build, task: f"make room for {build.worktree(task)}, then run next {task}",
}


def write_task_hold(build, task, why, kind):
    build.output.append(f"hold {task}: {why}")
    build.output.append(f"  {HOLD_TODO[kind](build, task)}")
    if task == "fixup":
        build.output += [f"  fix: {cause}" for cause in fixup_cycle(build.change, build.entries).cause]
    build.waiting = True


def set_task_hold(build, task, why, kind):
    build.log("held", task, {"hold": kind, "why": why})
    write_task_hold(build, task, why, kind)


def new_task_worktree(build, task, at=None):
    """The task's worktree. A task's sits on its branch, made from the
    change branch's tip at the task's first round, and is kept from round to
    round; the integration review's is made fresh for each run, detached at
    the commit it reviews, the change branch's tip unless at names a
    restarted run's. A task's that a cut-off merge left off its branch is put
    back, with the setup a hook may need. Whatever else is at the path is
    removed first. None when the worktree cannot be made."""
    root = build.change.root
    path = worktree_path(build.change, task)
    branch = task_branch(build.change, task)
    if task != "integration" and os.path.exists(join(path, ".git")):
        head = run_git(path, "symbolic-ref", "--quiet", "HEAD")
        if not head.code and head.output[0] == f"refs/heads/{branch}":
            return path
        if head.code and not run_git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").code:
            leave_squash(build, task)
            return path
    if remove_worktree(root, path):
        return None
    if task == "integration":
        arguments = ["worktree", "add", "-q", "--detach", path, at or f"refs/heads/{build.change.branch}"]
    else:
        if run_git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").code:
            check_git(root, "branch", branch, f"refs/heads/{build.change.branch}")
        arguments = ["worktree", "add", "-q", path, branch]
    return None if run_git(root, *arguments).code else path


def start_task_agent(build, task, agent, round, at=None):
    path = new_task_worktree(build, task, at)
    if not path:
        set_task_hold(build, task, f"the worktree {build.worktree(task)} cannot be made", "worktree-unmade")
        return
    commit = check_git(path, "rev-parse", "HEAD").output[0]
    plan_task = build.task(task)
    tier = "reviewer" if agent == "reviewer" else plan_task.tier
    build.log("run", task, {"agent": agent, "tier": tier, "round": round, "commit": commit})
    cause = fixup_cycle(build.change, build.entries).cause if task == "fixup" else []
    build.started.add(task)
    build.output.append(f"start audectra-change:{agent} {task} round {round}")
    build.output += [f"  {line}" for line in brief(build.change, plan_task, agent, round, commit, cause)]


def report_left(build, path):
    build.output.append(f"left: {path} cannot be removed; delete it once nothing holds a file in it")


def reset_task_round(build, task, commit, again):
    """A round cut off is started again, never repaired: its worktree is
    discarded and its task branch reset to the commit its run started from.
    A worktree that cannot be removed is reported and nothing logged, so the
    round stays cut off and the next call tries again."""
    root = build.change.root
    left = remove_worktree(root, worktree_path(build.change, task))
    if left:
        build.output.append(f"hold {task}: the worktree {left} cannot be removed")
        build.output.append(f"  close what holds a file in it, then run {again}")
        build.waiting = True
        return False
    if task != "integration":
        check_git(root, "branch", "-f", task_branch(build.change, task), commit)
    return True


def round_restarts(build, run):
    """How often the run's round was restarted: its runs of the same agent
    and round, less the first. A restart cut off before its run does not
    count."""
    return sum(1 for entry in build.entries
               if entry.event == "run" and entry.task == run.task
               and entry.fields.get("agent") == run.fields.get("agent")
               and entry.fields.get("round") == run.fields.get("round")) - 1


def restart_cut_off_rounds(build):
    for state in [item for item in build.states if item.open_run]:
        run = state.open_run
        agent, round, commit = run.fields.get("agent"), run.fields.get("round"), run.fields.get("commit", "")
        # The round is thrown away whole: a record it had already written
        # would pass for the one its new run has still to write.
        written = written_file(build.change, state.task, agent, round)
        if os.path.exists(written):
            os.remove(written)
        if round_restarts(build, run) >= 1:
            set_task_hold(build, state.task, f"round {round} of the {agent} was cut off twice", "cap-cut-off")
            continue
        if not reset_task_round(build, state.task, commit, "next --resume"):
            continue
        build.log("restart", state.task)
        build.output.append(f"restarted {agent} {state.task} round {round} from {commit[:7]}; "
                            "the cut-off run's work is dropped")
        start_task_agent(build, state.task, agent, int(round), at=commit)


def close_task_run(build, task):
    """Closes the task's open run: the file the agent was to write is
    checked and a failing one sent back; then git status on the user's
    checkout and on the task's worktree, where anything not expected holds
    the task. On a task held at its close, this repeats the close. A task
    with nothing to close (its hold was on a merge or a worktree, or the call
    is a repeat) gets its due step taken, the held one included."""
    state = build.state(task)
    if not state:
        raise Stop(f"task '{task}' is not a task of the plan")
    run = state.open_run or (state.last_run if state.hold and state.last_run and not state.returned else None)
    if not run:
        build.retry = task
        return
    agent = run.fields.get("agent")
    round = int(run.fields.get("round"))
    worktree = worktree_path(build.change, task)
    written = written_file(build.change, task, agent, round)
    shown = display_path(build.change.root, written)

    if os.path.isfile(written):
        errors = record_errors(written)
    else:
        errors = [RecordError(0, f"there is no {written}")]
    if not errors and agent == "reviewer":
        reviewed = read_record(written).frontmatter.get("reviewed")
        if not run.fields.get("commit", "").startswith(reviewed):
            errors = [RecordError(0, f"reviewed is {reviewed}, and the commit under review is {run.fields.get('commit')}")]
    if errors:
        build.output.append(f"send back audectra-change:{agent} {task}")
        build.output += [f"  {shown}{f':{error.line}' if error.line else ''}: {error.message}" for error in errors]
        build.waiting = True
        return

    user_changes = git_changes(build.change.root)
    if user_changes:
        set_task_hold(build, task, f"your checkout has changes no step made: {', '.join(line[3:] for line in user_changes)}",
                      "checkout")
        return
    left = git_changes(worktree)
    if left:
        set_task_hold(build, task, f"the worktree holds what is not committed: {', '.join(line[3:] for line in left)}",
                      "worktree-dirty")
        return
    commit = check_git(worktree, "rev-parse", "HEAD").output[0]
    if agent == "reviewer" and commit != run.fields.get("commit"):
        set_task_hold(build, task, f"the task branch moved during its review, to {commit}; a review changes nothing",
                      "branch-moved")
        return

    build.log("returned", task, {"commit": commit})
    # The integration review's worktree serves its one review only.
    if task == "integration":
        gone = remove_worktree(build.change.root, worktree)
        if gone:
            report_left(build, gone)


def leave_squash(build, task):
    """Puts the task's worktree back on its branch, clean, after a commit
    that was not to be."""
    path = worktree_path(build.change, task)
    check_git(path, "reset", "-q", "--hard")
    check_git(path, "clean", "-fdq")
    check_git(path, "checkout", "-q", task_branch(build.change, task))


def squash_task(build, task):
    """The task's work as one commit on the change branch's tip, with its
    handoff's message. It is made in the task's own worktree, whose setup a
    hook may need, so whatever refuses it leaves nothing in the user's
    checkout. None when the task is held instead."""
    root = build.change.root
    branch = task_branch(build.change, task)
    if run_git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").code:
        raise Stop(f"the branch {branch} is gone, and its work is not on {build.change.branch}")
    path = new_task_worktree(build, task)
    if not path:
        set_task_hold(build, task, f"the worktree {build.worktree(task)} cannot be made", "worktree-unmade")
        return None
    left = git_changes(path)
    if left:
        set_task_hold(build, task, f"the worktree holds what is not committed: {', '.join(line[3:] for line in left)}",
                      "worktree-dirty")
        return None
    tip = check_git(root, "rev-parse", f"refs/heads/{build.change.branch}").output[0]
    # The tip is merged into the work, not the work into the tip: the files
    # in the worktree stay, and on Windows one held open could not change.
    # The merge commit is dropped by the reset, so only the commit after it
    # runs the hooks.
    check_git(path, "checkout", "-q", "--detach")
    merge = run_git(path, "merge", "-q", "--ff", "--no-edit", "--no-verify", "--no-gpg-sign", tip)
    if merge.code:
        conflicts = run_git(path, "diff", "--name-only", "--diff-filter=U").output
        leave_squash(build, task)
        if not conflicts:
            raise Stop(f"merging {build.change.branch} into the work of {branch} failed: {' '.join(merge.error + merge.output)}")
        set_task_hold(build, task, f"merging {branch} conflicts in {', '.join(conflicts)}", "conflict")
        return None
    check_git(path, "reset", "-q", "--soft", tip)
    if not run_git(path, "diff", "--cached", "--quiet").code:
        return tip
    message = commit_message(read_record(handoff_path(build.change, task, last_handoff(build.change, task))))
    handle, file = tempfile.mkstemp(suffix=".txt", prefix="audectra-change-")
    try:
        with os.fdopen(handle, "wb") as text:
            text.write(message.encode("utf-8"))
        commit = run_git(path, "commit", "-q", "-F", file)
    finally:
        os.remove(file)
    if commit.code:
        leave_squash(build, task)
        set_task_hold(build, task, f"the commit was refused: {one_line(commit)}", "commit-refused")
        return None
    return check_git(path, "rev-parse", "HEAD").output[0]


def one_line(result):
    """What git or a hook printed, as a log line can hold it: its end, which
    names the failure."""
    return " ".join(" ".join(result.error + result.output).split())[-500:]


def squashed_commit(build, task):
    """The commit an earlier call made of the task's last run and brought
    onto the change branch before it was cut off, or nothing."""
    commit = None
    for entry in build.entries:
        if entry.task == task and entry.event == "run":
            commit = None
        elif entry.task == task and entry.event == "squashed":
            commit = entry.fields.get("commit")
    return commit if commit and is_ancestor(build.change.root, commit) else None


def merge_task(build, task):
    """The commit is logged before the change branch moves to it, so a call
    cut off anywhere is taken up without a second merge: logged and on the
    branch, it is merged; otherwise it is made again."""
    root = build.change.root
    if git_changes(root):
        set_task_hold(build, task, "your checkout has changes, and a merge needs it clean", "checkout")
        return False
    commit = squashed_commit(build, task)
    if not commit:
        commit = squash_task(build, task)
        if not commit:
            return False
        build.log("squashed", task, {"commit": commit})
        # Git would overwrite a file it ignores without a word.
        forward = run_git(root, "merge", "-q", "--ff-only", "--no-overwrite-ignore", commit)
        if forward.code:
            leave_squash(build, task)
            set_task_hold(build, task, f"your checkout cannot take the commit: {one_line(forward)}", "checkout-refused")
            return False
    left = remove_worktree(root, worktree_path(build.change, task))
    if left:
        report_left(build, left)
    run_git(root, "branch", "-q", "-D", task_branch(build.change, task))
    build.log("merged", task, {"commit": commit})
    build.output.append(f"merged {task}")
    return True


def past_cap(build, task, round):
    """Whether a round is one more than the cap and the user's yeses allow. A
    fix-up's count starts again at each done rule that passed: the cap is
    there for what stays broken, not for how often the user asks."""
    entries = build.entries
    before = 0
    if task == "fixup":
        start = max((index + 1 for index, entry in enumerate(entries)
                     if entry.event == "done-rule" and entry.fields.get("result") == "passed"), default=0)
        before = max((int(entry.fields.get("round")) for entry in entries[:start]
                      if entry.event == "run" and entry.task == task), default=0)
        entries = entries[start:]
    granted = sum(1 for entry in entries
                  if entry.event == "gate" and entry.task == task and entry.fields.get("choice") == "round")
    return round - before > COUNTED_ROUNDS + granted


def moved_since_review(build, task):
    """Whether the task branch holds a commit its last review did not read,
    which resolving a hold leaves."""
    if squashed_commit(build, task):
        return False
    tip = run_git(build.change.root, "rev-parse", "--verify", "--quiet", f"refs/heads/{task_branch(build.change, task)}")
    return not tip.code and tip.output[0] != build.state(task).last_run.fields.get("commit")


def task_step(build, task):
    """The step due for one task: its first round once what it waits for is
    merged, a cut-off round the cap's yes let go on, the reviewer after the
    implementer, a merge after an approval, one more review first where the
    branch moved since, or the next round after a review that asks for
    changes, unless that passes the cap. True after a merge."""
    state = build.state(task.id)
    last = state.last_run
    if not last:
        if any(not (build.state(other) and build.state(other).merged) for other in task.after):
            return False
        start_task_agent(build, task.id, IMPLEMENTER_BY_TIER.get(task.tier, ""), 1)
        return False
    round = int(last.fields.get("round"))
    if not state.returned:
        # A round cut off twice, and the cap's yes was one more.
        if reset_task_round(build, task.id, last.fields.get("commit"), "next"):
            start_task_agent(build, task.id, last.fields.get("agent"), round + 1, at=last.fields.get("commit"))
        return False
    if last.fields.get("agent") != "reviewer":
        start_task_agent(build, task.id, "reviewer", round)
        return False
    if review_verdict(build.change, task.id, round) == "approve":
        if moved_since_review(build, task.id):
            start_task_agent(build, task.id, "reviewer", round + 1)
            return False
        return merge_task(build, task.id)
    if past_cap(build, task.id, round + 1):
        set_task_hold(build, task.id, f"the review of round {round} asks for changes after two reworks", "cap")
        return False
    start_task_agent(build, task.id, IMPLEMENTER_BY_TIER.get(task.tier, ""), round + 1)
    return False


def start_fixup_cycle(build):
    """A new fix-up cycle. Its rounds go on from the last cycle's and count
    against the task fixup's cap, so a done rule that stays red cannot start
    cycles without end."""
    state = build.state("fixup")
    last = state.last_run if state else None
    round = int(last.fields.get("round")) + 1 if last else 1
    if past_cap(build, "fixup", round):
        set_task_hold(build, "fixup", f"a fix-up would start round {round}, past the cap", "cap")
        return
    start_task_agent(build, "fixup", IMPLEMENTER_BY_TIER[build.task("fixup").tier], round)


def after_task_step(build):
    """Once every task is merged, stopped or after a stopped task, and
    nothing is open or held: the done rule, then one integration review
    where the plan has more than one task, again only after a task merged
    since, then fix-up cycles until the done
    rule passes and nothing calls for one, or a stop ends them; then close,
    with what only the log knows."""
    stopped = dict(stopped_tasks(build.tasks, build.entries))
    for task in build.tasks:
        if not build.state(task.id).merged and task.id not in stopped:
            return
    if any(state.open_run or (state.hold and state.task != build.retry) for state in build.states):
        return

    cycle = fixup_cycle(build.change, build.entries)
    if cycle.open:
        # A round inside a cycle: its review says what to change next. Once
        # it merges, the done rule is due again.
        if task_step(build, build.task("fixup")):
            after_task_step(build)
        return
    entries = build.entries
    last_merge = max((index for index, entry in enumerate(entries) if entry.event == "merged"), default=-1)
    last_amendment = max((index for index, entry in enumerate(entries)
                          if entry.event == "gate" and entry.fields.get("gate") == "amendment"), default=-1)
    last_done = max((index for index, entry in enumerate(entries) if entry.event == "done-rule"), default=-1)
    if last_done < max(last_merge, last_amendment, 0):
        # What is already known to be missing is built first, so the done
        # rule and the integration review read the whole change once.
        if cycle.cause:
            start_fixup_cycle(build)
            return
        build.output.append("run done")
        return
    integration = build.state("integration")
    if len(build.tasks) > 1 and not (integration and integration.stopped):
        last = integration.last_run if integration else None
        if last and not integration.returned:
            # A review cut off twice that the cap's yes let go on starts
            # again, counted.
            task_step(build, build.task("integration"))
            return
        if not last or any(entry.event == "merged" and entry.task != "fixup" for entry in entries[entries.index(last):]):
            start_task_agent(build, "integration", "reviewer", int(last.fields.get("round")) + 1 if last else 1)
            return
    if cycle.cause:
        start_fixup_cycle(build)
        return
    build.output.append("close")
    build.output += [f"  not built: {task}, {reason}" for task, reason in stopped.items()
                     if task not in ("fixup", "integration")]
    if "integration" in stopped:
        build.output.append("  skipped: the integration review")
    build.output += [f"  left unanswered: {cause}" for cause in cycle.unanswered]
    build.output.append(f"  done rule: {entries[last_done].fields.get('result')}")


def due_steps(build, again="next"):
    """Every step that is due, for every task with no open run and no hold
    (or whose hold the session's next <task> retries), until a pass takes
    none: a merge can make the tasks after it ready."""
    if not any(entry.event == "gate" and entry.fields.get("gate") == "plan" for entry in build.entries):
        build.output.append("wait: the plan's gate has no yes; no round starts before it")
        build.waiting = True
        return
    differing = unapproved(build.change)
    if differing:
        build.output.append(f"wait: {', '.join(differing)} not as approved; show the user each difference and ask, then log "
                            f"gate gate=amendment, or put the approved copy back, and run {again}")
        build.output += [f"  git diff --no-index {approved_path(build.change, path)} {join(build.change.folder, path)}"
                         for path in differing]
        build.waiting = True
        return
    progress = True
    while progress:
        progress = False
        for task in build.tasks:
            state = build.state(task.id)
            if state.open_run or state.merged or state.stopped:
                continue
            if state.hold and task.id != build.retry:
                continue
            if task_step(build, task):
                progress = True
    after_task_step(build)
    build.retry = None


def run(args):
    resume = "--resume" in args
    named = [argument for argument in args if argument != "--resume"]
    if len(named) > 1 or (resume and named) or any(argument.startswith("-") for argument in named):
        raise Stop("usage: audectra-change next [<task>] or next --resume")
    root = repository_root()
    with engine_lock(root):
        build = Build(open_change(root))
        # A named task's own hold reports it, with the task still running.
        if not named and git_changes(root):
            raise Stop(f"your checkout has uncommitted work; commit it or put it away, then run {' '.join(['next', *args])}", 1)
        if resume:
            for state in [item for item in build.states if item.hold]:
                write_task_hold(build, state.task, state.hold, state.hold_kind)
            # A restart would build to a text the user is about to answer for.
            if not unapproved(build.change):
                restart_cut_off_rounds(build)
        if named:
            close_task_run(build, named[0])
        due_steps(build, "next --resume" if resume else "next")
        for state in build.states:
            # Nothing runs yet for a session that takes the build up.
            if state.open_run and state.task not in build.started and not resume:
                run_fields = state.open_run.fields
                build.output.append(f"running: {run_fields.get('agent')} {state.task} round {run_fields.get('round')}")
        return build.output, 1 if build.waiting else 0
