---
name: open
description: The one command of audectra-change, typed by the user to start a change from a request or a work item, or to take up one left open. Settles the spec with the user, has it reviewed and approved, then builds a small change itself, has it reviewed and closes it with one commit; a change one run cannot carry is handed on to be built by several agents. It is for the user to type, and a passing mention of a change opens nothing.
---

# Open

You are the session. The user's request, where they gave one: $ARGUMENTS

## The records

A change's files live in `.audectra/changes/<yyyymmdd>-<name>/` at the root
of the user's checkout, `<records>` below: the day the change starts, then
its name in lowercase-kebab. A new change never takes a folder that is
already there: git ignores the records, so what it overwrites is lost.
Before the first one, write `.audectra/changes/.gitignore` holding `*`: the
records are never committed from there.

**The branch** is `feature/<name>`, for a bug `bugfix/<name>`. A rule for
branch names in the repository's `AGENTS.md` or `CLAUDE.md` comes before
that, and where it has none, one in the user's `CLAUDE.md`. `branch:` in
`spec.md` records it, since the folder does not tell it; a spike's stays
empty. An older spec without that line is on the branch named as its folder.

`spec.md` is the draft, `approved.md` its copy as the user approved it,
`plan.md` the plan, `review-<n>.md` each code review, and `result.md` the
end: a change without one is open.

Look there first. Where a change is open, ask which to take up, whether to
drop one, or whether to start the new one; a request that plainly names one
is the answer, and with no request and only one open, take that one up
without asking. Before you leave an unfinished change, commit its own files
on its branch and note in `plan.md` that the commit is unfinished; the build
later amends it. A large change has nothing to commit. A dropped change gets a `result.md` that says so, and its
branch stays the user's. A request that is feedback on a change with a
`result.md` whose branch is unmerged reopens that one, as Close says.

**Taking one up**, go on from what the files and the branch show, never
from memory:

- `approved/plan.md`: a large change being built. Open
  `audectra-change:large-stage`, and leave every difference to it.
- no `approved.md`: the spec is a draft. Finish it, and go on with the spec
  review, also where one may have run: nothing on disk says so.
- `spec.md` differs from `approved.md`: show the difference and ask.
- approved, no `plan.md`: plan, at the size and from the base the spec
  names. A spike is answered.
- `plan.md`: go on after the last step its progress names; a large change
  goes on in `audectra-change:large-stage`.

**The user's work stays theirs.** The change's own files are those `plan.md`
lists, and every other uncommitted file is the user's, whenever it appeared:
never commit, change, stash or discard one. They may have staged some, so
name the paths in every commit: `git add -- <new files>`, then
`git commit -- <own files>`, and to amend
`git commit --amend --no-edit -- <own files>`.

## Asking

Ask only what the repository cannot answer and what would change the
result, together in one dialog, each option saying what it does and what it
trades off, your recommendation first. Research outside the repository
waits for those answers: they can make it needless.

- **What goes wrong while it is open** comes first in each question: the user
  has not read what you have, and options alone do not say why it matters.
- **A question whose need or options hang on another's answer** waits for the
  next dialog. Asked beside it, it cannot be answered.

## Recommending

What exists is judged as if it were proposed today: advice to keep, work
around or change it says whether you would design it that way now. That it
is built, documented or approved is a cost of changing it, named beside the
advice and never a reason for the design. Where the two point different
ways, the advice gives both options.

Where a part the change modifies, reads from or writes to loses data, or
fails silently or open, ask with the spec's questions whether its fix joins
this change, with that advice and what the fix would cost: the user may not
know that the flaw is there. A yes is specified like the rest of the
change, a no is a decision. Look for such flaws in no other part. One met
after the approval is named at the close, and a spike names it with its
answer.

## The full test suite

It runs at most once in a whole small change: after the review's fixes, as
the last step of the build, and only where the repository asks for it or you
cannot tell which checks are affected.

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

Write `spec.md` from `${CLAUDE_PLUGIN_ROOT}/templates/spec.md`, with the
request word for word, a work item's text where it came from one, and in the
frontmatter the kind, the size you expect, `small` or `large`, the change's
branch, and the base: the branch and commit the change starts from.

Where the change writes text an agent reads, load
`audectra-change:guideline-bar` too: its run on the old text comes before
the approval.

## 2. Spec review

Start `audectra-change:critic` with the request word for word and the
spec's absolute path, and nothing else: anything more tells it what the
file meant. Settle each finding in the spec, or drop it for a reason. After
changing a statement, hold it against every other one.

## 3. Approval

Begin your message with the entries marked `Not asked:` under Decisions, word
for word as they stand there: the user has met none of them. With none, say
nothing about it. Then show the whole spec, not a summary, with what its size
means: small, built by you as one commit, or large, built by several agents;
and the base. End on one plain yes or no question, asked in
the message itself, since a dialog would hide the spec. Where a yes starts
a second spec review, below, say so before the question. The user may name
the other size. Write it into the spec.

**A second spec review** follows the yes where something no critic has read
changes how the design works: a part, a rule or a behaviour added, replaced
or taken out. A value, a wording or a finding settled as it asked is none.
It waits for the yes, so that one reading covers all the user added. Start a
fresh critic as in 2 and settle its findings; where that changes the goal, a
statement or a decision, show the difference and ask again; a no takes back
only what settling them changed, and the earlier yes stands. Settling them
starts no further review, only something new from the user does.

After the yes, and that review where one is due, copy `spec.md` to
`approved.md`. From here on, a change to the
goal, a statement or a decision, whoever asks for it, is made in `spec.md`,
shown as a difference and asked before it is built; on the yes, the same
rule decides on a review, then copy again; on a no, put `approved.md` back over `spec.md`. Once a large change's plan
is approved, `audectra-change:large-stage` says how, and you copy nothing by
hand: the engine would miss the change.

