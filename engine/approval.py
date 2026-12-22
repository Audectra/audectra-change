"""What the user approved: copies made at a gate's yes, spec.md's as
approved.md beside it, plan.md's and each task.md's under approved/ at the
same path. The engine and its briefs read only the copies, so an edit in
progress reaches no round before its own yes."""

import os
import shutil

from core import join


def approved_folder(change):
    return join(change.folder, "approved")


def approved_path(change, relative):
    return join(change.folder, "approved.md") if relative == "spec.md" else join(approved_folder(change), relative)


def _records_in(folder):
    tasks = join(folder, "tasks")
    names = sorted(os.listdir(tasks)) if os.path.isdir(tasks) else []
    paths = ["plan.md", *(f"tasks/{name}/task.md" for name in names)]
    return [path for path in paths if os.path.isfile(join(folder, path))]


def _read(path):
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as file:
        return file.read()


def unapproved(change):
    """The records that differ from their approved copy, one added or
    removed since included."""
    paths = ["spec.md", *dict.fromkeys(_records_in(change.folder) + _records_in(approved_folder(change)))]
    return [path for path in paths if _read(join(change.folder, path)) != _read(approved_path(change, path))]


def approve(change):
    for path in unapproved(change):
        source, copy = join(change.folder, path), approved_path(change, path)
        if os.path.isfile(source):
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            shutil.copyfile(source, copy)
        else:
            os.remove(copy)
