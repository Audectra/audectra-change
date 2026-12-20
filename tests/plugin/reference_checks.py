"""The references between the plugin's files. Each fails silently when it
goes stale: nothing errors, and a session or an agent just runs without the
rule it was meant to have. Each find_ function returns its failures for a
plugin root, one line each; an empty list means it passed."""

import json
import os
import re

# Directories a link check never walks into.
SKIPPED_DIRECTORIES = {".git", ".idea", ".worktrees"}


def read_text(path):
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as stream:
        return stream.read()


def read_lines(path):
    """The lines of a file split at CRLF, CR or LF, without a last empty
    line after a final line break."""
    text = read_text(path)
    if not text:
        return []
    lines = re.split(r"\r\n|\r|\n", text)
    if lines[-1] == "":
        lines.pop()
    return lines


def plugin_name(root):
    manifest = os.path.join(root, ".claude-plugin", "plugin.json")
    # Only the top-level name prefixes the scoped references; author.name
    # never does.
    with open(manifest, encoding="utf-8-sig") as stream:
        name = json.load(stream).get("name")
    if not name:
        raise ValueError(f"no name in {manifest}")
    return name


def relative_path(root, path):
    return os.path.relpath(path, root).replace("\\", "/")


def is_markdown(name):
    return os.path.splitext(name)[1].lower() == ".md"


def skill_directories(root):
    """(name, full path) of each directory under skills/."""
    skills = os.path.join(root, "skills")
    if not os.path.isdir(skills):
        return []
    return [(entry.name, entry.path) for entry in sorted(os.scandir(skills), key=lambda e: e.name)
            if entry.is_dir()]


def agent_files(root):
    """(file name, base name, full path) of each .md file under agents/."""
    agents = os.path.join(root, "agents")
    if not os.path.isdir(agents):
        return []
    return [(entry.name, os.path.splitext(entry.name)[0], entry.path)
            for entry in sorted(os.scandir(agents), key=lambda e: e.name)
            if entry.is_file() and is_markdown(entry.name)]


def plugin_files(root):
    """Every file under skills/ and agents/."""
    files = []
    for directory in ("skills", "agents"):
        path = os.path.join(root, directory)
        if not os.path.isdir(path):
            continue
        for parent, directories, names in os.walk(path):
            directories.sort()
            files.extend(os.path.join(parent, name) for name in sorted(names))
    return files


def markdown_files(directory):
    files = []
    entries = sorted(os.scandir(directory), key=lambda e: e.name)
    files.extend(entry.path for entry in entries if entry.is_file() and is_markdown(entry.name))
    for entry in entries:
        if entry.is_dir() and entry.name.lower() not in SKIPPED_DIRECTORIES:
            files.extend(markdown_files(entry.path))
    return files


def is_skill(root, name):
    return os.path.isfile(os.path.join(root, "skills", name, "SKILL.md"))


def frontmatter_lines(path):
    """The lines between a file's first two --- lines."""
    lines = read_lines(path)
    result = []
    for line in lines[1:]:
        if line == "---":
            break
        result.append(line)
    return result


def frontmatter_value(path, key):
    pattern = re.compile("^" + re.escape(key) + r":\s*(.*?)\s*$")
    for line in frontmatter_lines(path):
        match = pattern.search(line)
        if match:
            return match.group(1)
    return ""


def frontmatter_list(path, key):
    """A block list comes back one entry per item; a value on the key's own
    line comes back as that one entry. A skill list written as [a, b] so
    names no skill, while a grant written on its key's line is found."""
    pattern = re.compile("^" + re.escape(key) + r":\s*(.*?)\s*$")
    entries = []
    in_list = False
    for line in frontmatter_lines(path):
        match = pattern.search(line)
        if match:
            in_list = True
            if match.group(1):
                entries.append(match.group(1))
        elif re.search(r"^\S", line):
            in_list = False
        elif in_list:
            item = re.search(r"^\s*- (.*?)\s*$", line)
            if item:
                entries.append(item.group(1))
    return entries


def scoped_references(path, plugin):
    """The names written as <plugin>:<name> in a file, each once."""
    text = read_text(path)
    references = []
    for match in re.finditer(re.escape(plugin) + ":[a-z][a-z0-9-]*", text):
        name = match.group(0)[len(plugin) + 1:].rstrip("-")
        if name not in references:
            references.append(name)
    return references


def find_name_mismatch(root):
    """A skill is found by its directory and an agent by its file, while the
    loader goes by the name inside: a mismatch means every reference to it
    resolves here and finds nothing at run time."""
    failures = []
    for directory, path in skill_directories(root):
        file = os.path.join(path, "SKILL.md")
        if not os.path.isfile(file):
            failures.append(f"skills/{directory}: no SKILL.md")
            continue
        name = frontmatter_value(file, "name")
        if name != directory:
            failures.append(f"skills/{directory}/SKILL.md: name '{name}' is not the directory")
    for file_name, base_name, path in agent_files(root):
        name = frontmatter_value(path, "name")
        if name != base_name:
            failures.append(f"agents/{file_name}: name '{name}' is not the file name")
    return failures


