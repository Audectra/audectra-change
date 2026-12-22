import os
import unittest
from pathlib import Path

from helpers import (PLUGIN_ROOT, RepositoryCase, append_log, commit_all, git, git_lines, head_commit,
                     read_file, read_log, update_file, write_file)


class NextCase(RepositoryCase):

    def setUp(self):
        super().setUp()
        self.change = self.new_change()

    def rounds(self, task, rounds, last_verdict):
        """Takes a task through its rounds until the review of the last one,
        each review but the last asking for changes."""
        for round in range(1, rounds + 1):
            self.implement(self.change, task, f"# round {round}")
            self.engine("next", task)
            self.review(self.change, task, round, "changes" if round < rounds else last_verdict)
            result = self.engine("next", task)
        return result

    def merge_count(self):
        return len(git_lines(self.repository, "rev-list", "--merges", "HEAD"))

    def conflicting_approval(self):
        """csv approved, and the change branch edited the same file since."""
        self.implement(self.change, "csv", "# from the task")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        write_file(self.repository, "src/csv.ps1", "# from the change branch\n")
        commit_all(self.repository, "a conflicting edit")


class NextBeforeTheGateTests(NextCase):

    def test_next_no_plan_gate_starts_nothing(self):
        # Arrange
        before = self.events(self.change)

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines, ["wait: the plan's gate has no yes; no round starts before it"])
        self.assertEqual(result.code, 1)
        self.assertEqual(self.events(self.change), before)


