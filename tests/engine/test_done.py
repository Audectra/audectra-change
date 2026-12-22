from helpers import RepositoryCase, git, read_log, update_file, write_file

# The done rule runs in bash, so these cases hold for the Python engine only.


class DoneTests(RepositoryCase):

    def new_change(self, **options):
        change = super().new_change(**options)
        self.engine_ok("log", "gate", "gate=plan")
        return change

    def test_done_green_rule_logs_each_exit_code_and_removes_its_worktree(self):
        # Arrange
        change = self.new_change(done_rule=(
            "| check | if [ -f made.txt ]; then exit 0; else exit 5; fi |",
            "| setup | echo x > made.txt |",
        ))

        # Act
        result = self.engine("done")

        # Assert
        self.assertEqual(result.code, 0)
        self.assertEqual(result.lines[-1], "done rule: passed")
        entry = read_log(change.folder)[-1]
        self.assertEqual(entry.event, "done-rule")
        self.assertEqual(entry.fields, {"result": "passed", "setup-1": "0", "check-1": "0"})
        self.assertFalse(change.worktree("done").exists())
        self.assertEqual(git(self.repository, "status", "--porcelain"), "")

    def test_done_red_rule_exits_one_and_logs_the_failure(self):
        # Arrange
        change = self.new_change(done_rule=("| check | exit 0 |", '| check | echo "2 failed"; exit 3 |'))

        # Act
        result = self.engine("done")

        # Assert
        self.assertEqual(result.code, 1)
        self.assertIn("  2 failed", result.lines)
        entry = read_log(change.folder)[-1]
        self.assertEqual(entry.fields["check-2"], "3")
        self.assertEqual(entry.fields["result"], "failed")

    def test_done_plan_edited_since_its_gate_runs_the_approved_rule(self):
        # Arrange
        change = self.new_change(done_rule=("| check | exit 0 |",))
        update_file(change.folder, "plan.md", r"\| check \| exit 0 \|", "| check | exit 9 |")

        # Act
        result = self.engine("done")

        # Assert
        self.assertEqual(result.code, 0)
        self.assertEqual(result.lines[0], "check-1: exit 0: exit 0")

    def test_done_setup_fails_runs_no_check(self):
        # Arrange
        change = self.new_change(done_rule=("| setup | exit 2 |", "| check | exit 0 |"))

        # Act
        result = self.engine("done")

        # Assert
        self.assertEqual(result.code, 1)
        self.assertEqual(list(read_log(change.folder)[-1].fields), ["result", "setup-1"])

    def test_done_untracked_file_on_the_checkout_is_copied_by_setup(self):
        # Arrange
        self.new_change(done_rule=(
            '| setup | cp "$AUDECTRA_CHANGE_CHECKOUT/local.settings.json" . |',
            "| check | if [ -f local.settings.json ]; then exit 0; else exit 4; fi |",
        ))
        write_file(self.repository, "local.settings.json", "{}")
        with open(self.repository / ".git" / "info" / "exclude", "a", encoding="utf-8") as exclude:
            exclude.write("local.settings.json\n")

        # Act
        result = self.engine("done")

        # Assert
        self.assertEqual(result.code, 0, result.stdout)

    def test_done_leftover_done_worktree_starts_a_fresh_one(self):
        # Arrange
        change = self.new_change(done_rule=("| check | if [ -f stale.txt ]; then exit 6; else exit 0; fi |",))
        git(self.repository, "worktree", "add", "-q", "--detach", str(change.worktree("done")), "export")
        write_file(change.worktree("done"), "stale.txt", "from a run cut off")

        # Act
        result = self.engine("done")

        # Assert
        self.assertEqual(result.code, 0)
        self.assertFalse(change.worktree("done").exists())
