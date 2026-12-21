# audectra-change

A Claude Code plugin that takes one engineering change from a sentence to a
reviewed branch in one session: shape, plan, build, close. You steer it
interactively and it asks you few things, each one worth reading.

## What it is and what it aims at

You describe a change; the plugin shapes it into a written spec, plans it,
has sub-agents build it, has fresh sub-agents review it, and leaves a
branch and a written record of why.

The idea behind it: no two runs share memory, so everything a later run
needs crosses in a written file, committed with the change. The work is
split by who is good at it. The engine holds what is mechanical, the skills
hold judgement, and the user holds only decisions.

## Who it suits, and who not

It suits an engineer working in Claude Code who wants a change shaped,
planned, built by sub-agents and reviewed, with a record of the reasoning
left in the repository.

It does not suit:

- unattended runs: the session asks you at its gates and waits;
- claude.ai: the plugin ships a command in `bin/`, which it refuses to
  install;
- a machine without Python 3.10 or later and Git (on Windows, Git for
  Windows with its bash).

## A change, from start to finish

`/audectra-change:open` starts a change, or takes up the one open on the
branch. For a new one it asks the kind: a feature, a bug or a spike. Each
stage hands on to the next on its own; the stops you meet are listed.

1. **Shape.** The session settles the goal with you first, then the target
   design, its gaps, the views and the statements (each one behaviour, with
   how it is checked), and writes `change.md`. A bug starts from an
   analysis with a reproduction. Stops: the goal, and a design gate where
   the design brings in a new component.
2. **Plan.** It writes `plan.md` (the done rule, the facts the tasks rest
   on) and a `task.md` per task. A critic reads `change.md` once, cold,
   and the session settles each finding. Stop: the plan's gate.
3. **Build.** One implementer per task works in its own worktree and
   writes a handoff; a fresh reviewer reruns its proofs; the task merges
   when the review passes. The done rule runs after the merges, and one
   more review reads the whole branch where there is more than one task.
   Stops: a task sent back twice asks whether to allow another round, an
   edit to the records after the plan's gate asks an amendment gate, and
   the build's last question asks whether to go on to close.
4. **Close.** The session writes `close.md` from the records: what each
   statement became, what stayed unverified and the checks that are
   yours. Its title and text are the pull request's.

A spike has only a question and no build: you meet the goal's stop, then it
is answered in a scratch worktree and written into `close.md`. A bug adds
the analysis and a failing test before its fix.

Everything lands in `docs/changes/<date>-<name>/`: `change.md`, `plan.md`,
`tasks/<id>/` with each task, its handoffs and reviews, a `log.md` and
`close.md`. The plugin never pushes. Merging and pushing the change's
branch are yours.

## How it works

- **The engine** is the command `audectra-change` in `bin/`, written in
  Python. Skills call it, agents never do. `status` says where the branch
  stands, `check` validates a record against its template, `digest` prints
  what a gate's yes covers, `next` says what the build does next, `log`
  records an event and `done` runs the done rule.
- **Skills** come in three sorts: one command you type (`open`), the stage
  skills the session runs (shape, plan, build, close) and the bars, which
  state what a record or a run must hold (the change, the evidence, the
  commit, the implementation, the review and the guideline bar).
- **Agents** are the implementer, the senior implementer for tasks that
  write guidelines, the reviewer and the critic. Each task runs in its own
  worktree, with a fresh implementer and a fresh reviewer that reruns every
  proof itself. A change is one task unless one run cannot carry it.
- **Templates** under `templates/` own the shape of every record, and the
  engine checks a record against its template.
- **The log**, `log.md`, is the one source of where a change stands. A new
  session reads it and resumes where the last one stopped.

## How it differs

By approach, whatever else you use:

- Workflow rules written only as prompt text drift, and nothing notices.
  Here a tested engine holds the mechanics, and prose holds only judgement.
- Hand-overs held in a conversation are lost with it. Here each crosses in
  a committed file, so a cut-off session resumes.
- Review at the end, or by the writer, finds problems late or not at all.
  Here a fresh reviewer reruns each task's proofs before it merges.
- A question at every step trains you to click yes. Here a few gates each
  show what their yes covers.
- One agent per role needs its own knowledge each time. Here a change is
  one task unless it is larger than a run can carry, and knowledge travels
  in skills.

## Install and requirements

```text
/plugin marketplace add Audectra/agent-plugins
/plugin install audectra-change@audectra
```

It needs Python 3.10 or later and Git on the machine; on Windows, Git for
Windows with its bash. Start a change with `/audectra-change:open` and
describe it.

## For contributors

[docs/design.md](docs/design.md) is the plugin's design and the lessons it
is held against. [AGENTS.md](AGENTS.md) says how to change the plugin and
what to run before a commit.
