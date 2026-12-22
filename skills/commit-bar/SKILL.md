---
name: commit-bar
description: The bar on the message of every commit the session and the implementers make in a change - the repository's own message rule first, otherwise a conventional commit whose type follows what it holds, the work item in the footer, and a hook never skipped. Held by audectra-change:open for a small change's commit, and preloaded into audectra-change:implementer and audectra-change:senior-implementer for the message their handoff gives their task's commit. It is not a request to commit anything.
user-invocable: false
---

# Commit messages

A change leaves one commit, a large one a commit per task, read later by
people and tools that sort them by their first line.

- **The repository's own rule comes first.** Look before the first commit:
  its `AGENTS.md`, `CLAUDE.md` or contributing guide, a commit-message
  linter's configuration, a commit hook. What it fixes holds, and this bar
  fills only what it leaves open.
- **Otherwise a conventional commit**, `<type>(<scope>): <subject>`. The
  type follows what this commit holds, never what the change is for: `feat`
  for behaviour gained, `fix` for behaviour corrected, `refactor`, `perf`,
  `test`, `docs`, `build`, `ci`, and `chore` for none of these. A test
  committed with the code it proves takes that code's type. The scope is
  one the repository's log already uses, or none; the subject says what the
  commit does, in the imperative, lower case, with no full stop.
- **The subject covers the whole commit**: what the change or the task was
  for, never a list of its parts.
- **The work item goes in the footer**, never in the subject, where
  the spec's frontmatter names one. A subject says what the code now does
  in words that hold once the tracker is forgotten; "address review" tells
  the log's reader nothing.
- **A hook is never skipped**: it is the repository's own check. A message
  it rejects is rewritten to what it asks and committed again, never forced
  past it.
