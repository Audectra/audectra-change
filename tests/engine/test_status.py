from helpers import TODAY, RepositoryCase, append_log, commit_all, git, head_commit, update_file, write_file


class StatusTests(RepositoryCase):

    def write_plan(self, folder, *tasks):
        write_file(folder, "change.md", "---\nkind: feature\n---\n\n## Goal\n\nExport.\n")
        write_file(folder, "plan.md", "## Tasks\n\n" + "\n".join(f"- {task}" for task in tasks) + "\n")
        for task in tasks:
            write_file(folder, f"tasks/{task}/task.md", f"---\ntier: standard\nfiles: [src/{task}.cs]\n---\n")

    def open_with_plan(self, *tasks):
        self.engine_ok("log", "opened", "name=export")
        folder = self.change_folder()
        self.write_plan(folder, *tasks)
        commit_all(self.repository, "plan")
        return folder

    def test_status_no_change_on_branch_lists_the_open_changes(self):
        # Arrange
        self.engine_ok("log", "opened", "name=alpha")
        git(self.repository, "switch", "-q", "main")
        self.engine_ok("log", "opened", "name=beta")
        self.engine_ok("log", "closed")
        git(self.repository, "switch", "-q", "main")

        # Act
        result = self.engine("status")

        # Assert
        self.assertEqual(result.lines, [
            "no change on branch main",
            "open changes:",
            f"  alpha (docs/changes/{TODAY}-alpha)",
        ])

    def test_status_new_change_prints_where_it_stands(self):
        # Arrange
        self.engine_ok("log", "opened", "name=export")
        self.engine_ok("log", "stage", "stage=shape")

        # Act
        result = self.engine("status")

        # Assert
        self.assertEqual(result.lines, [
            f"change: export, kind not yet written, in docs/changes/{TODAY}-export",
            "stage: shape",
            "closed: no",
            "tasks: none yet",
            "holds: none",
            "amendment: none",
            "cut off: none",
            "worktrees left behind: none",
        ])
        self.assertEqual(result.code, 0)

    def test_status_change_closed_says_at_which_commit(self):
        # Arrange
        self.engine_ok("log", "opened", "name=export")
        self.engine_ok("log", "stage", "stage=close")
        head = head_commit(self.repository)
        self.engine_ok("log", "closed")

        # Act
        result = self.engine("status")

        # Assert
        self.assertEqual(result.lines[1:3], ["stage: close", f"closed: at {head}"])

    def test_status_tasks_in_the_log_shows_states_holds_and_cut_off_rounds(self):
        # Arrange
        folder = self.open_with_plan("csv", "size", "docs", "later")
        append_log(folder,
                   "run | csv | agent=implementer tier=standard round=1 commit=aaa1111",
                   "returned | csv | file=handoff.md commit=bbb2222",
                   "run | csv | agent=reviewer tier=standard round=1 commit=bbb2222",
                   "returned | csv | file=review-1.md commit=ccc3333",
                   "merged | csv | commit=ddd4444",
                   "run | size | agent=implementer tier=standard round=1 commit=ddd4444",
                   "run | docs | agent=implementer tier=standard round=1 commit=ddd4444",
                   "held | docs | why=git status shows src/other.cs changed on your checkout")

        # Act
        result = self.engine("status")

        # Assert
        self.assertEqual(result.lines, [
            f"change: export, feature, in docs/changes/{TODAY}-export",
            "stage: none logged",
            "closed: no",
            "tasks:",
            "  csv: merged",
            "  size: implementer running, round 1",
            "  docs: held: git status shows src/other.cs changed on your checkout",
            "  later: waiting",
            "holds:",
            "  docs: git status shows src/other.cs changed on your checkout",
            "amendment: none",
            "cut off:",
            "  size: implementer, round 1, started from ddd4444",
            "worktrees left behind: none",
        ])

    def test_status_task_edited_after_the_plans_gate_shows_an_amendment(self):
        # Arrange
        folder = self.open_with_plan("csv")
        self.engine_ok("log", "gate", "gate=plan")
        update_file(folder, "tasks/csv/task.md", r"src/csv\.cs", "src/csv.cs, src/size.cs")

        # Act
        result = self.engine("status")

        # Assert
        amendment = result.lines.index("amendment:")
        self.assertRegex(result.lines[amendment + 1],
                         rf"docs/changes/{TODAY}-export/tasks/csv/task\.md \| 2 \+-")

    # A removal that fails on Windows leaves the directory and drops it from
    # git's list of worktrees.
    def test_status_directory_of_a_merged_task_shows_it_left_behind(self):
        # Arrange
        folder = self.open_with_plan("csv")
        (self.repository / ".worktrees" / "csv").mkdir(parents=True)
        append_log(folder, "merged | csv | commit=ddd4444")

        # Act
        result = self.engine("status")

        # Assert
        self.assertEqual(result.lines[-2:], ["worktrees left behind:", "  .worktrees/csv"])

    def test_status_fixup_running_again_after_its_merge_is_not_left_behind(self):
        # Arrange
        folder = self.open_with_plan("csv")
        (self.repository / ".worktrees" / "fixup").mkdir(parents=True)
        append_log(folder,
                   "merged | fixup | commit=ddd4444",
                   "run | fixup | agent=senior-implementer tier=high round=2 commit=ddd4444")

        # Act
        result = self.engine("status")

        # Assert
        self.assertEqual(result.lines[-1], "worktrees left behind: none")
