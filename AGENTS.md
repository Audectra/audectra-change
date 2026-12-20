# AGENTS.md

How to work in this repository. Every rule here is held by a check or by
review, and the reason sits beside the rule.

## What this repository is

It holds one Claude Code plugin, `audectra-change`, owned by `Audectra`.
The plugin guides an
engineer through one interactive session: shape, then plan, then build,
then close. The user picks the kind at the start, a feature, a bug or a
spike, and everything else follows from what the files show. The build
stage runs the plan as a batch of tasks, one implementer sub-agent and one
fresh reviewer sub-agent per task.

The idea it carries: no two runs share memory, so everything a later run
needs crosses in a written artifact. The skills are the bars on what crosses
each handoff. There are three sorts of skill. A command is what the user
types:
`open`, the entry every change starts and resumes through. A stage
skill runs in the main session,
opened by the entry, by the stage before it, or by a later stage that
sends the change back. A discipline skill is a bar:
a stage loads the ones it writes against, and each agent has its own
preloaded through the `skills:` key of its file, or named by its brief.

What is mechanical is the engine's: one command, `audectra-change`, in
Python 3, which skills call and agents never do
([docs/design.md](docs/design.md), The engine).

The layout the plugin is being built towards; a path that does not exist
yet is not a defect:

```text
.claude-plugin/plugin.json        # name: audectra-change
bin/audectra-change               # the launcher, in bash
bin/audectra-change.ps1           # the same launcher, for PowerShell
engine/                           # the engine, Python 3
templates/                        # one per record, the owner of its shape
skills/<name>/SKILL.md            # one directory per skill
skills/<name>/<sibling>.md        # optional, one level deep
agents/<name>.md                  # the implementers, the reviewer and the critic
tests/run.py                      # the one runner of every test
tools/                            # developer tools, never copied anywhere
docs/                             # design
AGENTS.md  README.md  LICENSE
```

Directories carry no `audectra-change-` prefix: the plugin namespace
supplies it, so the entry opens as `/audectra-change:open` and an agent
is `audectra-change:implementer`.

## Before you commit

Run `python tests/run.py` (`python3` where that is its name). It needs
Python 3.10 or later and Git with its bash, and runs every test: the engine's, and the reference checks between the plugin's
files. A stale reference fails silently, since nothing errors and a session
or an agent just runs without the rule it was meant to have. Each rule
below that a reference check holds names its check, and each check has a
case in the suite that makes it fail.

Before a merge, also run it on Linux (Ubuntu in WSL serves): the plugin
runs on both, and nothing else proves it.

After touching a manifest or any frontmatter, also run
`claude plugin validate .` and read its warnings: the loader's own
validator is the authority on structure, and the suite does not repeat it.
One warning is expected, that claude.ai refuses a plugin with a `bin/`,
which the design accepts; it is why the run is not `--strict`.

Everything else in this file is held by review.

## Changing the plugin

A run can show that a text changes what its reader does; none shows that
a skill is good, so a change to one is held by how it is made, and graded on what follows, in this order.

- **It is held against the design, as shape holds a request against
  its target design.** [docs/design.md](docs/design.md) says what the
  plugin is when it is whole. Name the idea there that the change
  serves, then picture the plugin with the change in it: who owns each
  decision, which file carries it, what the user is asked. Where the
  change collides with the design, or with another change, it is never
  fitted around the collision. Reshape it to a line the design already
  draws, or change the design in `design.md`, in the same commit. A plugin
  patched around each finding in turn is one nobody would have drawn.
- **It does not cost the user at the keyboard.** A change that adds a
  question, or makes a number a gate shows untrue, needs a stronger
  reason than one that takes either away: the gates are few so that
  each is read.
- **Each rule changes what its reader would do without it**, and gives
  its reason where that isn't obvious. A rule is read on every load, and
  one that changes nothing is paid for by every session.
- **It lands where the fault was made, not where it showed.** Sort each
  finding by the stage that should have caught it. A fix at the symptom
  leaves the stage before it making the same fault in the next change.
- **It takes a mechanism out before it puts one in**: one count over
  two, a copy dropped over a copy checked. Two sources for one fact
  come to disagree, and every added rule is read by every run.
- **Changes made together are one design.** They are stated in one
  sentence before any is written, and where two of them touch one
  hand-over, a fact still has one owner and one file.
- **A claim about a cause or an effect is tested before it is built
  on**, with what the test could not show said beside its result. A
  fix built on a guessed cause is the next finding.
- **A skill or an agent file is written by a high-tier model.** A
  weaker one returns text that passes every check here and reads flat,
  or carries a rule its writer made up. A script that its tests decide
  can be written by any model.
