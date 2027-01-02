# Design

What the plugin is when it is whole: the design every change to it is held
against. The numbers in brackets name the lessons a part rests on.

## Goal and vision

- **Goal:** an engineer uses the plugin for any change, because a small one
  costs minutes, a few questions and one commit. A large one can still be
  split across several implementers. In both, mistakes are caught in the
  spec or by a fresh reviewer before the work reaches the engineer's main
  branch.
- **Vision:** no two runs share memory, so everything a later run needs
  crosses in a written file. The plugin is the bar on what crosses each
  hand-over, and it has no more hand-overs than the change needs.

Every change goes through the same phases. Its size decides who builds it
and what drives the build, never whether it has a spec or a fresh review.

## Lessons it rests on

| # | Lesson |
|---|---|
| 1 | Hand-overs are where work goes wrong. A fresh reader that reruns the proofs catches real defects: an encoded path past the sign-in check, a database the server could not write, tests green with the code taken out, a suite failing one run in six. |
| 2 | A question at every step reads as noise: in a walk the user came to read per-review questions as edges that did not matter. That a question is read only when it shows what its yes covers is the plugin's principle, not a measured result. |
| 3 | A copy goes stale, and a run then builds to a text nobody approved. Each fact has one owner; the one copy there is, of what the user approved, exists to be compared with. |
| 4 | A record of *what* the product does duplicates the tests and decays. The *why* is in no test, and it is recorded only where an alternative was weighed: a record that rejects nothing is a second record that drifts. |
| 5 | Rules written as skill text are followed unreliably, and less as they grow. In an earlier version about 3,200 lines of skill text came from 77 decisions in under two weeks, about a third of them citing a finding from a run. |
| 6 | Deterministic logic written as prose is a state machine nobody tests. In an earlier version the build's recovery rules alone took 211 lines. |
| 7 | Checkers fail quietly too. One check caught 42 of 235 bad names; another read clean behind a suppression that could never fire again. |
| 8 | A hook pays off only where a tool-call mistake would otherwise be silent. In Claude Code a PreToolUse matcher matches the tool name, a plugin's agents carry no hooks of their own, and a sub-agent starts in the session's directory, where `cd` does not persist between its commands. |
| 9 | Documents grow out of proportion: about 40,000 words of documents for about 23,000 of code and tests in one walked change. The session reads about as many tokens as all its agents together. |
| 10 | A view gets built with data and no other state unless its states are named. |
| 11 | The state a cut-off run leaves is unknowable; it is started again from a point that can be seen, and recovery is bounded. |
| 12 | An unscoped second review pass does not converge: it found 18, 16 and 18 new rows in turn. Findings live in a file, and each says what would satisfy it. |
| 13 | A process of one size is not used for small work. A request for a README took the version before this one 83 minutes, 11 question dialogs and 43 commits. The floor that caught the real defects is a statement, its test and a fresh review. |
| 14 | A rule to reread a file is not followed: told to reread its spec, a session read it in the same call that wrote it. A second look comes from a fresh reader, or it does not happen. |
| 15 | A review of a fix that did only what its finding asked finds little. In ten changes on real repositories half of the 20 code reviews were such repeats, or followed a small request after the close, and none of those found a blocker or a major; six of the ten first reviews did. |
| 16 | A stop that comes too early or too late costs a second one. In the same changes a quarter of the questions were answered with a question, every branch was merged or pushed after its close, and three closed with a fix the session already recommended. |

## The workflow

The user types one command, `open`. The phases are **spec → spec review →
approval → plan → build and code review → close**, and the session names the
kind itself: a **feature**, a **bug** or a **spike**.

| | Small | Large |
|---|---|---|
| When | the default | one run cannot carry it, or the user asks for it |
| Plan | a few lines, no question | tasks, with a gate |
| Who builds | the session, on the change's branch | an implementer per task, each in a worktree |
| Code review | one fresh reviewer | one per task; one of the whole branch where there are several |
| Engine, Python | not used | drives the build |
| Commits | one | one per task, one per merged fix-up |

The size is named with the spec in hand, never guessed at the start. That
parts could be built side by side does not make a change large: one run
carries a feature across several projects, and each task more costs an
implementer and a reviewer. (9, 13)

