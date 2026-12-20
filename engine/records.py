"""The records of a change. A record is a markdown file: frontmatter of
`key: value` lines, lists on one line as [a, b]; an optional title; and
level-2 sections. Its shape has one owner, its template in the plugin's
templates/: the headings and table headers a record must have are read from
there, and this code names only the fields and columns it reads."""

import os
import re
from dataclasses import dataclass, field

from core import PLUGIN_ROOT, Stop, join
from repository import KEBAB, change_folder_of
from text import read_lines

FRONTMATTER = re.compile(r"([A-Za-z][\w-]*):[ \t]*(.*?)[ \t]*")
FENCE = re.compile(r"\s*(```|~~~)")
HEADING = re.compile(r"## (.+?)\s*")
TITLE = re.compile(r"# (.+?)\s*")
TABLE_LINE = re.compile(r"\s*\|")
TABLE_RULE = re.compile(r"\s*\|[\s:|-]+")
LIST_ENTRY = re.compile(r"\s*-\s+(\S+)\s*")
UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")


@dataclass
class Entry:
    line: int
    text: str


@dataclass
class Section:
    heading: str
    line: int
    body: list = field(default_factory=list)


@dataclass
class Record:
    path: str
    frontmatter: dict
    frontmatter_line: dict
    title: str
    sections: list


@dataclass
class Row:
    line: int
    cells: list


@dataclass
class Table:
    line: int
    header: list
    rows: list


@dataclass
class RecordError:
    line: int
    message: str


def read_record(path):
    lines = read_lines(path)
    frontmatter = {}
    frontmatter_line = {}
    index = 0
    if lines and lines[0] == "---":
        index = 1
        while index < len(lines) and lines[index] != "---":
            match = FRONTMATTER.fullmatch(lines[index])
            if match:
                key, value = match.group(1), match.group(2)
                listed = re.fullmatch(r"\[(.*)\]", value)
                if listed:
                    value = [item.strip() for item in listed.group(1).split(",") if item.strip()]
                frontmatter[key] = value
                frontmatter_line[key] = index + 1
            index += 1
        index += 1
    title = None
    seen_text = False
    fenced = False
    section = None
    sections = []
    for index in range(index, len(lines)):
        line = lines[index]
        if FENCE.match(line):
            fenced = not fenced
        heading = None if fenced else HEADING.fullmatch(line)
        if heading:
            section = Section(heading.group(1), index + 1)
            sections.append(section)
        elif section:
            section.body.append(Entry(index + 1, line))
        elif not seen_text and line.strip():
            # A title is the first line with text, before any section.
            seen_text = True
            match = TITLE.fullmatch(line)
            if match:
                title = match.group(1)
    return Record(path, frontmatter, frontmatter_line, title, sections)


def read_template(name):
    return read_record(join(PLUGIN_ROOT, "templates", name))


def get_section(record, heading):
    return next((section for section in record.sections if section.heading == heading), None)


def section_content(section):
    """A section's lines that hold text."""
    return [entry for entry in section.body if entry.text.strip()]


def section_none(section):
    content = section_content(section)
    return len(content) == 1 and content[0].text.strip() == "none"


def split_table_row(text):
    inner = text.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|") and not inner.endswith("\\|"):
        inner = inner[:-1]
    return [cell.strip().replace("\\|", "|") for cell in UNESCAPED_PIPE.split(inner)]


def read_section_table(section):
    """The first table in a section: its header, then its rows, each with
    its line. A cell holds a pipe written as \\|."""
    block = []
    for entry in section.body:
        if TABLE_LINE.match(entry.text):
            block.append(entry)
        elif block:
            break
    if len(block) < 2 or not TABLE_RULE.fullmatch(block[1].text):
        return None
    return Table(block[0].line, split_table_row(block[0].text),
                 [Row(entry.line, split_table_row(entry.text)) for entry in block[2:]])


def table_cell(table, row, column):
    # Cells are read only from a table with its template's header, so a
    # missing column is a template that lacks one the code reads.
    index = table.header.index(column)
    return row.cells[index] if index < len(row.cells) else ""


def read_record_table(record, template, heading):
    """A record's table in one section, when its header is its template's:
    cells are read only from such a table, and record_shape_errors reports
    the others."""
    section = get_section(record, heading)
    template_section = get_section(template, heading)
    if not section or not template_section:
        return None
    table = read_section_table(section)
    template_table = read_section_table(template_section)
    if table and template_table and table.header == template_table.header:
        return table
    return None


