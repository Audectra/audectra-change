"""Scratch repositories and the engine run as a process, for every test.

The engine is reached through bin/audectra-change, as a session reaches it,
so a test asserts on what a session sees: the output, the exit code and the
files and commits left behind.
"""

import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
LAUNCHER = PLUGIN_ROOT / "bin" / "audectra-change"
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")


def find_bash():
    """Git Bash on Windows, found beside git.exe: the bash on the Windows
    PATH can be WSL's."""
    if os.name != "nt":
        return shutil.which("bash")
    git = Path(shutil.which("git")).resolve()
    for candidate in (git.parent / "../bin/bash.exe", git.parent / "../../bin/bash.exe"):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeError(f"no Git Bash beside {git}")


BASH = find_bash()


@dataclass
class Result:
    code: int
    stdout: str
    stderr: str

    @property
    def lines(self):
        text = self.stdout.rstrip("\n")
        return text.split("\n") if text else []

    @property
    def message(self):
        """The engine's stop message, without its prefix."""
        first = self.stderr.split("\n", 1)[0]
        return first.removeprefix("audectra-change: ")


def engine_command(*args):
    return [BASH, str(LAUNCHER), *args]


def run_engine(cwd, *args, env=None):
    completed = subprocess.run(
        engine_command(*args), cwd=cwd, capture_output=True, env=env)
    return Result(completed.returncode,
                  completed.stdout.decode("utf-8").replace("\r\n", "\n"),
                  completed.stderr.decode("utf-8").replace("\r\n", "\n"))


def git(root, *args, check=True):
    completed = subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotepath=false", *args],
        capture_output=True)
    out = completed.stdout.decode("utf-8")
    if check and completed.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {completed.stderr.decode('utf-8')}")
    return out


def git_lines(root, *args):
    text = git(root, *args).rstrip("\n")
    return text.split("\n") if text else []


def head_commit(root):
    return git(root, "rev-parse", "HEAD").strip()


def write_file(root, path, text):
    full = Path(root) / path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_bytes(text.encode("utf-8"))
    return full


def read_file(root, path):
    return (Path(root) / path).read_bytes().decode("utf-8")


def update_file(root, path, pattern, replacement):
    """Replaces a pattern and fails when it is not there, so a test cannot
    pass on an edit that changed nothing."""
    text = read_file(root, path)
    if not re.search(pattern, text):
        raise AssertionError(f"no '{pattern}' in {path}")
    write_file(root, path, re.sub(pattern, lambda _: replacement, text))


def commit_all(root, message="test"):
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", message)


@dataclass
class LogEntry:
    time: str
    event: str
    task: str
    fields: dict


FREE_TEXT_KEYS = ("what", "why")


def parse_log_line(line):
    """A log line as the engine writes it: the free-text field comes last
    and runs to the end of the line."""
    parts = line.split(" | ", 3)
    if len(parts) < 3:
        return None
    fields = {}
    rest = parts[3] if len(parts) == 4 else ""
    while (match := re.match(r"^([a-z][a-z0-9-]*)=(.*)$", rest)):
        key, value = match.group(1), match.group(2)
        if key in FREE_TEXT_KEYS:
            fields[key] = value
            break
        value, _, rest = value.partition(" ")
        fields[key] = value
    return LogEntry(parts[0], parts[1], parts[2], fields)


def read_log(folder):
    path = Path(folder) / "log.md"
    if not path.is_file():
        return []
    text = path.read_bytes().decode("utf-8").rstrip("\r\n")
    return [entry for line in text.split("\n") if (entry := parse_log_line(line.rstrip("\r")))]


def append_log(folder, *lines):
    """Appends lines to a change's log as next or done would, and commits
    them."""
    with open(Path(folder) / "log.md", "ab") as log:
        log.write("".join(f"2026-12-08T10:00:00Z | {line}\n" for line in lines).encode("utf-8"))
    commit_all(git(folder, "rev-parse", "--show-toplevel").strip(), "log")


def _remove_readonly(function, path, _):
    os.chmod(path, stat.S_IWRITE)
    function(path)


def remove_tree(path):
    """Git writes its objects read-only, which a plain removal cannot
    delete on Windows."""
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_remove_readonly)
    else:
        shutil.rmtree(path, onerror=_remove_readonly)


