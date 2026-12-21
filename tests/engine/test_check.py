import re
import shutil
import uuid

from helpers import PLUGIN_ROOT, RepositoryCase, read_file, update_file, write_file

# A valid feature change, planned, built and closed: each case of check
# makes one slip on a copy of it.
SAMPLE = {
    "change.md": """---
kind: feature
work-item:
---

# Export the report

## Goal

Readers can export a report.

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
| export-size | Die Größe steht im Export. | a test of the size line |

## Decisions

none

## Critic's findings

- The size line was unclear; settled in the statements.
""",
    "plan.md": """# Plan

## Done rule

| Step | Command |
|---|---|
| setup | dotnet restore |
| check | dotnet test |

## Facts

| Fact | Evidence |
|---|---|
| The exporter writes UTF-8. | src/Exporter.cs:12 |

## Review skills

none

## Tasks

- csv
- size
""",
    "tasks/csv/task.md": """---
tier: standard
after: []
statements: [export-csv]
files: [src/Exporter.cs, tests/ExporterTests.cs]
retires: []
---

# csv

Rows keep the order the report shows.
""",
    "tasks/size/task.md": """---
tier: high
after: [csv]
statements: [export-size]
files: [./src/Exporter.cs]
retires: []
---

# size
""",
    "tasks/csv/handoff.md": """# Handoff

## Changed files

- src/Exporter.cs

## Proofs

`dotnet test`: 12 passed.

## Statements

export-csv: built and tested.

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
    "close.md": """# Export the report as CSV

## Statements

- export-csv: built, tested by ExporterTests.
- export-size: built.

## Unverified

none

## Your checks

none
""",
    "log.md": """2026-12-08T10:00:00Z | opened | - | name=sample
2026-12-08T10:30:00Z | run | - | agent=critic round=1 commit=0123abc
""",
}

SPIKE_CHANGE = "---\nkind: spike\n---\n\n# Can the exporter stream?\n\n## Goal\n\nKnow.\n\n## Question\n\nCan it?\n"


class SampleCase(RepositoryCase):

    def write_sample(self, name=None):
        folder = self.repository / "docs" / "changes" / (name or uuid.uuid4().hex)
        for path, text in SAMPLE.items():
            write_file(folder, path, text)
        return folder

    def shown(self, folder, path):
        return f"docs/changes/{folder.name}/{path}"


class CheckTests(SampleCase):

    def set_one_task(self, change):
        """Leaves the plan one task, csv, which carries both statements."""
        update_file(change, "plan.md", r"- size\n", "")
        shutil.rmtree(change / "tasks" / "size")
        update_file(change, "tasks/csv/task.md", r"statements: \[export-csv\]", "statements: [export-csv, export-size]")

    def crlf_records(self, change):
        for file in change.rglob("*"):
            if file.is_file():
                update_file(change, file.relative_to(change).as_posix(), r"\n", "\r\n")

    def test_check_reports_it(self):
        cases = [
            ("unknown_kind", "change.md", "unknown kind 'chore'",
             lambda c: update_file(c, "change.md", "kind: feature", "kind: chore")),
            ("no_kind", "change.md", "no kind",
             lambda c: update_file(c, "change.md", r"kind: feature\n", "")),
            ("missing_heading", "change.md", "no '## Gaps' section",
             lambda c: update_file(c, "change.md", r"## Gaps\n", "")),
            ("bug_without_analysis", "change.md", "no '## Analysis' section",
             lambda c: update_file(c, "change.md", "kind: feature", "kind: bug")),
            ("statements_header_changed", "change.md", "header is not | Slug | Behaviour | Checked by |",
             lambda c: update_file(c, "change.md", r"\| Behaviour \|", "| Behavior |")),
            ("read_column_renamed", "change.md", "header is not | Slug | Behaviour | Checked by |",
             lambda c: update_file(c, "change.md", r"\| Checked by \|", "| Check |")),
            ("change_broken_under_plan", "plan.md", "change.md fails its own check",
             lambda c: update_file(c, "change.md", r"\| Slug \|", "| Id |")),
            ("unescaped_pipe_in_cell", "plan.md", "the row has 3 cells and the header 2",
             lambda c: update_file(c, "plan.md", r"\| check \| dotnet test \|", "| check | dotnet test | tee out.txt |")),
            ("severity_column_renamed", "tasks/csv/review-1.md",
             "header is not | Severity | Where | Finding | Satisfied when |",
             lambda c: update_file(c, "tasks/csv/review-1.md", r"\| Severity \|", "| Level |")),
            ("slug_not_kebab", "change.md", "slug 'Export_CSV' is not lowercase-kebab",
             lambda c: update_file(c, "change.md", r"\| export-csv \|", "| Export_CSV |")),
            ("slug_not_unique", "change.md", "slug 'export-csv' is not unique",
             lambda c: update_file(c, "change.md", r"\| export-size \|", "| export-csv |")),
            ("statement_not_checked", "change.md", "statement 'export-size' has no way it is checked",
             lambda c: update_file(c, "change.md", r"\| a test of the size line \|", "|  |")),
            ("no_check_command", "plan.md", "the done rule has no check command",
             lambda c: update_file(c, "plan.md", r"\| check \| dotnet test \|", "| setup | dotnet build |")),
            ("command_in_code_span", "plan.md", "the command holds a backtick, which bash reads as a command to run; write it plain",
             lambda c: update_file(c, "plan.md", r"\| check \| dotnet test \|", "| check | `dotnet test` |")),
            ("unknown_step", "plan.md", "step 'verify' is neither setup nor check",
             lambda c: update_file(c, "plan.md", r"\| setup \|", "| verify |")),
            ("fact_without_evidence", "plan.md", "the fact has no evidence",
             lambda c: update_file(c, "plan.md", r"\| src/Exporter\.cs:12 \|", "| |")),
            ("review_skills_empty", "plan.md", "'Review skills' is empty",
             lambda c: update_file(c, "plan.md", r"## Review skills\n\nnone\n", "## Review skills\n\n")),
            ("listed_task_without_file", "plan.md", "task 'docs' has no tasks/docs/task.md",
             lambda c: update_file(c, "plan.md", r"- size\n", "- size\n- docs\n")),
            ("unlisted_task_folder", "plan.md", "tasks/stray/ is neither listed nor reserved",
             lambda c: write_file(c, "tasks/stray/task.md", "---\ntier: standard\nfiles: [a]\n---\n")),
            ("statement_carried_by_no_task", "plan.md", "statement 'export-size' is carried by no task",
             lambda c: update_file(c, "tasks/size/task.md", r"statements: \[export-size\]", "statements: []")),
            ("task_names_unknown_statement", "plan.md", "task 'csv' names statement 'nosuch', which change.md lacks",
             lambda c: update_file(c, "tasks/csv/task.md", r"statements: \[export-csv\]",
                                   "statements: [export-csv, nosuch]")),
            ("after_unknown_task", "plan.md", "task 'size' waits for 'docs', which is not a task of the plan",
             lambda c: update_file(c, "tasks/size/task.md", r"after: \[csv\]", "after: [csv, docs]")),
            ("after_cycle", "plan.md", "task 'csv' waits for itself through after",
             lambda c: update_file(c, "tasks/csv/task.md", r"after: \[\]", "after: [size]")),
            ("together_tasks_share_file", "plan.md",
             "tasks 'csv' and 'size' can run together and both name 'src/Exporter.cs'",
             lambda c: update_file(c, "tasks/size/task.md", r"after: \[csv\]", "after: []")),
            ("one_task_no_view_without_critic", "plan.md", "the log has no run of the critic",
             lambda c: (self.set_one_task(c), update_file(c, "log.md", r".*\| run \|.*\n", ""))),
            ("critic_findings_missing", "plan.md", "change.md has no '## Critic's findings'",
             lambda c: update_file(c, "change.md", r"\n## Critic's findings\n\n.*\n", "")),
            ("no_tier", "tasks/csv/task.md", "no tier",
             lambda c: update_file(c, "tasks/csv/task.md", r"tier: standard\n", "")),
            ("unknown_tier", "tasks/csv/task.md", "unknown tier 'low'",
             lambda c: update_file(c, "tasks/csv/task.md", "tier: standard", "tier: low")),
            ("no_files", "tasks/csv/task.md", "no files",
             lambda c: update_file(c, "tasks/csv/task.md", r"files: \[.*\]", "files: []")),
            ("handoff_section_missing", "tasks/csv/handoff.md", "no '## Deviations' section",
             lambda c: update_file(c, "tasks/csv/handoff.md", r"## Deviations\n\nnone\n\n", "")),
            ("handoff_section_empty", "tasks/csv/handoff.md", "'Proofs' is empty; write none",
             lambda c: update_file(c, "tasks/csv/handoff.md", r"`dotnet test`: 12 passed\.\n", "")),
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
            ("close_without_title", "close.md", "no title",
             lambda c: update_file(c, "close.md", r"^# .*\n", "")),
            ("close_section_missing", "close.md", "no '## Unverified' section",
             lambda c: update_file(c, "close.md", r"## Unverified\n\nnone\n\n", "")),
            ("close_skips_statement", "close.md", "statement 'export-size' is not named",
             lambda c: update_file(c, "close.md", r"- export-size: built\.\n", "")),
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

        def spike_change_and_close(c):
            write_file(c, "change.md", SPIKE_CHANGE)
            write_file(c, "close.md", "# The exporter can stream\n\n## Answer\n\nYes.\n\n## Evidence\n\nA probe.\n")

        cases = [
            ("valid_change", "change.md", lambda c: None),
            ("valid_plan", "plan.md", lambda c: None),
            ("valid_task", "tasks/size/task.md", lambda c: None),
            ("valid_handoff", "tasks/csv/handoff.md", lambda c: None),
            ("valid_review", "tasks/csv/review-1.md", lambda c: None),
            ("valid_close", "close.md", lambda c: None),
            ("reserved_task_folders", "plan.md",
             lambda c: (write_file(c, "tasks/integration/review-1.md", ""), write_file(c, "tasks/fixup/handoff.md", ""))),
            ("changes_with_major", "tasks/csv/review-1.md", changes_with_major),
            ("spike_change_and_close", "close.md", spike_change_and_close),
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
            "docs/changes/line and count/tasks/csv/task.md:2: unknown tier 'low'; a tier is standard or high",
            "docs/changes/line and count/tasks/csv/task.md:5: no files",
            "docs/changes/line and count/tasks/csv/task.md: 2 errors",
        ])

    def test_check_stops_with_usage_error(self):
        cases = [
            ("log_file", "docs/changes/2026-12-08-sample/log.md", "log.md is written by the engine"),
            ("file_outside_change", ".git/HEAD", "not a record of a change"),
            ("missing_file", "docs/changes/2026-12-08-sample/nosuch.md", "no such file"),
        ]
        self.write_sample("2026-12-08-sample")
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
        write_file(change, "tasks/csv/handoff.md",
                   "# Handoff\n\n## Changed files\n\n- src/Exporter.cs\n\n## Proofs\n\n## Statements\n\nbuilt\n\n"
                   "## Deviations\n\nnone\n\n## Could not settle\n\nnone\n")

        # Act
        result = self.engine("check", str(change / "tasks/csv/handoff.md"))

        # Assert
        shown = self.shown(change, "tasks/csv/handoff.md")
        self.assertEqual(result.lines, [f"{shown}:7: 'Proofs' is empty; write none", f"{shown}: 1 error"])

    def test_read_record_heading_in_fence_is_no_section(self):
        # Arrange
        change = self.write_sample()
        write_file(change, "tasks/csv/handoff.md",
                   "# Handoff\n\n## Changed files\n\n- src/Exporter.cs\n\n## Proofs\n\n```text\n## Deviations\n```\n\n"
                   "## Statements\n\nbuilt\n\n## Could not settle\n\nnone\n")

        # Act
        result = self.engine("check", str(change / "tasks/csv/handoff.md"))

        # Assert
        shown = self.shown(change, "tasks/csv/handoff.md")
        self.assertEqual(result.lines, [f"{shown}: no '## Deviations' section", f"{shown}: 1 error"])

    def test_read_record_text_before_heading_has_no_title(self):
        # Arrange
        change = self.write_sample()
        update_file(change, "close.md", r"^# .*\n", "Some text.\n# Late\n")

        # Act
        result = self.engine("check", str(change / "close.md"))

        # Assert
        shown = self.shown(change, "close.md")
        self.assertEqual(result.lines, [f"{shown}:1: no title: the first line is '# <title>'", f"{shown}: 1 error"])

    def test_read_record_crlf_bom_and_non_ascii_reads_as_lf(self):
        # Arrange
        change = self.write_sample()
        text = ("---\nkind: bug\n---\n\n# Größe im Export\n\n## Goal\n\nÄnderung.\n\n## Analysis\n\nText.\n\n"
                "## Target design\n\nText.\n\n## Gaps\n\nnone\n\n## Views\n\nnone\n\n## Statements\n\n"
                "| Slug | Behaviour | Checked by |\n|---|---|---|\n| größe | Die Größe steht im Export. | ein Test |\n\n"
                "## Decisions\n\nnone\n")
        (change / "change.md").write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"))

        # Act
        result = self.engine("check", str(change / "change.md"))

        # Assert
        shown = self.shown(change, "change.md")
        self.assertEqual(result.lines, [f"{shown}:31: slug 'größe' is not lowercase-kebab", f"{shown}: 1 error"])


class ReadSectionTableTests(SampleCase):

    def test_read_section_table_escaped_pipe_stays_in_its_cell(self):
        # Arrange
        change = self.write_sample()
        update_file(change, "change.md", r"\| export-csv \|", r"| export\|csv |")

        # Act
        result = self.engine("check", str(change / "change.md"))

        # Assert
        shown = self.shown(change, "change.md")
        self.assertEqual(result.lines, [f"{shown}:28: slug 'export|csv' is not lowercase-kebab", f"{shown}: 1 error"])


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise AssertionError(f"'{old}' occurs {text.count(old)} times, not once")
    return text.replace(old, new)


# Each template, filled in: where it goes in a change folder, the change.md
# it is checked beside when not the sample's, and what fills it.
TEMPLATE_FILLS = {
    "change-feature.md": ("change.md", None, [
        ("# <title>", "# Export the report"),
        ("## Goal\n", "## Goal\n\nReaders can export a report.\n"),
        ("## Target design\n", "## Target design\n\nOne exporter beside the report.\n"),
        ("## Gaps\n", "## Gaps\n\nnone\n"),
        ("|---|---|---|\n", "|---|---|---|\n| export-csv | The report exports as CSV. | a test |\n"),
    ]),
    "change-bug.md": ("change.md", None, [
        ("# <title>", "# The export drops a row"),
        ("## Goal\n", "## Goal\n\nThe export holds every row.\n"),
        ("## Analysis\n", "## Analysis\n\nThe last row is cut.\n"),
        ("## Target design\n", "## Target design\n\nThe loop reads every row.\n"),
        ("## Gaps\n", "## Gaps\n\nnone\n"),
        ("|---|---|---|\n", "|---|---|---|\n| every-row | The export holds every row. | a test |\n"),
    ]),
    "change-spike.md": ("change.md", None, [
        ("# <title>", "# Can the exporter stream?"),
        ("## Goal\n", "## Goal\n\nKnow.\n"),
        ("## Question\n", "## Question\n\nCan it?\n"),
    ]),
    "close.md": ("close.md", None, [
        ("# <title>", "# Export the report as CSV"),
        ("## Statements\n", "## Statements\n\n- export-csv: built.\n- export-size: built.\n"),
    ]),
    "close-spike.md": ("close.md", SPIKE_CHANGE, [
        ("# <title>", "# The exporter can stream"),
        ("## Answer\n", "## Answer\n\nYes.\n"),
        ("## Evidence\n", "## Evidence\n\nA probe.\n"),
    ]),
    "handoff.md": ("tasks/csv/handoff.md", None, [
        ("## Changed files\n", "## Changed files\n\n- src/Exporter.cs\n"),
        ("## Proofs\n", "## Proofs\n\ndotnet test: 12 passed.\n"),
        ("## Statements\n", "## Statements\n\nexport-csv: built.\n"),
    ]),
    "plan.md": ("plan.md", None, [
        ("| Step | Command |\n|---|---|\n", "| Step | Command |\n|---|---|\n| check | dotnet test |\n"),
        ("| Fact | Evidence |\n|---|---|\n", "| Fact | Evidence |\n|---|---|\n| It writes UTF-8. | unverified |\n"),
        ("- <task id>", "- csv\n- size"),
    ]),
    "review.md": ("tasks/csv/review-1.md", None, [
        ("verdict:\n", "verdict: approve\n"),
        ("reviewed:\n", "reviewed: 0123abc\n"),
        ("## Ran\n", "## Ran\n\ndotnet test: 12 passed.\n"),
    ]),
    "task.md": ("tasks/size/task.md", None, [
        ("statements: []", "statements: [export-size]"),
        ("files: []", "files: [src/Exporter.cs]"),
        ("# <task id>", "# size"),
    ]),
}

# The engine reads neither: only the session and the agents do.
UNCHECKED_TEMPLATES = ("result.md", "spec.md")

STATEMENTS_TABLE = "| Slug | Behaviour | Checked by |\n|---|---|---|\n"


class TemplateTests(SampleCase):

    def templates(self):
        return sorted(path.name for path in (PLUGIN_ROOT / "templates").glob("*.md")
                      if path.name not in UNCHECKED_TEMPLATES)

    def filled(self, name):
        """The template filled in, placed in a sample change; its record's
        path."""
        record, change_md, fills = TEMPLATE_FILLS[name]
        text = (PLUGIN_ROOT / "templates" / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
        for old, new in fills:
            text = replace_once(text, old, new)
        change = self.write_sample()
        if change_md:
            write_file(change, "change.md", change_md)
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

    # check picks a change's template by its kind: a change made from the
    # template is held to that kind's rules.
    def test_template_change_kind_declares_its_kind(self):
        cases = [
            ("feature", STATEMENTS_TABLE, "Text.\n", "a feature has its statements in the table"),
            ("bug", STATEMENTS_TABLE, "Text.\n", "a bug has its statements in the table"),
            ("spike", "## Question\n", "", "no '## Question' section"),
        ]
        for kind, old, new, expected in cases:
            with self.subTest(kind):
                # Arrange
                path = self.filled(f"change-{kind}.md")
                path.write_bytes(replace_once(path.read_bytes().decode("utf-8"), old, new).encode("utf-8"))

                # Act
                result = self.engine("check", str(path))

                # Assert
                self.assertIn(expected, result.stdout)