**Large** is a change one run cannot carry, or one the user wants built
that way. One run carries a feature across several projects with its tests,
more than a thousand lines; that parts could be built side by side is no
reason. Open `audectra-change:large-stage` for it: it plans and builds, and
comes back here at Close.

## 4. Plan

No question. Write `plan.md` in a few lines:

- the start commit;
- the change's own files, each listed before you first write to it, also
  later in the build;
- the setup a fresh checkout needs, and the checks this diff can affect, as
  commands, and whether the full suite is due;
- **Progress**, a line added as each step of the build ends: the step, the
  commit, and what a review left open. A new session starts from it.

Where the change needs a file that holds the user's uncommitted work, ask
them to commit it or put it away first.

## 5. Build and code review

1. Create the spec's branch and build what the spec says. A bug starts with
   its test, run and seen to fail on the unfixed code; keep that output in
   `plan.md`. The code never names the change, its records or a statement's
   number: its next reader has none of them.
2. Run the affected checks, all but the full suite.
3. Commit, with a message to `audectra-change:commit-bar`. Where the change
   writes text an agent reads, make the run on the new text now.
4. Make the reviewer's worktree with
   `git worktree add --detach <records>/worktree <commit>`,
   and start `audectra-change:reviewer` with these lines and nothing about
   how you built it: the worktree, the start commit and the commit under
   review, `approved.md`, the setup and the checks from `plan.md`, all but
   the full suite, for a bug the test that must fail without the fix, for
   agent text the two transcripts, and
   `<records>/review-<n>.md` to write, all paths absolute.
   Once it returns, remove the worktree with
   `git worktree remove --force`; one a cut-off session left goes the same
   way first.
5. Check each finding in the code before you act on it, fix what holds, run
   the checks the fix can affect, and amend the commit; where it changed
   what an agent does on reading the text, repeat the run on the new text.
   Prove each fix with a test seen failing without it or, where no test can
   hold it, with the check that showed the fault.
6. Ask about every change you would still recommend to what this change
   built: from a review's For the user, a finding you did not act on, or your
   own work. A recommendation that comes after the close reopens what the
   user took for done. Note them under Progress, then ask once for all, each
   with what it would change in the spec, so that one yes covers both. Build a
   yes as you build a fix; a no goes into `result.md`. Work beyond this
   change is named at the close, not asked. With nothing to recommend, ask
   nothing.
7. A second, fresh reviewer reads the commit, with the first review named,
   only where something no reviewer has read does more than its finding or
   the user's yes asked for, or would lose data or weaken security if it were
   wrong, as with any finding about either: your own test holds only the
   cases you thought of. It runs once, after the answer in 6, so that it
   reads what a yes added too. Ask the user about what it still finds only
   where leaving it would lose data or weaken security, or a statement does
   not hold; name the rest at the close. Progress names what no reviewer
   read.
8. Where the plan has the full suite, run it now, once. A fix it asks for is
   made as in 5, and only what failed is run again.

**A build that proves too big** for one run stops. Tell the user, and ask
whether to commit the work as the base for a large change or to discard the
change's own files, with its commit where there is one. Either way write `size: large` into `spec.md` and open
`audectra-change:large-stage`, whose gate shows that difference.

## 6. Close

A large change first asks what step 6 of the build asks, without a note in
`plan.md`, which the engine compares with its approved copy. A yes goes in as
an amendment or a fix-up.

Write `result.md` from `${CLAUDE_PLUGIN_ROOT}/templates/result.md`, for a
reader who has only the diff; it is also the pull request's text. Its title
reads like the commit's subject. It says what each statement became, what
no run verified, which fixes no reviewer read, and what the user should check
by hand. What a review put
under For the user, and a finding you did not act on with your reason, goes
in too: nobody else passes it on.

Where the user's `CLAUDE.md` or the repository's `AGENTS.md` names a place
for change records, copy `spec.md` and `result.md` there, in a folder named
as `<records>` is, unless the instructions for that place say how its folders
are named; undated folders already there are no such instruction. Where that
place is in the repository, amend the commit with them, a large change's last one; a spike has no commit, so leave them uncommitted and say so.
Where none is named, copy nothing and do not ask. The records' own
`result.md` is written last, after that: it marks the change closed.

Tell the user what was built, what is unverified, which fixes no reviewer
read, what to check, and the branch it is on. End on one plain yes or no
question that offers the branch's next step and names it exactly: merge it
into its base, or push it and open a pull request. A rule in the repository's
`AGENTS.md` or `CLAUDE.md`, then in the user's `CLAUDE.md`, decides which, and
where pushing is forbidden you offer the merge alone; without a rule the
repository's history does, and where that is unclear, offer the merge. Never
merge or push without that yes, which covers this one step. One that does not
go through cleanly you undo and report.

**Feedback reopens the change** while its branch is unmerged: write
the feedback into `plan.md` under Progress, for a large change as an
amendment or a fix-up, then remove `result.md`, since a session cut off now
leaves only the files. Go on from the phase the feedback touches, and amend the
commit, or add one where the branch is already pushed. In a small
change, step 7 of the build decides whether a fresh reviewer reads it, once
per reopening.

## A spike

Its spec holds the goal and the question, with what would be done
differently on each answer. It takes the approval, and no spec review, plan,
branch, commit, code review or offer at the end. Answer it in a scratch worktree under the
change's folder, removed afterwards with `git worktree remove --force`. `result.md` holds the answer under
Built, with the evidence for it to `audectra-change:evidence-bar`.
