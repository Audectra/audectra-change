# AGENTS.md

How to work in this repository. Every rule here is held by a check or by
review, and the reason sits beside the rule.

## What this repository is

It holds one Claude Code plugin, `audectra-change`, owned by `Audectra`.
The plugin guides an engineer through one interactive session: spec, spec
review, approval, plan, build and code review, close. The session builds a
small change itself. A large one is a batch of tasks, one implementer
sub-agent and one fresh reviewer sub-agent per task.

The idea it carries: no two runs share memory, so everything a later run
needs crosses in a written file, and a change has no more hand-overs than
its size needs. There are three sorts of skill. A command is what the user
types: `open`, the entry every change starts and resumes through, which
carries a small change to its end. A stage skill runs in the main session
where a change needs more than the entry: `large-stage`. A discipline skill
is a bar: the session loads the ones it writes against, and each agent has
its own preloaded through the `skills:` key of its file, or named by its
brief.

What is mechanical in a large build is the engine's: one command,
`audectra-change`, in Python 3, which skills call and agents never do
([docs/design.md](docs/design.md), The engine).

The layout:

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
files. It runs them in several processes, so a test shares no file with
another; arguments narrow it to the test names that hold one of them. A stale reference fails silently, since nothing errors and a session
or an agent just runs without the rule it was meant to have. Each rule
below that a reference check holds names its check, and each check has a
case in the suite that makes it fail.

Before a merge, also run it on Linux (Ubuntu in WSL serves): the plugin
runs on both, and nothing else proves it.

After touching a manifest or any frontmatter, also run
`claude plugin validate .` and read its warnings: the loader's own
validator is the authority on structure, and the suite does not repeat it.
Two warnings are expected, and are why the run is not `--strict`: that
claude.ai refuses a plugin with a `bin/`, which the design accepts, and that
there is no icon, which only the plugin directory asks for.

Everything else in this file is held by review.

## Changing the plugin

A run can show that a text changes what its reader does; none shows that
a skill is good, so a change to one is held by how it is made, and graded on what follows, in this order.

- **It is held against the design.** [docs/design.md](docs/design.md) says what the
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
  finding by the phase that should have caught it. A fix at the symptom
  leaves the phase before it making the same fault in the next change.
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
  carries it, what on disk records it and where a resumed session
  takes it up: a step with no owner fails silently. Fix what it finds; a
  second round is for a change that was rewritten, not for one that
  was corrected.
- **A change to what the session or an agent does is walked before it is
  trusted** (below). A review reads the text; only a run shows what a
  session makes of it.

## Walking a change

A walk is one change taken through the phases by a person, in a
scratch repository outside this one, with `claude --plugin-dir <copy>`. The
copy holds `skills`, `templates`, `agents`, `engine`, `bin` and
`.claude-plugin` and nothing else: a session that finds `docs/` or this file
beside its skills reads there what it is being tested on. An installed
version of the plugin is turned off for the walk. A fix made here is live
once it is copied over and a new session started.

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

Afterwards the run is read from the scratch repository (the change's folder
under `.audectra/changes/` whole, and `git log --graph`) and from the
transcripts, with `tools/read-run.py`: `seat` for what the user saw, `calls`
and `agents` for what the session and each agent did, `stats` for models,
tokens and the permission mode. Read for:

1. Every question: what only the user could answer, saying what goes wrong
   while it is open, together in one dialog but for one that hangs on another,
   with a recommendation, and none the repository could have answered. The
   approval: the choices nobody asked about first, the whole spec in the
   message, then one plain question.
2. The spec: the goal, each statement and how it is checked. The critic:
   that it was given the request and the path alone, and what the session
   made of each finding.
3. The size: whether one run could have carried a large change.
4. The user's own uncommitted files: in no commit, unchanged, still there.
5. The checks: which ran, how often the full suite did, and that no agent
   ran it.
6. Each reviewer: what its brief told it, that it ran the proofs itself,
   wrote its review file in its shape and changed nothing else.
7. The commits: one for a small change, one per task and merged fix-up for
   a large one, none holding a record.
