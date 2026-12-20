import os
import shutil
import subprocess
import sys
import unittest

from helpers import BASH, PLUGIN_ROOT, RepositoryCase, Result, git, write_file

LAUNCHER = (PLUGIN_ROOT / "bin" / "audectra-change").as_posix()
POWERSHELL_LAUNCHER = str(PLUGIN_ROOT / "bin" / "audectra-change.ps1")


def completed(process):
    return Result(process.returncode, process.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n"),
                  process.stderr.decode("utf-8", errors="replace").replace("\r\n", "\n"))


class LauncherCase(RepositoryCase):

    def setUp(self):
        super().setUp()
        write_file(self.repository, "docs/changes/2026-12-08-sample/tasks/a/task.md",
                   "---\ntier: standard\nfiles: [src/a.cs]\n---\n")
        write_file(self.repository, "docs/changes/2026-12-08-sample/tasks/b/task.md",
                   "---\ntier: low\nfiles: [src/b.cs]\n---\n")

    def launch(self, *args, env=None):
        """The launcher run through bash, as a skill's load-time line does."""
        return completed(subprocess.run([BASH, LAUNCHER, *args], cwd=self.repository, capture_output=True, env=env))

    def fake_python(self, name, script):
        """A stand-in for an interpreter on a PATH of its own."""
        folder = self.scratch / "path"
        folder.mkdir(exist_ok=True)
        write_file(folder, name, f"#!/bin/sh\n{script}\n")
        os.chmod(folder / name, 0o755)
        return folder


class LauncherTests(LauncherCase):

    def test_launcher_argument_with_space_and_quote_reaches_the_engine_whole(self):
        # Act
        result = self.launch("say \"hi\" it's a b")

        # Assert
        self.assertIn("unknown subcommand 'say \"hi\" it's a b'", result.stderr)
        self.assertEqual(result.code, 2)

    def test_launcher_passes_the_exit_code_back(self):
        for name, task, code in [("check_passes", "a", 0), ("check_fails", "b", 1)]:
            with self.subTest(name):
                # Act
                result = self.launch("check", f"docs/changes/2026-12-08-sample/tasks/{task}/task.md")

                # Assert
                self.assertEqual(result.code, code)

    def test_launcher_no_python_three_ten_exits_two_naming_python(self):
        cases = [
            ("python_too_old", "python3", "exit 1"),
            ("store_stand_in", "python", "echo 'Python was not found; run without arguments to install'; exit 9009"),
        ]
        for condition, name, script in cases:
            with self.subTest(condition):
                # Arrange
                path = self.fake_python(name, script)

                # Act
                result = self.launch("status", env={**os.environ, "PATH": str(path)})

                # Assert
                self.assertIn("needs Python 3.10 or later", result.stderr)
                self.assertEqual(result.code, 2)

    def test_launcher_python3_too_old_runs_python(self):
        # Arrange
        path = self.fake_python("python3", "exit 1")
        real = sys.executable.replace("\\", "/")
        self.fake_python("python", f'exec "{real}" "$@"')
        git_folder = os.path.dirname(shutil.which("git"))

        # Act
        result = self.launch("check", "docs/changes/2026-12-08-sample/tasks/a/task.md",
                             env={**os.environ, "PATH": os.pathsep.join([str(path), git_folder])})

        # Assert
        self.assertEqual(result.code, 0, result.stderr)

    # Linux and macOS run nothing but an executable launcher, and a plain git
    # add on Windows records it as not executable.
    def test_launcher_in_the_index_is_executable(self):
        # Act
        entry = git(PLUGIN_ROOT, "ls-files", "--stage", "bin/audectra-change")

        # Assert
        self.assertRegex(entry, r"^100755 ")


@unittest.skipUnless(shutil.which("pwsh") or os.name == "nt", "no PowerShell to run the twin")
class PowerShellLauncherTests(LauncherCase):

    def launch_in(self, shell, *args):
        options = ["-ExecutionPolicy", "Bypass"] if os.name == "nt" else []
        return completed(subprocess.run([shell, "-NoProfile", "-NonInteractive", *options, "-File", POWERSHELL_LAUNCHER, *args],
                                        cwd=self.repository, capture_output=True))

    def shells(self):
        """pwsh where there is one, and on Windows Windows PowerShell 5.1,
        where a session without pwsh lands."""
        shells = [shell for shell in [shutil.which("pwsh")] if shell]
        if os.name == "nt":
            shells.append(os.path.join(os.environ["SystemRoot"], "System32/WindowsPowerShell/v1.0/powershell.exe"))
        return shells

    # A double quote is what legacy native-argument passing strips.
    def test_powershell_launcher_argument_with_space_and_quote_reaches_the_engine_whole(self):
        for shell in self.shells():
            with self.subTest(shell):
                # Act
                result = self.launch_in(shell, "say \"hi\" it's a b")

                # Assert
                self.assertIn("unknown subcommand 'say \"hi\" it's a b'", result.stderr)
                self.assertEqual(result.code, 2)

    def test_powershell_launcher_passes_the_exit_code_back(self):
        for shell in self.shells():
            for task, code in [("a", 0), ("b", 1)]:
                with self.subTest(shell=shell, task=task):
                    # Act
                    result = self.launch_in(shell, "check", f"docs/changes/2026-12-08-sample/tasks/{task}/task.md")

                    # Assert
                    self.assertEqual(result.code, code, result.stderr)

    # The fault it guards: PowerShell hands the extensionless bash launcher
    # to Windows to open, and the call waits on a dialog nobody sees.
    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_powershell_launcher_bin_on_path_is_found_before_the_bash_launcher(self):
        for shell in self.shells():
            with self.subTest(shell):
                # Arrange
                env = {**os.environ, "PATH": os.pathsep.join([str(PLUGIN_ROOT / "bin"), os.environ["PATH"]])}

                # Act
                found = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command",
                                        "(Get-Command audectra-change).Source"], capture_output=True, env=env)

                # Assert
                self.assertEqual(found.stdout.decode().strip(), POWERSHELL_LAUNCHER)
