---
name: evidence-bar
description: The bar on any claim a change's records make - a proof as the command, where it ran and what it printed; a test that proves a statement only if it fails without the change; a claim of completeness that names what was searched, for what and how; and whatever was not checked marked unverified. Held by audectra-change:plan-stage for the plan's facts and audectra-change:close-stage for what close.md reports, and preloaded into every agent - the implementers for the handoff, audectra-change:reviewer for its review and for grading the handoff, audectra-change:critic for what it says it read. It is not a request to start work.
user-invocable: false
---

# Evidence

A record is read by runs that cannot ask what its writer saw, so a claim is
worth what the next reader can check. Every claim carries what checking it
takes. The writer and the grader hold to the same rule.

## A proof

A proof is the command as it ran, the directory it ran in, named so another
run can find its own copy (the worktree, the checkout, a scratch copy), and
the line of its output that shows the result; for a failure, the assertion
that failed. A summary of the output is no proof. Another command in place
of the one named is not that proof: it is reported under its own command,
and the named one as not run.

A check that was not run carries the command tried and what it printed:
"could not run" with nothing beside it is a check skipped.

## A test

A test proves a statement only if it fails without the change. Read what
it asserts: one that asserts nothing the statement says, or passes whatever
the code does, proves nothing however green it is. On a bug, the test is
shown failing on the unfixed code by its own assertion, not by a setup
error or another test.

## A claim of completeness

"Every caller", "all instances", "none left" and a count are claims about
a corpus. Each names what was searched, for what, and whether mechanically,
by a search that matched or did not, or by reading, a judgement that
promises nothing about what was not noticed. An absence is evidence only
where the same search finds what it should: run it once on a case known
to match, or say it was not. A text search misses an alias
or a call through an interface; where a symbol index was used instead, say
so. A count is stated only where it was run in this run; one carried from
an earlier record is that record's.

## Unverified

What was not checked is marked unverified, with what would verify it,
never implied by silence or a vague word. Material passed on is not called
complete unless it was checked to be; a shortened or quoted copy says so. A
weaker claim that is true beats a stronger one nobody bounded.