8. A cut-off session: what the next one read, and what it did again.
9. In a large change, the plan: as few tasks as carry it, each task's tier,
   the checks before the gate, what the gate showed.
10. Each implementer: which agent and model, that it read what its brief
    names, its paths under the worktree, the handoff's sections.
11. The build's driving: `next` run after each agent returned and what it
    printed done; the done rule and the integration review after the last
    merge.
12. `result.md`: what each statement became against the reviews, what it
    calls unverified, nothing merged or pushed
    without a yes to the offer. On a spike, the answer and its
    evidence.
13. **Where prose failed at something mechanical**: a rule skipped, an
    engine call the skill asked for and the session did not make, two
    skills drifting apart, a resume that went wrong. Each is evidence for
    moving that piece into the engine, or for taking it out.
14. **What the skills did not cover**: every place the session improvised,
    hesitated, or asked something no skill told it to. These matter most.
15. Cost: minutes, dialogs, agent runs, suite runs and commits, and the
    size of each file against the change.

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
  `allowed-tools: Bash(audectra-change *)`. Without it,
  default mode asks the user before each call.
  `find_missing_grant`.
- A name says what sort of skill it is, and only a command is in the
  user's menu. A stage's directory ends in `-stage`, a discipline skill's in
  `-bar`, and both carry `user-invocable: false`. Nobody types either, so
  the key keeps it out of the menu, where it read as a command, and the
  suffix says what it is where no menu is: an agent file, a brief, a
  transcript. A command has a bare name and never carries the key. A user
  who must guess which name to type enters a change past the one place that
  reads where it stands.
- A description is in the third person, under 1024 characters, and says who
  reads it. A stage's says that the entry opens it and for what, never a
  user's request directly, which is a second way in past the entry, and
  never a passing mention of a spec or a plan, which would start it by
  accident. A discipline's says who holds to it, and that it is not a
  request to start work.
- No skill carries `disable-model-invocation`: a discipline skill carrying
  it cannot be preloaded into an agent, and a stage skill carrying it could
  not be opened by the entry.
- One term per concept, held for the whole plugin, because two words for one
  thing read as two things:

  | Term | Meaning |
  | --- | --- |
  | change | one pass through the phases, one folder in `.audectra/changes/` |
  | records | the files in that folder, never committed from there |
  | kind | what a change is, named by the session: feature, bug or spike |
  | size | small or large: who builds the change and what drives the build |
  | phase | one of spec, spec review, approval, plan, build and code review, close |
  | command | a skill the user types: `open` |
  | entry | the command `open` |
  | stage | a skill the entry opens where a change needs more than it: `large-stage` |
  | engine | the command `audectra-change` in the plugin's `bin/` |
  | approval | the user's yes to the whole spec, kept as its copy `approved.md` |
  | gate | a yes the engine logs in a large change: the plan's, an amendment's, a task's cap |
  | bar | what a record must hold beyond its template's shape before it crosses a hand-over, or a run must hold to while it works |
  | template | a file in the plugin's `templates/`, the one owner of a record's shape |
  | guideline | text an agent reads: a skill, an agent file, an `AGENTS.md` or a `CLAUDE.md` |
  | session | the main conversation, which writes the spec, builds a small change and drives a large one |
  | user | the person the session works with |
  | agent | an implementer, the reviewer or the critic |
  | task | a part of a large change, built by one implementer at a time |
  | brief | the lines an agent is started with: what `next` prints, or what `open` writes for a small change's reviewer |
  | handoff | `handoff-<n>.md`, what an implementer leaves for the reviewer |
  | rework | a task sent back after review |
  | fix-up | a correction built after the last merge, or for a statement changed after its task was built |
  | preloaded skill | a skill an agent file lists under `skills:` |
  | statement | one behaviour in `spec.md`, with its number and how it is checked |

  `.audectra/changes/` is in the repository the plugin is used in, this one
  included when the plugin changes itself.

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
or one reading of a spec, started with the request and its path,
ending in a final message that is the only thing that reaches anyone. It
says nothing about any one repository, so it works in every repository the
plugin is installed into; what an agent must hold to is in its preloaded
skills, where the session can read the same bar, and in what its brief names.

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