- **One fresh review per change, by a reader that did not write it.**
  Tell it what the change is for and what it guards against, and ask
  for blockers and majors only: a defect that makes a session or an
  agent do the wrong thing, or two files that contradict each other. It
  also greps every universal claim the change makes, every "every",
  "never" and "always", against each file the claim covers: a universal
  claim is true of the files a writer looked at and false of the one they
  did not.
  An open-ended "find problems" returns style. Give it the cases to
  trace end to end, and for each new path ask who acts, which file
  carries it, which log line records it and where a resumed session
  takes it up: a step with no owner fails silently. Fix what it finds; a
  second round is for a change that was rewritten, not for one that
  was corrected.
- **A change to what a stage or an agent does is walked before it is
  trusted** (below). A review reads the text; only a run shows what a
  session makes of it.

## Walking a change

A walk is one change taken through the stages by a person, in a
scratch repository outside this one, with the plugin loaded from this
checkout: `claude --plugin-dir <this repository>`. A fix made here is
live in the next session started that way.

The person at the keyboard answers as on real work, does not repair
the plugin mid-run, and does not help the session past a place where
it is stuck: a dead end is the finding. They note only what a
transcript cannot show: a question they could not answer from its
options, a wait that felt wrong, a moment they did not know what the
session was doing.

Whoever reads the walk is given the scratch repository's path, the id of each
session of the walk and the person's notes, and asks for whichever is
missing. A walk resumed in a second session has one transcript per
session, and `tools/read-run.py` takes one at a time.

Afterwards the run is read from the scratch repository (the change
folder whole and `git log --graph`) and
from the transcripts, with `tools/read-run.py`: `seat` for what the
user saw, `calls` and `agents` for what the session and each agent
did, `stats` for models, tokens and the permission mode. Read for:

1. Each stage against its skill: how it started, what it committed
   before it handed on, that it opened the next stage itself.
2. Every question: asked through the question tool, with a
   recommendation, with what it asks about shown first, and none the
   repository could have answered. A gate: the summary of what its yes
   covers in its options.
3. Shape: the goal confirmed first, each statement and how it is
   checked. The critic: that it read
   `change.md` and the repository and nothing written later, and what
   the session made of each finding.
4. The plan: the done rule and its evidence, each task's tier against
   the tier rule, the checks before the gate, what the gate showed.
5. Each implementer: which agent and model, that it read what its
   brief names and nothing else outside its worktree, its paths under
   the worktree, the handoff's sections.
6. Each reviewer: that it ran the proofs itself, wrote its review file
   in its shape and changed nothing else.
7. The build's driving: a clean tree at its start, `next` run after each
   agent returned and what it printed done, a fix-up's rounds counted
   against the cap of the task `fixup`.
8. The log: one line per event as it happened, and whether a second
   session could resume from it.
9. The merge, the done rule after it, the integration review.
10. `close`: what each statement became against the handoffs and
    reviews, nothing pushed. On a spike, the answer and its evidence.
11. **Where prose failed at something mechanical**: a rule skipped,
    an engine call the skill asked for and the session did not make,
    two skills drifting apart, a state the session reasoned its way
    through, a resume that went wrong. Each is the evidence for
    moving that piece into the engine.
12. **What the skills did not cover**: every place the session
    improvised, hesitated, or asked something no skill told it to.
    These matter most.
13. Cost: runs per agent and tier against what the plan's gate said,
    and the size of each file against the change.

Report findings most consequential first, each against the file it is
a finding against; propose each fix and wait for a yes.

## Writing a skill

A skill and an agent file are guidelines and meet
[skills/guideline-bar/SKILL.md](skills/guideline-bar/SKILL.md); what
follows is particular to this plugin.

- Frontmatter is `name` and `description`, on a stage or a discipline
  skill the one key below, on a skill that calls the engine its grant
  key, and nothing else: any other key
  changes how a skill loads, in a place no reader of its body looks.
  `name` equals the directory, since every reference resolves by the
  directory and the loader goes by the name. `find_name_mismatch`.
- A skill that runs the engine, naming one of its commands as
  `audectra-change <command>`, carries
  `allowed-tools: Bash(audectra-change *)`. Without it, auto mode skips
  its load-time line and default mode refuses to load it.
  `find_missing_grant`.
- A name says what sort of skill it is, and only a command is in the
  user's menu. A
  stage's directory is its stage word with `-stage`, a discipline
  skill's ends in `-bar`, and both carry `user-invocable: false`. Nobody
  types either, so the key keeps it out of the menu, where it read as a
  command, and the suffix says what it is where no menu is: an agent
  file, a brief, a transcript. A command has a bare name and never
  carries the key. A user who must guess which name to type guesses a
  stage, and enters a change past the one place that reads where it
  stands.
