from helpers import RepositoryCase, append_log, commit_all, read_log, update_file, write_file


class DigestTests(RepositoryCase):

    def setUp(self):
        super().setUp()
        self.change = self.new_change(done_rule=("| setup | Write-Output ready |", "| check | exit 0 |"))

    def summary(self, result):
        """The lines after 'summary:', which a gate's options carry."""
        lines = result.lines
        return lines[lines.index("summary:") + 1:]

    def test_digest_goal_change_prints_the_goal_and_a_summary(self):
        # Arrange
        arguments = ("goal",)

        # Act
        result = self.engine("digest", *arguments)

        # Assert
        self.assertEqual(result.lines, [
            "goal:",
            "  Readers export the report as CSV.",
            "  Its size is part of the export.",
            "",
            "summary:",
            "Readers export the report as CSV.",
            "Its size is part of the export.",
        ])

    def test_digest_goal_longer_than_the_summary_says_what_the_message_holds_more(self):
        # Arrange
        update_file(self.change.folder, "change.md", r"Its size is part of the export\.",
                    "Its size is part of the export.\nIt never mails.\nIt keeps the order.")
        commit_all(self.repository, "a longer goal")

        # Act
        result = self.engine("digest", "goal")

        # Assert
        self.assertEqual(self.summary(result), [
            "Readers export the report as CSV.",
            "Its size is part of the export.",
            "... and 2 more lines in the message",
        ])

    def test_digest_design_change_prints_design_gaps_and_views(self):
        # Arrange
        arguments = ("design",)

        # Act
        result = self.engine("digest", *arguments)

        # Assert
        self.assertEqual(result.lines, [
            "target design:",
            "  One exporter beside the report.",
            "gaps:",
            "  none",
            "views:",
            "  none",
            "",
            "summary:",
            "One exporter beside the report.",
            "gap lines: 0; view lines: 0",
        ])

    def test_digest_plan_unverified_written_otherwise_counts_it(self):
        # Arrange
        update_file(self.change.folder, "plan.md", r"\| Excel opens it\. \| unverified \|",
                    "| Excel opens it. | Unverified, no access to Excel |")
        commit_all(self.repository, "another spelling")

        # Act
        result = self.engine("digest", "plan")

        # Assert
        self.assertIn("unverified facts: 1", self.summary(result))

    def test_digest_plan_two_tasks_lists_tasks_done_rule_facts_and_forecast(self):
        # Arrange
        arguments = ("plan",)

        # Act
        result = self.engine("digest", *arguments)

        # Assert
        self.assertEqual(result.lines, [
            "tasks:",
            "  csv: standard; statements export-csv; after none",
            "  size: high; statements export-size; after csv",
            "done rule:",
            "  setup: Write-Output ready",
            "  check: exit 0",
            "unverified facts:",
            "  Excel opens it.",
            "forecast, without rework: standard 1, high 1, reviewer 3",
            "",
            "summary:",
            "2 tasks; done rule: exit 0",
            "unverified facts: 1",
            "forecast, without rework: standard 1, high 1, reviewer 3",
        ])

    def test_digest_amendment_task_edited_after_the_plans_gate_prints_the_diff(self):
        # Arrange
        self.engine_ok("log", "gate", "gate=plan")
        update_file(self.change.folder, "tasks/size/task.md", r"src/size\.ps1", "src/size.ps1, src/report.ps1")

        # Act
        result = self.engine("digest", "amendment")

        # Assert
        self.assertIn("+files: [src/size.ps1, src/report.ps1]", result.lines)
        self.assertRegex(self.summary(result)[-1], r"1 file changed, 1 insertion\(\+\), 1 deletion\(-\)")

    def test_digest_cap_task_at_its_cap_shows_rounds_restarts_and_open_findings(self):
        # Arrange
        write_file(self.change.folder, "tasks/csv/review-2.md", "\n".join([
            "---", "verdict: changes", "reviewed: 0123abc", "---", "", "## Ran", "", "tests", "",
            "## Findings", "", "| Severity | Where | Finding | Satisfied when |", "|---|---|---|---|",
            "| major | src/csv.ps1:4 | Quotes are not escaped. | a quoted field round-trips |",
            "| minor | src/csv.ps1:9 | A name reads oddly. | it is renamed |", "",
            "## For the user", "", "none", "",
        ]))
        commit_all(self.repository, "review")
        append_log(self.change.folder,
                   "run | csv | agent=implementer tier=standard round=1 commit=aaa1111",
                   "restart | csv",
                   "run | csv | agent=implementer tier=standard round=1 commit=aaa1111",
                   "run | csv | agent=implementer tier=standard round=3 commit=bbb2222",
                   "held | csv | why=a fourth counted round is due")

        # Act
        result = self.engine("digest", "cap", "csv")

        # Assert
        self.assertEqual(self.summary(result), [
            "csv: 3 counted rounds, 1 restarts",
            "held: a fourth counted round is due",
            "open findings: 1; first: major at src/csv.ps1:4: Quotes are not escaped.; "
            "satisfied when a quoted field round-trips",
        ])

    def test_digest_last_a_carrier_stopped_shows_statements_stopped_tasks_and_done_rule(self):
        # Arrange
        update_file(self.change.folder, "tasks/size/task.md", r"statements: \[export-size\]",
                    "statements: [export-size, export-csv]")
        write_file(self.change.folder, "tasks/csv/handoff.md", "## Statements\n\nexport-csv: built, tested by CsvTests.\n")
        write_file(self.change.folder, "tasks/csv/review-1.md",
                   "---\nverdict: approve\nreviewed: 0123abc\n---\n\n## For the user\n\n"
                   "Open a large report by hand,\nwith ten thousand rows.\n\nCheck the size line.\n")
        commit_all(self.repository, "handoff")
        append_log(self.change.folder,
                   "merged | csv | commit=ccc3333",
                   "gate | size | gate=cap choice=stop commit=ddd4444",
                   "done-rule | - | result=passed setup-1=0 check-1=0")

        # Act
        result = self.engine("digest", "last")

        # Assert
        self.assertEqual(result.lines, [
            "statements:",
            "  export-csv (csv merged; size stopped)",
            "    csv: export-csv: built, tested by CsvTests.",
            "  export-size (size stopped)",
            "for the user:",
            "  csv/review-1:",
            "    Open a large report by hand,",
            "    with ten thousand rows.",
            "",
            "    Check the size line.",
            "stopped:",
            "  size (stopped)",
            "done rule: passed (setup-1=0 check-1=0)",
            "runs taken: none",
            "",
            "summary:",
            "statements: 0 of 2 built",
            "stopped: size",
            "done rule: passed; reviews with something for you: 1",
        ])

    def test_digest_last_runs_in_the_log_counts_them_per_tier_and_the_critic(self):
        # Arrange
        append_log(self.change.folder,
                   "run | - | agent=critic round=1 commit=aaa1111",
                   "run | csv | agent=implementer tier=standard round=1 commit=aaa1111",
                   "restart | csv",
                   "run | csv | agent=implementer tier=standard round=1 commit=aaa1111",
                   "returned | csv | file=handoff.md commit=bbb2222",
                   "run | csv | agent=reviewer tier=reviewer round=1 commit=bbb2222",
                   "run | size | agent=senior-implementer tier=high round=1 commit=ccc3333")

        # Act
        result = self.engine("digest", "last")

        # Assert
        self.assertIn("runs taken: standard 2, high 1, reviewer 1, critic 1", result.lines)

    def test_digest_refuses(self):
        cases = [
            ("unknown_gate", ("review",), "usage"),
            ("cap_without_task", ("cap",), "usage"),
            ("goal_with_task", ("goal", "csv"), "usage"),
            ("amendment_before_the_plans_gate", ("amendment",), "no plan gate yet"),
        ]
        for condition, arguments, expected in cases:
            with self.subTest(condition):
                # Arrange
                before = len(read_log(self.change.folder))

                # Act
                result = self.engine("digest", *arguments)

                # Assert
                self.assertRegex(result.message, expected)
                self.assertEqual(result.code, 2)
                self.assertEqual(len(read_log(self.change.folder)), before)
