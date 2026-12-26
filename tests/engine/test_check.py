import re
import shutil
import uuid

from helpers import PLUGIN_ROOT, SPEC_MD, RepositoryCase, update_file, write_file

# A valid change, planned and built: each case of check makes one slip on a
# copy of it.
SAMPLE = {
    "spec.md": SPEC_MD,
    "plan.md": """# Plan

## Done rule

| Step | Command |
|---|---|
| setup | dotnet restore |
| check | dotnet test |

## Review skills

none

## Expected runs

standard 1, high 1, reviewer 3

## Tasks

- csv
- size
""",
    "tasks/csv/task.md": """---
tier: standard
after: []
statements: [1]
files: [src/Exporter.cs, tests/ExporterTests.cs]
retires: []
---

# csv

Rows keep the order the report shows.
""",
    "tasks/size/task.md": """---
tier: high
after: [csv]
statements: [2]
files: [./src/Exporter.cs]
retires: []
---

# size
""",
    "tasks/csv/handoff-1.md": """# Handoff

## Commit message

feat: export the report

## Changed files

- src/Exporter.cs

## Proofs

`dotnet test`: 12 passed.

## Statements

1: built and tested.

## Deviations

none

## Could not settle

none
""",
    "tasks/csv/review-1.md": """---
verdict: approve
reviewed: 0123abc
---

# Review

## Ran

`dotnet test`: 12 passed.

## Findings

| Severity | Where | Finding | Satisfied when |
|---|---|---|---|
| minor | src/Exporter.cs:3 | A name reads oddly. | it is renamed |

## For the user

none
""",
}


class SampleCase(RepositoryCase):

    def write_sample(self, name=None):
        folder = self.repository / ".audectra" / "changes" / (name or uuid.uuid4().hex)
        for path, text in SAMPLE.items():
            write_file(folder, path, text)
        return folder

    def shown(self, folder, path):
        return f".audectra/changes/{folder.name}/{path}"