def find_missing_preload(root):
    """An agent that preloads a skill which does not exist runs without that
    bar, and one that preloads by a bare name can be handed a skill of that
    name from outside the plugin."""
    plugin = plugin_name(root)
    failures = []
    for file_name, _, path in agent_files(root):
        for entry in frontmatter_list(path, "skills"):
            if not entry:
                continue
            if not entry.startswith(f"{plugin}:"):
                failures.append(
                    f"agents/{file_name}: preloads '{entry}', which is not scoped to this plugin and can be "
                    f"taken by a skill of that name outside it; write {plugin}:<name>")
                continue
            skill = entry[len(plugin) + 1:]
            if not is_skill(root, skill):
                failures.append(f"agents/{file_name}: preloads '{entry}', and there is no skills/{skill}/SKILL.md")
    return failures


def find_unresolved_reference(root):
    """A <plugin>:<name> that names no skill and no agent is a hand-over to
    nothing: the next stage is not opened, the agent is not found."""
    plugin = plugin_name(root)
    failures = []
    for file in plugin_files(root):
        for reference in scoped_references(file, plugin):
            agent = os.path.join(root, "agents", f"{reference}.md")
            if not is_skill(root, reference) and not os.path.isfile(agent):
                failures.append(f"{relative_path(root, file)}: {plugin}:{reference} names no skill and no agent")
    return failures


def find_unreached_skill(root):
    """A skill that no agent preloads and no other skill or agent file names
    binds nobody. The one exception is open, the entry a user starts."""
    plugin = plugin_name(root)
    prefix = re.compile("^" + re.escape(plugin) + ":")
    preloaded = [prefix.sub("", entry, count=1)
                 for _, _, path in agent_files(root)
                 for entry in frontmatter_list(path, "skills")]
    files = plugin_files(root)
    failures = []
    for skill, path in skill_directories(root):
        if skill == "open":
            continue
        own = path + os.sep
        reached = skill in preloaded or any(
            skill in scoped_references(file, plugin) for file in files if not file.startswith(own))
        if not reached:
            failures.append(f"skills/{skill}: no agent preloads it and nothing names {plugin}:{skill}")
    return failures


def find_broken_link(root):
    """A link to a sibling file that is not there sends a reader to nothing.
    Links inside fenced code blocks are examples and are not followed."""
    failures = []
    for file in markdown_files(root):
        fenced = False
        directory = os.path.dirname(file)
        for line in read_lines(file):
            if re.search(r"^\s*(```|~~~)", line):
                fenced = not fenced
                continue
            if fenced:
                continue
            for link in re.finditer(r"\]\(([^) ]*)\)", line):
                target = re.sub(r"#.*$", "", link.group(1))
                if not target or re.search(r"^(https?|mailto):", target, re.IGNORECASE):
                    continue
                # Joined as text, as a leading slash in a link still means
                # a path beside the file.
                if not os.path.exists(directory + os.sep + target):
                    failures.append(f"{relative_path(root, file)}: link to '{target}', which does not exist")
    return failures


def find_forbidden_agent_tool(root):
    """An agent that can spawn agents or ask the user breaks the build
    stage: a delegated review is one nobody recorded, and no user is there
    to answer. With a tools: list, neither tool is on it; without one, both
    are disallowed."""
    failures = []
    for file_name, _, path in agent_files(root):
        tools = frontmatter_value(path, "tools")
        disallowed = frontmatter_value(path, "disallowedTools")
        if tools:
            for tool in ("Agent", "Task", "AskUserQuestion"):
                if re.search(rf"\b{tool}\b", tools):
                    failures.append(f"agents/{file_name}: tools lists {tool}")
        else:
            for tool in ("Agent", "AskUserQuestion"):
                if not re.search(rf"\b{tool}\b", disallowed):
                    failures.append(f"agents/{file_name}: no tools list, and disallowedTools lacks {tool}")
    return failures


def find_missing_grant(root):
    """A skill that runs the engine without the grant key has the call
    skipped in auto mode, the mode the plugin runs in, with nothing to show
    it. A skill counts as running the engine where any of its files has the
    command's name after a backtick or at the start of a line, then a
    lowercase word: how a call is written in code, and rarely in prose."""
    plugin = plugin_name(root)
    grant = f"Bash({plugin} *)"
    call = re.compile(r"(?:`|^[ \t]*)" + re.escape(plugin) + r"[ \t]+[a-z]", re.MULTILINE)
    failures = []
    for directory, path in skill_directories(root):
        file = os.path.join(path, "SKILL.md")
        if not os.path.isfile(file):
            continue
        runs = False
        for parent, _, names in os.walk(path):
            if any(call.search(read_text(os.path.join(parent, name))) for name in names):
                runs = True
                break
        if not runs:
            continue
        if not any(grant in entry for entry in frontmatter_list(file, "allowed-tools")):
            failures.append(f"skills/{directory}/SKILL.md: runs the engine and lacks allowed-tools: {grant}")
    return failures


CHECKS = [
    find_name_mismatch,
    find_missing_preload,
    find_unresolved_reference,
    find_unreached_skill,
    find_broken_link,
    find_forbidden_agent_tool,
    find_missing_grant,
]
