---
name: spec-bar
description: The bar on a change's spec before the user approves it - a goal as an outcome, a design that shows the system with the change in it, no gap a builder would have to fill where a user would notice, statements of one behaviour each with how they are checked, and the decisions that chose between alternatives. Held by audectra-change:open as it writes the spec, read by audectra-change:critic when it reviews one, and used by the implementers and audectra-change:reviewer to read statements and views. It is not a request to start work, and a passing mention of a spec opens nothing.
user-invocable: false
---

# What a spec holds

The critic, the reviewer and any agent that builds read the spec and nothing
of the conversation it came from. Where it is silent, whoever builds decides
alone, where the user is not. It is as short as the change allows: the user
reads all of it before saying yes, and a small change's fits on a screen or
two.

## Goal

An outcome somebody can observe once the change is in: what is different,
and for whom. A goal that names work ("add an exporter") cannot tell anyone
when it is reached.

- **A bug** adds, under Design, its analysis: the behaviour expected and the
  behaviour seen; the reproduction, as commands with what they printed; the
  root cause at its sites, by path and line; and what else reaches that
  cause. A cause no reproduction showed is marked as an assumption.
- **A spike** has a question in place of a design, worded so that its answer
  settles something.

## Design

The system with the change in it: the parts it adds or changes, what each
owns, and how they meet what is already there, in the words the code uses.
How each is written is the builder's. Where the request collides with
itself, with the existing design or with the goal, say so and ask: a design
fitted around each collision in turn is one nobody would have drawn.

What the design contrasts, lists or explains to a reader is in the spec, not
only that it does: "compared by approach" without the approaches leaves the
whole comparison to be invented.

## Gaps

A gap is a place where the builder would have to invent something a user or
a caller notices, or where two parts of the spec disagree. Look for one in
each part the design brings in: data that is missing, malformed or changed
since; an action two can take at once; a request that fails or answers late;
something stored that cannot be written.

A gap that happens in real use, that loses data or that cannot be undone is
settled in a statement. Any other is left out, or takes one line where the
user would want to know. Where several gaps come from one choice in the
design, look for the simpler design without that choice first.

## Views

A view is what a person looks at or operates: a page, a dialog, a form, a
command's output. The spec gives it a sketch in text with its labels and
messages, and what it shows in each state it can reach: empty, waiting,
failed, partly filled, holding far more than expected, running an action. A
state nobody named is one nobody builds.

## Statements

A statement is one behaviour the delivered thing has, in the present tense.

- **A behaviour**, never how it is built and never a duty of a person.
- **One**: where a reader could accept one half and reject the other, it is
  two.
- **Checked by** names a check that the nearest wrong result would fail. A
  check the wrong code passes too proves nothing. It is a test, a command or
  something the reviewer reads, never another agent: the reviewer is the
  fresh reader already.
- **True beside every other statement.** Two that cannot both hold are found
  here or paid for after the build.

## Decisions

An answer that chose between alternatives: the question, what was chosen and
what was turned down, in the user's words where they gave some. An answer
that rejected nothing is not recorded.

A choice the session made alone, and that the user would notice, stands here
too, its question marked `Not asked:`. It is written down as it is made, also
while a review's findings are settled: the approval begins with these, and a
resumed session has them from nowhere else.
