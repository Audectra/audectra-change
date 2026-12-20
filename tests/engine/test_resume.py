from helpers import PLUGIN_ROOT, RepositoryCase, git, remove_tree, new_repository

# A change taken through shape and plan into build by the engine when it
# was PowerShell: csv merged, size's implementer cut off with its worktree, and a
# fix-up whose text holds spaces and an '='.
BUNDLE = PLUGIN_ROOT / "tests" / "fixtures" / "resume.bundle"


class ResumeTests(RepositoryCase):

    def setUp(self):
        super().setUp()
        remove_tree(self.repository)
        self.repository = new_repository(self.repository)
        git(self.repository, "fetch", "-q", str(BUNDLE), "+refs/heads/*:refs/heads/*", "--update-head-ok")
        git(self.repository, "switch", "-q", "export")

    def shown(self, result):
        """The output with this run's paths made the same on every run and
        system."""
        root = str(self.repository)
        return [line.replace(root, "<root>").replace(str(PLUGIN_ROOT), "<plugin>").replace("\\", "/")
                for line in result.lines]

    def test_status_change_opened_by_the_powershell_engine_prints_as_it_did(self):
        # Act
        result = self.engine("status")

        # Assert
        self.assertEqual(result.code, 0)
        self.assertEqual(self.shown(result), [
            "change: export, feature, in docs/changes/2026-12-18-export",
            "stage: build",
            "closed: no",
            "tasks:",
            "  csv: merged",
            "  size: senior-implementer running, round 1",
            "holds: none",
            "amendment: none",
            "cut off:",
            "  size: senior-implementer, round 1, started from f5345e65b6941d57a12e29d03dfadbcf30e3a9c0",
            "worktrees left behind: none",
        ])

    def test_next_resume_change_opened_by_the_powershell_engine_restarts_its_cut_off_round(self):
        # Act
        result = self.engine("next", "--resume")

        # Assert
        self.assertEqual(result.code, 0)
        self.assertEqual(self.shown(result), [
            "restarted senior-implementer size round 1 from f5345e6; the cut-off run's work is dropped",
            "start audectra-change:senior-implementer size round 1",
            "  worktree: <root>/.worktrees/size",
            "  read, in the user's checkout:",
            "    <root>/docs/changes/2026-12-18-export/change.md",
            "    <root>/docs/changes/2026-12-18-export/plan.md",
            "    <root>/docs/changes/2026-12-18-export/tasks/size/task.md",
            "  set up first, in the worktree: echo ready",
            "  review skills: none",
            "  write: <root>/.worktrees/size/docs/changes/2026-12-18-export/tasks/size/handoff.md, "
            "from <plugin>/templates/handoff.md; commit it with your work on change/export/size",
            "  scope: change only src/size.ps1; build only export-size; everything else is out of scope",
        ])

    def test_digest_cap_change_opened_by_the_powershell_engine_reads_the_fixup_whole(self):
        # Act
        result = self.engine("digest", "cap", "fixup")

        # Assert
        self.assertIn("  the session's finding: the grid sets width=320 and overflows", result.lines)
