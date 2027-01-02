# audectra-change

A Claude Code plugin that takes one engineering change from a sentence to a
reviewed branch in one session. A small change costs minutes, a few
questions and one commit; a large one is split across several agents.

## What it is and what it aims at

You describe a change. The session writes a short spec, has a fresh agent
review it, and asks for your yes. Then the change is built, a second fresh
agent reviews the code, and you get a branch and a pull request text.

The idea behind it: mistakes are cheapest in the spec, and whoever wrote
something is the wrong one to check it. So every change that builds
something, whatever its size, has a written spec that you approve and a
reviewer that saw none of the work. Everything else grows only with the change.

## Who it suits, and who not

It suits an engineer working in Claude Code who wants to approve what is
built before it is built, and to have it reviewed before they read it.

It does not suit:

- unattended runs: the session asks for your approval and waits;
- claude.ai: the plugin ships a command in `bin/`, which it refuses to
  install.

## A change, from start to finish

`/audectra-change:open <what you want>` starts a change. Typed alone, it
takes up one you left open.

1. **Spec.** The session reads the repository, then asks what only you can
   answer, in one dialog, or a second where a question hangs on an answer.
   `spec.md` holds the goal, the design and numbered
   statements, each one behaviour with how it is checked. A bug is
   reproduced and its root cause found first.
2. **Spec review.** A fresh agent, the critic, reads the spec against your
   request and the repository, and the session settles what it finds.
   Where your answers then change the design, a second one reads it after
   your yes, before anything is built.
3. **Approval.** You see the choices the session made without asking you,
   then the whole spec, and whether the change is small or
   large, and answer yes or no. You can name the other size.
4. **Plan and build.** See below.
5. **Code review.** A fresh reviewer gets the spec and the diff, not the
   conversation. It reruns the affected checks and each statement's test,
   and reports what the diff holds that the spec does not cover. A fix is
   reviewed again only where it does more than was asked, or where a wrong
   fix would lose data or weaken security. Before that, the session
   asks about anything it would still change.
6. **Close.** `result.md` says what was built, what is unverified and what
   you should check. It is also the pull request's text. The session ends by
   offering to merge the branch, or to push it and open a pull request.

| | Small, the default | Large |
|---|---|---|
| When | one run can carry it | one run cannot, or you ask for it |
| Built by | the session | an implementer per task, each in its own worktree |
| You also approve | nothing more | the plan with its tasks |
| Reviewed | once | each task, then the whole branch where there are several |
| Leaves | one commit | one commit per task, and one per later fix |

A **spike** answers a question instead: you approve the question, and
`result.md` holds the answer and its evidence, with no branch.

The plugin merges or pushes only on your yes at the close. In a small change
your own uncommitted files are left alone. A large one asks you to stash
them or commit them on another branch first.

**Changing your mind** is fine at any time: say so, also while agents are at
work. The session shows what would change in the spec and asks before it is
built. Feedback after the close reopens the change as long as its branch is
unmerged: type it after `/audectra-change:open`, in a new session too.

## What it costs

Two runs on Claude Opus 5.6, each a single measurement:

| | Small: a README | Large: a stock journal with a command and a web page |
|---|---|---|
| From request to close | 14 minutes, 6 of them a test suite | 20 minutes, with two requirements changed on the way |
| Asked of you | 2 question dialogs, 1 approval | 1 question dialog, 2 approvals, and 1 for each change |
| Agent runs | 2 | 10 |
| Commits | 1 | 3 |

For an edit you could describe in one line and check at a glance, a plain
session is quicker.

## Where the records are

In `.audectra/changes/<yyyymmdd>-<name>/` in your checkout, dated the day the
change started and ignored by git. A session that is cut off is taken up from
there by the next one.

The branch is `feature/<name>`, for a bug `bugfix/<name>`. A rule for branch
names in the repository's `AGENTS.md` or `CLAUDE.md`, or in your own
`CLAUDE.md`, replaces that.

To keep the spec and the result of every change, name a place in your
`CLAUDE.md` or the repository's `AGENTS.md`, for example:

```text
Change records are kept in docs/changes/.
```

## How it works

- **Skills** are what the session and the agents read: `open`, the one
  command you type; `large-stage`, which plans and drives a large change;
  and the bars, which say what a spec, a proof, a commit, a review or a text
  for agents must hold.
- **Agents** are the critic, the reviewer and two implementers. The senior
  implementer takes the tasks that write text an agent reads.
- **The engine**, the command `audectra-change` in `bin/`, drives a large
  build: which agent starts next, what each one is told, when a task merges
  and how a cut-off build goes on. A small change does not use it.
- **Templates** under `templates/` own the shape of the records.

## How it differs

By approach, whatever else you use:

- One process for every change is too heavy for small ones, and so it gets
  skipped. Here the size follows the spec, and only the spec, your approval
  and the fresh review are always there.
- Review by the writer finds little. Here the spec and the code are each
  read by an agent that did not write them.
- A question at every step trains you to click yes. Here a small
  change asks for answers, usually once, and once for approval, with the
  whole spec in view. It asks again only where a second review of the spec
  changes what you approved, and for what it would still change,
  and at the close offers the next step.
- Hand-overs held in a conversation are lost with it. Here each is a file.
- Workflow rules written only as prompt text drift. Here what several agents
  need coordinated is tested code.

## Install and requirements

```text
/plugin marketplace add Audectra/agent-plugins
/plugin install audectra-change@audectra
```

It needs Git, on Windows Git for Windows with its bash, and for a large
change Python 3.10 or later. With Docker or Podman, a change to a text for
agents can be tried in a container instead of on your machine; the session
offers to set one up.

## For contributors

[docs/design.md](docs/design.md) is the plugin's design and the lessons it
is held against. [AGENTS.md](AGENTS.md) says how to change the plugin and
what to run before a commit.
