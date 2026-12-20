---
name: plan-stage
description: The second stage of a feature or a bug with audectra-change, run by the session - writes plan.md and each task's task.md from change.md, has the critic read change.md, and asks the plan's gate; after that gate it takes every amendment to change.md, plan.md or a task.md and asks its gate. Opened by audectra-change:shape-stage, by audectra-change:open, or by audectra-change:build-stage for an amendment; a passing mention of a plan opens nothing.
user-invocable: false
allowed-tools: Bash(audectra-change *)
---

# Plan

You are the session. This stage settles, in files, what the build is held
to, and writes no code. Load `audectra-change:change-bar`,
`audectra-change:evidence-bar` and `audectra-change:commit-bar` before the
first file, and `audectra-change:guideline-bar` where the change writes
text an agent reads; ask as `audectra-change:open` says.

Run `audectra-change status` for the change's folder, and read
`change.md` whole. `audectra-change digest amendment` tells the two cases
apart: before the plan's gate it refuses with `there is no plan gate yet`,
and this is the plan; after it, every edit is an amendment, below. Where
it prints that nothing differs and you do not know what to amend, as
after a session cut off, ask the user; with nothing to amend, log
`audectra-change log stage stage=build` and open
`audectra-change:build-stage`.

## plan.md

From `${CLAUDE_PLUGIN_ROOT}/templates/plan.md`:

- **The done rule**: the repository's own commands for a fresh checkout,
  its setup and its checks, from its `AGENTS.md`, `CLAUDE.md`, CI or
  build files; never a second definition of done. `done` runs each command
  in bash and the agents run them in their own shell, so each is a plain
  command that runs the same in both. Whether it passes on the code as it
  stands is a fact like any other: run it in a scratch worktree, never
  through the engine's `done`, whose result
  would count against the build. A rule red before any task is the user's
  question before the gate: fix it as the first task, or repair it outside
  this change.
- **The facts** the tasks rest on, each with its evidence to
  `audectra-change:evidence-bar`, checked now where it can be: read the
  lines yourself, run the command. What cannot be checked here is
  `unverified`, never left out to make the plan read clean.
- **The review skills** the repository brings for its stack, if any, one
  `- <skill>` per line and nothing else on it: the engine drops a line
  with more on it, and nothing says so. Where the change writes text an
  agent reads, `audectra-change:guideline-bar` is among them.
- **The tasks**, by id.

## The tasks

A change is one task. One run carries a feature across several projects
with its tests, more than a thousand lines, and each further task costs an
implementer and a reviewer run, and the plan an integration review. Split
only a change clearly larger than that, along a contract between the parts;
that parts could run side by side is no reason. Two tasks have their place
beside it: the one that first makes a red done rule green, and the one an
amendment adds after a merge.

Each `tasks/<id>/task.md`, from `${CLAUDE_PLUGIN_ROOT}/templates/task.md`,
holds its tier, the tasks it waits for, its statements, its files and the
tests it retires, and in its text only:

- a contract with another task, in its exact shape, in the task that makes
  it; the task that uses it waits for that one;
- what the user decided that `change.md` does not say, a red done rule to
  repair among it.

It never says how the code does it: no algorithm, no order of file
operations, no framework feature to use or leave out; that is decided where
the code is written. For a change's one task the text is often empty, and
`files` may name folders; tasks that can run together name each file, since
`check` finds a shared one by its name alone.

**The tier**: `high` for a task that writes or changes a guideline (a
skill, an agent file, an `AGENTS.md` or a `CLAUDE.md`), since no check
shows such text done badly; otherwise `standard`, whose work the checks
and the review grade.

Read each task's file in order, as its implementer will, before the gate:
a proof that cannot pass yet, a file the work needs and `files` lacks, and
one thing stated two ways each cost a round once the build has started.

## The critic

The critic reads every `change.md` once before the plan's gate, however
small the change: `audectra-change check` on `plan.md` prints an error until
the log has its run. Commit, and start
`audectra-change:critic` with `change.md`'s absolute path as its whole
prompt: anything more tells it what the file meant. When it returns,
write each finding as it came, one line each, under `## Critic's findings`
at the end of `change.md`, commit, and run
`audectra-change log run agent=critic`: until then the findings exist
only in this conversation. Then apply each to `change.md` and the tasks,
or reject it with its reason, saying which on its line, and commit. There
is no second reading.

## The gate

Run `audectra-change check` on `change.md`, `plan.md` and each `task.md`
until none prints an error, and commit. Run `audectra-change digest plan`,
then ask: approve, or revise first. The digest shows neither the gaps nor
the design: name in the message and in the approving option each gap listed
because no design can close it, and whatever the user had approved or
chosen that is gone since. On a revision, change the files,
commit and ask again. On the yes, `audectra-change log gate gate=plan`,
then `audectra-change log stage stage=build`, and open
`audectra-change:build-stage`.

## Amendments

Every edit to `change.md`, `plan.md` or a `task.md` after the plan's gate,
from the user, a handoff or a review, is an amendment, and only this stage
makes one. A statement changed after its task has merged gets a new task
that carries it: the merged code was built to the old text.

Make the edits, run the same `check`s, commit, run
`audectra-change digest amendment` and ask once, the diff in the message.
On the yes, `audectra-change log gate gate=amendment`, then
`audectra-change log stage stage=build`, and open
`audectra-change:build-stage`. On a no, revert the edits, commit, and go
back to the build the same way.
