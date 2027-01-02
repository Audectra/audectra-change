---
name: large-stage
description: Plans and builds a large change with audectra-change, run by the session once its spec is approved - splits it into tasks, asks the plan's gate, and drives the engine's next, which names each implementer and each fresh reviewer to start, until the branch holds one reviewed commit per task. Opened by audectra-change:open for a change whose approved size is large; a passing request to plan or build something opens nothing.
user-invocable: false
allowed-tools: Bash(audectra-change *)
---

# A large change

You are the session. The spec is approved and one run cannot carry it. You
plan and drive; you write none of its code. The records and how you ask are
as `audectra-change:open` says.

**Taking one up**, on the branch its `spec.md` names: where the records hold
no `approved/plan.md`, the plan has no yes, and you go on at Plan. Otherwise
run `audectra-change next --resume`, which knows where the build stands.

## Plan

The user's checkout is clean while a large change is built: ask them to
put their own work away first, committed on another branch or stashed, never
on the change's. Create the branch the spec names from its base, unless it
exists. Write `plan.md` from `${CLAUDE_PLUGIN_ROOT}/templates/plan.md`:

- **Done rule**: the repository's own commands that prove the change done in
  a fresh checkout, setups and checks, the full suite among them. They run
  in bash, after the last merge and after each fix-up. Try the setups and
  the quick checks once, in a scratch worktree at the base: a command that
  cannot run there fails only when everything is built. A setup copies an
  ignored file it needs from the user's checkout, five folders above every
  worktree.
- **Review skills** the repository has for its stack, one `- <skill>` per
  line and nothing else on it, or none. Where the change writes text an
  agent reads, `audectra-change:guideline-bar` is one.
- **Expected runs**, without rework: an implementer per task, by tier, a
  reviewer per task, and one more reviewer of the whole branch where there
  are several tasks.
- **Tasks**, by id, in lowercase-kebab.

**As few tasks as carry it.** Each costs an implementer and a reviewer. Split
along a contract between the parts, never only so that parts run side by
side.

Each `tasks/<id>/task.md`, from
`${CLAUDE_PLUGIN_ROOT}/templates/task.md`, names the statements it builds by
number, the files it may change, the tasks it waits for under `after`, the
tests it retires and its tier: `high` for text an agent reads, since no
check shows such text done badly, otherwise `standard`. Every statement is
carried by a task, also one that a build which proved too big has already
begun: no reviewer has read that work. The text below holds only a contract
with another task, in its exact shape and in the task that makes it, and
what the user decided that the spec does not say; for text an agent reads
also the run on the old text, its task and transcript, so the implementer
makes the run on the new one and names its transcript under Proofs. How the code does it is
the implementer's.

Run `audectra-change check` on `spec.md`, `plan.md` and each `task.md` until
none prints an error.

**The gate.** Show `plan.md` and every `task.md` whole in your message, and
where `spec.md` differs from `approved.md`, that difference. End on one
plain yes or no question. On the yes, and after a second spec review where
`audectra-change:open` asks for one, run
`audectra-change log gate gate=plan`, which copies what was approved, then
`audectra-change next`.

## Build

Do what each call of `next` prints, and nothing it does not:

- **`start <agent> <task> round <n>`**, with a brief indented beneath it:
  start that agent in the background, the brief as printed its whole
  prompt. Every start of one call goes out together. Use no worktree option
  of the agent tool: the engine made the worktree.
- **`send back <agent> <task>`**: continue that same agent with the lines
  beneath it.
- As an agent returns, run `audectra-change next <task>` for its task,
  whatever its last message says: the engine reads the file it wrote.
- **`running:`**: that agent is still at work. Wait for it.
- **`run done`**: run `audectra-change done` in the background, since it can
  outlast a command's time limit, then `audectra-change next`.
- **`hold <task>: <why>`**: the line beneath says what it needs. Do what is
  yours in the task's worktree, a conflict or a refused message; ask the
  user for what is theirs, their checkout or a choice.
- **`wait: ... not as approved`**: an amendment, below.

`next --resume` is only for a new session: it starts again every round
nothing is running for, and would take an agent still at work for one cut
off.

Between a handoff and its review, ask the user nothing: the reviewer rules
on every open point with the code in front of it.

## Amendments

A change to the goal, a statement, a decision or the plan, whoever asks for
it, is made in `spec.md`, `plan.md` or a `task.md`, never in their approved
copies; only the gate's log line may change those. Run the checks, show the difference and ask. On the yes, and
after a second spec review where `audectra-change:open` asks for one, run
`audectra-change log gate gate=amendment`; on a no, put the approved copy
back. Then `audectra-change next <task>` for each agent that returned
meanwhile, or the call the `wait:` line names, or bare `next`.

A statement changed after its task was built needs no new task: the engine
starts a fix-up for it, and the gate's line names it. A new statement goes
into a task: one not started yet, or a merged one, which makes it a fix-up
too. Any other change the merged code must follow, and a request within the
statements, you log yourself with
`audectra-change log fixup what=<what must become true>`.

## Close

**`close`**: everything is merged and proven, but for what the lines beneath
it name.

Where the spec has a view and you can open it, look at each state it names
first, and log what is wrong as a fix-up. Then go on at Close in
`audectra-change:open`: `result.md` is written from the last handoff of each
task, every review and those lines. Feedback after it is an amendment or a
fix-up here, once `result.md` is removed.
