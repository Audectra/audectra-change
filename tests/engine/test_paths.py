import os
import subprocess

from helpers import RepositoryCase, write_file


class PathTests(RepositoryCase):

    def setUp(self):
        super().setUp()
        self.change = self.new_change()
        self.engine_ok("log", "gate", "gate=plan")
        self.engine_ok("next")

    def test_next_non_ascii_path_in_gits_output_is_printed_whole(self):
        # Arrange
        self.implement(self.change, "csv")
        write_file(self.repository, "grüße.txt", "mine")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertEqual(result.lines[0], "hold csv: your checkout has changes no step made: grüße.txt")

    def test_next_merge_removes_the_worktree_and_leaves_a_linked_folders_target(self):
        # Arrange
        with open(self.repository / ".git" / "info" / "exclude", "a", encoding="utf-8") as exclude:
            exclude.write("node_modules\n")
        target = self.scratch / "node_modules"
        write_file(target, "kept.js", "kept")
        link = self.repository / ".worktrees" / "csv" / "node_modules"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
        else:
            os.symlink(target, link, target_is_directory=True)
        self.implement(self.change, "csv")
        self.engine("next", "csv")
        self.review(self.change, "csv")

        # Act
        result = self.engine("next", "csv")

        # Assert
        self.assertIn("merged csv", result.lines)
        self.assertFalse(os.path.lexists(self.repository / ".worktrees" / "csv"))
        self.assertTrue((target / "kept.js").is_file())