def frontmatter_list(record, key):
    """A frontmatter value as a list: a one-line list, a single value, or
    none."""
    value = record.frontmatter.get(key)
    values = value if isinstance(value, list) else [value]
    return [item for item in values if item]


def fact_unverified(evidence):
    """A fact's evidence marks it unverified with the template's one token,
    whatever its case and whatever follows it."""
    return re.match(r"\s*unverified\b", evidence, re.IGNORECASE) is not None


def record_shape_errors(record, template):
    """Every heading of the template is in the record; where the template's
    section holds a table, the record's holds one with the same header, or
    none."""
    errors = []
    for template_section in template.sections:
        section = get_section(record, template_section.heading)
        if not section:
            errors.append(RecordError(0, f"no '## {template_section.heading}' section"))
            continue
        template_table = read_section_table(template_section)
        if not template_table or section_none(section):
            continue
        table = read_section_table(section)
        expected = "| " + " | ".join(template_table.header) + " |"
        if not table:
            errors.append(RecordError(section.line, f"'{section.heading}' holds neither the table {expected} nor none"))
        elif table.header != template_table.header:
            errors.append(RecordError(table.line, f"the table's header is not {expected}"))
        else:
            # An unescaped pipe splits a cell, and the code would read only
            # the part before it.
            for row in table.rows:
                if len(row.cells) != len(table.header):
                    errors.append(RecordError(
                        row.line, f"the row has {len(row.cells)} cells and the header {len(table.header)}; "
                                  "write a pipe inside a cell as \\|"))
    return errors


def statement_slugs(change):
    kind = change.frontmatter.get("kind")
    if kind not in ("feature", "bug"):
        return []
    table = read_record_table(change, read_template(f"change-{kind}.md"), "Statements")
    return [table_cell(table, row, "Slug") for row in table.rows] if table else []


def change_errors(record):
    kind = record.frontmatter.get("kind")
    if not kind:
        return [RecordError(1, "no kind in the frontmatter; a kind is feature, bug or spike")]
    if kind not in ("feature", "bug", "spike"):
        return [RecordError(record.frontmatter_line.get("kind", 0),
                            f"unknown kind '{kind}'; a kind is feature, bug or spike")]
    template = read_template(f"change-{kind}.md")
    errors = record_shape_errors(record, template)
    if kind == "spike":
        return errors
    section = get_section(record, "Statements")
    if not section:
        return errors
    if not read_section_table(section):
        return errors + [RecordError(section.line, f"a {kind} has its statements in the table")]
    table = read_record_table(record, template, "Statements")
    if not table:
        return errors
    seen = set()
    for row in table.rows:
        slug = table_cell(table, row, "Slug")
        if not KEBAB.fullmatch(slug):
            errors.append(RecordError(row.line, f"slug '{slug}' is not lowercase-kebab"))
        elif slug in seen:
            errors.append(RecordError(row.line, f"slug '{slug}' is not unique"))
        else:
            seen.add(slug)
        if not table_cell(table, row, "Checked by"):
            errors.append(RecordError(row.line, f"statement '{slug}' has no way it is checked"))
    return errors


def plan_task_entries(section):
    """The lines of a plan's Tasks section, one '- <id>' each; the id is
    None on a line of another form."""
    result = []
    for entry in section_content(section):
        match = LIST_ENTRY.fullmatch(entry.text)
        result.append((entry.line, match.group(1) if match else None))
    return result


def plan_task_ids(change_folder):
    path = join(change_folder, "plan.md")
    if not os.path.isfile(path):
        return []
    section = get_section(read_record(path), "Tasks")
    return [task for _, task in plan_task_entries(section) if task] if section else []


def _normal_file(path):
    path = path.replace("\\", "/")
    return path[2:] if path.startswith("./") else path


