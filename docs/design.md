# Design

What the plugin is when it is whole: the design every change to it is held
against. The numbers in brackets name the lessons a part rests on.

## Goal and vision

- **Goal:** carry one engineering change from a sentence to a reviewed
  branch, interactively, in one session, with few gates that the user
  actually reads.
- **Vision:** no two runs share memory, so everything a later run needs
  crosses in a written file. The plugin is the bar on what crosses each
  hand-over.

The engine holds what is mechanical, the skills hold judgement, and the user
holds only decisions.

## Lessons it rests on

| # | Lesson |
|---|---|
| 1 | Hand-overs are where work goes wrong. A fresh reader that reruns the proofs catches real defects: an encoded path past the sign-in check, a database the server could not write, tests green with the code taken out, a suite failing one run in six. |
| 2 | A question at every step reads as noise: in a walk the user came to read per-review questions as edges that did not matter. That a gate is read only when it shows what its yes covers is the plugin's principle, not a measured result. |
| 3 | A copy goes stale, and a run then builds to a text nobody approved. Each fact has one owner. |
| 4 | A record of *what* the product does duplicates the tests and decays. The *why* is in no test, and it is recorded only where an alternative was weighed: a record that rejects nothing is a second record that drifts. |
| 5 | Rules written as skill text are followed unreliably, and less as they grow. A walk's session skipped a message its skill required; rules drift between skills that depend on each other; in an earlier version about 3,200 lines of skill text came from 77 decisions in under two weeks, about a third of them citing a finding from a run. |
| 6 | Deterministic logic written as prose is a state machine nobody tests. In an earlier version the build's recovery rules alone took 211 lines. Another agent system moved its driver, hooks and audit from scripts into tested, typed code. |
| 7 | Checkers fail quietly too. One check caught 42 of 235 bad names; another read clean behind a suppression that could never fire again, and removing one line produced 202 findings. Errors and warnings are counted apart, because a number that only goes up is a number nobody reads. |
| 8 | A hook pays off only where a tool-call mistake would otherwise be silent. A write guard fails closed only where a kernel sandbox covers the shell. A PreToolUse refusal reaches the model as tool output, so it describes. In Claude Code a PreToolUse matcher matches the tool name, a plugin's agents carry no hooks of their own, and a sub-agent starts in the session's directory, where `cd` does not persist between its commands. |
| 9 | Documents grow out of proportion: about 40,000 words of documents for about 23,000 of code and tests in one walked change. The session reads about as many tokens as all its agents together. |
| 10 | A view gets built with data and no other state unless its states are named. A picture helps a person decide; the text carries the decision. A render check sees errors and overflow; the session itself looks at every screenshot for layout and wording. |
| 11 | The state a cut-off run leaves is unknowable; it is started again from a point that can be seen. The restart consumes no attempt, and recovery is bounded. |
| 12 | An unscoped second review pass does not converge: it found 18, 16 and 18 new rows in turn. Findings live in the file the next run reads, and each says what would satisfy it. |
| 13 | Small work skips heavy process. The floor that caught the real defects is a statement, its test and a fresh review. One run without the plugin carried in 12 minutes a feature that a walk split into three tasks and took 114 minutes over, and each failed three of the same 13 probes. |

## The workflow

One entry, `open`, then four stages: **shape → plan → build → close**.

The only choice at the start is the kind: **feature**, **bug** or **spike**.
Everything else is derived from what the files show, so nothing depends on an
early guess, and a change that grows or shrinks needs no rule of its own.
(2, 9, 13)

| What | When |
|---|---|
| the design gate | when `change.md` introduces a new component, before its statements are written |
| the critic, a fresh agent that reads `change.md` | once, before the plan's gate, on every feature and bug |
| an integration review | when the plan has more than one task |
| an analysis, and its failing test first | kind bug; a bug that proves to be a feature changes the kind in `change.md`'s frontmatter, not in the log, and its analysis is replaced by a design |
| shape and close only: no plan, no build, no gate but the goal; any code it writes is thrown away | kind spike |

On a feature or a bug, the stops the user always meets are the goal, the
plan's gate and the build's last question; on a spike, only the goal. The
design gate, a task at its cap and an amendment come only where the files
call for them.

