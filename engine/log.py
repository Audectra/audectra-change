"""The log of a change, log.md: one line per event, written by the engine
only and committed with each write.
  <time> | <event> | <task id or -> | <key=value ...>
A value holds no space, except a free-text field's, the what of a fix-up
or the why of a hold: it comes last and runs to the end of the line, so
whatever it holds, an '=' included, reads back as written."""

import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import join
from git import check_git, run_git
from repository import change_value
from text import read_lines

FREE_TEXT_KEYS = ("what", "why")
FIELD = re.compile(r"([a-z][a-z0-9-]*)=(.*)")


@dataclass
class LogEntry:
    time: str
    event: str
    task: str
    fields: dict = field(default_factory=dict)


def parse_log_line(line):
    parts = line.split(" | ", 3)
    if len(parts) < 3:
        return None
    fields = {}
    rest = parts[3] if len(parts) == 4 else ""
    while (match := FIELD.fullmatch(rest)):
        key, value = match.group(1), match.group(2)
        if key in FREE_TEXT_KEYS:
            fields[key] = value
            break
        value, _, rest = value.partition(" ")
        fields[key] = value
    return LogEntry(parts[0], parts[1], parts[2], fields)


def read_log(change_folder):
    path = join(change_folder, "log.md")
    if not os.path.isfile(path):
        return []
    return [entry for line in read_lines(path) if (entry := parse_log_line(line))]


def format_log_line(event, task="-", fields=None):
    time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pairs = [f"{key}={'' if value is None else value}" for key, value in (fields or {}).items()]
    if pairs:
        return f"{time} | {event} | {task} | {' '.join(pairs)}"
    return f"{time} | {event} | {task}"


def save_change_files(change, paths, subject):
    """Commits the given files of the change alone, so nothing else the user
    has staged goes into the engine's commit. The subject names the event;
    the work item from change.md, where it names one, is the footer."""
    check_git(change.root, "add", "--", *paths)
    message = ["-m", subject]
    work_item = change_value(change, "work-item")
    if isinstance(work_item, list):
        work_item = ", ".join(work_item)
    if work_item:
        message += ["-m", work_item]
    check_git(change.root, "commit", "-q", *message, "--", *paths)


def add_log_entry(change, event, task="-", fields=None, with_=()):
    """with_ names more files of the change that go into the same commit,
    such as a review next copies in beside its returned line."""
    path = join(change.folder, "log.md")
    line = format_log_line(event, task, fields)
    before = None
    if os.path.isfile(path):
        with open(path, "rb") as file:
            before = file.read()
    with open(path, "ab") as file:
        file.write(f"{line}\n".encode("utf-8"))
    subject = f"docs({change.name}): log {event}" + (f" {task}" if task != "-" else "")
    try:
        save_change_files(change, [path, *with_], subject)
    except BaseException:
        # The line is the engine's own: take it back out, so the log holds
        # only what was committed and a repeated call writes it once.
        run_git(change.root, "reset", "-q", "--", path, *with_)
        if before is not None:
            with open(path, "wb") as file:
                file.write(before)
        else:
            os.remove(path)
        raise
