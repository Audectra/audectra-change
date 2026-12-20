import subprocess

from helpers import (TODAY, RepositoryCase, commit_all, engine_command, git, git_lines, head_commit,
                     read_file, read_log, write_file)


class LogOpenedTests(RepositoryCase):

    def test_log_opened_new_name_creates_branch_folder_and_commit(self):
        # Arrange
        folder = self.change_folder("export-report")

        # Act
        result = self.engine("log", "opened", "name=export-report")

        # Assert
        self.assertEqual(result.code, 0)
        self.assertEqual(git(self.repository, "branch", "--show-current").strip(), "export-report")
        self.assertEqual([entry.event for entry in read_log(folder)], ["opened"])
        self.assertEqual(git(self.repository, "log", "-1", "--format=%B").rstrip(), "docs(export-report): log opened")
        self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])

    def test_log_opened_refuses(self):
        cases = [
            ("name_not_kebab", "Export_Report", "not lowercase-kebab"),
            ("branch_exists", "taken", "branch taken exists"),
            ("folder_of_a_merged_change", "merged", "docs/changes/2026-11-01-merged already carries the name merged"),
        ]
        for condition, name, expected in cases:
            with self.subTest(condition):
                # Arrange
                git(self.repository, "branch", "-f", "taken")
                write_file(self.repository, "docs/changes/2026-11-01-merged/log.md",
                           "2026-11-01T10:00:00Z | closed | - | commit=abc1234\n")

                # Act
                result = self.engine("log", "opened", f"name={name}")

                # Assert
                self.assertIn(expected, result.message)
                self.assertEqual(result.code, 2)

    def test_log_opened_detached_head_refuses(self):
        # Arrange
        git(self.repository, "switch", "-q", "--detach")

        # Act
        result = self.engine("log", "opened", "name=export")

        # Assert
        self.assertIn("HEAD is detached", result.message)