class NextThroughTheTasksTests(NextCase):

    def setUp(self):
        super().setUp()
        self.engine_ok("log", "gate", "gate=plan")

    def test_next_plan_approved_starts_the_ready_task_only(self):
        # Arrange
        worktree = self.repository / ".worktrees" / "csv"

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 1")
        self.assertIn("  scope: change only src/csv.ps1; build only export-csv; everything else is out of scope",
                      result.lines)
        self.assertIn("  read, in the user's checkout:", result.lines)
        self.assertEqual(len([line for line in result.lines if line.startswith("start")]), 1)
        self.assertEqual(result.code, 0)
        self.assertEqual(git(worktree, "branch", "--show-current").strip(), "change/export/csv")
        run = read_log(self.change.folder)[-1]
        self.assertEqual(f"{run.event} {run.task} {run.fields['agent']} {run.fields['tier']} {run.fields['round']}",
                         "run csv implementer standard 1")

    def test_next_worktree_on_another_branch_is_made_fresh_on_the_task_branch(self):
        # Arrange
        worktree = self.repository / ".worktrees" / "csv"
        git(self.repository, "worktree", "add", "-q", "-b", "change/earlier/csv", str(worktree))

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 1")
        self.assertEqual(git(worktree, "branch", "--show-current").strip(), "change/export/csv")

    def test_next_implementer_returned_starts_the_reviewer(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        worktree = self.repository / ".worktrees" / "csv"
        review = Path(worktree, self.change.path, "tasks", "csv", "review-1.md")
        template = PLUGIN_ROOT / "templates" / "review.md"

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:reviewer csv round 1")
        self.assertIn(f"  write: {review}, from {template}, with reviewed: {head_commit(worktree)}; "
                      "leave it uncommitted and change nothing else", result.lines)
        self.assertEqual(self.events(self.change)[-3:], ["run csv", "returned csv", "run csv"])

    def test_next_handoff_missing_a_section_sends_it_back(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        worktree = self.repository / ".worktrees" / "csv"
        update_file(worktree, f"{self.change.path}/tasks/csv/handoff.md", r"## Deviations\n\nnone\n\n", "")
        commit_all(worktree, "handoff without deviations")
        before = self.events(self.change)

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines, [
            "send back audectra-change:implementer csv",
            f"  {self.change.path}/tasks/csv/handoff.md: no '## Deviations' section",
            "running: implementer csv round 1",
        ])
        self.assertEqual(result.code, 1)
        self.assertEqual(self.events(self.change), before)

    def test_next_review_approves_merges_and_starts_the_task_after_it(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0:2], ["merged csv", "start audectra-change:senior-implementer size round 1"])
        self.assertFalse((self.repository / ".worktrees" / "csv").exists())
        self.assertEqual(git_lines(self.repository, "branch", "--list", "change/export/csv"), [])
        self.assertTrue((self.change.folder / "tasks" / "csv" / "review-1.md").exists())
        self.assertTrue((self.repository / "src" / "csv.ps1").exists())
        self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])

    def test_next_review_asks_for_changes_starts_the_next_round_as_a_rework(self):
        # Arrange
        self.engine("next")

        # Act
        result = self.rounds("csv", 1, "changes")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 2")
        rework = [line for line in result.lines if line.startswith("  rework: ")]
        self.assertTrue(rework)
        for line in rework:
            self.assertRegex(line, r"the last review .*tasks[\\/]csv[\\/]review-1\.md and the last handoff ")

    def test_next_changes_after_two_reworks_holds_for_the_cap(self):
        # Arrange
        self.engine("next")

        # Act
        result = self.rounds("csv", 3, "changes")

        # Assert
        self.assertEqual(result.lines[0], "hold csv: the review of round 3 asks for changes after two reworks")
        self.assertEqual(result.code, 1)

    def test_next_cap_answered_round_starts_one_more_counted_round(self):
        # Arrange
        self.engine("next")
        self.rounds("csv", 3, "changes")
        self.engine_ok("log", "gate", "gate=cap", "task=csv", "choice=round")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 4")

    def test_next_cap_answered_stop_starts_neither_the_task_nor_the_tasks_after_it(self):
        # Arrange
        self.engine("next")
        self.rounds("csv", 3, "changes")
        self.engine_ok("log", "gate", "gate=cap", "task=csv", "choice=stop")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual([line for line in result.lines if line.startswith("start ")], [])
        self.assertEqual(self.events(self.change)[-1], "gate csv")

    def test_next_stray_file_on_the_checkout_holds_until_it_is_gone(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        write_file(self.repository, "stray.txt", "written by an agent")
        held = self.engine("next", "csv")
        (self.repository / "stray.txt").unlink()

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(held.lines[0:2], [
            "hold csv: your checkout has changes no step made: stray.txt",
            "  commit them or put them away, then run next csv",
        ])
        self.assertEqual(held.code, 1)
        self.assertEqual(result.lines[0], "start audectra-change:reviewer csv round 1")

    def test_next_implementer_left_uncommitted_work_holds_the_task(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        write_file(self.repository / ".worktrees" / "csv", "scratch.txt", "not committed")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0:2], [
            "hold csv: the worktree holds what is not committed: scratch.txt",
            "  have them committed on the task branch or removed, then run next csv",
        ])
        self.assertEqual(result.code, 1)

    def test_next_merge_conflicts_holds_and_leaves_the_checkout_clean(self):
        # Arrange
        self.engine("next")
        self.conflicting_approval()

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "hold csv: merging change/export/csv conflicts in src/csv.ps1")
        self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])
        self.assertFalse((self.repository / ".git" / "MERGE_HEAD").exists())

    def test_next_conflict_resolved_between_sessions_merges_on_next_task(self):
        # Arrange
        self.engine("next")
        self.conflicting_approval()
        self.engine("next", "csv")
        worktree = self.repository / ".worktrees" / "csv"
        git(worktree, "merge", "-q", "export", check=False)
        write_file(worktree, "src/csv.ps1", "# both\n")
        commit_all(worktree, "resolve")
        self.engine("next", "--resume")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "merged csv")
        self.assertEqual(read_file(self.repository, "src/csv.ps1").strip(), "# both")

    def test_next_worktree_could_not_be_made_then_room_made_starts_on_next_task(self):
        # Arrange
        write_file(self.repository, ".worktrees/csv", "a file where the worktree goes")
        held = self.engine("next")
        (self.repository / ".worktrees" / "csv").unlink()

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(held.lines[0:2], [
            "hold csv: the worktree .worktrees/csv cannot be made",
            "  make room for .worktrees/csv, then run next csv",
        ])
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 1")

    def test_next_reviewer_committed_on_the_task_branch_holds_the_task(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        worktree = self.repository / ".worktrees" / "csv"
        reviewed = head_commit(worktree)
        write_file(worktree, "src/csv.ps1", "# edited by the reviewer\n")
        git(worktree, "commit", "-q", "-am", "unreviewed")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertRegex(result.lines[0], r"^hold csv: the task branch moved during its review")
        self.assertEqual(result.lines[1],
                         f"  in .worktrees/csv reset the branch to {reviewed} or keep the commit, then run next csv")
        self.assertFalse((self.repository / "src" / "csv.ps1").exists())

    def test_next_repeated_after_it_merged_takes_what_is_due(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        self.engine("next", "csv")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines, ["running: senior-implementer size round 1"])
        self.assertEqual(result.code, 0)

    def test_next_cut_off_before_the_merged_line_logs_merged_once(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        self.engine("next", "csv")
        # Takes back the merged line and the next task's run line: the
        # merge and the deleted branch stay, as a call cut off between
        # them leaves them.
        git(self.repository, "reset", "-q", "--hard", "HEAD~2")
        before = self.merge_count()

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "merged csv")
        self.assertEqual(self.merge_count(), before)

    def test_next_task_branch_already_merged_logs_merged_without_merging_again(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        git(self.repository, "merge", "-q", "--no-ff", "--no-edit", "change/export/csv")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "merged csv")
        self.assertEqual(self.merge_count(), 1)

    def test_next_amendment_open_starts_nothing(self):
        # Arrange
        update_file(self.change.folder, "tasks/csv/task.md", r"src/csv\.ps1", "src/csv.ps1, src/report.ps1")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines,
                         ["wait: an amendment is open; ask with digest amendment, log gate gate=amendment, then run next"])
        self.assertEqual(result.code, 1)

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to delete an open file")
    def test_next_worktree_cannot_be_removed_is_left_and_named(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        worktree = self.repository / ".worktrees" / "csv"

        # Act
        # Readable for git status, but not deletable while it is open.
        with open(worktree / "src" / "csv.ps1", "rb"):
            result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0:2], [f"left: {worktree} cannot be removed; delete it once nothing holds a file in it", "merged csv"])