- **Spec.** The session reads the repository first, then asks in one dialog
  what only the user can answer, starting with the goal. Each question says
  what goes wrong while it is open, and one that hangs on another's answer
  waits for the next dialog. (16) `spec.md` holds the
  request, the goal, the design, the statements and the decisions that chose
  between alternatives.
  - A statement is one behaviour, numbered, with how it is checked.
  - A gap that happens in real use, loses data or cannot be undone is
    settled in a statement. Where several come from one choice, the simpler
    design without it is looked for first.
  - An existing design is judged as if it were proposed today; that it is
    built or documented is a cost of changing it, never a reason for it.
    Where a part the change modifies, reads from or writes to loses data, or
    fails silently or open, the session asks whether the fix joins the
    change, and one met after the approval is named at the close: a session
    sees such a flaw and leaves it, because nobody asked for the fix.
  - A bug adds its reproduction and root cause; one whose reproduction shows
    the code doing what was intended is a feature.
  - A view has a sketch in text and every state it can reach.
    (1, 3, 4, 10)
- **Spec review.** The critic, a fresh agent, gets the request and the
  spec's path and nothing else, so it reads what the file says and not what
  the session meant. It judges the product described, never the file. It
  reads once, and a fresh one reads again after the user's yes only where
  the design changed since: the user's answers bring in parts nobody else
  has read. Settling its findings starts no third. (1, 12, 14)
- **Approval.** The session shows the whole spec and its size in its
  message, and ends on one plain yes or no question: a dialog would hide
  what the yes covers. It begins with the choices it made alone, which the
  spec's Decisions mark `Not asked:`. The user can name the other size. On the yes,
  and after the second review where one is due, the spec
  is copied to `approved.md`; from then on a difference between the two is
  shown and asked before it is built. (2, 3)
- **Plan, build and code review, small.** `plan.md` is a few lines: the
  change's own files, the checks its diff can affect, and the progress a new
  session starts from. The session builds and commits its own files by name.
  The reviewer works on that commit in a scratch worktree, reruns the checks
  and also reports what the diff holds that the spec does not cover, since
  whoever built it also had the conversation. Fixes amend the commit. A
  second review runs only where a fix does more than its finding asked for,
  or where a wrong one would lose data or weaken security, and what it
  still finds is asked about only where leaving it would lose data or weaken
  security, or a statement does not hold, and is otherwise named at the
  close; any other fix is proven by a test or a check, and
  the close names it as not reviewed again. Before that review and the full
  suite the session asks once about what it would still change in what it
  built, so that one review reads the answer's work too. (1, 12, 13, 15, 16)
- **Plan, build and code review, large.** The skill `large-stage` takes over
  after the approval, below.
- **Close.** `result.md` says what was built, what is unverified and what
  the user should check; it is also the pull request's text. The session ends
  by offering the branch's next step, a merge or a push with a pull request,
  and takes it only on a yes. Feedback reopens the change while its branch is
  unmerged; in a small change it is reviewed again by the same rule as a fix. (15, 16)

A spike has a question for a spec. It takes the approval and no spec review,
branch or code review; the session answers it in a scratch worktree, and
`result.md` holds the answer and its evidence.

**The user's work stays theirs.** A small change starts from a checkout as
it is, uncommitted work included, and never commits, changes or discards a
file it did not list as its own. A large one needs the checkout clean, since
every merge moves it.

**The full test suite runs at most once in a small change**, after the
review's fixes, and only where the repository asks for it or the affected
checks cannot be told. In a large one it belongs to the done rule. No
reviewer and no implementer runs it.

## A large change

The session plans and drives; it writes none of the code but what resolves a
conflict or a refused commit.

- **The plan** is `plan.md`, with the done rule as commands, the review
  skills the repository has, the expected agent runs and the task ids, and a
  `tasks/<id>/task.md` per task: its tier, the statements it builds, the
  files it may change, the tasks it waits for and the tests it retires. It
  says what must hold, never how the code does it. As few tasks as carry the
  change, split along a contract between the parts.
- **The gate** shows the plan and every task whole. Its yes copies them
  under `approved/`, and the engine and every brief read only the copies, so
  an edit in progress reaches no agent before its own yes. (3)
- **The build** is the engine's `next`: the session does what each call
  prints. One worktree per task, a fresh implementer and a fresh reviewer
  per round; tasks that wait for nothing unmerged run together; two reworks,
  then the user. For fix-ups that count starts again at each done rule that
  passed.
