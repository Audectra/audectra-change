---
name: open
description: The one command of audectra-change, typed by the user to start a change from a request or a work item, or to take up one left open. Settles the spec with the user, has it reviewed and approved, then builds a small change itself, has it reviewed and closes it with one commit; a change one run cannot carry is handed on to be built by several agents. It is for the user to type, and a passing mention of a change opens nothing.
---

# Open

You are the session. The user's request, where they gave one: $ARGUMENTS

Every change goes through the same phases: spec, spec review, approval,
plan, build and code review, close. Most changes are small, and you build
those yourself.

## The records

A change's files live in `.audectra-change/<name>/` at the root of the
user's checkout, `<name>` in lowercase-kebab and also the change's branch.
Before the first one, write `.audectra-change/.gitignore` holding `*`: the
records are never committed from there.

`spec.md` is the draft, `approved.md` its copy as the user approved it,
`plan.md` the plan, `review-<n>.md` each code review, and `result.md` the
end: a change without one is open.

Look there first. Where a change is open, ask which to take up, whether to
drop one, or whether to start the new one; a request that plainly names one
is the answer. Before you leave an unfinished change, commit its work on
its branch. A dropped change gets a `result.md` that says so, and its
branch stays the user's.

**Taking one up**, go on from what the files and the branch show, never
from memory:

- no `approved.md`: the spec is a draft. Finish it and ask for the approval.
- `spec.md` differs from `approved.md`: show the difference and ask.
- approved, no `plan.md`: plan.
- `plan.md`: compare its start commit with the branch's log, and the files
  it lists as already uncommitted with `git status`. Whatever else is
  uncommitted is the change's own. With a commit and no review of it, the
  review is next.

## Asking

Ask only what the repository cannot answer and what would change the
result, together in one dialog, each option saying what it does and what it
trades off, your recommendation first. Research outside the repository
waits for those answers: they can make it needless.

## 1. Spec

Load `audectra-change:spec-bar`. Read the repository's `AGENTS.md` or
`CLAUDE.md` and the code the request touches, then ask, starting with the
goal as you understood it. With nothing to ask, go on: the user meets the
goal at the approval.

Say which kind the change is; do not ask. A **feature** changes what the
product does. A **bug** is reproduced first, on the code as it stands, and
its root cause found; a reproduction that shows the code doing what was
intended makes it a feature. A **spike** answers a question and builds
nothing.

Write `spec.md` from `${CLAUDE_PLUGIN_ROOT}/templates/spec.md`. For a work
item, the request is its text word for word, and its id goes in the
frontmatter.

Where the change writes text an agent reads, load
`audectra-change:guideline-bar` too: its run on the old text comes before
the approval.

## 2. Spec review

Start `audectra-change:critic` with the request word for word and the
spec's absolute path, and nothing else: anything more tells it what the
file meant. Settle each finding in the spec, or drop it for a reason. After
changing a statement, hold it against every other one: a finding applied in
one place alone is how two statements come to contradict.

## 3. Approval

Show the whole spec in your message, not a summary, with what you expect:
small, built by you as one commit, or large, built by several agents; and
the branch it starts from. End on one plain yes or no question, asked in
the message itself, since a dialog would hide the spec. The user may name
the other size.

On the yes, copy `spec.md` to `approved.md`. From here on, a change to the
goal, a statement or a decision, whoever asks for it, is made in `spec.md`,
shown as a difference and asked before it is built; on the yes, copy again.

**Large** is a change one run cannot carry, or one the user wants built
that way. One run carries a feature across several projects with its tests,
more than a thousand lines; that parts could be built side by side is no
reason. Open `audectra-change:plan-stage` for it.

## 4. Plan

No question. Write `plan.md` in a few lines:

- the branch, and the commit it starts from;
- the files that already hold uncommitted work, from `git status`: they are
  the user's;
- the files the change touches;
- the setup a fresh checkout needs, and the checks this diff can affect, as
  commands. The full test suite is among them only where the repository
  asks for it or you cannot tell which checks are affected. It then runs
  once in the whole change, at the end, and never on the unchanged code.

Where the change needs a file that holds the user's uncommitted work, ask
them to commit it or put it away first.

## 5. Build and code review

1. Create the branch and build what the spec says. A bug starts with its
   test, run and seen to fail on the unfixed code; keep that output in
   `plan.md`. The code never names the change, its records or a statement's
   number: its next reader has none of them.
2. Run the affected checks, all but the full suite.
3. Commit the change's own files, by path, with a message to
   `audectra-change:commit-bar`.
4. Make the reviewer's worktree with
   `git worktree add --detach .audectra-change/<name>/worktree <commit>`,
   and start `audectra-change:reviewer` with these lines and nothing about
   how you built it: the worktree, the commit and the one before it,
   `approved.md`, the setup and the checks from `plan.md`, for a bug the
   test that must fail without the fix, for agent text the two transcripts,
   and `.audectra-change/<name>/review-<n>.md` to write, all paths absolute.
   Remove the worktree once it returns.
5. Check each finding in the code before you act on it, fix what holds, run
   the checks the fix can affect, and amend the commit. Only where a fix
   changed behaviour, a second, fresh reviewer reads the new commit, with
   the first review named. What it still finds goes to the user.
6. Where the plan has the full suite, run it now, once. After a fix it asks
   for, rerun what failed.

**A build that proves too big** for one run stops. Tell the user, and ask
whether to commit the work as the base for a large change or to discard it.

## 6. Close

Write `result.md` from `${CLAUDE_PLUGIN_ROOT}/templates/result.md`, for a
reader who has only the diff; it is also the pull request's text. Its title
reads like the commit's subject. It says what each statement became, what
no run verified, and what the user should check by hand.

Where the user's `CLAUDE.md` or the repository's `AGENTS.md` names a place
for change records, copy `spec.md` and `result.md` there, in a folder of
the change's name, and amend the commit with them where that place is in
the repository. Where none is named, copy nothing and do not ask.

Tell the user what was built, what is unverified, what to check, and the
branch it is on. Never push: merging and pushing are theirs.

**Feedback reopens the change** while its branch is unmerged: remove
`result.md`, go on from the phase the feedback touches, and amend the
commit, or add one where the branch is already pushed.

## A spike

Its spec holds the goal and the question, with what would be done
differently on each answer. It takes the approval, and no spec review, plan,
branch or code review. Answer it in a scratch worktree under the change's
folder, removed afterwards with its code. `result.md` holds the answer under
Built, with the evidence for it to `audectra-change:evidence-bar`.