**A gate shows what its yes covers in the question itself.** Each gate's
options carry a short summary of what the yes covers; the full list sits in
the session's message before the question; the engine's `digest` prints
both. The question cannot be asked
without the summary showing, so it cannot be skipped the way a walk's
session skipped the message. Option previews are no way around this: not
every client shows them. (2, 5)

- **shape** is one file, `change.md`: the goal, confirmed first; the target
  design; the gaps; each view with its states; the statements, one
  behaviour each, with a slug and how it is checked.
  - The design is questioned while it can still change: its gaps are listed
    before its gate, and where several come from one choice, the simplest
    design without it is worked out. The user chooses where the two trade
    something, and the gate shows one design.
  - A gap that happens in real use, loses data or cannot be undone is a
    statement, never only listed. One that no design can close is listed
    with why none can. The session names it at the plan's gate, with
    whatever the user had approved or chosen that is gone since.
  - An answer that chose between alternatives is recorded word for word:
    the question, the options, the choice and the user's words.
  - Every answer is applied at once everywhere it lands; the session
    searches for each place that cites the slug or the view.
  - The critic reads the whole
    file before the plan's gate, and its findings are settled in the file:
    what it lacks, and what it holds that neither the goal nor the bar
    needs.
    (1, 3, 4, 10, 12)
- **plan** is `plan.md` on every kind but spike: the done rule as commands
  with their setup, the facts with their evidence or marked unverified, the
  review skills the repository or a plugin brings, if any, and the list
  of task ids.
  Each task's fields live only in its
  `tasks/<id>/task.md`: tier, the tasks it waits for (`after`),
  statements, files, tests retired, a contract with another task and what
  the user decided that `change.md` does not say. It says what must hold,
  never how the code does it, and writes no code. A change is one task
  unless one run cannot carry it, and the plan is then a few lines; the
  tier is `high` for a task that writes or changes a guideline, and
  `standard` otherwise. Before its gate the engine's `check`, run
  on `change.md`, `plan.md` and each `task.md`, not the session, checks
  that every slug is unique, every statement is carried by a task, every
  task has its tier and its files, and no two tasks that can run together
  name the same file. (3, 6, 13)
- **build** keeps its substance, and the engine drives it. The session runs
  `next --resume` as the build's first call in every session, which also
  prints every hold still open; `next <task>` when an agent returns,
  naming the task it ran for, and once the user has resolved its hold in
  the repository; and bare `next` after each answer the build asks for,
  either answer of the cap included, and after `done`; it does what each
  call prints.
  - it starts only on a clean tree: `next --resume` stops on uncommitted
    work of the user's before anything runs;
  - one worktree per task; a fresh implementer and a fresh reviewer that
    reruns every proof; findings with a bar;
  - tasks whose `after` tasks are all merged run together;
  - `next` prints each brief: the records the agent reads, by path, the
    last handoff and review, the plan's review skills, the template of
    the file it writes, and the task's scope. Apart from the scope,
    generated afresh from `task.md` each time it is printed, a brief
    copies nothing and is never committed (3);
  - when an agent returns, `next` checks the file it wrote against its
    template and sends a failing one back to the same agent; then runs
    `git status` on the user's checkout and the task's worktree and holds
    the task on anything unexpected; then takes every step that is due;
  - no agent writes to the user's checkout: an implementer commits on its
    task branch, and `next` commits a reviewer's review;
  - a merge conflict holds its task, and the user resolves it on the task
    branch, in its worktree;
  - two reworks, then the user;
  - once the tasks are through, a done rule that starts from a clean
    checkout and records each command's exit code, then an integration
    review where the plan has more than one task, run once (12);
  - fix-ups after the last merge (a red done rule, an integration
    review's `changes`, or the session's `fixup` line) form the task
    `fixup`, on the `high` tier where a task of the plan is and
    `standard` otherwise, with its own reviewer and the task cap;
    the done rule runs again after each.
- **close** writes `close.md` from the files; it is the pull request's
  text. It says what each statement became, what is unverified, and which
  checks are the user's. It never pushes. On a spike, `change.md` holds the
  goal and the question the spike answers, and `close.md` the answer and
  its evidence.

## The engine (5, 6, 7, 9, 11)

What is mechanical is tested code that no session can bend: one command,
`audectra-change`, in the plugin's `bin/`. Skills call it through the Bash
tool, since the grant key names Bash; a call from PowerShell runs the same
engine through the launcher's twin, below. Agents never call it.
Only the entry's `status` cannot be skipped; a skipped
`next`, `log gate` or `check` is what a walk reads for.

