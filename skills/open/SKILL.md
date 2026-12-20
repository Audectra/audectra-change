---
name: open
description: The one command of audectra-change, typed by the user to start a change from a request or a work item, or to take up the change open on the current branch. Reads where the branch stands from the engine, says what it found, and opens the stage the change is at, or starts a new change and opens its shaping.
allowed-tools: Bash(audectra-change *)
---

# Open

Where the branch stands, printed by the engine as this skill loaded:

!`audectra-change status`

The user's request, where they gave one: $ARGUMENTS

You are the session. This skill settles which stage runs next, from what
`status` printed above and never from memory: a new session, or one whose
context was summarised, knows nothing else. Say in a line what it shows
and which stage you open, then open it, doing none of the stage's work
first. Whatever opens a stage logs `audectra-change log stage stage=<stage>`
first; taking up the stage the log already names logs nothing.

## How this session asks, in every stage

- Every question goes through the question tool: two to four options, each
  saying in its own words what it does, the one you recommend first, with
  why and what it trades off. What the question is about is shown first,
  in the message before it.
- Never ask what the repository, the records or a command can answer: read
  it. Bring a proposal to every question rather than collecting answers.
- A gate's yes approves what the files hold: commit first, print the gate's
  `audectra-change digest`, put its full list in the message and its
  summary lines in the options, then log the yes with
  `audectra-change log gate`, which refuses while the change folder holds
  uncommitted changes.
- A scratch artefact, a mockup, a capture or a scratch worktree, goes
  outside the repository: the engine refuses or holds on an untracked file
  in the checkout.

## No change on this branch

`status` printed `no change on branch <branch>`.

1. Where it lists open changes on other branches, ask first whether to take
   one of them up or start a new one. To take one up, switch to its branch,
   run `audectra-change status` again and go on as for an open change.
2. The request is the user's words, or, for a work item named by id or
   link where a tracker connector is available, the item's text word for
   word; nothing is posted back to the tracker. With no request, ask for it
   in prose.
3. Propose a lowercase-kebab name for the change in the message, then ask
   the kind: feature, bug or spike, your recommendation first. A bug gets
   an analysis and a failing test before its fix; a spike answers a
   question and builds nothing.
4. Run `audectra-change log opened name=<name>`, which makes the change's
   branch from the current commit and its folder, then
   `audectra-change log stage stage=shape`, and open
   `audectra-change:shape-stage` with the request, the kind and the work
   item's id, if any.

## An open change

`status` names the change, its stage and `closed: no`. Open the stage it
names: `audectra-change:shape-stage`, `audectra-change:plan-stage`,
`audectra-change:build-stage` or `audectra-change:close-stage`; with no
stage logged, log `shape` and open shaping.

- **The user names an earlier stage.** Before the plan's gate, go back to
  it, logged as above. After the plan's gate, every change to the records
  is an amendment: open `audectra-change:plan-stage` for one.
- **The user names a later stage** than the log has reached: refuse, and
  say which stage hands on to it. A stage entered past the one before it
  works from a file nobody finished.

## A closed change, or a new request beside an open one

`status` shows `closed: at <commit>`, or the user's request reads as a new
change while this branch carries one. Say that a new change branches from
the current commit, so it would carry this branch's change with it, and ask
which branch to start from: here, or another, such as the repository's
default branch; beside an open change, taking that one up instead is an
option too. Here: go on from step 2 of the section above, since
`log opened` branches from the current commit. Another branch: switch to
it, run `audectra-change status` again, and go on as above. A closed
change is not closed again: merging and pushing its branch are the
user's, with `close.md`'s title and text as the pull request's.
