---
name: mpi-continue
description: MPI workflow pack - Continue active MPI work, show/read one board task, or update one task-card state. Use when the user says "continue this MPI plan", "MPI continue", "continue", "resume", "keep going", "pick this back up", "read a handoff and continue", "move/update/set MPI-5 to doing/validating/done", "mark the card validating", "run the ready cards", "dispatch ready cards", "work the board", "$mpi-continue", or wants implementation to proceed from an MPI plan/handoff. Board-wide dispatch requests route to mpi-execute-parallel, and a read-only card lookup ("what is MPI-5", "show MPI-5") routes to mpi-show.
---

# mpi-continue Skill

Continue from the card, its plan, the latest handoff, and the workspace as it
really is. Plans are living documents: when reality drifted, fix the plan;
never force the next unchecked item.

Route first. `<here>` is `${CLAUDE_PLUGIN_ROOT}/skills/mpi-continue`; read a
sub-file only when its line applies:

- Read-only lookup ("what is MPI-5?", "show MPI-5") -> invoke `mpi-show` and
  stop; never re-inline the lookup here. "Continue it" afterwards comes back.
- Move or set one card without implementing -> read `<here>/card-update.md`.
- Whole board ("run the ready cards") or a `## Parallel Batch` next -> read `<here>/dispatch.md`.
- `state/index.json` shows an open message, stale coordination records, or
  another writer's claim or pending state on a file you need -> read
  `<here>/peers.md`.

Recipes (read the one you call): `beginImplementation`, `moveTask`, `writeTask`, `appendEvent` in
`${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/task-board-ops/implement.md`; `findBoard`/`findTask` in
`${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/task-board-ops/read.md`; checklist shape in
`${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/plan-ops/derive.md`; sessions and claims in `${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/coordination-ops/lifecycle.md`,
their status values in `${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/coordination-ops/statuses.md`.

## Card contract

These are the only legal values. Do not copy them from other cards on the board; other cards may be wrong.

- `column`: `todo` | `doing` | `done`
- `maturity`:
  - `todo`: `idea` | `planned` | `research` | `needs-decision` | `blocked` | `deferred`
  - `doing`: `in-progress` | `validating`
  - `done`: `complete` | `rejected`

`research` needs investigation first; `needs-decision` waits on a decision;
`blocked` waits on another card or outside dependency; `deferred` is
deliberately postponed; `rejected` closed unbuilt, kept as the decision record.

Not maturity values: `active`, `accepted`, `done`, `implementing`,
`implementation`, `validated`, `Validated`, `validation`, `spec`, `scoped`,
`designed`, `review`. Process detail goes in `status`, `attention`,
`description`, or workspace files. An invalid or incoherent maturity is fixed by
the same write that changes or confirms the column. Every write goes through a
recipe - never hand-edit a `task.json`. A field this contract does not cover ->
read `${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/task-board-ops/_schema.md` first.

## Discovered work

Work found while implementing the active card belongs to the active card. That
is the default and needs no approval.

- Same system, same files, or needed for this card's verification -> fold it
  in: a `checklist.md` item, a `plan.md` extension, a `validation.md` note.
- Breaks users or the next release, in any system: small and no other live
  session claims the files -> fix it now; otherwise create a card without
  asking - the only card an agent creates unasked. Either way the close-out
  leads with it.
- Everything else -> one line in the card's `brief.md` under `## Noticed`; the
  close-out prints only the count.
- A card for non-breaking work only when the user asks in the current request:
  `python "${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/scripts/task_ops.py" create
  --title "..." --column todo`. Never hand-write a `task.json`; half of one is
  invisible.

First extend an open `todo`/`doing` card already covering the same system. Several cards
on one system is the failure this prevents; an umbrella afterwards is a repair, not the goal.

## Findings