- A description is in the third person, under 1024 characters, and says who
  reads it. A stage's says what opens it: the entry, the stage before
  it, or a later stage sending the change back. Never a
  user's request directly, which is a second way
  in past the entry, and never a passing mention of a spec or a plan,
  which would start it by accident. A discipline's says which stage
  and which agent hold to it, and that it is not a request to start work.
- No skill carries `disable-model-invocation`: a discipline skill carrying
  it cannot be preloaded into an agent, and a stage skill carrying it could
  not be opened by the stage before it.
- One term per concept, held for the whole plugin, because two words for one
  thing read as two things:

  | Term | Meaning |
  | --- | --- |
  | change | one pass through the stages, one folder in `docs/changes/` |
  | kind | what a change is, picked at its start: feature, bug or spike |
  | stage | one of shape, plan, build, close |
  | command | a skill the user types: `open` |
  | entry | the command `open`, which opens the stage a change is at |
  | engine | the command `audectra-change` in the plugin's `bin/` |
  | gate | a question whose yes approves what the files hold, answered by the user and logged with the commit it approved; `docs/design.md` names each |
  | bar | what a written artifact must hold beyond its template's shape before it crosses a handoff, or a run must hold to while it works |
  | template | a file in the plugin's `templates/`, the one owner of a record's shape |
  | guideline | text an agent reads: a skill, an agent file, an `AGENTS.md` or a `CLAUDE.md` |
  | session | the main conversation, which plans and orchestrates |
  | user | the person the session works with |
  | agent | an implementer, the reviewer or the critic |
  | task | a unit of work delegated to an agent |
  | batch | the tasks of one plan |
  | brief | what `next` prints for one agent's run |
  | handoff | `handoff.md` and the agent's final message |
  | rework | a task sent back after review |
  | preloaded skill | a skill an agent file lists under `skills:` |
  | statement | one behaviour in `change.md`, with a slug and how it is checked |
  | slug | a statement's id: an authored name, unique within its change, fixed once the plan is approved |

  `docs/changes/` is in the repository the plugin is used
  in, this one included when the plugin changes itself.

- Name a tool only where the rule is about it, since a tool name dates the
  skill; no model is named in a skill body, the agent file chooses it.
- One file by default. A `SKILL.md` aims under 200 lines and never passes
  500; a sibling file sits one level deep.
- A skill or an agent file names another skill or an agent by its scoped
  name, `audectra-change:<name>`, so the reference can be checked; a
  name that resolves to nothing is a hand-over to nothing.
  `find_unresolved_reference`.
- A skill nothing reaches binds nobody, so every skill but the
  entry is preloaded by an agent or named from outside its own
  directory. `find_unreached_skill`.
- A relative markdown link resolves; fenced examples are not followed.
  `find_broken_link`.

## Writing an agent file

An agent file is short and describes a run: one task, started with a brief,
or one reading of a file, started with its path,
ending in a final message that is the only thing that reaches anyone. It
says nothing about any one repository, so it works in every repository the
plugin is installed into; what an agent must hold to is in its preloaded
skills, where a stage can read the same bar, and in what its brief names.

- Frontmatter keys are `name`, `description`, `model`, `skills`, and `tools`
  or `disallowedTools`. `name` equals the file name without `.md`.
  `find_name_mismatch`.
- `skills:` is a list, one `- audectra-change:<name>` per line, each an
  existing skill: an agent that preloads a missing one runs without that bar. The
  name is scoped because a bare one can be taken by a skill of the same
  name from outside the plugin, and the agent then runs to somebody
  else's bar with nothing to show it. `find_missing_preload`.
- No agent holds the agent-spawning tool or the question tool. A
  reviewer that delegates its review is a review nobody recorded, and what
  an agent could not settle is a line in its handoff or its review, not a question to a
  user who is not there. An agent with a `tools:` line lists neither; one
  without it disallows both. `find_forbidden_agent_tool`.

## Conventions

- Conventional commits, one concern per commit, so the log reads as the
  changelog and a revert takes out one thing.
- Prose is hard-wrapped by hand at about 78 columns. A touched paragraph is
  not reflowed: a reflow buries a one-word change in a whole-paragraph diff.
- The code the plugin ships, its tests and its tools are Python 3 with
  the standard library only, the engine on 3.10 or later; the bash
  launcher and its PowerShell twin are the exceptions. Code sorts
  ordinally, writes times as UTC and prints UTF-8 with LF, so its result
  does not vary by machine.
- A new check guards what fails silently, and gets a case in
  the suite that makes it fail.