def plan_errors(record, change_folder):
    from log import read_log
    template = read_template("plan.md")
    errors = record_shape_errors(record, template)

    done_rule = get_section(record, "Done rule")
    table = read_record_table(record, template, "Done rule")
    # A table with another header is reported by its shape, not again here.
    if done_rule and (table or not read_section_table(done_rule)):
        checks = 0
        for row in table.rows if table else []:
            step = table_cell(table, row, "Step")
            if step not in ("setup", "check"):
                errors.append(RecordError(row.line, f"step '{step}' is neither setup nor check"))
            if step == "check":
                checks += 1
            command = table_cell(table, row, "Command")
            if not command:
                errors.append(RecordError(row.line, "the step has no command"))
            elif "`" in command:
                errors.append(RecordError(
                    row.line, "the command holds a backtick, which bash reads as a command to run; write it plain"))
        if not checks:
            errors.append(RecordError(done_rule.line, "the done rule has no check command"))

    table = read_record_table(record, template, "Facts")
    for row in table.rows if table else []:
        if not table_cell(table, row, "Evidence"):
            errors.append(RecordError(row.line, "the fact has no evidence; write unverified where there is none"))

    review_skills = get_section(record, "Review skills")
    if review_skills and not section_content(review_skills):
        errors.append(RecordError(review_skills.line, "'Review skills' is empty; list them or write none"))

    tasks_section = get_section(record, "Tasks")
    if not tasks_section:
        return errors
    listed = []
    tasks = {}
    for line, task in plan_task_entries(tasks_section):
        if not task:
            errors.append(RecordError(line, "a task is listed as '- <id>'"))
            continue
        listed.append(task)
        path = join(change_folder, f"tasks/{task}/task.md")
        if not os.path.isfile(path):
            errors.append(RecordError(line, f"task '{task}' has no tasks/{task}/task.md"))
            continue
        tasks[task] = (line, read_record(path))
    if not listed:
        errors.append(RecordError(tasks_section.line, "no task is listed"))

    task_root = join(change_folder, "tasks")
    if os.path.isdir(task_root):
        for name in sorted(os.listdir(task_root)):
            if os.path.isdir(join(task_root, name)) and name not in listed and name not in ("integration", "fixup"):
                errors.append(RecordError(0, f"tasks/{name}/ is neither listed nor reserved"))

    change_path = join(change_folder, "change.md")
    change = read_record(change_path) if os.path.isfile(change_path) else None
    if not change:
        errors.append(RecordError(0, "no change.md beside it"))
    elif change_errors(change):
        errors.append(RecordError(0, "change.md fails its own check, so its statements may be read wrong; check it first"))
    slugs = statement_slugs(change) if change else []
    carried = set()
    for task, (line, task_record) in tasks.items():
        for slug in frontmatter_list(task_record, "statements"):
            if slug not in slugs:
                errors.append(RecordError(line, f"task '{task}' names statement '{slug}', which change.md lacks"))
            carried.add(slug)
    for slug in slugs:
        if slug not in carried:
            errors.append(RecordError(0, f"statement '{slug}' is carried by no task"))

    # What each task waits for, directly and through the tasks it waits for.
    after = {}
    for task, (line, task_record) in tasks.items():
        after[task] = frontmatter_list(task_record, "after")
        for other in after[task]:
            if other not in listed:
                errors.append(RecordError(line, f"task '{task}' waits for '{other}', which is not a task of the plan"))
    waits_for = {}
    for task, (line, _) in tasks.items():
        reached = set()
        pending = list(after[task])
        while pending:
            other = pending.pop()
            if other in reached or other not in after:
                reached.add(other)
                continue
            reached.add(other)
            pending.extend(after[other])
        if task in reached:
            errors.append(RecordError(line, f"task '{task}' waits for itself through after"))
        waits_for[task] = reached

    # Two tasks neither of which waits for the other can run together, and a
    # file both name would conflict at the merge.
    ids = list(tasks)
    for i, first in enumerate(ids):
        for second in ids[i + 1:]:
            if second in waits_for[first] or first in waits_for[second]:
                continue
            first_files = [_normal_file(path) for path in frontmatter_list(tasks[first][1], "files")]
            for path in frontmatter_list(tasks[second][1], "files"):
                path = _normal_file(path)
                if path in first_files:
                    errors.append(RecordError(
                        tasks[second][0],
                        f"tasks '{first}' and '{second}' can run together and both name '{path}'; order them with after"))

    critics = [entry for entry in read_log(change_folder) if entry.event == "run" and entry.fields.get("agent") == "critic"]
    if not critics:
        errors.append(RecordError(0, "the log has no run of the critic"))
    # The critic writes no file: findings the session leaves out of change.md
    # are lost with the session.
    findings = get_section(change, "Critic's findings") if change else None
    if critics and change and not (findings and section_content(findings)):
        errors.append(RecordError(
            0, "the critic has run, and change.md has no '## Critic's findings' with its findings, or none"))
    return errors


