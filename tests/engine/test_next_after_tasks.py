import shutil

from helpers import RepositoryCase, git, git_lines, head_commit, update_file, write_file

FIX_CAUSE = r"the integration review .*review-1\.md asks for changes$"


class NextAfterTasksCase(RepositoryCase):

    def setUp(self):
        super().setUp()
        self.change = self.new_change()

    def integration_head(self):
        return head_commit(self.change.worktree("integration"))

    def lines_like(self, result, prefix):
        return [line for line in result.lines if line.startswith(prefix)]

    def assert_all_match(self, lines, pattern):
        self.assertTrue(lines)
        for line in lines:
            self.assertRegex(line, pattern)

    def complete_task(self, task, round=1):
        """One task through its implementer, its reviewer's approval and its
        merge; returns what the last next printed."""
        self.implement(self.change, task, round=round)
        self.engine("next", task)
        self.review(self.change, task, round, "approve")
        return self.engine("next", task)

    def integration_review(self, verdict):
        """The integration review's reviewer, in its detached worktree."""
        self.review(self.change, "integration", 1, verdict)
        return self.engine("next", "integration")

    def set_one_task(self):
        folder = self.change.folder
        update_file(folder, "plan.md", r"- size\n", "")
        shutil.rmtree(folder / "tasks" / "size")
        update_file(folder, "tasks/csv/task.md", r"statements: \[1\]", "statements: [1, 2]")

    def start_fixup(self):
        """Both tasks merged, the done rule run and the integration review
        asking for changes: returns what next printed as the fix-up started."""
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        return self.integration_review("changes")

    def integration_cut_off_twice(self):
        """Both tasks merged, the done rule run, and the integration review
        cut off twice, which holds it for the cap."""
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        self.engine("next", "--resume")
        return self.engine("next", "--resume")

    def start_red_done_rule(self):
        """One task, merged, and a done rule that stays red, run once."""
        self.set_one_task()
        update_file(self.change.folder, "plan.md", r"\| check \| exit 0 \|", "| check | exit 4 |")
        self.engine_ok("log", "gate", "gate=plan")
        self.engine("next")
        self.complete_task("csv")
        self.engine("done")

    def fixup_to_cap(self):
        """The red done rule's fix-up through three rounds whose reviews ask
        for changes, held for the cap."""
        self.start_red_done_rule()
        self.engine("next")
        for round in range(1, 4):
            self.implement(self.change, "fixup", f"# fix-up round {round}", round)
            self.engine("next", "fixup")
            self.review(self.change, "fixup", round, "changes")
            self.engine("next", "fixup")

    def stop_fixup(self):
        self.fixup_to_cap()
        self.engine_ok("log", "gate", "gate=cap", "task=fixup", "choice=stop")