class CheckTests(SampleCase):

    def set_one_task(self, change):
        """Leaves the plan one task, csv, which carries both statements."""
        update_file(change, "plan.md", r"- size\n", "")
        shutil.rmtree(change / "tasks" / "size")
        update_file(change, "tasks/csv/task.md", r"statements: \[1\]", "statements: [1, 2]")

    def crlf_records(self, change):
        for file in change.rglob("*"):
            if file.is_file():
                update_file(change, file.relative_to(change).as_posix(), r"\n", "\r\n")

    def test_check_reports_it(self):
        cases = [
            ("missing_heading", "spec.md", "no '## Design' section",
             lambda c: update_file(c, "spec.md", r"## Design\n", "")),
            ("no_base", "spec.md", "no base",
             lambda c: update_file(c, "spec.md", r"base: main 0123abc\n", "")),
            ("statements_header_changed", "spec.md", "header is not | # | Behaviour | Checked by |",
             lambda c: update_file(c, "spec.md", r"\| Behaviour \|", "| Behavior |")),
            ("no_statement", "spec.md", "there is no statement",
             lambda c: update_file(c, "spec.md", r"\| [12] \|.*\n", "")),
            ("statement_without_a_number", "spec.md", "statement 'export' is not a number",
             lambda c: update_file(c, "spec.md", r"\| 1 \|", "| export |")),
            ("statement_twice", "spec.md", "statement 1 is there twice",
             lambda c: update_file(c, "spec.md", r"\| 2 \|", "| 1 |")),
            ("statement_not_checked", "spec.md", "statement 2 has no way it is checked",
             lambda c: update_file(c, "spec.md", r"\| a test of the size line \|", "|  |")),
            ("spec_broken_under_plan", "plan.md", "spec.md fails its own check",
             lambda c: update_file(c, "spec.md", r"\| # \|", "| Id |")),
            ("unescaped_pipe_in_cell", "plan.md", "the row has 3 cells and the header 2",
             lambda c: update_file(c, "plan.md", r"\| check \| dotnet test \|", "| check | dotnet test | tee out.txt |")),
            ("severity_column_renamed", "tasks/csv/review-1.md",
             "header is not | Severity | Where | Finding | Satisfied when |",
             lambda c: update_file(c, "tasks/csv/review-1.md", r"\| Severity \|", "| Level |")),
            ("no_check_command", "plan.md", "the done rule has no check command",
             lambda c: update_file(c, "plan.md", r"\| check \| dotnet test \|", "| setup | dotnet build |")),
            ("command_in_code_span", "plan.md", "the command holds a backtick, which bash reads as a command to run; write it plain",
             lambda c: update_file(c, "plan.md", r"\| check \| dotnet test \|", "| check | `dotnet test` |")),
            ("unknown_step", "plan.md", "step 'verify' is neither setup nor check",
             lambda c: update_file(c, "plan.md", r"\| setup \|", "| verify |")),
            ("review_skills_empty", "plan.md", "'Review skills' is empty",
             lambda c: update_file(c, "plan.md", r"## Review skills\n\nnone\n", "## Review skills\n\n")),
            ("listed_task_without_file", "plan.md", "task 'docs' has no tasks/docs/task.md",
             lambda c: update_file(c, "plan.md", r"- size\n", "- size\n- docs\n")),
            ("unlisted_task_folder", "plan.md", "tasks/stray/ is neither listed nor reserved",
             lambda c: write_file(c, "tasks/stray/task.md", "---\ntier: standard\nfiles: [a]\n---\n")),
            ("statement_carried_by_no_task", "plan.md", "statement 2 is carried by no task",
             lambda c: update_file(c, "tasks/size/task.md", r"statements: \[2\]", "statements: []")),
            ("task_names_unknown_statement", "plan.md", "task 'csv' names statement 7, which spec.md lacks",
             lambda c: update_file(c, "tasks/csv/task.md", r"statements: \[1\]", "statements: [1, 7]")),
            ("after_unknown_task", "plan.md", "task 'size' waits for 'docs', which is not a task of the plan",
             lambda c: update_file(c, "tasks/size/task.md", r"after: \[csv\]", "after: [csv, docs]")),
            ("after_cycle", "plan.md", "task 'csv' waits for itself through after",
             lambda c: update_file(c, "tasks/csv/task.md", r"after: \[\]", "after: [size]")),
            ("together_tasks_share_file", "plan.md",
             "tasks 'csv' and 'size' can run together and both name 'src/Exporter.cs'",
             lambda c: update_file(c, "tasks/size/task.md", r"after: \[csv\]", "after: []")),
            ("no_tier", "tasks/csv/task.md", "no tier",
             lambda c: update_file(c, "tasks/csv/task.md", r"tier: standard\n", "")),
            ("unknown_tier", "tasks/csv/task.md", "unknown tier 'low'",
             lambda c: update_file(c, "tasks/csv/task.md", "tier: standard", "tier: low")),
            ("no_files", "tasks/csv/task.md", "no files",
             lambda c: update_file(c, "tasks/csv/task.md", r"files: \[.*\]", "files: []")),
            ("handoff_section_missing", "tasks/csv/handoff-1.md", "no '## Deviations' section",
             lambda c: update_file(c, "tasks/csv/handoff-1.md", r"## Deviations\n\nnone\n\n", "")),
            ("handoff_section_empty", "tasks/csv/handoff-1.md", "'Proofs' is empty; write none",
             lambda c: update_file(c, "tasks/csv/handoff-1.md", r"`dotnet test`: 12 passed\.\n", "")),
            ("handoff_without_commit_message", "tasks/csv/handoff-1.md", "the task's commit needs a message",
             lambda c: update_file(c, "tasks/csv/handoff-1.md", "feat: export the report", "none")),
            ("no_verdict", "tasks/csv/review-1.md", "no verdict",
             lambda c: update_file(c, "tasks/csv/review-1.md", r"verdict: approve\n", "")),
            ("reviewed_is_no_commit", "tasks/csv/review-1.md", "reviewed 'HEAD' is not a commit",
             lambda c: update_file(c, "tasks/csv/review-1.md", "reviewed: 0123abc", "reviewed: HEAD")),
            ("review_section_missing", "tasks/csv/review-1.md", "no '## For the user' section",
             lambda c: update_file(c, "tasks/csv/review-1.md", r"## For the user\n", "")),
            ("changes_with_only_minor", "tasks/csv/review-1.md",
             "the verdict is changes, and no finding is a blocker or a major",
             lambda c: update_file(c, "tasks/csv/review-1.md", "verdict: approve", "verdict: changes")),
            ("unknown_severity", "tasks/csv/review-1.md", "unknown severity 'nit'",
             lambda c: update_file(c, "tasks/csv/review-1.md", r"\| minor \|", "| nit |")),
        ]
        for condition, file, expected, mutate in cases:
            with self.subTest(condition):
                # Arrange
                change = self.write_sample()
                mutate(change)

                # Act
                result = self.engine("check", str(change / file))

                # Assert
                self.assertEqual(result.code, 1)
                self.assertIn(expected, result.stdout)

    def test_check_passes(self):
        def changes_with_major(c):
            update_file(c, "tasks/csv/review-1.md", "verdict: approve", "verdict: changes")
            update_file(c, "tasks/csv/review-1.md", r"\| minor \|", "| major |")

        cases = [
            ("valid_spec", "spec.md", lambda c: None),
            ("valid_plan", "plan.md", lambda c: None),
            ("valid_task", "tasks/size/task.md", lambda c: None),
            ("valid_handoff", "tasks/csv/handoff-1.md", lambda c: None),
            ("valid_review", "tasks/csv/review-1.md", lambda c: None),
            ("reserved_task_folders", "plan.md",
             lambda c: (write_file(c, "tasks/integration/review-1.md", ""), write_file(c, "tasks/fixup/handoff-1.md", ""))),
            ("changes_with_major", "tasks/csv/review-1.md", changes_with_major),
            ("crlf_records", "plan.md", self.crlf_records),
        ]
        for condition, file, mutate in cases:
            with self.subTest(condition):
                # Arrange
                change = self.write_sample()
                mutate(change)

                # Act
                result = self.engine("check", str(change / file))

                # Assert
                self.assertEqual(result.lines, [f"{self.shown(change, file)}: 0 errors"])
                self.assertEqual(result.code, 0)

    def test_check_record_with_errors_prints_file_line_and_count(self):
        # Arrange
        change = self.write_sample("line and count")
        update_file(change, "tasks/csv/task.md", "tier: standard", "tier: low")
        update_file(change, "tasks/csv/task.md", r"files: \[.*\]", "files: []")

        # Act
        result = self.engine("check", "csv/task.md", cwd=change / "tasks")

        # Assert
        self.assertEqual(result.lines, [
            ".audectra/changes/line and count/tasks/csv/task.md:2: unknown tier 'low'; a tier is standard or high",
            ".audectra/changes/line and count/tasks/csv/task.md:5: no files",
            ".audectra/changes/line and count/tasks/csv/task.md: 2 errors",
        ])

    def test_check_stops_with_usage_error(self):
        cases = [
            ("file_without_a_shape", ".audectra/changes/sample/log.md", "not a record with a shape"),
            ("file_outside_change", ".git/HEAD", "not a record with a shape"),
            ("missing_file", ".audectra/changes/sample/nosuch.md", "no such file"),
        ]
        write_file(self.write_sample("sample"), "log.md", "")
        for condition, file, expected in cases:
            with self.subTest(condition):
                # Arrange
                path = self.repository / file

                # Act
                result = self.engine("check", str(path))

                # Assert
                self.assertRegex(result.message, expected)
                self.assertEqual(result.code, 2)


