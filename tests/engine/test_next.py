import os
import subprocess
import sys
import unittest
from pathlib import Path

from helpers import (PLUGIN_ROOT, RepositoryCase, append_log, commit_all, git, git_lines, head_commit,
                     read_file, read_log, update_file, write_file)


CUT_OFF = 9
# Ends the engine as a kill would, right before its first git call that holds
# the given word.
CUTTER = f"""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
run = subprocess.run
def run_or_end(command, **options):
    if sys.argv[2] in command:
        os._exit({CUT_OFF})
    return run(command, **options)
subprocess.run = run_or_end
import main
sys.exit(main.main(sys.argv[3:]))
"""


def run_cut_off(cwd, point, *args):
    return subprocess.run([sys.executable, "-c", CUTTER, str(PLUGIN_ROOT / "engine"), point, *args],
                          cwd=cwd, capture_output=True).returncode


class NextCase(RepositoryCase):

    def setUp(self):
        super().setUp()
        self.change = self.new_change()

    def rounds(self, task, rounds, last_verdict):
        """Takes a task through its rounds until the review of the last one,
        each review but the last asking for changes."""
        for round in range(1, rounds + 1):
            self.implement(self.change, task, f"# round {round}", round)
            self.engine("next", task)
            self.review(self.change, task, round, "changes" if round < rounds else last_verdict)
            result = self.engine("next", task)
        return result

    def refuse_message(self, message):
        """A commit-msg hook that refuses this one message."""
        hook = write_file(self.repository, ".git/hooks/commit-msg",
                          f'#!/bin/sh\nif grep -qx "{message}" "$1"; then echo "name a work item" >&2; exit 1; fi\n')
        hook.chmod(0o755)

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

    def test_next_uncommitted_work_on_the_checkout_starts_nothing(self):
        # Arrange
        write_file(self.repository, "notes.txt", "mine")

        # Act
        result = self.engine("next")

        # Assert
        self.assertIn("uncommitted work", result.message)
        self.assertEqual(result.code, 1)
        self.assertEqual(self.events(self.change), ["gate -"])

    def test_next_resume_merge_cut_off_keeps_the_setup_a_hook_needs(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        with open(self.repository / ".git" / "info" / "exclude", "a", encoding="utf-8") as exclude:
            exclude.write("tools/\n")
        write_file(self.change.worktree("csv"), "tools/lint", "made by the setup")
        hook = write_file(self.repository, ".git/hooks/pre-commit", "#!/bin/sh\ntest -f tools/lint\n")
        hook.chmod(0o755)
        run_cut_off(self.repository, "commit", "next", "csv")

        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.lines[0], "merged csv")

    def test_next_plan_approved_starts_the_ready_task_only(self):
        # Arrange
        worktree = self.change.worktree("csv")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 1")
        self.assertIn("  scope: change only src/csv.ps1; build only statements 1; everything else is out of scope",
                      result.lines)
        self.assertIn("  read, in the user's checkout:", result.lines)
        self.assertEqual(len([line for line in result.lines if line.startswith("start")]), 1)
        self.assertEqual(result.code, 0)
        self.assertEqual(git(worktree, "branch", "--show-current").strip(), "change/20261226-export/csv")
        run = read_log(self.change.folder)[-1]
        self.assertEqual(f"{run.event} {run.task} {run.fields['agent']} {run.fields['tier']} {run.fields['round']}",
                         "run csv implementer standard 1")

    def test_next_worktree_on_another_branch_is_made_fresh_on_the_task_branch(self):
        # Arrange
        worktree = self.change.worktree("csv")
        git(self.repository, "worktree", "add", "-q", "-b", "change/earlier/csv", str(worktree))

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 1")
        self.assertEqual(git(worktree, "branch", "--show-current").strip(), "change/20261226-export/csv")

    def test_next_implementer_returned_starts_the_reviewer(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        worktree = self.change.worktree("csv")
        records = self.change.folder / "tasks" / "csv"
        template = PLUGIN_ROOT / "templates" / "review.md"
        start = head_commit(self.repository)

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:reviewer csv round 1")
        self.assertIn(f"    {records / 'handoff-1.md'}", result.lines)
        self.assertIn(f"  review: commit {head_commit(worktree)} on change/20261226-export/csv, against its start commit {start}",
                      result.lines)
        self.assertIn(f"  write: {records / 'review-1.md'}, from {template}, with reviewed: {head_commit(worktree)}; "
                      "change nothing else", result.lines)
        self.assertEqual(self.events(self.change)[-3:], ["run csv", "returned csv", "run csv"])

    def test_next_handoff_missing_a_section_sends_it_back(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        update_file(self.change.folder, "tasks/csv/handoff-1.md", r"## Deviations\n\nnone\n\n", "")
        before = self.events(self.change)

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines, [
            "send back audectra-change:implementer csv",
            f"  {self.change.path}/tasks/csv/handoff-1.md: no '## Deviations' section",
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
        self.assertFalse((self.change.worktree("csv")).exists())
        self.assertEqual(git_lines(self.repository, "branch", "--list", "change/20261226-export/csv"), [])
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
            self.assertRegex(line, r"the last review .*review-1\.md$")
        self.assertIn(f"    {self.change.folder / 'tasks' / 'csv' / 'handoff-1.md'}", result.lines)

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
        write_file(self.change.worktree("csv"), "scratch.txt", "not committed")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0:2], [
            "hold csv: the worktree holds what is not committed: scratch.txt",
            "  have them committed on the task branch or removed, then run next csv",
        ])
        self.assertEqual(result.code, 1)

    def test_next_merge_conflicts_holds_and_leaves_the_checkout_as_it_was(self):
        # Arrange
        self.engine("next")
        self.conflicting_approval()
        before = head_commit(self.repository)

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "hold csv: merging change/20261226-export/csv conflicts in src/csv.ps1")
        self.assertEqual(head_commit(self.repository), before)
        self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])

    def test_next_hook_refuses_the_commit_holds_and_leaves_the_checkout_as_it_was(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        self.refuse_message("feat: add csv")
        before = head_commit(self.repository)

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertRegex(result.lines[0], "^hold csv: the commit was refused: .*name a work item")
        self.assertEqual(result.code, 1)
        self.assertEqual(head_commit(self.repository), before)
        self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])

    def test_next_refused_message_corrected_in_the_handoff_merges(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        self.refuse_message("feat: add csv")
        self.engine("next", "csv")
        update_file(self.change.folder, "tasks/csv/handoff-1.md", "feat: add csv", "feat: export csv")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "merged csv")
        self.assertEqual(git(self.repository, "log", "-1", "--format=%s").strip(), "feat: export csv")

    def test_next_merge_would_overwrite_an_ignored_file_of_the_users_holds(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        with open(self.repository / ".git" / "info" / "exclude", "a", encoding="utf-8") as exclude:
            exclude.write("src/csv.ps1\n")
        write_file(self.repository, "src/csv.ps1", "mine")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertRegex(result.lines[0], "^hold csv: your checkout cannot take the commit: .*src/csv.ps1")
        self.assertEqual(read_file(self.repository, "src/csv.ps1"), "mine")

    def test_next_conflict_resolved_between_sessions_is_reviewed_then_merges(self):
        # Arrange
        self.engine("next")
        self.conflicting_approval()
        self.engine("next", "csv")
        worktree = self.change.worktree("csv")
        git(worktree, "merge", "-q", "feature/export", check=False)
        write_file(worktree, "src/csv.ps1", "# both\n")
        commit_all(worktree, "resolve")
        self.engine("next", "--resume")

        # Act
        resolved = self.engine("next", "csv")
        self.review(self.change, "csv", 2, "approve")
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(resolved.lines[0], "start audectra-change:reviewer csv round 2")
        self.assertEqual(result.lines[0], "merged csv")
        self.assertEqual(read_file(self.repository, "src/csv.ps1").strip(), "# both")

    def test_next_worktree_could_not_be_made_then_room_made_starts_on_next_task(self):
        # Arrange
        write_file(self.change.folder, "worktrees/csv", "a file where the worktree goes")
        held = self.engine("next")
        (self.change.worktree("csv")).unlink()

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(held.lines[0:2], [
            "hold csv: the worktree .audectra/changes/20261226-export/worktrees/csv cannot be made",
            "  make room for .audectra/changes/20261226-export/worktrees/csv, then run next csv",
        ])
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 1")

    def test_next_reviewer_committed_on_the_task_branch_holds_the_task(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        worktree = self.change.worktree("csv")
        reviewed = head_commit(worktree)
        write_file(worktree, "src/csv.ps1", "# edited by the reviewer\n")
        git(worktree, "commit", "-q", "-am", "unreviewed")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertRegex(result.lines[0], r"^hold csv: the task branch moved during its review")
        self.assertEqual(result.lines[1],
                         f"  in .audectra/changes/20261226-export/worktrees/csv reset the branch to {reviewed}, "
                         "then run next csv")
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

    def test_next_resume_merge_cut_off_merges_the_task_once(self):
        # Each point is a git call of the merge: the call ends right before it.
        cases = [("before_the_squash_commit", "commit"), ("before_the_fast_forward", "--ff-only"),
                 ("before_the_merged_line", "-D")]
        for number, (condition, point) in enumerate(cases):
            with self.subTest(condition):
                # Arrange
                if number:
                    self.tearDown()
                    self.setUp()
                self.engine("next")
                self.implement(self.change, "csv")
                self.engine("next", "csv")
                self.review(self.change, "csv", 1, "approve")
                cut = run_cut_off(self.repository, point, "next", "csv")

                # Act
                result = self.engine("next", "--resume")

                # Assert
                self.assertEqual(cut, CUT_OFF)
                self.assertEqual(result.lines[0:2],
                                 ["merged csv", "start audectra-change:senior-implementer size round 1"])
                self.assertEqual(git_lines(self.repository, "log", "--format=%s"), ["feat: add csv", "init"])
                self.assertEqual(self.events(self.change).count("merged csv"), 1)
                self.assertEqual(git_lines(self.repository, "status", "--porcelain"), [])

    def test_next_record_differs_from_its_approved_copy_starts_nothing(self):
        cases = [("spec.md", "approved.md"), ("plan.md", "approved/plan.md"),
                 ("tasks/csv/task.md", "approved/tasks/csv/task.md")]
        for record, copy in cases:
            with self.subTest(record):
                # Arrange
                approved = read_file(self.change.folder, record)
                write_file(self.change.folder, record, approved + "\nOne more line.\n")

                # Act
                result = self.engine("next")
                write_file(self.change.folder, record, approved)

                # Assert
                self.assertRegex(result.lines[0], f"^wait: {record} not as approved; ")
                self.assertEqual(result.lines[1:], [
                    f"  git diff --no-index {self.change.folder / copy} {self.change.folder / record}"])
                self.assertEqual(result.code, 1)
                self.assertEqual([event for event in self.events(self.change) if event.startswith("run")], [])

    def test_next_amendment_approved_builds_to_the_new_text(self):
        # Arrange
        update_file(self.change.folder, "tasks/csv/task.md", r"src/csv\.ps1", "src/csv.ps1, src/report.ps1")
        self.engine_ok("log", "gate", "gate=amendment")

        # Act
        result = self.engine("next")

        # Assert
        self.assertEqual(result.lines[0], "start audectra-change:implementer csv round 1")
        self.assertTrue([line for line in result.lines if "change only src/csv.ps1, src/report.ps1;" in line])

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to delete an open file")
    def test_next_worktree_cannot_be_removed_is_left_and_named(self):
        # Arrange
        self.engine("next")
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv", 1, "approve")
        worktree = self.change.worktree("csv")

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
        self.started = git(self.repository, "rev-parse", "change/20261226-export/csv").strip()

    def test_next_resume_cut_off_implementer_restarts_the_round_from_its_commit(self):
        # Arrange
        worktree = self.change.worktree("csv")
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
        self.assertEqual(git(self.repository, "rev-parse", "change/20261226-export/csv").strip(), self.started)
        self.assertFalse((worktree / "scratch.txt").exists())

    def test_next_resume_unanswered_amendment_restarts_the_round_only_after_its_yes(self):
        # Arrange
        update_file(self.change.folder, "spec.md", "exports as CSV", "exports as TSV")

        # Act
        waiting = self.engine("next", "--resume")
        events = self.events(self.change)
        self.engine_ok("log", "gate", "gate=amendment")
        result = self.engine("next", "--resume")

        # Assert
        self.assertRegex(waiting.lines[0], "^wait: spec.md not as approved; .* run next --resume$")
        self.assertFalse([line for line in waiting.lines if line.startswith(("start", "running"))])
        self.assertEqual(events[-1], "run csv")
        self.assertEqual(result.lines[1], "start audectra-change:implementer csv round 1")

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

    def test_next_resume_cut_off_round_had_written_its_record_sends_the_new_run_back(self):
        for agent in ("implementer", "reviewer"):
            with self.subTest(agent):
                # Arrange
                self.implement(self.change, "csv")
                if agent == "reviewer":
                    self.engine("next", "csv")
                    self.review(self.change, "csv", 1, "approve")
                restarted = self.engine("next", "--resume")

                # Act
                result = self.engine("next", "csv")

                # Assert
                self.assertEqual(restarted.lines[1], f"start audectra-change:{agent} csv round 1")
                self.assertEqual(result.lines[0], f"send back audectra-change:{agent} csv")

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
            "hold csv: merging change/20261226-export/csv conflicts in src/csv.ps1",
            "  in .audectra/changes/20261226-export/worktrees/csv merge feature/export into change/20261226-export/csv, resolve it and commit there, "
            "then run next csv",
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
