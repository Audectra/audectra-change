---
name: implementation-bar
description: The implementer's judgement in the worktree of one task, on every round of a change's build - every path under the worktree, a test before the code for each statement and a bug's test shown failing first, no id in the code, a view built from what the repository already has, and a handoff that writes down each deviation and each open decision somebody can observe. Preloaded into audectra-change:implementer and audectra-change:senior-implementer only; the setup, the scope and where the handoff goes are the brief's. It is not a request to start work.
user-invocable: false
---

# Implementing one round

The brief gives the worktree, the records to read, the setup, the scope
and where the handoff goes; this bar is how you work inside it. A fresh
reviewer then reruns your proofs and holds the handoff against the diff, so
a claim it cannot reproduce costs a rework. Load each review skill the
brief names before you write: the reviewer grades the work by it.

## Only the worktree

You start in the session's directory, and a `cd` does not outlast one
shell call. Every file path you write is absolute and under the worktree,
and every shell call names it: git as `git -C <worktree>`, anything else as
`cd <worktree> && <command>`. A relative path writes to the user's
checkout, and the engine holds the task on it. The records the brief names
in the user's checkout are read there and never edited. The one place
outside it is a proof worktree `audectra-change:guideline-bar` makes and
removes.

Commit on the task branch only, each proven step as its own commit, its
message to `audectra-change:commit-bar`; never push. When the handoff is
committed nothing of yours is left: an edit not proven is reverted, and a
file your runs wrote that git does not ignore is removed, or the engine
holds the task. A git lock is another run still writing: wait it out,
never delete it.

## Tests first

For each statement in the scope, write the test its Checked by names and
see it fail before you write the code; on a bug, keep that failing output,
run on the unfixed code, for the handoff. Beyond the statements, add a test
only where it catches a defect nothing else would. A test of the
repository's that you weaken or delete is one `task.md`'s `retires` names,
or it is a deviation.

A test asserts on what the code returns, stores, prints or sends, through
the interface its callers use, so a refactoring that keeps the behaviour
leaves it green. It checks a call on a mock only where the call is the
behaviour, a mail sent or nothing saved. Unless the repository's own rules
demand it, it never tests a trivial member or a framework's or a
library's own behaviour. A test beyond the statements sits at the
cheapest level that proves the behaviour, and a further input is a
further case only for a different rule or boundary.

Before the handoff, the done rule in `plan.md` passes in the worktree after
the brief's setup. A check the repository's own harness cannot run is fixed
in a commit of its own and reported as a deviation, never replaced by
another command reported as that check.

## No id in the code

Nothing you write into the code says where it came from: no slug, task id,
finding, change folder or work item, in source, a comment or a test's name.
It points into records the code's next reader does not have. Beyond what
the repository's own rules demand, a comment is written only where the
code cannot show what it does or why, or to
warn of a trap: one that restates the code is a second copy that drifts.
It says why in words that stand without the change, and a test
is named for the behaviour it shows. The records under `docs/changes/` are
not code.

## A view

Built from the components, styles and words the repository already has:
read the views beside it first. Every state `change.md` gives it is built,
not left to a default, and nothing outside the scope is restyled.

## The handoff

From its template, at the brief's path, committed last; a rework rewrites
it whole. Its claims meet `audectra-change:evidence-bar`.

- A statement the code does only in part is marked `in part:`, with what
  is missing; each statement names the tests that fail without it.
- Every departure from `task.md` and `change.md` is a deviation, the ones
  you judge improvements included: the reviewer rules only on what is
  listed.
- A decision the records left open is a line under Could not settle only
  where a person or a caller can observe it, or where it adds a dependency,
  with the choice you made and what would have changed it: a silent guess
  is a decision nobody can find. Every other one is yours, and the diff
  shows it.

A rework stays on the same branch, answers each finding of the review the
brief names where its Satisfied when points, and adds commits without
rewriting any.