def task_errors(record):
    errors = []
    tier = record.frontmatter.get("tier")
    if not tier:
        errors.append(RecordError(1, "no tier"))
    elif tier not in ("standard", "high"):
        errors.append(RecordError(record.frontmatter_line.get("tier", 0),
                                  f"unknown tier '{tier}'; a tier is standard or high"))
    if not frontmatter_list(record, "files"):
        errors.append(RecordError(record.frontmatter_line.get("files") or 1, "no files"))
    return errors


def handoff_errors(record):
    template = read_template("handoff.md")
    errors = record_shape_errors(record, template)
    for template_section in template.sections:
        section = get_section(record, template_section.heading)
        if section and not section_content(section):
            errors.append(RecordError(section.line, f"'{section.heading}' is empty; write none"))
    return errors


def review_errors(record):
    template = read_template("review.md")
    errors = record_shape_errors(record, template)
    verdict = record.frontmatter.get("verdict")
    if not verdict:
        errors.append(RecordError(1, "no verdict"))
    elif verdict not in ("approve", "changes"):
        errors.append(RecordError(record.frontmatter_line.get("verdict", 0),
                                  f"unknown verdict '{verdict}'; a verdict is approve or changes"))
    reviewed = record.frontmatter.get("reviewed")
    if not reviewed:
        errors.append(RecordError(1, "no reviewed commit"))
    elif not isinstance(reviewed, str) or not re.fullmatch(r"[0-9a-f]{7,40}", reviewed):
        errors.append(RecordError(record.frontmatter_line.get("reviewed", 0), f"reviewed '{reviewed}' is not a commit"))
    table = read_record_table(record, template, "Findings")
    blocking = 0
    for row in table.rows if table else []:
        severity = table_cell(table, row, "Severity")
        if severity not in ("blocker", "major", "minor"):
            errors.append(RecordError(row.line, f"unknown severity '{severity}'; a severity is blocker, major or minor"))
        elif severity != "minor":
            blocking += 1
    if verdict == "changes" and not blocking:
        errors.append(RecordError(record.frontmatter_line.get("verdict", 0),
                                  "the verdict is changes, and no finding is a blocker or a major"))
    return errors


def close_errors(record, change_folder):
    errors = []
    if not record.title:
        errors.append(RecordError(1, "no title: the first line is '# <title>'"))
    change_path = join(change_folder, "change.md")
    if not os.path.isfile(change_path):
        return errors + [RecordError(0, "no change.md beside it, so its kind is unknown")]
    change = read_record(change_path)
    if change_errors(change):
        errors.append(RecordError(0, "change.md fails its own check, so its statements may be read wrong; check it first"))
    spike = change.frontmatter.get("kind") == "spike"
    errors += record_shape_errors(record, read_template("close-spike.md" if spike else "close.md"))
    if spike:
        return errors
    section = get_section(record, "Statements")
    if not section:
        return errors
    text = "\n".join(entry.text for entry in section.body)
    for slug in statement_slugs(change):
        if not re.search(rf"(?<![a-z0-9-]){re.escape(slug)}(?![a-z0-9-])", text):
            errors.append(RecordError(section.line, f"statement '{slug}' is not named"))
    return errors


RECORD_KINDS = [
    (r"change\.md", "change"),
    (r"plan\.md", "plan"),
    (r"close\.md", "close"),
    (r"log\.md", "log"),
    (r"tasks/[^/]+/task\.md", "task"),
    (r"tasks/[^/]+/handoff\.md", "handoff"),
    (r"tasks/[^/]+/review-[1-9][0-9]*\.md", "review"),
]


def record_kind(change_folder, path):
    """Which record a file is, by its path in its change folder."""
    relative = os.path.relpath(path, change_folder).replace("\\", "/")
    return next((kind for pattern, kind in RECORD_KINDS if re.fullmatch(pattern, relative)), None)


def record_errors(path):
    """The errors of one record, against its template and the rules across
    the records of its change."""
    change_folder = change_folder_of(path)
    kind = record_kind(change_folder, path) if change_folder else None
    if not kind:
        raise Stop(f"not a record of a change under docs/changes/: {path}")
    if kind == "log":
        raise Stop("log.md is written by the engine and has no shape to check")
    record = read_record(path)
    if kind == "change":
        return change_errors(record)
    if kind == "plan":
        return plan_errors(record, change_folder)
    if kind == "task":
        return task_errors(record)
    if kind == "handoff":
        return handoff_errors(record)
    if kind == "review":
        return review_errors(record)
    return close_errors(record, change_folder)