class NextTasksWithNothingBetweenThemTests(NextCase):

    def test_next_two_independent_tasks_start_together(self):
        # Arrange
        update_file(self.change.folder, "tasks/size/task.md", r"after: \[csv\]", "after: []")
        commit_all(self.repository, "size waits for nothing")
        self.engine_ok("log", "gate", "gate=plan")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual([line for line in result.lines if line.startswith("start ")], [
            "start audectra-change:implementer csv round 1",
            "start audectra-change:senior-implementer size round 1",
        ])


class NextResumeTests(NextCase):

    def setUp(self):
        super().setUp()
        self.engine_ok("log", "gate", "gate=plan")
        self.engine("next")
        self.started = git(self.repository, "rev-parse", "change/export/csv").strip()

    def test_next_resume_cut_off_implementer_restarts_the_round_from_its_commit(self):
        # Arrange
        worktree = self.repository / ".worktrees" / "csv"
        write_file(worktree, "src/csv.ps1", "# half done")
        commit_all(worktree, "half")
        write_file(worktree, "scratch.txt", "uncommitted")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines[0],
                         f"restarted implementer csv round 1 from {self.started[:7]}; the cut-off run's work is dropped")
        self.assertEqual(result.lines[1], "start audectra-change:implementer csv round 1")
        self.assertEqual(self.events(self.change)[-2:], ["restart csv", "run csv"])
        self.assertEqual(git(self.repository, "rev-parse", "change/export/csv").strip(), self.started)
        self.assertFalse((worktree / "scratch.txt").exists())

    def test_next_resume_restart_cut_off_before_its_run_restarts_once_more(self):
        # Arrange
        append_log(self.change.folder, "restart | csv")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines[1], "start audectra-change:implementer csv round 1")

    def test_next_resume_cut_off_twice_then_cap_round_starts_round_two_without_a_rework(self):
        # Arrange
        self.engine("next", "--resume")
        self.engine("next", "--resume")
        self.engine_ok("log", "gate", "gate=cap", "task=csv", "choice=round")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 2")
        self.assertEqual([line for line in result.lines if line.startswith("  rework:")], [])

    def test_next_resume_cut_off_implementer_again_holds_for_the_cap(self):
        # Arrange
        self.engine("next", "--resume")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines[0:2], [
            "hold csv: round 1 of the implementer was cut off twice",
            "  ask the user: round starts it again, counted; stop ends the task. Then log gate gate=cap task=csv "
            "choice=round or choice=stop, and run next",
        ])
        self.assertEqual(result.code, 1)

    def test_next_resume_cut_off_reviewer_restarts_the_review(self):
        # Arrange
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines[1], "start audectra-change:reviewer csv round 1")
        self.assertFalse(Path(self.repository, ".worktrees", "csv", self.change.path,
                              "tasks", "csv", "review-1.md").exists())

    def test_next_resume_cap_hold_left_open_prints_it_again_and_logs_nothing(self):
        # Arrange
        self.rounds("csv", 3, "changes")
        before = self.events(self.change)

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines, [
            "hold csv: the review of round 3 asks for changes after two reworks",
            f"  show the user {self.change.folder / 'tasks' / 'csv' / 'review-3.md'} and ask: round starts one more, "
            "counted; stop ends the task. Then log gate gate=cap task=csv choice=round or choice=stop, and run next",
        ])
        self.assertEqual(result.code, 1)
        self.assertEqual(self.events(self.change), before)

    def test_next_resume_conflict_hold_left_open_prints_it_again_and_logs_nothing(self):
        # Arrange
        self.conflicting_approval()
        self.engine("next", "csv")
        before = self.events(self.change)

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines, [
            "hold csv: merging change/export/csv conflicts in src/csv.ps1",
            "  in .worktrees/csv merge export into change/export/csv, resolve it and commit there, then run next csv",
        ])
        self.assertEqual(result.code, 1)
        self.assertEqual(self.events(self.change), before)

    def test_next_resume_uncommitted_work_on_the_checkout_stops(self):
        # Arrange
        write_file(self.repository, "notes.txt", "mine")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertIn("uncommitted work", result.message)
        self.assertEqual(result.code, 1)
        self.assertTrue((self.repository / "notes.txt").exists())