def new_repository(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.name", "Test")
    git(path, "config", "user.email", "test@example.invalid")
    git(path, "config", "commit.gpgsign", "false")
    git(path, "commit", "-q", "--allow-empty", "-m", "init")
    return path


@dataclass
class Change:
    root: Path
    name: str
    folder: Path

    @property
    def path(self):
        return self.folder.relative_to(self.root).as_posix()


CHANGE_MD = """---
kind: feature
work-item:
---

# Export the report

## Goal

Readers export the report as CSV.
Its size is part of the export.

## Target design

One exporter beside the report.

## Gaps

none

## Views

none

## Statements

| Slug | Behaviour | Checked by |
|---|---|---|
| export-csv | The report exports as CSV. | a test of the exporter |
| export-size | The export names its size. | a test of the size line |

## Decisions

none

## Critic's findings

none
"""


def plan_md(done_rule):
    return "\n".join([
        "# Plan", "", "## Done rule", "", "| Step | Command |", "|---|---|",
        *done_rule, "",
        "## Facts", "", "| Fact | Evidence |", "|---|---|",
        "| The exporter writes UTF-8. | src/csv.ps1:1 |", "| Excel opens it. | unverified |", "",
        "## Review skills", "", "none", "", "## Tasks", "", "- csv", "- size", "",
    ])


class RepositoryCase(unittest.TestCase):
    """A fresh repository per test, the engine run in it."""

    def setUp(self):
        self.scratch = Path(tempfile.mkdtemp(prefix="audectra-change-"))
        self.repository = new_repository(self.scratch / "repository")

    def tearDown(self):
        remove_tree(self.scratch)

    def engine(self, *args, cwd=None, env=None):
        return run_engine(cwd or self.repository, *args, env=env)

    def engine_ok(self, *args):
        """A call the test arranges with, which must succeed."""
        result = self.engine(*args)
        if result.code:
            raise AssertionError(f"audectra-change {' '.join(args)} exited {result.code}: {result.stderr}")
        return result

    def change_folder(self, name="export"):
        return self.repository / "docs" / "changes" / f"{TODAY}-{name}"

    def new_change(self, name="export", done_rule=("| check | exit 0 |",)):
        """A feature change with two tasks, csv and then size, opened and
        committed on its branch: where digest, done and next start from."""
        self.engine_ok("log", "opened", f"name={name}")
        folder = self.change_folder(name)
        write_file(folder, "change.md", CHANGE_MD)
        write_file(folder, "plan.md", plan_md(list(done_rule)))
        write_file(folder, "tasks/csv/task.md",
                   "---\ntier: standard\nafter: []\nstatements: [export-csv]\nfiles: [src/csv.ps1]\nretires: []\n---\n")
        write_file(folder, "tasks/size/task.md",
                   "---\ntier: high\nafter: [csv]\nstatements: [export-size]\nfiles: [src/size.ps1]\nretires: []\n---\n")
        commit_all(self.repository, "shape and plan")
        return Change(self.repository, name, folder)

    def events(self, change):
        return [f"{entry.event} {entry.task}" for entry in read_log(change.folder)]

    def implement(self, change, task, content=None):
        """What an implementer leaves: its work and a handoff, committed on
        the task branch in the task's worktree."""
        worktree = change.root / ".worktrees" / task
        write_file(worktree, f"src/{task}.ps1", f"{content or '# ' + task}\n")
        write_file(worktree, f"{change.path}/tasks/{task}/handoff.md", "\n".join([
            "# Handoff", "", "## Changed files", "", f"- src/{task}.ps1", "", "## Proofs", "",
            "pwsh tests: 3 passed", "", "## Statements", "", f"built what tasks/{task}/task.md names", "",
            "## Deviations", "", "none", "", "## Could not settle", "", "none", "",
        ]))
        commit_all(worktree, f"work on {task}")

    def review(self, change, task, round=1, verdict="approve"):
        """What a reviewer leaves: its review, uncommitted, in the worktree's
        change folder; a verdict of changes carries one major finding."""
        worktree = change.root / ".worktrees" / task
        commit = head_commit(worktree)
        if verdict == "changes":
            findings = ["| Severity | Where | Finding | Satisfied when |", "|---|---|---|---|",
                        f"| major | src/{task}.ps1:1 | It does nothing. | it exports |"]
        else:
            findings = ["none"]
        write_file(worktree, f"{change.path}/tasks/{task}/review-{round}.md", "\n".join([
            "---", f"verdict: {verdict}", f"reviewed: {commit}", "---", "", "# Review", "", "## Ran", "",
            "pwsh tests: 3 passed", "", "## Findings", "", *findings, "", "## For the user", "", "none", "",
        ]))
