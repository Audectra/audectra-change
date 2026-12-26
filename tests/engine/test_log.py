import subprocess

from helpers import (SPEC_MD, RepositoryCase, engine_command, git, read_file, read_log, remove_tree, update_file,
                     write_file)


class LogTests(RepositoryCase):

    def setUp(self):
        super().setUp()
        self.change = self.new_change()

    def test_log_refuses_as_the_engines_to_write(self):
        cases = [("run", "next"), ("returned", "next"), ("held", "next"), ("squashed", "next"),
                 ("merged", "next"), ("restart", "next"),
                 ("done-rule", "done")]
        for event, writer in cases:
            with self.subTest(event):
                # Act
                result = self.engine("log", event)

                # Assert
                self.assertEqual(result.message, f"{event} is written by {writer}, never by log")

    def test_log_refuses(self):
        cases = [
            ("unknown_event", ["started"], "unknown event 'started'"),
            ("missing_field", ["gate"], "gate needs gate=<value>"),
            ("unknown_key", ["fixup", "what=a", "by=me"], "fixup takes no by"),
            ("unknown_gate", ["gate", "gate=goal"], "unknown gate 'goal'"),
            ("amendment_before_the_plan", ["gate", "gate=amendment"], "the plan's gate has no yes yet"),
            ("cap_without_choice", ["gate", "gate=cap", "task=fixup"], "needs choice=round or choice=stop"),
            ("cap_of_unknown_task", ["gate", "gate=cap", "task=docs", "choice=stop"], "task 'docs' is not a task of the plan"),
            ("space_in_value", ["gate", "gate=a b"], "gate holds a space"),
        ]
        for condition, arguments, expected in cases:
            with self.subTest(condition):
                # Act
                result = self.engine("log", *arguments)

                # Assert
                self.assertIn(expected, result.message)
                self.assertEqual(result.code, 2)
                self.assertEqual(read_log(self.change.folder), [])

    def test_log_plan_gate_spec_never_approved_refuses(self):
        # Arrange
        (self.change.folder / "approved.md").unlink()

        # Act
        result = self.engine("log", "gate", "gate=plan")

        # Assert
        self.assertIn("approved.md", result.message)
        self.assertEqual(read_log(self.change.folder), [])

    def test_log_plan_gate_copies_the_spec_the_plan_and_each_task(self):
        # Arrange
        update_file(self.change.folder, "spec.md", "One exporter", "Two exporters")

        # Act
        self.engine_ok("log", "gate", "gate=plan")

        # Assert
        for record, copy in [("spec.md", "approved.md"), ("plan.md", "approved/plan.md"),
                             ("tasks/size/task.md", "approved/tasks/size/task.md")]:
            self.assertEqual(read_file(self.change.folder, copy), read_file(self.change.folder, record))

    def test_log_branch_without_records_refuses(self):
        # Arrange
        update_file(self.change.folder, "spec.md", "branch: feature/export", "branch: feature/other")

        # Act
        result = self.engine("log", "gate", "gate=plan")

        # Assert
        self.assertIn("no change on branch feature/export", result.message)

    def test_log_works_on_the_change_whose_spec_names_the_branch(self):
        cases = [
            ("same_name_other_branch", "20261227-export", "branch: bugfix/export", "20261226-export"),
            ("branch_used_again", "20261227-export", "branch: feature/export", "20261227-export"),
            ("folder_that_says_nothing_of_the_branch", "20261227-abc-12", "branch: feature/export", "20261227-abc-12"),
        ]
        for condition, other, branch_line, expected in cases:
            with self.subTest(condition):
                # Arrange
                folder = self.change_folder(other)
                write_file(folder, "spec.md", SPEC_MD.replace("branch: feature/export", branch_line))
                before = {name: len(read_log(self.change_folder(name))) for name in (other, "20261226-export")}

                # Act
                self.engine_ok("log", "fixup", "what=it exports")

                # Assert
                written = [name for name, count in before.items() if len(read_log(self.change_folder(name))) > count]
                self.assertEqual(written, [expected])
                remove_tree(folder)

    def test_log_spec_without_a_branch_is_found_by_its_folders_name(self):
        # Arrange
        update_file(self.change.folder, "spec.md", "branch: feature/export\n", "")
        folder = self.change.folder.rename(self.change_folder("export"))
        git(self.repository, "switch", "-q", "-c", "export")

        # Act
        self.engine_ok("log", "fixup", "what=it exports")

        # Assert
        self.assertEqual([entry.event for entry in read_log(folder)], ["fixup"])

    def test_log_fixup_text_with_spaces_and_an_equals_sign_reads_back_whole(self):
        # Arrange
        what = "the grid sets width=320 and overflows"

        # Act
        self.engine_ok("log", "fixup", f"what={what}")

        # Assert
        self.assertEqual(read_log(self.change.folder)[-1].fields["what"], what)

    def test_log_two_calls_at_once_write_both_lines(self):
        # Arrange
        calls = [("log", "gate", "gate=plan"), ("log", "fixup", "what=at the same time")]

        # Act
        processes = [subprocess.Popen(engine_command(*call), cwd=self.repository,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                     for call in calls]
        codes = [process.wait() for process in processes]

        # Assert
        self.assertEqual(codes, [0, 0])
        self.assertEqual(sorted(entry.event for entry in read_log(self.change.folder)), ["fixup", "gate"])