# How the engine reads a record, shown through what check reports on one
# that holds the case.
class ReadRecordTests(SampleCase):

    def test_read_record_frontmatter_reads_values_and_one_line_lists(self):
        cases = [
            ("value_and_empty_list",
             "---\nwork-item:\ntier: low\nafter: [a, b]\nfiles: []\nretires: []\n---\n",
             [":3: unknown tier 'low'; a tier is standard or high", ":5: no files", ": 2 errors"]),
            ("empty_value_and_list",
             "---\nwork-item:\ntier:\nfiles: [a, b]\n---\n",
             [":1: no tier", ": 1 error"]),
        ]
        for condition, text, expected in cases:
            with self.subTest(condition):
                # Arrange
                change = self.write_sample()
                write_file(change, "tasks/csv/task.md", text)

                # Act
                result = self.engine("check", str(change / "tasks/csv/task.md"))

                # Assert
                shown = self.shown(change, "tasks/csv/task.md")
                self.assertEqual(result.lines, [shown + line for line in expected])

    def test_read_record_sections_keep_heading_and_line(self):
        # Arrange
        change = self.write_sample()
        write_file(change, "tasks/csv/handoff-1.md",
                   "# Handoff\n\n## Commit message\n\nfeat: a\n\n## Changed files\n\n- src/Exporter.cs\n\n## Proofs\n\n## Statements\n\nbuilt\n\n"
                   "## Deviations\n\nnone\n\n## Could not settle\n\nnone\n")

        # Act
        result = self.engine("check", str(change / "tasks/csv/handoff-1.md"))

        # Assert
        shown = self.shown(change, "tasks/csv/handoff-1.md")
        self.assertEqual(result.lines, [f"{shown}:11: 'Proofs' is empty; write none", f"{shown}: 1 error"])

    def test_read_record_heading_in_fence_is_no_section(self):
        # Arrange
        change = self.write_sample()
        write_file(change, "tasks/csv/handoff-1.md",
                   "# Handoff\n\n## Commit message\n\nfeat: a\n\n## Changed files\n\n- src/Exporter.cs\n\n## Proofs\n\n```text\n## Deviations\n```\n\n"
                   "## Statements\n\nbuilt\n\n## Could not settle\n\nnone\n")

        # Act
        result = self.engine("check", str(change / "tasks/csv/handoff-1.md"))

        # Assert
        shown = self.shown(change, "tasks/csv/handoff-1.md")
        self.assertEqual(result.lines, [f"{shown}: no '## Deviations' section", f"{shown}: 1 error"])

    def test_read_record_crlf_bom_and_non_ascii_reads_as_lf(self):
        # Arrange
        change = self.write_sample()
        text = SPEC_MD.replace("Its size is part", "Größe ist Teil").replace("| 2 | The", "| größe | The")
        (change / "spec.md").write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"))

        # Act
        result = self.engine("check", str(change / "spec.md"))

        # Assert
        shown = self.shown(change, "spec.md")
        self.assertEqual(result.lines, [f"{shown}:29: statement 'größe' is not a number", f"{shown}: 1 error"])