class LogEventTests(RepositoryCase):

    def setUp(self):
        super().setUp()
        self.engine_ok("log", "opened", "name=export")
        self.folder = self.change_folder()

    def last_message(self):
        return git(self.repository, "log", "-1", "--format=%B").rstrip()

    def test_log_refuses_as_the_engines_to_write(self):
        cases = [("returned", "next"), ("held", "next"), ("merged", "next"), ("restart", "next"),
                 ("finished", "next"), ("done-rule", "done")]
        for event, writer in cases:
            with self.subTest(event):
                # Act
                result = self.engine("log", event)

                # Assert
                self.assertEqual(result.message, f"{event} is written by {writer}, never by log")

    def test_log_refuses(self):
        cases = [
            ("unknown_event", ["started"], "unknown event 'started'"),
            ("missing_field", ["stage"], "stage needs stage=<value>"),
            ("unknown_key", ["stage", "stage=plan", "by=me"], "stage takes no by"),
            ("unknown_stage", ["stage", "stage=review"], "unknown stage 'review'"),
            ("run_of_implementer", ["run", "agent=implementer"], "only for the critic"),
            ("cap_without_choice", ["gate", "gate=cap", "task=fixup"], "needs choice=round or choice=stop"),
            ("cap_of_unknown_task", ["gate", "gate=cap", "task=docs", "choice=stop"], "task 'docs' is not a task of the plan"),
            ("space_in_value", ["stage", "stage=a b"], "stage holds a space"),
        ]
        for condition, arguments, expected in cases:
            with self.subTest(condition):
                # Arrange
                before = len(read_log(self.folder))

                # Act
                result = self.engine("log", *arguments)

                # Assert
                self.assertIn(expected, result.message)
                self.assertEqual(result.code, 2)
                self.assertEqual(len(read_log(self.folder)), before)

    def test_log_gate_uncommitted_change_folder_refuses_with_one(self):
        # Arrange
        write_file(self.folder, "change.md", "---\nkind: feature\n---\n")

        # Act
        result = self.engine("log", "gate", "gate=goal")

        # Assert
        self.assertIn("uncommitted changes", result.message)
        self.assertEqual(result.code, 1)

    def test_log_gate_untracked_file_hidden_by_config_refuses_with_one(self):
        # Arrange
        git(self.repository, "config", "status.showUntrackedFiles", "no")
        write_file(self.folder, "change.md", "---\nkind: feature\n---\n")

        # Act
        result = self.engine("log", "gate", "gate=goal")

        # Assert
        self.assertIn("uncommitted changes", result.message)
        self.assertEqual(result.code, 1)

    def test_log_commit_fails_leaves_the_log_as_it_was(self):
        # Arrange
        log = read_file(self.folder, "log.md")
        git_lock = write_file(self.repository, ".git/index.lock", "")

        # Act
        try:
            result = self.engine("log", "stage", "stage=shape")
        finally:
            git_lock.unlink()

        # Assert
        self.assertEqual(result.code, 2)
        self.assertEqual(read_file(self.folder, "log.md"), log)
        self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])

    def test_log_gate_committed_files_records_the_commit_it_approved(self):
        # Arrange
        write_file(self.folder, "change.md", "---\nkind: feature\n---\n")
        commit_all(self.repository, "shape the goal")
        approved = head_commit(self.repository)

        # Act
        self.engine_ok("log", "gate", "gate=goal")

        # Assert
        entry = read_log(self.folder)[-1]
        self.assertEqual(entry.event, "gate")
        self.assertEqual(entry.fields["gate"], "goal")
        self.assertEqual(entry.fields["commit"], approved)

    def test_log_gate_cap_with_choice_writes_task_and_choice(self):
        # Act
        self.engine_ok("log", "gate", "gate=cap", "task=fixup", "choice=stop")

        # Assert
        entry = read_log(self.folder)[-1]
        self.assertEqual(entry.task, "fixup")
        self.assertEqual(entry.fields["choice"], "stop")
        self.assertEqual(self.last_message(), "docs(export): log gate fixup")

    def test_log_change_names_work_item_puts_it_in_the_footer(self):
        # Arrange
        write_file(self.folder, "change.md", "---\nkind: feature\nwork-item: AB#42\n---\n")
        commit_all(self.repository, "shape")

        # Act
        self.engine_ok("log", "stage", "stage=plan")

        # Assert
        self.assertEqual(self.last_message(), "docs(export): log stage\n\nAB#42")

    def test_log_fixup_text_with_spaces_and_an_equals_sign_reads_back_whole(self):
        # Arrange
        what = "the grid sets width=320 and overflows"

        # Act
        self.engine_ok("log", "fixup", f"what={what}")

        # Assert
        self.assertEqual(read_log(self.folder)[-1].fields["what"], what)

    def test_log_run_critic_twice_counts_its_rounds(self):
        # Arrange
        self.engine_ok("log", "run", "agent=critic")

        # Act
        self.engine_ok("log", "run", "agent=critic")

        # Assert
        rounds = [entry.fields["round"] for entry in read_log(self.folder) if entry.event == "run"]
        self.assertEqual(rounds, ["1", "2"])

    def test_log_user_staged_another_file_commits_the_log_alone(self):
        # Arrange
        write_file(self.repository, "notes.txt", "mine")
        git(self.repository, "add", "notes.txt")

        # Act
        self.engine_ok("log", "stage", "stage=shape")

        # Assert
        self.assertEqual(git_lines(self.repository, "show", "--name-only", "--format=", "HEAD"),
                         [f"docs/changes/{TODAY}-export/log.md"])
        self.assertEqual(git_lines(self.repository, "diff", "--cached", "--name-only"), ["notes.txt"])

    def test_log_two_calls_at_once_write_both_lines(self):
        # Arrange
        calls = [("log", "stage", "stage=shape"), ("log", "fixup", "what=at the same time")]

        # Act
        processes = [subprocess.Popen(engine_command(*call), cwd=self.repository,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                     for call in calls]
        codes = [process.wait() for process in processes]

        # Assert
        self.assertEqual(codes, [0, 0])
        self.assertEqual(sorted(entry.event for entry in read_log(self.folder)), ["fixup", "opened", "stage"])
        self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])
