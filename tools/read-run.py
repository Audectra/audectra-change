#!/usr/bin/env python3
"""Read the transcript of a walked run of the plugin.

    python tools/read-run.py <session.jsonl> seat
    python tools/read-run.py <session.jsonl> calls [--width N]
    python tools/read-run.py <session.jsonl> agents [--width N]
    python tools/read-run.py <session.jsonl> stats

seat    what the user saw and decided: the session's messages, every
        question with its options, every answer, with times.
calls   every tool call of the session and every result that was an error.
agents  the same for each sub-agent of the session, in the order they ran.
stats   per run: agent, model, turns, tokens, first and last timestamp;
        and the permission modes the session recorded.

Claude Code keeps a session at
~/.claude/projects/<directory, every non-alphanumeric character as ->/
<session-id>.jsonl, and its sub-agents in <session-id>/subagents/ beside
it. Standard library only; a developer's tool, never copied into a
repository the plugin is used in.
"""
import glob
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def records(path):
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            try:
                yield number, json.loads(line)
            except ValueError:
                continue


def stamp(record):
    return (record.get("timestamp") or "")[11:19]


def blocks(record):
    content = record.get("message", {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content or []


def result_text(block):
    content = block.get("content")
    if isinstance(content, list):
        content = " ".join(x.get("text", "") for x in content if isinstance(x, dict))
    return str(content)


def noise(text):
    return text.startswith("Base directory for this skill") or "<command-" in text \
        or "<local-command" in text or text.startswith("<system-reminder>")


def seat(path):
    asked = set()
    for number, record in records(path):
        kind = record.get("type")
        if kind not in ("user", "assistant"):
            continue
        for block in blocks(record):
            what = block.get("type")
            if what == "text":
                text = block["text"]
                limit = 100 if noise(text) else 4000
                print(f"{number} {stamp(record)} {kind.upper()}: {text[:limit]}")
                typed = re.search(r"<command-args>(.+?)</command-args>", text, re.S)
                if typed:
                    print(f"{number} {stamp(record)} USER TYPED: {typed.group(1)[:4000]}")
            elif what == "tool_use" and block["name"] == "AskUserQuestion":
                asked.add(block["id"])
                for question in block["input"].get("questions", []):
                    print(f"{number} {stamp(record)} ASK [{question.get('header')}] "
                          f"{question['question']}")
                    for option in question.get("options", []):
                        print(f"      - {option['label']}: {option.get('description', '')}")
            elif what == "tool_use" and block["name"] in ("Skill", "Agent", "Task"):
                print(f"{number} {stamp(record)} {block['name'].upper()}: "
                      f"{json.dumps(block['input'], ensure_ascii=False)[:200]}")
            elif what == "tool_result" and block.get("tool_use_id") in asked:
                print(f"{number} {stamp(record)} ANSWER: {result_text(block)[:1500]}")


def calls(path, width):
    for number, record in records(path):
        if record.get("type") not in ("user", "assistant"):
            continue
        for block in blocks(record):
            what = block.get("type")
            if what == "tool_use":
                arguments = json.dumps(block["input"], ensure_ascii=False)
                print(f"{number} {stamp(record)} {block['name']}: {arguments[:width]}")
            elif what == "tool_result" and block.get("is_error"):
                print(f"{number} {stamp(record)} ERROR: {result_text(block)[:width]}")


def agent_files(path):
    folder = os.path.join(os.path.splitext(path)[0], "subagents")
    found = []
    for transcript in glob.glob(os.path.join(folder, "*.jsonl")):
        meta = {}
        meta_path = transcript[:-len(".jsonl")] + ".meta.json"
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
        first = next((r.get("timestamp") for _, r in records(transcript)
                      if r.get("timestamp")), "")
        found.append((first, transcript, meta))
    if not found:
        print(f"no sub-agent transcripts under {folder}: either none ran, or "
              "this is not where the session keeps them", file=sys.stderr)
    return sorted(found, key=lambda entry: entry[:2])


def stats_of(path):
    usage, models, modes, first, last = {}, set(), {}, "", ""
    for _, record in records(path):
        if record.get("timestamp"):
            first = first or record["timestamp"]
            last = record["timestamp"]
        if record.get("permissionMode"):
            modes[record["permissionMode"]] = modes.get(record["permissionMode"], 0) + 1
        message = record.get("message", {})
        if record.get("type") == "assistant" and message.get("usage"):
            usage[message.get("id")] = message["usage"]
            models.add(message.get("model"))

    def total(key):
        return sum(u.get(key, 0) for u in usage.values())

    return {
        "models": ", ".join(sorted(m for m in models if m)),
        "turns": len(usage),
        "input": total("input_tokens"),
        "output": total("output_tokens"),
        "cache read": total("cache_read_input_tokens"),
        "cache written": total("cache_creation_input_tokens"),
        "from": first[11:19],
        "to": last[11:19],
    }, modes


def stats(path):
    numbers, modes = stats_of(path)
    print("session |", " | ".join(f"{k}: {v}" for k, v in numbers.items()))
    print("permission modes |", modes or "none recorded")
    for _, transcript, meta in agent_files(path):
        numbers, _ = stats_of(transcript)
        label = f"{meta.get('agentType', '?')} — {meta.get('description', '')}"
        print(label, "|", " | ".join(f"{k}: {v}" for k, v in numbers.items()))


def main(argv):
    if len(argv) < 3 or argv[2] not in ("seat", "calls", "agents", "stats"):
        print(__doc__, file=sys.stderr)
        return 2
    path, view = argv[1], argv[2]
    width = int(argv[argv.index("--width") + 1]) if "--width" in argv else 240
    if view == "seat":
        seat(path)
    elif view == "calls":
        calls(path, width)
    elif view == "stats":
        stats(path)
    else:
        for _, transcript, meta in agent_files(path):
            print(f"=== {meta.get('agentType', '?')} — {meta.get('description', '')} "
                  f"({os.path.basename(transcript)})")
            calls(transcript, width)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