class NextAfterTwoTasksTests(NextAfterTasksCase):

    def setUp(self):
        super().setUp()
        self.engine_ok("log", "gate", "gate=plan")
        self.engine("next")
        self.complete_task("csv")

    def test_next_two_tasks_and_a_fixup_leave_one_commit_each_with_the_handoffs_message(self):
        # Arrange
        self.start_fixup()
        message = "fix: export the size\n\nThe size line was missing.\n\nAB#42"
        self.implement(self.change, "fixup", message=message)
        self.engine("next", "fixup")
        self.review(self.change, "fixup")

        # Act
        self.engine("next", "fixup")

        # Assert
        commits = git(self.repository, "log", "--format=%B%x00").split("\0")
        self.assertEqual([commit.strip() for commit in commits if commit.strip()],
                         [message, "feat: add size", "feat: add csv", "init"])
        self.assertEqual(git_lines(self.repository, "log", "--name-only", "--format="),
                         ["src/fixup.ps1", "src/size.ps1", "src/csv.ps1"])

    def test_next_statement_amended_after_its_task_merged_starts_a_fixup(self):
        cases = [
            ("changed", r"\| 1 \| The report exports as CSV\.", "| 1 | The report exports as TSV.",
             "statement 1 changed since it was built; it was: The report exports as CSV."),
            ("gone", r"\| 1 \|.*\n", "", "statement 1 is gone since it was built; it was: The report exports as CSV."),
            ("new", r"(?=\| 2 \|)", "| 3 | It names its author. | a test |\n", "statement 3 is new since it was built"),
        ]
        for number, (condition, pattern, replacement, cause) in enumerate(cases):
            with self.subTest(condition):
                # Arrange
                if number:
                    self.tearDown()
                    self.setUp()
                update_file(self.change.folder, "spec.md", pattern, replacement)
                if condition != "changed":
                    update_file(self.change.folder, "tasks/csv/task.md", r"statements: \[1\]",
                                "statements: []" if condition == "gone" else "statements: [1, 3]")
                self.engine_ok("log", "gate", "gate=amendment")

                # Act
                result = self.complete_task("size")

                # Assert
                self.assertEqual(result.lines[0:2],
                                 ["merged size", "start audectra-change:senior-implementer fixup round 1"])
                self.assertEqual(self.lines_like(result, "  fix: "), [f"  fix: {cause}"])

    def test_next_statement_amended_during_its_tasks_review_starts_a_fixup(self):
        # Arrange
        self.implement(self.change, "size")
        self.engine("next", "size")
        self.review(self.change, "size")
        update_file(self.change.folder, "spec.md", "The export names its size", "The export names its size in KB")
        self.engine_ok("log", "gate", "gate=amendment")

        # Act
        result = self.engine("next", "size")

        # Assert
        self.assertEqual(result.lines[0:2], ["merged size", "start audectra-change:senior-implementer fixup round 1"])

    def test_next_done_rule_amended_after_it_ran_is_due_again(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        self.integration_review("approve")
        update_file(self.change.folder, "plan.md", r"\| check \| exit 0 \|", "| check | exit 0 |\n| check | exit 7 |")
        self.engine_ok("log", "gate", "gate=amendment")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines, ["run done"])

    def test_next_held_task_dropped_from_the_plan_closes_without_it(self):
        # Arrange
        for round in range(1, 4):
            self.implement(self.change, "size", f"# round {round}", round)
            self.engine("next", "size")
            self.review(self.change, "size", round, "changes")
            self.engine("next", "size")
        update_file(self.change.folder, "plan.md", r"- size\n", "")
        (self.change.folder / "tasks" / "size" / "task.md").unlink()
        self.engine_ok("log", "gate", "gate=amendment")
        self.engine("done")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines, ["close", "  done rule: passed"])

    def test_next_task_added_after_the_integration_review_gets_a_review_of_the_whole_branch(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        self.integration_review("approve")
        update_file(self.change.folder, "plan.md", r"- size\n", "- size\n- author\n")
        write_file(self.change.folder, "tasks/author/task.md", "---\ntier: standard\nstatements: []\nfiles: [src/author.ps1]\n---\n")
        self.engine_ok("log", "gate", "gate=amendment")
        self.engine("next")
        self.complete_task("author")
        self.engine("done")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:reviewer integration round 2")

    def test_next_statement_of_two_tasks_amended_after_one_merged_starts_a_fixup(self):
        # Arrange
        update_file(self.change.folder, "tasks/size/task.md", r"statements: \[2\]", "statements: [1, 2]")
        self.engine_ok("log", "gate", "gate=amendment")
        update_file(self.change.folder, "spec.md", "exports as CSV", "exports as TSV")
        self.engine_ok("log", "gate", "gate=amendment")

        # Act
        result = self.complete_task("size")

        # Assert
        self.assertEqual(self.lines_like(result, "  fix: "),
                         ["  fix: statement 1 changed since it was built; it was: The report exports as CSV."])

    def test_next_statement_amended_after_its_review_asked_for_changes_starts_no_fixup(self):
        # Arrange
        self.implement(self.change, "size")
        self.engine("next", "size")
        self.review(self.change, "size", 1, "changes")
        self.engine("next", "size")
        self.implement(self.change, "size", "# again", 2)
        self.engine("next", "size")
        self.review(self.change, "size", 2, "changes")
        self.engine("next", "size")
        self.implement(self.change, "size", "# once more", 3)
        self.engine("next", "size")
        self.review(self.change, "size", 3, "changes")
        self.engine("next", "size")
        update_file(self.change.folder, "spec.md", "The export names its size", "The export names its size in KB")
        self.engine_ok("log", "gate", "gate=amendment")
        self.engine_ok("log", "gate", "gate=cap", "task=size", "choice=round")
        self.engine("next")

        # Act
        result = self.complete_task("size", 4)

        # Assert
        self.assertEqual(result.lines, ["merged size", "run done"])

    def test_next_statement_amended_before_its_task_merged_starts_no_fixup(self):
        # Arrange
        update_file(self.change.folder, "spec.md", "The export names its size", "The export names its size in KB")
        self.engine_ok("log", "gate", "gate=amendment")

        # Act
        result = self.complete_task("size")

        # Assert
        self.assertEqual(result.lines, ["merged size", "run done"])

    def test_next_last_task_merged_asks_for_the_done_rule(self):
        # Arrange
        self.implement(self.change, "size")
        self.engine("next", "size")
        self.review(self.change, "size", 1, "approve")

        # Act
        result = self.engine("next", "size")

        # Assert
        self.assertEqual(result.lines, ["merged size", "run done"])
        self.assertEqual(result.code, 0)

    def test_next_done_passed_starts_the_integration_review_on_the_change_branch(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        tip = head_commit(self.repository)

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:reviewer integration round 1")
        self.assertIn(f"  review: the change branch at commit {tip}, every task together, against its base main 0123abc",
                      result.lines)
        self.assertEqual(self.integration_head(), tip)

    def test_next_integration_worktree_left_over_is_made_fresh_at_the_tip(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        first = git(self.repository, "rev-list", "--max-parents=0", "HEAD").split("\n")[0]
        git(self.repository, "worktree", "add", "-q", "--detach",
            str(self.change.worktree("integration")), first)
        tip = head_commit(self.repository)

        # Act
        result = self.engine("next")

        # Assert
        self.assertIn(f"  review: the change branch at commit {tip}, every task together, against its base main 0123abc",
                      result.lines)
        self.assertEqual(self.integration_head(), tip)

    def test_next_integration_approves_closes(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")

        # Act
        result = self.integration_review("approve")

        # Assert
        self.assertEqual(result.lines, ["close", "  done rule: passed"])
        self.assertFalse((self.change.worktree("integration")).exists())

    def test_next_integration_asks_for_changes_starts_a_fixup_on_the_high_tier(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")

        # Act
        result = self.integration_review("changes")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:senior-implementer fixup round 1")
        self.assert_all_match(self.lines_like(result, "  fix: "), FIX_CAUSE)

    def test_next_fixup_review_asks_for_changes_starts_a_rework_that_keeps_the_cause(self):
        # Arrange
        self.start_fixup()
        self.implement(self.change, "fixup")
        self.engine("next", "fixup")
        self.review(self.change, "fixup", 1, "changes")

        # Act
        result = self.engine("next", "fixup")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:senior-implementer fixup round 2")
        self.assert_all_match(self.lines_like(result, "  fix: "), FIX_CAUSE)
        self.assertTrue(self.lines_like(result, "  rework: "))

    def test_next_resume_cut_off_fixup_implementer_restarts_with_its_cause(self):
        # Arrange
        self.start_fixup()

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines[1], "start audectra-change:senior-implementer fixup round 1")
        self.assert_all_match(self.lines_like(result, "  fix: "), FIX_CAUSE)

    def test_next_fixup_line_during_a_cycle_opens_the_next_cycle(self):
        # Arrange
        self.start_fixup()
        self.engine_ok("log", "fixup", "what=the size line rounds down")

        # Act
        result = self.complete_task("fixup")

        # Assert
        self.assertEqual(result.lines[0:2], ["merged fixup", "start audectra-change:senior-implementer fixup round 2"])
        self.assertEqual(self.lines_like(result, "  fix: "), ["  fix: the size line rounds down"])

    def test_next_fixup_merged_runs_the_done_rule_again_and_not_the_integration_review(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        self.integration_review("changes")
        merged = self.complete_task("fixup")
        self.engine("done")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(merged.lines, ["merged fixup", "run done"])
        self.assertEqual(result.lines, ["close", "  done rule: passed"])
        self.assertEqual(self.events(self.change).count("run integration"), 1)

    def test_next_fixup_line_after_close_reopens_the_build(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        self.integration_review("approve")
        self.engine_ok("log", "fixup", "what=the size line reads 0 KB for small files")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:senior-implementer fixup round 1")
        self.assertIn("  fix: the size line reads 0 KB for small files", result.lines)

    def test_next_resume_cut_off_integration_review_restarts_it_at_its_commit(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        reviewed = self.integration_head()

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines[1], "start audectra-change:reviewer integration round 1")
        self.assertEqual(self.events(self.change)[-2:], ["restart integration", "run integration"])
        self.assertEqual(self.integration_head(), reviewed)

    def test_next_resume_integration_cut_off_twice_holds_it_for_the_cap(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        self.engine("next", "--resume")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines, [
            "hold integration: round 1 of the reviewer was cut off twice",
            "  ask the user: round starts it again, counted; stop skips it. Then log gate gate=cap task=integration "
            "choice=round or choice=stop, and run next",
        ])

    def test_next_integration_cap_round_starts_the_review_again_counted(self):
        # Arrange
        self.integration_cut_off_twice()
        reviewed = self.integration_head()
        self.engine_ok("log", "gate", "gate=cap", "task=integration", "choice=round")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:reviewer integration round 2")
        self.assertEqual(self.integration_head(), reviewed)

    def test_next_integration_cap_stop_skips_the_review(self):
        # Arrange
        self.integration_cut_off_twice()
        self.engine_ok("log", "gate", "gate=cap", "task=integration", "choice=stop")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines, ["close", "  skipped: the integration review", "  done rule: passed"])


    def test_next_fourth_fixup_after_green_done_rules_starts_without_the_cap(self):
        # Arrange
        self.complete_task("size")
        self.engine("done")
        self.engine("next")
        self.integration_review("approve")
        for round in range(1, 4):
            self.engine_ok("log", "fixup", f"what=feedback {round}")
            self.engine("next")
            self.implement(self.change, "fixup", f"# {round}", round)
            self.engine("next", "fixup")
            self.review(self.change, "fixup", round, "approve")
            self.engine("next", "fixup")
            self.engine("done")
        self.engine_ok("log", "fixup", "what=feedback 4")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:senior-implementer fixup round 4")


class NextAfterOneTaskTests(NextAfterTasksCase):

    def test_next_fixup_at_its_cap_names_what_a_further_round_would_answer(self):
        # Arrange
        self.fixup_to_cap()

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertRegex(result.lines[0], "^hold fixup: ")
        self.assertRegex(result.lines[1], r"show the user .*review-3\.md and ask")
        self.assertIn("  fix: the done rule failed: check-1 exit 4 exited 4", result.lines)

    def test_next_task_stopped_closes_naming_what_was_not_built(self):
        # Arrange
        self.engine_ok("log", "gate", "gate=plan")
        self.engine("next")
        self.complete_task("csv")
        for round in range(1, 4):
            self.implement(self.change, "size", f"# round {round}", round)
            self.engine("next", "size")
            self.review(self.change, "size", round, "changes")
            self.engine("next", "size")
        self.engine_ok("log", "gate", "gate=cap", "task=size", "choice=stop")
        self.engine("done")
        self.engine("next")

        # Act
        result = self.integration_review("approve")

        # Assert
        self.assertEqual(result.lines, ["close", "  not built: size, stopped", "  done rule: passed"])

    def test_next_done_rule_fails_starts_a_fixup_naming_the_failing_command(self):
        # Arrange
        self.start_red_done_rule()

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer fixup round 1")
        self.assertIn("  fix: the done rule failed: check-1 exit 4 exited 4", result.lines)
        self.assertNotIn("run integration", self.events(self.change))

    def test_next_fixup_cap_answered_stop_finishes_with_the_causes_left_unanswered(self):
        # Arrange
        self.stop_fixup()

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines, [
            "close",
            "  left unanswered: the done rule failed: check-1 exit 4 exited 4",
            "  done rule: failed",
        ])

    def test_next_fixup_line_after_a_stop_starts_no_cycle_and_is_left_unanswered(self):
        # Arrange
        self.stop_fixup()
        self.engine("next")
        self.engine_ok("log", "fixup", "what=the export drops the header")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "close")
        self.assertIn("  left unanswered: the export drops the header", result.lines)
