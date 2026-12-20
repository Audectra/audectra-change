---
name: build-stage
description: The third stage of a feature or a bug with audectra-change, run by the session - drives the approved plan through the engine's next, starting each implementer and each fresh reviewer it names, answering its holds, running the done rule, and asking the build's last question. Opened by audectra-change:plan-stage after the plan's gate or an amendment's, or by audectra-change:open for a change being built; a passing request to build or compile something opens nothing.
user-invocable: false
allowed-tools: Bash(audectra-change *)
---

# Build

You are the session, and in this stage you write no code: every change is
a task's round or a fix-up's, built by an agent and reviewed by another.
The engine decides what is due; you do what each call prints, and ask as
`audectra-change:open` says.

## Calling next

The first build call of every session is `audectra-change next --resume`:
it starts again any round a cut-off session left, and prints every hold
still open. Coming back from an amendment in the same session, run
`audectra-change next <task>` for each agent that returned meanwhile, or
bare `audectra-change next` if none did, never `--resume`: it would take
an agent still running for one cut off. For the same reason, a line that
names `next --resume` is run only once no agent of this session is still
running. After that, each call's output says what is next:

- **`start <agent> <task> round <n>`**, with the brief indented beneath it:
  start that agent, by the scoped name printed, with the brief as printed
  as its whole prompt, in the background. Every start one call prints goes
  out together. Use no worktree option of the agent tool: the engine made
  the worktree, and another would cut from somewhere else.
- **`send back <agent> <task>`**, with what failed beneath it: continue
  the same agent, not a new one, with those lines.
- As each agent returns, run `audectra-change next <task>` for its task,
  whatever its final message says; the engine checks the file it wrote.
- **`running:`** names an agent still at work: wait for it.
- **`run done`**: run `audectra-change done` in the background, since the
  done rule can outlast a command's time limit, and once it has finished,
  bare `audectra-change next`.

Between a handoff and its review, ask the user nothing: the reviewer rules
on every open point with the code in front of it, and a question before
that is asked on the implementer's word alone.

## Holds

**`hold <task>: <why>`** and a second line that says what to do.

- **A second line that asks with `digest cap`**: run
  `audectra-change digest cap <task>`, put its full list in the message,
  and ask: one more round, or stop, as the line says each does, the
  summary in the options. Log the answer as
  `audectra-change log gate gate=cap task=<task> choice=round` or
  `choice=stop`, then bare `audectra-change next`.
- **Any other**: tell the user what it found and what the line asks of
  them, in the repository. Once they say it is done, run the command the
  line names.

## Anything that changes the records

`wait:` on an amendment, or on the plan's gate, opens
`audectra-change:plan-stage`, logged with
`audectra-change log stage stage=plan`. So does a request of the user's
that would change `change.md`, `plan.md` or a `task.md`. The build takes
up again when that stage hands back.

## The last question

**`ask last`**: every task is merged or stopped, the done rule has run and
the reviews are in.

1. **Where `change.md` has views and a browser is available**, capture
   every state each view can reach at the widths it names, and look at
   each capture yourself. Log what you can fix as
   `audectra-change log fixup what=<the finding>` and run bare
   `audectra-change next`, which says what follows. What only the
   user can judge is one of their checks. With no browser, say so: those
   checks are the user's, by hand.
2. Run `audectra-change digest last`, put its full list and your view
   checks in the message, and ask: go on to close, or give feedback first.
3. An answer that changes a statement is an amendment, above. One that
   asks for code within the statements is logged with
   `audectra-change log fixup what=<it>`, then bare `audectra-change next`.
   On the yes, `audectra-change log gate gate=last`, then
   `audectra-change log stage stage=close`, and open
   `audectra-change:close-stage`.