- **A merged task is one commit**, with the message its handoff gives. It is
  made in the task's own worktree, whose setup a hook may need, and the
  change's branch is then fast-forwarded to it. A conflict or a hook that
  refuses it holds the task and leaves nothing in the user's checkout. What
  is then committed on the task's branch gets a review before it merges.
- **After the last merge** the done rule runs in a fresh worktree, then one
  review of the whole branch where there are several tasks. A red done rule,
  a review asking for changes or a finding of the session's becomes a
  fix-up, with its own reviewer and the same cap. (12)
- **An amendment** is a change to the spec, the plan or a task after the
  gate. No round starts while one is unanswered. A statement that changed
  after its task was built becomes a fix-up, not a new task.

**A small build that proves too big** stops. The user chooses whether its
work is committed as the base the tasks start from or discarded.

## The engine (5, 6, 7, 11)

What is mechanical in a large build is tested code that no session can bend:
one command, `audectra-change`, in the plugin's `bin/`. The session calls
it, agents never do, and a small change never needs it: what is left there
is one branch, one commit and one reviewer, which prose carries.

| Command | What it holds |
|---|---|
| `check <file>` | a large change's spec, plan, task, handoff or review against its template, and the rules across them: every statement carried by a task, no two tasks that can run together naming the same file |
| `next [<task>] [--resume]` | the build: it closes a returned run, takes every step that is due and prints each brief |
| `log gate …`, `log fixup …` | what the session decides or the user answered: the plan's gate, an amendment, a task at its cap, a fix-up. The first two copy what was approved |
| `done` | the done rule, in a fresh worktree of the change branch's tip |

- **The log**, `log.md`, is a plain file among the records, one line per
  event, written by the engine only. With git, it is where a build stands.
- **When an agent returns**, `next` checks the file it wrote and sends a
  failing one back to the same agent. It then runs `git status` on the
  user's checkout and on the task's worktree and holds the task on anything
  uncommitted it did not expect. A stray commit on the change's branch, or a
  write to a file git ignores, it does not see.
- **A cut-off session.** `next --resume` starts a round that was cut off
  again and never repairs it: its worktree is discarded, its record removed
  and its branch reset to the commit the run started from. A round cut off
  twice goes to the user. A task's commit is logged before the branch moves
  to it, so a merge cut off anywhere is taken up without a second one.
- **The lock.** `next` and `log` hold a lock in the repository's git
  directory for the whole call, and `done` for its log write.
- **`done` is the one long call**, run in the background. It runs each
  command in bash, on Windows Git Bash beside `git.exe` and never WSL's,
  which would run the rule in Linux.
- **The launcher.** `bin/audectra-change` is a bash script that runs the
  engine with the first of `python3` and `python` that is 3.10 or later. Its
  twin, `bin/audectra-change.ps1`, does the same from PowerShell, which
  would otherwise hand the extensionless launcher to Windows to open and
  wait on a dialog nobody sees.
- **Templates own the shapes.** A record the engine checks, and the spec and
  the result of every change, has the one owner of its shape in
  `templates/`. A skill or a brief names it by path and never restates it,
  and `check` parses the same file. A small change's `plan.md` is a few lines
  that `open` describes. (3)

## Records (3, 4)

In the user's checkout, under `.audectra/changes/<yyyymmdd>-<name>/`, dated
the day the change starts, so the folders sort by it:

```text
spec.md        the draft: request, goal, design, statements, decisions
approved.md    its copy, as the user approved it
plan.md        the plan; a small change's progress
review-<n>.md  a small change's code reviews
result.md      the pull request's text; a change without one is open
               and for a large change:
approved/      the plan and the tasks, as approved
tasks/<id>/    task.md  handoff-<n>.md  review-<n>.md
log.md         one line per event of the build
worktrees/     the engine's worktrees
```

Two task ids are reserved: `integration`, the review of the whole branch,
and `fixup`.

- **The branch** is recorded in `spec.md`, not told by the folder: branch
  names follow the repository's rule, else the user's, else `feature/<name>`
  or `bugfix/<name>`. The engine finds the change by the spec that names the
  current branch, the newest where a name was used again.
- `.audectra/changes/` holds its own `.gitignore`, so git never sees the
  records and the log holds only the user's work. The rest of `.audectra/`
  is free for other plugins.
