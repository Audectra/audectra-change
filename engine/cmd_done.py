"""done: the plan's done rule in a fresh worktree of the change branch's
tip, the setup commands first, then the checks, each in bash. The user's
checkout is in AUDECTRA_CHANGE_CHECKOUT, so a setup command can copy what
is untracked there. The one long call: only its log write takes the lock."""

import os
import shutil
import subprocess
import tempfile

from core import Stop, join
from git import run_git
from lock import engine_lock
from log import add_log_entry
from plan import done_steps
from repository import Change, open_change, repository_root
from worktree import add_worktree_exclude, remove_worktree


def find_bash():
    """Git Bash on Windows, found beside git.exe, never a bare bash: Windows
    finds WSL's first, which would run the rule in Linux against a checkout
    under /mnt/c."""
    if os.name != "nt":
        return shutil.which("bash")
    git = shutil.which("git")
    if not git:
        return None
    directory = os.path.dirname(os.path.realpath(git))
    for candidate in (join(directory, "../bin/bash.exe"), join(directory, "../../bin/bash.exe")):
        if os.path.isfile(candidate):
            return candidate
    return None


def run_step(bash, directory, command, checkout):
    # The command goes in a file, so no layer of quoting between here and
    # bash can change it.
    handle, script = tempfile.mkstemp(suffix=".sh", prefix="audectra-change-")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(f"{command}\n".encode("utf-8"))
        completed = subprocess.run([bash, script], cwd=directory, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   env={**os.environ, "AUDECTRA_CHANGE_CHECKOUT": checkout})
    finally:
        os.remove(script)
    text = completed.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n").rstrip("\n")
    return completed.returncode, text.split("\n") if text else []


def run(args):
    if args:
        raise Stop("usage: audectra-change done")
    root = repository_root()
    change = open_change(root)
    bash = find_bash()
    if not bash:
        raise Stop("the done rule runs in bash, and there is none; on Windows the plugin needs "
                   "Git for Windows with its bash beside git.exe")

    add_worktree_exclude(root)
    path = join(root, ".worktrees/done")
    left = remove_worktree(root, path)
    if left:
        raise Stop(f"the done rule's worktree {left} is left from an earlier run and cannot be removed; "
                   "close what holds a file in it, then run done again", 1)
    made = run_git(root, "worktree", "add", "-q", "--detach", path, f"refs/heads/{change.name}")
    if made.code:
        raise Stop(f"cannot make the worktree {path}: {' '.join(made.error)}", 1)

    output = []
    fields = {}
    passed = True
    try:
        # The approved rule: plan.md as committed on the change branch, not
        # as the checkout holds it now.
        committed = Change(path, change.name, join(path, change.path))
        for step in done_steps(committed):
            code, lines = run_step(bash, path, step.command, root)
            fields[step.key] = code
            output.append(f"{step.key}: {step.command}: exit {code}")
            if code:
                passed = False
                output += [f"  {line}" for line in lines[-40:]]
                # The checks mean nothing on a setup that failed.
                if step.step == "setup":
                    break
        line = {"result": "passed" if passed else "failed", **fields}
        with engine_lock(root):
            add_log_entry(change, "done-rule", fields=line)
    finally:
        left = remove_worktree(root, path)
        if left:
            output.append(f"the worktree {left} cannot be removed and is left")
    output.append(f"done rule: {line['result']}")
    return output, 0 if passed else 1
