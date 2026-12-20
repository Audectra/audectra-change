import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from plugin.reference_checks import CHECKS

REPOSITORY = Path(__file__).resolve().parent.parent.parent


def write_fixture_file(root, path, text):
    full = Path(root, path)
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_bytes(text.encode("utf-8"))


def read_fixture_file(root, path):
    return Path(root, path).read_bytes().decode("utf-8")


def add_fixture_text(root, path, text):
    write_fixture_file(root, path, read_fixture_file(root, path) + text + "\n")


def update_fixture_file(root, path, pattern, replacement):
    write_fixture_file(root, path, re.sub(pattern, replacement, read_fixture_file(root, path)))


def new_fixture_skill(root, name, body, *frontmatter):
    lines = ["---", f"name: {name}", "description: Holds one bar.", *frontmatter, "---", "", body, ""]
    write_fixture_file(root, f"skills/{name}/SKILL.md", "\n".join(lines))


def new_fixture_agent(root, name, *frontmatter):
    lines = ["---", f"name: {name}", "description: Does one task.", "model: sonnet", *frontmatter, "---", "", "Body.", ""]
    write_fixture_file(root, f"agents/{name}.md", "\n".join(lines))


def build_clean_fixture(root):
    # The fixture's plugin has a name of its own, so a check that hard-coded
    # the prefix instead of reading it would fail the clean fixture.
    write_fixture_file(root, ".claude-plugin/plugin.json",
                       '{\n  "name": "fixture",\n  "author": {\n    "name": "Someone"\n  }\n}\n')
    new_fixture_skill(root, "open", "Then fixture:plan follows. See [the shape](shape.md).\n\n!`fixture status`",
                      "allowed-tools: Bash(fixture *)")
    write_fixture_file(root, "skills/open/shape.md", "The shape.\n")
    new_fixture_skill(root, "plan", "The implementer is fixture:implementer.")
    new_fixture_skill(root, "handoff", "Body.")
    new_fixture_agent(root, "implementer", "skills:", "  - fixture:handoff", "disallowedTools: Agent, AskUserQuestion")
    new_fixture_agent(root, "reviewer", "skills:", "  - fixture:handoff", "tools: Read, Grep, Glob, Bash")


def convert_to_crlf(root):
    for path in Path(root).rglob("*"):
        if path.is_file() and path.suffix.lower() == ".md":
            update_fixture_file(root, path.relative_to(root), "\n", "\r\n")


# Each case is a change to a copy of the clean fixture, with the checks it
# must fail in the order they run, or none.
CASES = [
    ("clean_fixture", lambda root: None, []),
    ("skill_name_is_not_its_directory",
     lambda root: update_fixture_file(root, "skills/handoff/SKILL.md", r"(?m)^name: handoff$", "name: handoffs"),
     ["find_name_mismatch"]),
    ("agent_name_is_not_its_file",
     lambda root: update_fixture_file(root, "agents/reviewer.md", r"(?m)^name: reviewer$", "name: rev"),
     ["find_name_mismatch"]),
    ("agent_preloads_missing_skill",
     lambda root: new_fixture_agent(root, "reviewer", "skills:", "  - fixture:nosuch", "tools: Read"),
     ["find_missing_preload", "find_unresolved_reference"]),
    ("agent_preloads_by_bare_name",
     lambda root: new_fixture_agent(root, "reviewer", "skills:", "  - handoff", "tools: Read"),
     ["find_missing_preload"]),
    ("agent_preloads_on_one_line",
     lambda root: new_fixture_agent(root, "reviewer", "skills: [nosuch]", "tools: Read"),
     ["find_missing_preload"]),
    ("skill_names_missing_skill",
     lambda root: add_fixture_text(root, "skills/plan/SKILL.md", "Then fixture:nosuch."),
     ["find_unresolved_reference"]),
    ("agent_file_names_missing_skill",
     lambda root: add_fixture_text(root, "agents/reviewer.md", "See fixture:nosuch."),
     ["find_unresolved_reference"]),
    ("skill_reached_only_by_itself",
     lambda root: new_fixture_skill(root, "orphan", "Names itself: fixture:orphan."),
     ["find_unreached_skill"]),
    ("skill_nothing_opens",
     lambda root: new_fixture_skill(root, "spec", "Body."),
     ["find_unreached_skill"]),
    ("linked_sibling_is_gone",
     lambda root: os.remove(os.path.join(root, "skills/open/shape.md")),
     ["find_broken_link"]),
    ("fenced_web_and_anchor_links",
     lambda root: add_fixture_text(root, "skills/open/SKILL.md", "\n".join(
         ["```", "[x](nope.md)", "```", "[y](https://example.com) [z](shape.md#part)"])),
     []),
    ("tools_lists_spawning_tool",
     lambda root: new_fixture_agent(root, "reviewer", "skills:", "  - fixture:handoff", "tools: Read, Agent"),
     ["find_forbidden_agent_tool"]),
    ("tools_lists_question_tool",
     lambda root: new_fixture_agent(root, "reviewer", "skills:", "  - fixture:handoff", "tools: Read, AskUserQuestion"),
     ["find_forbidden_agent_tool"]),
    ("no_tools_list_and_question_tool_allowed",
     lambda root: new_fixture_agent(root, "implementer", "skills:", "  - fixture:handoff", "disallowedTools: Agent"),
     ["find_forbidden_agent_tool"]),
    ("empty_tools_line_and_nothing_disallowed",
     lambda root: new_fixture_agent(root, "implementer", "skills:", "  - fixture:handoff", "tools:"),
     ["find_forbidden_agent_tool"]),
    ("plugin_renamed_and_references_not",
     lambda root: update_fixture_file(root, ".claude-plugin/plugin.json", '"name": "fixture"', '"name": "renamed"'),
     ["find_missing_preload", "find_unreached_skill"]),
    ("crlf_checkout", convert_to_crlf, []),
    ("engine_skill_without_grant",
     lambda root: update_fixture_file(root, "skills/open/SKILL.md", r"(?m)^allowed-tools: .*\n", ""),
     ["find_missing_grant"]),
    ("sibling_file_runs_engine",
     lambda root: write_fixture_file(root, "skills/plan/steps.md", "Run `fixture next` after each agent."),
     ["find_missing_grant"]),
]


def failing_checks(root):
    return [check.__name__ for check in CHECKS if check(root)]


class ReferenceChecksTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.mkdtemp()
        cls.clean = os.path.join(cls.scratch, "clean")
        build_clean_fixture(cls.clean)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.scratch, ignore_errors=True)

    def test_reference_checks_repository_finds_nothing(self):
        # Arrange
        root = str(REPOSITORY)

        # Act
        failures = [failure for check in CHECKS for failure in check(root)]

        # Assert
        self.assertEqual(failures, [])

    def test_reference_checks_fixture_cases(self):
        for index, (condition, mutate, expected) in enumerate(CASES):
            outcome = "fails_" + "_and_".join(name.removeprefix("find_") for name in expected) if expected \
                else "finds_nothing"
            with self.subTest(f"{condition}_{outcome}"):
                # Arrange
                root = os.path.join(self.scratch, f"case-{index}")
                shutil.copytree(self.clean, root)
                mutate(root)

                # Act
                failing = failing_checks(root)

                # Assert
                self.assertEqual(failing, expected)


if __name__ == "__main__":
    unittest.main()