class ReadSectionTableTests(SampleCase):

    def test_read_section_table_escaped_pipe_stays_in_its_cell(self):
        # Arrange
        change = self.write_sample()
        update_file(change, "spec.md", r"\| 1 \|", r"| 1\|2 |")

        # Act
        result = self.engine("check", str(change / "spec.md"))

        # Assert
        shown = self.shown(change, "spec.md")
        self.assertEqual(result.lines, [f"{shown}:28: statement '1|2' is not a number", f"{shown}: 1 error"])


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise AssertionError(f"'{old}' occurs {text.count(old)} times, not once")
    return text.replace(old, new)


# Each template, filled in: where it goes in a change folder, and what fills
# it.
TEMPLATE_FILLS = {
    "spec.md": ("spec.md", [
        ("base:\n", "base: main 0123abc\n"),
        ("|---|---|---|\n", "|---|---|---|\n| 1 | The report exports as CSV. | a test |\n| 2 | It names its size. | a test |\n"),
    ]),
    "handoff.md": ("tasks/csv/handoff-1.md", [
        ("## Commit message\n", "## Commit message\n\nfeat: export the report\n"),
        ("## Changed files\n", "## Changed files\n\n- src/Exporter.cs\n"),
        ("## Proofs\n", "## Proofs\n\ndotnet test: 12 passed.\n"),
        ("## Statements\n", "## Statements\n\n1: built.\n"),
    ]),
    "plan.md": ("plan.md", [
        ("| Step | Command |\n|---|---|\n", "| Step | Command |\n|---|---|\n| check | dotnet test |\n"),
        ("- <task id>", "- csv\n- size"),
    ]),
    "review.md": ("tasks/csv/review-1.md", [
        ("verdict:\n", "verdict: approve\n"),
        ("reviewed:\n", "reviewed: 0123abc\n"),
        ("## Ran\n", "## Ran\n\ndotnet test: 12 passed.\n"),
    ]),
    "task.md": ("tasks/size/task.md", [
        ("statements: []", "statements: [2]"),
        ("files: []", "files: [src/Exporter.cs]"),
        ("# <task id>", "# size"),
    ]),
}

# The engine does not read it: only the session and the user do.
UNCHECKED_TEMPLATES = ("result.md",)


class TemplateTests(SampleCase):

    def templates(self):
        return sorted(path.name for path in (PLUGIN_ROOT / "templates").glob("*.md")
                      if path.name not in UNCHECKED_TEMPLATES)

    def filled(self, name):
        """The template filled in, placed in a sample change; its record's
        path."""
        record, fills = TEMPLATE_FILLS[name]
        text = (PLUGIN_ROOT / "templates" / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
        for old, new in fills:
            text = replace_once(text, old, new)
        change = self.write_sample()
        return write_file(change, record, text)

    def template_tables(self, name):
        """Each table header line of a template."""
        text = (PLUGIN_ROOT / "templates" / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
        return re.findall(r"^(\|[^\n]*\|)\n\|[\s:|-]+\n", text, re.MULTILINE)

    def test_template_filled_in_passes(self):
        for name in self.templates():
            with self.subTest(name):
                # Arrange
                path = self.filled(name)

                # Act
                result = self.engine("check", str(path))

                # Assert
                self.assertEqual(result.lines, [f"{path.relative_to(self.repository).as_posix()}: 0 errors"])
                self.assertEqual(result.code, 0)

    # A template table that does not parse would let check skip the shape
    # it owns without a word: a record whose header differs must be told
    # the template's.
    def test_template_parses_every_table(self):
        cases = [(name, header) for name in self.templates() for header in self.template_tables(name)]
        for name, header in cases:
            with self.subTest(f"{name} {header}"):
                # Arrange
                path = self.filled(name)
                text = replace_once(path.read_bytes().decode("utf-8"), header + "\n", "| Renamed" + header + "\n")
                path.write_bytes(text.encode("utf-8"))

                # Act
                result = self.engine("check", str(path))

                # Assert
                self.assertIn(f"the table's header is not {header}", result.stdout)
                self.assertEqual(result.code, 1)
