---
name: shape-stage
description: The first stage of a change with audectra-change, run by the session - settles the goal with the user, then the target design, the gaps, the views and the statements, and writes change.md; for a bug its analysis first, for a spike only its question. Opened by audectra-change:open for a new change or one still being shaped; a user's request to start goes to audectra-change:open, and a passing mention of a spec or a design opens nothing.
user-invocable: false
allowed-tools: Bash(audectra-change *)
---

# Shape

You are the session. This stage ends on one committed file, `change.md`,
that says what the change is for and what the system looks like with it
in. Every later run works from that file and never from this
conversation: what the user said and the file does not hold is lost.

Load `audectra-change:change-bar` before you write the file, and
`audectra-change:guideline-bar` too where the change writes text an agent
reads; `audectra-change:commit-bar` before the first commit; ask as
`audectra-change:open` says. Run `audectra-change status` for the change's
folder; every record named below is in it.

## Start from what is written

- **A new change:** write `change.md` from its kind's template,
  `${CLAUDE_PLUGIN_ROOT}/templates/change-feature.md`, `change-bug.md` or
  `change-spike.md` beside it, with the work item's id in its frontmatter
  where there is one. Read the repository before the first question: its
  `AGENTS.md` or `CLAUDE.md`, its README, the code the request touches.
- **A change taken up:** read `change.md` whole and go on from the last
  part written. A gate whose part was written last is asked again, since
  the session that wrote it may have stopped before the answer. With no
  `change.md` yet, ask for the request and the kind again, as for a new
  change.

## The goal, first

State back in a few sentences what the user wants to reach and for whom,
as an outcome, and write it under Goal. Commit, run
`audectra-change digest goal`, and ask whether it is the goal; on a yes,
`audectra-change log gate gate=goal`. Nothing else is settled before it:
scope collected before the goal is scope nothing can be held against.

- **A spike** writes its question next, to the bar, commits, runs
  `audectra-change check` on `change.md`, logs
  `audectra-change log stage stage=close` and opens
  `audectra-change:close-stage`, which answers it.
- **A bug** writes its analysis next. Reproduce it on the code as it
  stands, in a scratch worktree made with `git worktree add --detach` and
  removed after; find the root cause at
  its sites. A bug whose reproduction shows the code doing what was
  intended is a feature: say so, set `kind: feature`, and replace the
  analysis by a target design, the goal kept.

## The target design

Picture the system with the change in it, then hold the request against
that picture. Search the earlier folders under `docs/changes/` for
decisions about the same area and show what they decided as dated
history, the folder's date beside it, never as a requirement.

Lead with a proposal. Where a request collides with itself, the existing
design or the goal, name the collision and ask: change the design, narrow
the request, or keep it as a recorded decision; a request fitted around
each collision in turn leaves a design nobody would have drawn.

**Sweep the design's gaps while it can still change**: hold each part it
brings in against the bar's Gaps. A gap is closed where it can be: from the
repository; or by the user, where it is what the product does for the
people using it. Every other one is a line under Gaps before the design
gate is asked, and so is each one the bar makes a statement, with what the
design does about it.

Where several gaps come from one choice of the design, work out the
simplest design without that choice. Where it meets the goal and gives up
nothing the user would notice, it becomes the design. Where the two trade
something, the user chooses, in the same dialog as this stage's other
design questions, and the answer goes under Decisions. A design that
changed is swept again: the gate shows one design, and that one's gaps.

**The design gate**: where the design brings in a new component, commit,
run `audectra-change digest design`, ask, and on a yes
`audectra-change log gate gate=design`, before any statement is written.

## Views, statements, decisions

Move each gap the bar makes a statement from Gaps to Statements, and write
the rest to `audectra-change:change-bar`. Then sweep the whole draft against
it part by part, as the critic will; a gap that shows only now is settled
the same way.

**A mockup only where the user wants to see options** before choosing a
view: HTML variants, each one looked at in a
browser before it is shown. The choice goes into the view's text; the
mockups stay out of git.

**Every answer lands everywhere at once.** Before the next question,
search `change.md` for each place that cites the slug or the view the
answer touches and change them together: a file half-updated is two
answers.

## Ending the stage

Run `audectra-change check` on `change.md` until it prints no error, commit
it, log `audectra-change log stage stage=plan` and open
`audectra-change:plan-stage`. The plan's gate is the next the user meets,
and it covers this file too.
