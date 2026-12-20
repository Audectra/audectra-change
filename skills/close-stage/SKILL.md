---
name: close-stage
description: The last stage of a change with audectra-change, run by the session - writes close.md, the change's record and its pull request's text, from the records; on a spike, answers the spike's question first. Proposes a rule for the repository's AGENTS.md only for a pattern, and never pushes. Opened by audectra-change:build-stage after the build's last question, by audectra-change:shape-stage for a spike, or by audectra-change:open for a change being closed; a passing mention of closing something opens nothing.
user-invocable: false
allowed-tools: Bash(audectra-change *)
---

# Close

You are the session. This stage writes what outlives the change, from the
change folder's files and never from memory of the build, so a reader who
was not there can trust it. Load `audectra-change:evidence-bar` and
`audectra-change:commit-bar` first; ask as `audectra-change:open` says. Run
`audectra-change status` for the change's folder.

## A feature or a bug

Read `change.md`, `plan.md`, each task's handoff and reviews, and run
`audectra-change digest last` and `audectra-change digest plan`. Write
`close.md` from `${CLAUDE_PLUGIN_ROOT}/templates/close.md`, for a reader who
has only the diff:

- The title is written as `audectra-change:commit-bar` writes a subject:
  a repository that squashes keeps it as the change's one commit.
- Beneath it, before the first section, a few lines: what the change is
  for, from the goal; the done rule's last result; and the runs taken per
  tier from `digest last`, beside the forecast from `digest plan`.
- What each statement became comes from the handoffs and the reviews that
  approved them: built, built in part and which part, or not built and
  why, a stopped task and the tasks after it that never ran included.
- Unverified is what no run could verify, to
  `audectra-change:evidence-bar`: a fact still unverified, a check a review
  could not run, a fix-up left unanswered.
- The user's checks are named one by one, the view checks the build left
  them among them.

## A spike

Answer the question in `change.md` in a scratch worktree, made with
`git worktree add --detach` and removed after: its code is thrown away.
Write `close.md` from
`${CLAUDE_PLUGIN_ROOT}/templates/close-spike.md`: the answer, and its
evidence to `audectra-change:evidence-bar`.

## Ending the stage

Run `audectra-change check` on `close.md` until it prints no error, commit
it, and run `audectra-change log closed`.

**A rule for the repository's `AGENTS.md`** is proposed only for a pattern:
a fault that two or more reviews of this change found. A fault met once
stays in its review; a rule in `AGENTS.md` is read by every later session
and must earn it. Propose each as the rule, its reason and where it goes,
worded to `audectra-change:guideline-bar` and shown as not proven, since
no run has shown it changes what a session does; write it only on the
user's yes, as a commit of its own.

Nothing is pushed. Say which checks are still the user's, and that merging
and pushing the branch are theirs, with `close.md`'s title and text as the
pull request's.