`tasks/<id>/research/findings.md` is what the card has learned, plus the SUBJECTS it draws on. Research is filed by subject, not by card. A subject is a folder in the project's research tree, of two sorts: the job's OWN (its flow, its model: `flows/lipsync`), and under `techniques/` each technique it uses, named for what it IS (`techniques/ksampler-windowing`, `techniques/forced-window-cuts`, `techniques/reference-pruning`). What is true of a technique is filed under the technique, never left inside one flow's folder: the other jobs that use it look there, not in your flow. Every card that lists a subject reads its findings, so what one session works out reaches the others with nobody relaying it. A handoff is replaced by the next one; these files are not. Read ALL of it at Start, never a tail - `python "${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/scripts/task_ops.py" findings <id>` prints the card's file, every subject it lists, then the MAP: every other subject with one line saying what it is. Read the map against what this step touches, list each match (`... subject <id> <subject>`) and read it; do that again when the work moves to a technique not listed yet. Nothing under `## Ruled out` is tried again unless the brief says what is different this time. Every attempt leaves one line BEFORE its gate block prints - a failed one above all, because a failure nobody wrote down gets run again:
`python "${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/scripts/task_ops.py" finding <id> holds|ruled-out|inconclusive|decided|trap "<what - why - where the evidence is>" [--subject <subject> [--other]]`
`holds` = tried and it worked, or proved true; `ruled-out` = tried and failed; `inconclusive` = tried, no clear answer - say what would settle it; `decided` = the user's call, in their words (a reversal strikes the old line); `trap` = a tool or environment gotcha.
`--subject` on most findings: the technique when the line is about a technique, the job's own folder when it is only about this flow or model; without it the line stays on this card. No subject fits -> start one with `--new "<one line: what it is, and what tells it from its neighbours>"`. Learned something about ANOTHER job's subject -> `--subject <theirs> --other`: their sessions read it and this card does not start reading their file.
Progress is not a finding: that is `## Current State`. Format and limits: `${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/task-board-ops/findings.md`.

## Start

Source, first match wins: a handoff path (`.agents/mpi-kanban/state/handoffs/<uuid>.json`;
a legacy `docs/handoffs/` pointer -> load the canonical one it names); a card
id; a plan path; in Claude Desktop, the newest `open` handoff whose `session.tab` equals `get_session` `self`'s `sessionId` (deferred tool; how a cleared tab resumes);
a `doing` card with `attention.state === "required"`; a `doing` card linked to the active plan; without `board.json` only, a legacy
VALIDATING/IMPLEMENTING/PLANNING `kanban.md` entry with a `Plan file:` line.
None -> ask `Which MPI plan or handoff should I continue from? Please paste the path.`

1. The handoff's `task_card.id`, `plan.file`, and workspace links are the
   route; set its `status` to `accepted` so a later bare `continue` in this tab
   does not resume it again. Do not enumerate other tasks or done cards unless those pointers are missing, contradictory, or blocked.
2. Read `.agents/mpi-kanban/project-profile.md` and `project-knowledge-index.md`
   if present; load only the topic block matching the plan.
3. Read `lifecycle.md`, call `ensureStateRoot()`, and read `state/index.json`
   for blockers only. Register or renew an `implementer` session and create or
   attach a task coordination record for the card and plan.
4. Read the plan; find the card (handoff id, direct id, linked plan, or
   required attention in `doing`); read its findings and its subjects' (`## Findings`).
5. Check the workspace with small commands (`git status`, targeted reads).
6. Orient: done, pending, changed, obsolete, blocked? Other ready cards (`todo`,
   `planned`, a `plan.md`, no required attention) are never spawned unasked; Heads-up:
   `Ready cards: <ids> (<n>). Say "run the ready cards" to check which can run in parallel.`
   A batch next in this card -> `dispatch.md`. Stale plan -> fix it first: dated
   bullet in `## Plan Drift`, update `## Current State`, move or rewrite obsolete
   items. Note docs/rules/memory worth preserving.

## Gate 1 - Continue brief

This is still a stop: print the brief below and wait for the user's go before
implementing.