| Command | What it holds |
|---|---|
| `status` | where the change stands: its stage and whether it is closed, each task's state, the holds, an amendment, a cut-off round, a worktree left behind; the entry runs it in a load-time line, so it cannot be skipped |
| `check <file>` | a record against its template, and the rules across records |
| `digest <gate>` | what a gate's yes covers: the full list for the message and a short summary for the options |
| `next [<task>] [--resume]` | the build: it closes a returned run, takes every step that is due and prints each brief |
| `log <event>` | one line of the log, committed; `opened` also creates the change's branch and folder |
| `done` | the done rule, in a fresh worktree of the change branch's tip |

- **The launcher.** `bin/audectra-change` is a bash script, since a
  skill's load-time line runs in bash. It runs the Python entry under
  `engine/` with the first of `python3` and `python` that is 3.10 or
  later, and passes every argument and the exit code through; without one
  it says the plugin needs Python 3.10 or later. Its twin,
  `bin/audectra-change.ps1`, does the same for a call from PowerShell,
  Windows PowerShell 5.1 included: PowerShell finds it first, where it
  would hand the extensionless launcher to Windows to open and wait on a
  dialog nobody sees.
- **The grant key.** Every skill that calls the engine carries
  `allowed-tools: Bash(audectra-change *)`: without it auto mode replaces
  a load-time line by a note the session skips, and default mode refuses
  to load the skill.
- **The lock.** `next` and `log` hold an exclusive lock in the
  repository's git directory for the whole call, and `done` for its log
  write, so two calls at once take turns.
- **`done` is the one long call.** The build skill runs it in the
  background, since a done rule can outlast the Bash tool's limit. It
  runs each command in bash, on Windows Git Bash beside `git.exe` and
  never WSL's, which would run the rule in Linux.
- **Templates own the shapes.** Each record's shape has one owner, a
  template in the plugin's `templates/`. A skill or a brief names it by
  path and never restates it; `check` parses the same shape, and a test
  proves each template parses. (3)
