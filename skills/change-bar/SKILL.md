---
name: change-bar
description: The bar on what a change's change.md holds before it crosses to the plan - a goal as an outcome, a target design, the gaps and which of them become statements, each view with its states and widths, statements of one behaviour each with how they are checked, and the decisions that weighed alternatives. Held by audectra-change:shape-stage as it sweeps its draft and by audectra-change:plan-stage when it amends the file; audectra-change:critic reads the file against it before the plan's gate, and the implementers and audectra-change:reviewer build and grade statements and views by it. It is not a request to start work, and a passing mention of a change opens nothing.
user-invocable: false
---

# What change.md holds

Every run after the session reads `change.md` and nothing of this
conversation: the critic, the plan, each implementer and reviewer, and
close. Where the file is silent,
the first run to meet the silence decides alone, in code, where the user is
not. The bar is that no such place is left. The session sweeps its draft
against this text, and the critic and the reviewer judge by the same text.
The file's shape is its template's.

## Goal

An outcome somebody can observe once the change is in: what is different,
for whom. A goal that names work ("add an exporter") cannot tell a run when
it is done.

- **A bug** adds its analysis: the behaviour expected and the behaviour
  seen; the reproduction, as commands or steps with what they printed on
  the code as it stands; the root cause at its sites, by path and line;
  and what else reaches that cause. A cause no reproduction showed is
  marked as an assumption.
- **A spike** has a question in place of a design: worded so that its
  answer settles something, and naming what would be done differently on
  each answer.

## Target design

The system with the change in it: the parts it adds or changes, what each
owns, and how they meet the parts already there, in the terms the code
uses. How each is built is the implementer's.

## Gaps

A gap is a place where a later run would have to invent something a person
or a caller can observe, or where two parts of the file disagree. Sweep what
the target design brings in, part by part, since that is where a draft is
silent:

- a source of data: before it answers, unreadable, empty, malformed;
- an input somebody types, keeps or shares: naming nothing, malformed, kept
  from before what it names changed;
- something stored: missing, unwritable, outliving what it refers to;
- an action two can take at once, or one can take twice;
- a request that leaves the machine: slow, unanswered, answered late.

A gap that happens in real use or real data, that loses data or that cannot
be undone is a statement, and is never only listed: a listed gap is built
by nobody. One of these that no design can close is listed with why none
can, and the plan's gate names it. Every other gap is listed once under
Gaps, a line each, and decided no further: a behaviour the goal does not
need, decided anyway, widens the change.

## Views

A view is what a person looks at or operates: a page, a dialog, a form, a
command's output. Each view the change makes or alters is sketched in text,
with its labels and messages in their words, the widths it is looked at,
and what it shows in every state it can reach:

- with nothing to show, and what the person can do about it;
- waiting for its data;
- failed: what failed, beside what it is about, with a way back that loses
  nothing typed;
- holding part of its data;
- holding far more, or far longer text, than expected;
- running an action, until what the action led to shows.

A state the view cannot reach says so. A state takes no slug; the rule a
state shows does: who may act, what is refused, what is kept.

## Statements

A statement is one behaviour the delivered thing has, in the present tense
and in the words the code and this file already use, under its slug: a
noun phrase of a few kebab-case words, never the sentence cut short. A
behaviour the change takes away is a statement of what the product does
without it.

- **A behaviour**, never how it is built, a condition for accepting the
  work or a duty of a person: whatever rides in a statement is graded and
  reported as behaviour.
- **One behaviour.** Where a reader could accept one half and reject the
  other, it is two statements; a behaviour and its own boundary is one.
- **One slug per behaviour**: two slugs for one behaviour are two tests and
  a reader who cannot tell whether they differ.
- **Checked by** names the check and the input the nearest wrong rule
  fails: a check the wrong code passes too proves nothing.
- **A guideline's statements**, where the change writes text an agent
  reads, are what its reader does, for the few behaviours the text exists
  for; `audectra-change:guideline-bar` says how each is checked. Every
  other rule the user settled stands in the target design and is in the
  task's scope, neither missing as a statement nor extra.

## Decisions

An answer that chose between alternatives is recorded word for word: the
question, the options, the choice and the user's words. An answer that
rejected nothing is not recorded: it would be a second copy that drifts.