```text
Next: <one plain sentence: what I will do>
How: <one or two plain sentences: the approach>
Risk: <what could go wrong, or "none">
Known: <n> findings read (<card, subjects>); <the one that shapes this step, or "none bear on it">   (only when there are any)
Heads-up: <plan drift, a peer holding a needed file, an open message, other ready cards>   (only when one exists)
```

## Implementation

The card is in `doing` before any implementation edit, on every entry path:
`beginImplementation(id, actor, planPath, sessionTitle)` moves `todo -> doing`,
sets `in-progress`/`active` and the session, derives the checklist, appends the
events. Never implement a `todo` card in place; never leave `doing` at
`planned` or `implementing`. Always `To do -> Doing -> Done`.

```text
Stop only when you cannot carry on without the user:
- a look-and-feel or product call
- an eye-test
- anything public, sent as the user (email, messages), or that cannot be undone
- anything that costs money: state the price and the number of runs first; the
  yes covers only that, so ask again before going past it
Everything else: take your recommended option and say so in one line.
Questions that can wait go in the close-out's "Your call" line.
```

1. Renew the heartbeat; claim the files before editing them. A file turns out
   claimed by another writer, or has pending state -> `peers.md` before
   touching it.
2. Implement the briefed action within the stated files. Temporary logs come
   out after the user verifies.
3. **Self-verify always**: run the plan's `**Verify:**` / `## Verification`.
   Never commit or push here - that is `mpi-handoff` or `mpi-end-session`.

## Post-implementation gate

Mode: `**Verify mode:**` in `## Verification` (a phase's own value wins);
absent -> `auto`. First record the attempt's finding (`## Findings`) - before A, B and C
alike. Then print the matching block as-is, nothing around it. Line 1 is word for word
`Nothing breaking` (only when this step's check ran and passed), `Not checked: <why>`, or
`BREAKS USERS: <what>` - never a paraphrase. Add `Changed from the brief:`,
`Left before close:`, `Your call:`, or `Spent:` only when they apply.

**A. `auto`, passed -> no stop.** Run `## After verified work`, then go on.

```text
<BREAKS USERS: what + "fixed, test added" or "card MPI-n made"> | Nothing breaking
Done: <what landed> - <the check that proved it>
Continuing to the next step.
```

**B. `user-ux`, passed -> stop for the user's eyes.**

```text
<BREAKS USERS: ...> | Nothing breaking (automated checks)
Left before close: your look at it.
Check in the app: <exact, specific steps to look at and feel>
Say "1" if it looks right, or "2" and what to change.
```

**C. Failed or could not run -> stop; lead with the blocker.**

```text
<what failed, or "Not checked"> - <the specific failure, or why it could not run>
I will not mark this verified. Say how to proceed, or "2" to keep talking.
```

"2" or changes after B/C -> skip `## After verified work`, address them, and
append once: `Context getting large? Run mpi-handoff - it commits, pushes, and writes the handoff in about a minute.`

## After verified work

After A, or "1" after B.

1. Remove temporary logs.
2. Update the plan - the running notes `mpi-handoff` reads instead of
   reconstructing; stale costs ten minutes. A few lines: `## Completed`,
   `## Remaining Work`, `## Current State` (where it stands and the one next action - enough
   for a zero-memory session; a gotcha is a `trap` finding), `## Plan Drift` when reality diverged.
3. Complete or release claims (`complete`, `needs_review`,
   `needs_verification`, `needs_integration`, `verified`, `released`) and
   update the coordination task. Released ownership is not commit ownership.
4. Workspace, not `task.json`: tick `checklist.md`, note `validation.md`,
   `writeTask` for badges, append `checklist.updated`/`validation.updated`.
   `done` only once validation is in the workspace and verified - by the user
   for `user-ux`, by passing checks for `auto`.
5. After B with work left -> `Step verified. Say "continue", "handoff", or "end session".`
   Plan complete -> `Plan complete. Run mpi-end-session to close the card.`
