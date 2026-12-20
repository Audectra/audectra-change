---
name: guideline-bar
description: The bar on a change that writes a guideline, text an agent reads - a skill, an agent file, an AGENTS.md or a CLAUDE.md - what each rule in it holds, and how a statement about it is proven by fresh headless runs on the old text and on the new. Loaded by audectra-change:shape-stage and audectra-change:plan-stage where a change writes a guideline, named by the plan under its review skills so the implementers and audectra-change:reviewer load it from their brief, and held by audectra-change:close-stage when it words a rule for AGENTS.md. It is not a request to write or change a guideline.
user-invocable: false
---

# Writing a guideline

A guideline is text an agent reads: a skill, an agent file, an `AGENTS.md`
or a `CLAUDE.md`. Its reader learns the rule from nothing else and reads it
whole on every load, so every line is paid for by each run that reads it.
The repository's own rules for such text come first; this bar holds where
they are silent.

## What it holds

- **Each rule changes what its reader would do without it**, and gives its
  reason where that isn't obvious. It may come from a failure, a decision,
  a convention or a fact the reader cannot know. A rule the reader follows
  anyway changes nothing and is still read on every load.
- **Who reads it, and when, is settled first.** A skill's description is
  the only part always loaded, so it says when to load the skill and when
  not.
- **One owner per fact, and no conflict with what is loaded beside it**:
  read those texts before writing. Two copies come to disagree, and a
  reader given two rules picks one.
- **What is mechanical is a command or a check**, not a sentence: a
  sentence can be skipped, a check fails loudly.
- **The rule, never the case it was learned from**: no id, name, date,
  customer, incident or count. Keep the mechanism and the magnitude; a
  case is a pointer the reader will try to resolve.
- **Short.** A large part most readers skip goes in a file beside it.
- **Its task is on the `high` tier**: a weaker model returns text that
  reads right and changes nothing, or makes a rule up.

## How it is proven

A statement about a guideline is what its reader does, as
`audectra-change:change-bar` says, and each is proven by runs of a fresh
reader on the old text and on the new.

- **Checked by** names a prompt and what the reply, or a file the run
  writes, then shows. The prompt gives the situation the rule is for, and
  never the rule or the words the check looks for: a reply that repeats
  the prompt passes falsely.
- **A run** is `claude -p "<prompt>" --setting-sources project`, with
  `--model` set to the model the reader runs on. It starts in a fresh
  worktree, made with `git worktree add --detach <path> <commit>` at the
  absolute path `<checkout>/.worktrees/proof-<n>`, a name the engine's own
  worktrees never take, and removed after; delete `docs/changes/` in it
  first, since the change folder tells the rule. A plugin's own text loads with
  `--plugin-dir <worktree>`. Without `--setting-sources project` the
  user's own instructions load too and can stop the run, and a folder
  nobody trusted, outside the repository, loads no `AGENTS.md`.
- **The old text first, by the session, before the plan's gate:** three
  runs at the commit the change starts from, recorded among the plan's
  facts. At most one may pass. Where more do, the reader does it already:
  drop the statement or sharpen its prompt, while the user can still be
  asked. On a bug, these runs are the failing proof the handoff cites.
- **The new text by the implementer, and again by the reviewer:** three
  runs at the task's commit, and all three pass, each with its prompt and
  what it showed. The two counts stand in for the one test that fails
  without the change.
- **The reviewer reads each prompt for the rule's own words**; a prompt
  that holds them is a major finding, since its runs prove nothing.
- **What no run can show**, such as a question to the user, which a
  headless run has nobody to ask, is unverified and a check for the user.