- **The engine owns the log.** `log.md` holds one line per event,
  `<time> | <event> | <task or -> | <key=value …>`, appended and committed
  by the engine; it is the one source of where a change stands. `log`
  writes only the events the session is the writer of, so the session
  cannot write what `next` or `done` decides. The session logs `opened`
  from the entry, `stage` as each stage hands on (the last one is the
  change's stage), `gate` on each yes, the critic's `run` once it returns,
  `fixup` for a finding it makes after the build, and `closed` from
  close; `next` and `done` log the rest. A gate's yes is a `gate`
  line naming the commit it approved, and `log gate` refuses while the
  change folder holds uncommitted changes. Cost is counted from the `run`
  lines, in runs per tier.

Two rules `status` and `next` hold:

- **Amendment.** After the plan's gate, a `change.md`, `plan.md` or
  `task.md` that differs from the commit of the last `plan` or `amendment`
  gate is an amendment. `status` shows it, its gate shows the diff and is
  asked once, and `next` starts no round while one is open.
- **Restart (11).** `next --resume` starts a round cut off mid-run again
  and never repairs it: its worktree is discarded and its task branch
  reset to the commit its `run` line names, and the round keeps its
  number; its output says so, with that commit. Nothing on the user's
  checkout or the change branch is ever
  discarded. The restart consumes no attempt; a round cut off twice goes
  to the user.

## No hooks (8)

Lesson 8's condition leaves none. The engine's `next`, not the session,
runs `git status` on the user's checkout and the task's worktree after
each agent returns and holds the task on anything unexpected, so a stray
write is caught loudly, whether an edit or the shell made it, and since the
build starts on a clean tree no work of the user's can be lost. A missing
or malformed handoff or review is caught by `next`'s check of the returned
file. A PreToolUse guard could not be scoped to the plugin's agents anyway,
and it would not see the shell.

## Views (10)

- **The change file owns each view:** a sketch in text and every state.
- **A mockup is only a decision aid.** When the user wants to see options
  before choosing, the session renders HTML variants and looks at them in a
  browser before showing them. The choice goes into the text; the mockups
  stay out of git.
- **After the build,** the built views are captured at the named widths, in
  each state that can be reached. The session looks at every capture and
  logs what it can fix as a `fixup`, which `next` takes as a round of the
  task `fixup`. Only what it cannot judge is listed among
  the user's checks. The images stay out of git.
- **With no browser,** the session says so, and those checks stay the
  user's, by hand.

## Records (3, 4)

Committed on the branch, under `docs/changes/<date>-<name>/`:

```text
change.md      goal, kind, target design, views and their states,
               statements, decisions that weighed alternatives,
               the critic's findings
plan.md        done rule, facts, review skills,  (not for a spike)
               task ids
tasks/<id>/    task.md  handoff.md  review-<n>.md
log.md         one line per event, all stages
close.md       the pull request's title and text
```

Two task ids are reserved: `integration`, whose folder holds only its
reviews, and `fixup`, the fix-ups after the last merge, whose folder holds
handoffs and reviews and no `task.md`.

Across changes, nothing records *what* the product does; the tests own that.
The *why* stays findable: `shape` searches earlier change folders for
decisions about the same area and shows them as dated history, never as
requirements.

## Other functions

1. **Work items.** `open <id or link>`. With a tracker connector, the item's
   text becomes the request word for word. The id goes in every commit's
   footer; nothing is posted back unless the user asks.
2. **Cost.** A forecast in runs per tier at the plan's gate, and the runs
   taken in `close`, both from the log.
3. **Repository rules.** The reviewer grades against the repository's
   `AGENTS.md` or `CLAUDE.md`. Stack-specific rules come as an extra review
   skill that the plan names and each brief names again, to the
   implementer and the reviewer alike, so a written line decides, not a
   judgement made at the time. The repository or another plugin brings
   it; this plugin ships one, for guidelines.
4. **Lessons into `AGENTS.md`.** `close` proposes a rule only for a
   pattern.
5. **Guidelines.** A change that writes text an agent reads (a skill, an
   agent file, an `AGENTS.md` or a `CLAUDE.md`) holds to a bar of its own,
   which the plan names among its review skills. A statement about such
   text is what its reader does, proven by fresh headless runs in a
   worktree with the project's settings only: three on the old text before
   the plan's gate, at most one passing, and three on the new by the
   implementer and again by the reviewer, all passing. What no run can
   show, a question to the user among it, is the user's check.

## Not taken

| Idea | Why not |
|---|---|
| A track chosen at the start (small, standard, architectural) | an early guess; a change that grows loses its reader. The kind is chosen, the rest derived |
| Every answer recorded word for word | lesson 4: a record that rejects nothing is a second record |
| A PreToolUse guard on the agents' writes | lesson 8: it cannot be scoped to the plugin's agents and does not see the shell; `next`'s `git status` after each agent catches a stray write loudly |
| A SubagentStop check of the returned file | its input names no task; `next` checks the file anyway |
| A recorder of tokens per agent | no lesson asks for it; the stop input carries no tokens, and the session's own half of the cost would be missing |
| Screenshots committed into `close.md` | binaries for every state and width; the session judges them, and lists only what it cannot |
| A living spec merged at close, or an ADR per decision | lesson 4 |
| A gate after every stage | lesson 2 |
| A Stop hook on the main session | it fires at the end of every turn, not at a gate |
| A hook denying `git push` | the plugin never pushes |
| Moving finished changes to an archive folder | every path a change's files cite would break |
| An agent per role (backend, frontend, devops, guidelines) | they would differ only in knowledge, which a skill carries; one feature often crosses them, and a change is one task |
| A kind for guidelines | one change can touch code and a guideline, and the kind would be an early guess |
| Evals as a guideline's proof | an eval loads no `AGENTS.md`, compares with no plugin rather than with the old text, and refuses a shell on Windows |
| An engine in bash | no parser for the records, three awk dialects, and bash 3.2 on macOS |
| An engine in PowerShell 7 | a language models write less reliably than Python, a second one beside `tools/`, and an install on Linux, WSL and macOS for the plugin alone |

## Costs

- **Stricter formats:** a session that writes free prose into a table cell
  breaks the shape `check` parses. That is the price of shapes that can be
  checked.
- **Python 3.10 or later on every machine** that runs the plugin, and on
  Windows Git for Windows with its bash.
- **The grant key** in every skill that calls the engine.
- **No claude.ai or Cowork:** neither installs a plugin that has a `bin/`.

## Open points

- **Not yet probed:** whether a browser is available for screenshots;
  whether answering the question tool ends a skill's grant.
- **Untested:** macOS.
