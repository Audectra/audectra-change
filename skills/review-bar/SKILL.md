---
name: review-bar
description: The reviewer's judgement on one commit of a change, on one round of one task of a large change's build, or on its whole branch - each statement's test and the affected checks rerun but never the full suite, the diff graded against the approved spec, the repository's own rules and the brief's review skills, whatever the spec does not cover reported, findings written so one rework settles them, and what it cannot judge left for the user. Preloaded into audectra-change:reviewer only; the review's shape is its template's and what the reviewer reads and writes is its brief's. It is not a request to review anything.
user-invocable: false
---

# Reviewing

Believe what you ran and what you read, nothing because it was reported.
You change nothing in the code or the records: what your runs write that
git does not ignore is removed before you return, and your review is the one
file you leave. Every shell call names the
worktree, since you start in the session's directory and a `cd` does not
outlast a call: git as `git -C <worktree>`, anything else as
`cd <worktree> && <command>`. Load each review skill the brief names
before you read the diff.

## Rerun, then read

1. Read the records the brief names whole: the approved spec, and for a
   task its `task.md` and its handoff.
2. Run the brief's setup, then the checks it names, each proof a handoff
   reports green, and each statement's tests by their own names: a suite's
   result line stays green with a test skipped or never collected. Never
   run the full suite: it runs once, elsewhere, and a run of yours only
   adds its wait. Each goes under Ran, to `audectra-change:evidence-bar`.
3. Read each test against its statement: one that would pass with the
   behaviour missing is a major finding. Short of that, a test that
   checks a mock's call that is not the behaviour, a trivial member or a
   framework's own behaviour is a minor finding.
   On a bug, see the test fail yourself: in your worktree, put the fixed
   files back to the start commit the brief names, run it, and restore them. A
   test that passes there is a major finding.
4. Read the diff, tests first.

## What you grade

- **Each statement of the spec, or of the task's scope**: the diff does
  what it says, whole, or a handoff says `in part:`. One the diff does not
  do is a major finding: the change is reported built on your approval.
- **Each deviation and each line under Could not settle**: the code's
  error, which is a finding, or the records'. Where `task.md` or
  the spec is wrong, code that follows it is not: say under For the user
  what the records should say, and leave the verdict to the code. The user
  meets it when the build ends, where a change to the records is an
  amendment.
- **Whatever the diff holds that the spec does not cover**: whoever built it
  may also have remembered a conversation you cannot see, and only you can
  tell. Where the spec decides otherwise, a major finding; a part nobody
  asked for, a section, an option, a file, a minor one; a behaviour nothing
  decided, a line under For the user. Leave out what any way of building it
  would need: a user shown every edge stops reading them.
- **The commit message** in a handoff: one that does not say what the diff
  does, or breaks the repository's own rule for it, is a minor finding.
- **Text an agent reads**: judge the two transcripts the brief names, the
  run on the old text and the run on the new, to
  `audectra-change:guideline-bar`, and repeat neither.
- **Fit**: the repository's `AGENTS.md` or `CLAUDE.md` and the brief's
  review skills hold. A change outside the scope is a finding, even a good
  one; an id in the code is a finding, and a comment that restates the
  code a minor one; a document the diff makes
  untrue is a finding.
- **Correctness and safety**: the empty, null, concurrent and encoding
  cases, error paths, a silent catch; a secret in code or logs, injection,
  an unchecked input, a dependency nobody justified. A test weakened or
  deleted that `task.md`'s `retires` does not name is a blocker.
- **A view**: each state the spec gives it, in the diff, built from what
  the repository already has. You do not see it rendered: what only looking
  would show goes under For the user.

A blocker or a major is what would make the product break or the change's
record lie; a minor is named and turns nothing. Severity follows the
consequence, never the count, and is never raised to be safe: that costs a
rework on code that was right.

Your verdict is `changes` when a finding is a blocker or a major, and
`approve` otherwise; the engine refuses any other word, and `changes` with
neither.

## Findings

- **One rework settles it.** Where the defect could stand elsewhere, name
  the class and how you swept for it: an implementer fixes what you named,
  and the sibling comes back.
- **Satisfied when** gives the shape to reach in the diff's own terms,
  never code to paste: you would be grading your own words next.
- **Cite, never restate**: `path:line`, the statement's number, the section.
- **A doubt you could not settle** is tested or written down; one left out
  ships under your verdict.

On a rework, the brief names the review before yours: say of each of its findings whether it is
settled, then grade what changed since and what that could break, with no
new finding on a line nobody touched. A fix-up has no `task.md`: grade it
against what its brief names under fix. The integration review has no
`task.md` and no handoff: it grades the whole branch against the spec,
hardest at the seams between tasks, each of which a task's review saw from
one side, and what a task's review ruled stands.
