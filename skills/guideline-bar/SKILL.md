---
name: guideline-bar
description: The bar on a change that writes a guideline, text an agent reads - a skill, an agent file, an AGENTS.md or a CLAUDE.md - what each rule in it holds, and how the change is proven as a whole by one realistic task run on the old text and on the new. Loaded by audectra-change:open where a change writes a guideline, named among a large change's review skills so the implementers and audectra-change:reviewer load it from their brief. It is not a request to write or change a guideline.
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
  reason where that isn't obvious. It is written only for a failure seen in
  a session, a decision of the user or a fact the reader cannot know. A rule
  the reader follows anyway changes nothing and is still read on every load.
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
- **A large change puts it on the `high` tier**: a weaker model returns text that
  reads right and changes nothing, or makes a rule up.

## How it is proven

The change is proven once, as a whole, by comparing what a fresh agent does
with the old text and with the new on one realistic task.

- **The task** is real work the new text should affect, worded as a user
  would word it. It never holds a rule or the words the reviewer will look
  for: a run that was told the answer proves nothing.
- **The old text first, before the user approves the spec.** Where the agent
  already does what a rule asks, the rule is dropped while that is still
  free. On a bug, this run shows the fault.
- **The new text after the build**, on the same task and the same model.
- **A run** is `claude -p "<task>" --setting-sources project --model <the
  model the reader runs on> --output-format stream-json --verbose`, its
  output kept as the transcript in the change's records. It starts in a
  fresh clone outside the repository, checked out at the text under test: in
  a worktree inside the checkout it could read the records, which tell it
  the rule. A plugin's own text loads with `--plugin-dir <clone>`. Without
  `--setting-sources project` the user's own instructions load too.
- **Where the runs are made** is settled before the first one, which waits for
  the answer: a run already made on the user's machine cannot be taken back.
  The first that applies:
  1. what an instruction file names, the container or the host;
  2. what the project memory names;
  3. with `docker` or `podman` installed, what the user answers to the offer in
     [container.md](container.md), asked with the spec's other questions where
     they are still to come;
  4. the host, with nothing said about it.
- **No value from the container's `claude.env` is ever printed**: it holds the
  user's token, and what a command prints stands in this session's transcript.
  That the file is there is all to check; the short run shows whether the
  token works.
- **The spec names that place and the command**, and every run of the change
  uses them, so that a difference comes from the text and not from the place.
- **Where a run cannot be made there**, on the host too, say why and ask: put
  it right, make all this change's runs in the other place, or leave the
  change unproven. Take no other way without that answer, and no sub-agent of
  the session in place of the run. An implementer leaves the run unmade and
  says so in its handoff.
- **The reviewer judges both transcripts** and repeats neither: whether the
  agent did what the change is for, where it had not before, and whether
  anything got worse. An agent varies from run to run, so a difference the
  text does not explain is no proof.
- **What the task did not exercise is reported as unproven**, rule by rule,
  and so is a question to the user, which a headless run has nobody to ask.
- **Three runs on the new text**, all of them passing, for a rule whose miss
  would lose data or could not be undone.
- **No run** for an edit that changes no behaviour: wording, a corrected
  path, a copy removed.