- **A named place.** A line in the user's `CLAUDE.md` or the repository's
  `AGENTS.md` can name a place to keep them. Close then copies `spec.md` and
  `result.md` there, in a folder of the same name unless the place's own
  instructions name its folders, and into the change's commit where that place
  is in the repository. Without one, nothing is copied and nothing is asked.
- Nothing records *what* the product does; the tests own that.

## Text an agent reads

A change to a skill, an agent file, an `AGENTS.md` or a `CLAUDE.md` holds to
`guideline-bar`. A rule is written only for a failure seen, a decision of
the user or a fact its reader cannot know. The change is proven once, as a
whole: one realistic task, run by a fresh agent on the old text before the
approval and on the new text after the build, outside the repository, where
neither the records nor the new text can be found. The reviewer judges both
transcripts and repeats neither. What the task did not exercise is reported
as unproven. (5, 9)

**Where such a run is made.** Its agent works alone with a shell, so a user
with `docker` or `podman` is offered a container before the first run: there
it reaches none of their files and loads none of their connectors. The offer
costs one question per repository. The answer is kept in the project memory,
and a line in an instruction file comes before it. The change's spec names
the place, so both runs are made in the same one, and a place that fails is
asked about, never replaced in silence. The plugin ships a `Dockerfile` to
start from and no image, which would need a release for each version of Claude
Code.

## Other functions

- **Work items.** `open <id or link>`: the item's text is the request, and
  its id goes in the commit's footer. Nothing is posted back.
- **Repository rules.** The reviewer grades against the repository's
  `AGENTS.md` or `CLAUDE.md`. Rules for its stack come as review skills that
  a large change's plan names and each brief passes on.

## No hooks (8)

In a large build `next` checks the user's checkout and the worktree after
each agent returns, whether an edit or the shell wrote there, and starts only
from a clean tree, so there is no uncommitted work of the user's to lose. A PreToolUse guard could
not be scoped to the plugin's agents and would not see the shell.

## Not taken

| Idea | Why not |
|---|---|
| Records committed on the branch | in the version before this one they were most of the log; a named place keeps the two files worth keeping |
| One process for every size | lesson 13 |
| A size chosen at the start | a guess before anything was read; it is named with the spec, and a build that proves too big changes it |
| The engine for a small change | Python and a build's bookkeeping for one commit, with nothing to coordinate |
| Several runs each way for every rule of a guideline | more runs than the rest of the change took; one comparison of the whole, and three runs only for a rule whose miss loses data |
| A rule to reread one's own file | lesson 14 |
| Every answer recorded word for word | lesson 4 |
| A living spec merged at close, or an ADR per decision | lesson 4 |
| A gate after every phase | lesson 2 |
| A PreToolUse guard on the agents' writes, a SubagentStop check of the returned file | lesson 8; `next` checks both |
| A hook denying `git push` | the plugin pushes only on the user's yes at the close, which a hook would refuse too |
| A fresh review of every fix and every request after the close | lesson 15 |
| An agent per role (backend, frontend, devops) | they would differ only in knowledge, which a skill carries |
| Evals as a guideline's proof | an eval loads no `AGENTS.md`, compares with no plugin rather than with the old text, and refuses a shell on Windows |
| An engine in bash or PowerShell | no parser for the records and bash 3.2 on macOS; an install on Linux and macOS for the plugin alone |

## Costs

- **Records are in one clone only:** a deleted clone loses them, unless a
  place is named. No earlier change is searched for its decisions.
- **A fix nobody reads again** can be wrong where its test is too: the close
  names it, and the user can ask for a review.
- **A small build is not proven to have used only the spec:** the session
  also has the conversation, and the reviewer has to catch the difference.
- **One run each way for agent text** can mislead, since an agent varies
  from run to run.
- **Python 3.10 or later** on a machine that builds a large change, and on
  Windows Git for Windows with its bash.
- **No claude.ai or Cowork:** neither installs a plugin that has a `bin/`.

## Open points

- **Not walked yet:** a spike, a small build that proves too big, a merge or
  push at the close that does not go through, and in a large build a conflict, a refusing hook and the
  cap. The engine's part of the last three has tests.
- **A session may run the full suite while it writes the spec**, on code it
  has not changed. Both walks in a repository whose suite took minutes did,
  the second against a rule that forbade it.
- **Untested:** macOS.
