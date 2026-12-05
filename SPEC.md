# Mpi-Kanban Specification

> Status: active development. Breaking workflow and packaging changes are
> allowed before the next release.

## 1. Purpose

Mpi-Kanban is an all-or-nothing Agent Skills pack for planning, kanban
coordination, handoffs, cleanup, and multi-agent file ownership.

The workflow is:

```text
brainstorm -> create-plan/create-large-plan -> continue -> handoff/continue -> end-session -> cleanup
```

The human task board lives at `.agents/mpi-kanban/board.json` with per-task
workspaces under `.agents/mpi-kanban/tasks/<id>/`. Machine-readable agent
coordination state lives separately under `.agents/mpi-kanban/state/`. Legacy
projects may still have `.agents/mpi-kanban/kanban.md`; that Markdown file is
a migration input or snapshot, not the primary live board after the JSON task
board is present. After migration, skills should move the old Markdown board
under `.agents/mpi-kanban/legacy/` or leave only a tombstoned compatibility
file at the old path.

An MPI Kanban root represents one work context. That context may be a single
project folder, or it may be a VS Code `.code-workspace` whose `folders`
entries define the member folders for the shared board, coordination state, and
same-filesystem message inbox. Separate workspace roots remain separate work
contexts unless an agent explicitly routes a message to a known peer root.
The v0.8.0 mental model is one Kanban per VS Code work context, not one Kanban
per folder.

## 2. Distribution

The only supported install and update channel is the Claude Code plugin
marketplace:

```text
/plugin marketplace add MadPonyInteractive/mpi-kanban
/plugin install mpi-kanban@mad-pony-interactive
/plugin update mpi-kanban@mad-pony-interactive
```

Skills, hooks, and agents ship from one manifest at
`.claude-plugin/plugin.json`, published through
`.claude-plugin/marketplace.json` with source `./`. The install is
all-or-nothing: the workflow skills depend on the support skill `mpi-lib`, and
partial installs are unsupported.

The marketplace entry uses `source: "./"`, so the whole repository becomes
`${CLAUDE_PLUGIN_ROOT}`. `scripts/` is maintainer tooling and no shipped skill
may invoke it; a script a skill runs at runtime lives in
`skills/mpi-lib/scripts/`.

The plugin ships exactly one version stamp: the `version` field in
`.claude-plugin/plugin.json`. Claude Code uses it as the plugin update cache
key. `validate_pack_version()` fails a release whose stamp does not match the
latest released `## [x.y.z]` heading in `CHANGELOG.md`.

The pre-1.0 skills.sh / `npx skills` channel is retired, along with Codex
plugin packaging, Codex marketplace bundles, Kilo-specific generated skills,
and live-copy plugin cache bridges. A user on the pre-1.0 pack must remove its
15 skill folders before installing the plugin; both copies otherwise match the
same trigger phrases and one of them carries the pre-1.0 contract. See
`docs/migrating-to-1.0.md`.

## 3. Skill Set

- `mpi-init` - initialize/adopt a project, including JSON board bootstrap or
  migration, project mode, durable project knowledge, and backlog import.
- `mpi-project-refresh` - audit drift between project knowledge and repo
  reality, maintain board/state consistency, and handle project mode changes.
- `mpi-brainstorm` - explore an idea and capture a `todo` task.
- `mpi-create-plan` - create a compact/default plan.
- `mpi-create-large-plan` - create an adaptive, investigation-backed large
  plan.
- `mpi-continue` - resume/implement from the active task, plan, handoff, and
  current repo state; or perform a bounded direct task-card state update such
  as moving one `MPI-*` card to `doing`, `validating`, or `done`.
- `mpi-show` - read one task card and its direct task-folder links and report
  it, without starting implementation. Split out of `mpi-continue` so a lookup
  does not load the implementation body.
- `mpi-execute-parallel` - execute explicit safe `## Parallel Batch` sections,
  and dispatch the ready cards on the board.
- `mpi-message` - send, read, acknowledge, reply to, resolve, and explicitly
  route same-filesystem async coordination messages.
- `mpi-umbrella` - fold related board cards into one umbrella card, from a
  named set or from a board review. Proposes clusters, creates one umbrella at
  a time on approval, and never closes or moves the member cards.
- `mpi-handoff` - switch sessions mid-job. Commits and pushes per
  `push_policy`, writes a handoff JSON from the plan's running notes, prints a
  resume block, and leaves the card in `doing`. Runs no knowledge pass and
  spawns no sub-agent; budget is under two minutes.
- `mpi-end-session` - close out finished work. Syncs docs/rules/memory, commits
  and pushes per `push_policy`, runs the claim auditor, resolves every card
  parked in `validating`, and closes the task card.
- `mpi-cleanup` - propose conservative cleanup for stale workflow artifacts.
- `mpi-archive` - archive completed board tasks.
- `mpi-brief-rule` - return configured rule briefings or rule bundles.
- `mpi-lib` - shared reference library support skill; not a user workflow.

Fourteen workflow skills plus `mpi-lib`. `mpi-write-plan` and
`mpi-execute-next` were removed before 1.0. `mpi-handoff` merged into
`mpi-end-session` in 1.0 and split back out in 1.1, because the merge made
every session switch pay for a close-out; `mpi-nimbalyst-sync` and
`mpi-project-setup`/`mpi-project-mode` are removed.

### 3a. Hooks

Seven hooks ship in `hooks/`, registered by `hooks/hooks.json`. Each one exits 0
immediately when the project has no `.agents/mpi-kanban/board.json`, and each
fails closed with a printed reason rather than silently.

- `guard-git` (`PreToolUse`/Bash) - refuse `git checkout -- <path>`,
  `git checkout .`, `git restore` without `--staged`, destructive `git stash`,
  `git reset --hard`, and `git clean -f/-d/-x`. Branch operations,
  `restore --staged`, and read-only `stash` subcommands pass.
- `guard-card` (`PreToolUse`/Edit,Write,Bash) - refuse a code edit outside
  `.agents/` when no card is in `doing`, with the card contract inline and the
  file named so ownership seeds from the first real touch; and refuse a second
  card created in one session, which passes on retry once approved.
- `guard-claim` (`PreToolUse`/Edit,Write,Bash) - refuse a write to a path claimed
  by another live session. Reads both the `path` and `paths` claim shapes.
- Both read the written path from a `Bash` command as well as from the edit
  tools' `file_path`. A guard registered on the edit tools alone is bypassed by
  `sed -i`, a `>` redirect, `tee`, `cp` or `mv`, and a harness mode that prefers
  shell edits turns that bypass into the default path. Coverage is deliberately
  pattern-matched rather than parsed: a write hidden inside `python -c` or an
  interpreted script is not seen, and the fix for that is a wider command list,
  not a shell parser.
- `guard-shell` (`PreToolUse`/Bash) - refuse heredocs and multi-line escaped
  strings; require a script file or a single-quoted `python -c`.
- `guard-gpu` (`PreToolUse`/Bash) - refuse a GPU command that is not routed
  through `skills/mpi-lib/scripts/gpu_lease.py`. Opt-in: it does nothing until
  the project's `.agents/mpi-kanban.local.md` sets `gpu_command_patterns`, since
  the plugin is installed globally and most adopted repos have no GPU contention
  to arbitrate. It does not check whether a device is free, because free at
  check time is not free at run time.
- `session-start` (`SessionStart`) - report open claims, unresolved messages,
  active handoffs, and `doing` cards.
- `precompact-handoff` (`PreCompact`) - offer a handoff before auto-compaction.

Every hook has a case in `scripts/smoke_hooks.py`, which runs each one as a
real subprocess.

### 3b. Agents

Two read-only agents ship in `agents/`. A skill that dispatches an agent must
ship it; `validate_plugin.py` enforces that.

- `dispatcher` - plans the parallel split. Read-only, so it cannot clobber a
  worker.
- `claim-auditor` - runs at close-out. Classifies each factual assertion in the
  changelog, release notes, and cards closed this cycle as PROVEN, UNPROVEN,
  FALSE, or OVERSTATED, with the commit and source line that proves it, worst
  first, capped at 40 lines.

## 4. Shared Reference Model

Shared reference docs live under `skills/mpi-lib/`.

Consuming skills reference a shared file as
`${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/<sub/path>.md`. The placeholder is
substituted anywhere it appears in skill and agent content, including inside
hook `command` strings, so there is no discovery probe and no cached root.

A project-relative path such as `scripts/foo.py` resolves against the
*consuming project*, not the plugin, and is always a bug.
`validate_lib_references()` fails the run when a skill points at an `mpi-lib`
file that does not exist.

If a workflow skill cannot find `mpi-lib`, the install is broken; the skill
must say so and tell the user to reinstall the plugin.

## 5. Task Board Contract

The primary board index lives at:

```text
<project-root>/.agents/mpi-kanban/board.json
```

Human task workspaces live at:

```text
<project-root>/.agents/mpi-kanban/tasks/<id>/
```

Legacy projects may still contain:

```text
<project-root>/.agents/mpi-kanban/kanban.md
<project-root>/.claude/mpi-kanban/kanban.md
```

`mpi-init` is responsible for proposing migration of legacy board files during
project adoption. Migration must list files to move or snapshot, preserve
unknown files, and ask before overwriting an existing target or deleting a
legacy directory. Skills must not maintain both `board.json` and `kanban.md` as
competing live sources of truth.

After a JSON board exists:

- normal MPI skills must read and write `.agents/mpi-kanban/board.json` and
  `.agents/mpi-kanban/tasks/<id>/`;
- `.agents/mpi-kanban/state/index.json` must point at
  `.agents/mpi-kanban/board.json`;
- any retained `.agents/mpi-kanban/kanban.md` must be tombstoned as
  generated/display-only compatibility and must not be a canonical input;
- project boot docs such as `START-HERE.md`, `AGENTS.md`, `CLAUDE.md`,
  `README.md`, or project memory must not instruct agents to continue active
  work from `kanban.md`.

Fixed JSON board columns:

```json
{
  "schema": "mpi-kanban/board/v1",
  "next_id": 43,
  "columns": {
    "todo": ["MPI-40"],
    "doing": ["MPI-41"],
    "done": ["MPI-42"]
  }
}
```

Column IDs are locked as `todo`, `doing`, and `done`. User-facing labels are
`To do`, `Doing`, and `Done`. Each column stores ordered task IDs only. Task
IDs are system-assigned visible IDs in the form `MPI-<number>`; users may
reference these IDs, but must not edit or choose them.

`next_id` is the next integer to allocate for an `MPI-*` ID. It must only move
forward. If migration imports existing IDs, set `next_id` higher than the
largest imported numeric suffix.

Each task folder contains `task.json` plus optional linked work files:

```text
.agents/mpi-kanban/tasks/MPI-42/
  task.json
  brief.md
  plan.md
  checklist.md
  validation.md
  files.json
  events.jsonl
  handoffs/
  research/
```

Initial `task.json` shape:

```json
{
  "schema": "mpi-kanban/task-card/v1",
  "id": "MPI-42",
  "title": "Short task title",
  "description": "Optional short card summary.",
  "column": "doing",
  "maturity": "in-progress",
  "status": "active",
  "attention": {
    "state": "required",
    "reason": "Needs user decision before validation.",
    "updated_at": "2026-05-30T12:00:00Z"
  },
  "activeSessionTitle": "MPI-42 implementation session",
  "created_at": "2026-05-30T12:00:00Z",
  "updated_at": "2026-05-30T12:30:00Z",
  "links": {
    "brief": "brief.md",
    "plan": "plan.md",
    "checklist": "checklist.md",
    "validation": "validation.md",
    "files": "files.json",
    "events": "events.jsonl",
    "handoffs": "handoffs/",
    "research": "research/"
  }
}
```

Required fields are `schema`, `id`, `title`, `column`, `created_at`,
`updated_at`, and `links`. `description`, `attention`, and
`activeSessionTitle` are optional. `maturity` and `status` are compact badges
for UI scanning; they must not duplicate long plans, handoffs, research, or
implementation notes. Long-form work belongs in the linked task workspace
files.

Two `status` values take a card off the board while its folder stays in
`tasks/<id>/`, so links into it keep working: `archived` (written by
`task_ops.py archive`, done cards only) and `deleted` (written by the VS Code
extension's Delete). A folder with either status and no column listing it is
not an orphan, and `validate_board.py --fix` leaves it alone; a card with
either status that a column still lists is an error.

Canonical task-card `maturity` values are:

| Column  | Values |
| ------- | ------ |
| `todo`  | `idea`, `planned`, `research`, `needs-decision`, `blocked`, `deferred` |
| `doing` | `in-progress`, `validating` |
| `done`  | `complete`, `rejected` |

When to use each `todo` value: `idea` for raw unplanned items; `planned` for
scoped, ready work; `research` — the card needs investigation before it can be
planned; `needs-decision` — the work is understood but a user/product decision
is outstanding; `blocked` — ready in principle but waiting on another card or
an external dependency; `deferred` — deliberately postponed, not being picked
up in the current stretch.

For `done`: `complete` for finished work; `rejected` — closed without being
built, kept in `done` as a record of the decision.

JSON task boards must not use legacy Markdown column names or external tracker
phase names as maturity values. `implementing` in particular is not a task-card
maturity value; a card being implemented is `doing` with
`maturity: "in-progress"`.

Process labels such as `Validated`, `validated`, `validation`, `spec`,
`scoped`, `review`, `active`, `accepted`, `done`, `implementing`, or
`implementation` are not maturity values; represent them in `status`,
`attention`, `description`, or linked task workspace files.

Column and maturity must stay coherent:

- `todo` cards use `idea`, `planned`, `research`, `needs-decision`, `blocked`, or `deferred`.
- `doing` cards use `in-progress` or `validating`.
- `done` cards use `complete` or `rejected`.

Companion renderers should surface unknown maturity values as invalid with an
obvious fallback badge or board notice instead of rendering them as an unstyled
normal card.

Passive append-only event records live in:

```text
.agents/mpi-kanban/events.jsonl
.agents/mpi-kanban/tasks/<id>/events.jsonl
```

Each line is one JSON object:

```json
{"schema":"mpi-kanban/event/v1","id":"MPI-42","type":"task.moved","at":"2026-05-30T12:30:00Z","actor":"claude","from":"todo","to":"doing","summary":"Moved into active implementation."}
```

Supported initial event types are `task.created`, `task.updated`,
`task.moved`, `task.deleted`, `attention.required`, `attention.cleared`,
`checklist.updated`, `checklist.item_checked`,
`checklist.item_unchecked`, `validation.updated`, `migration.started`,
`migration.task_imported`, and `migration.completed`. Events are an audit trail
and task-board history. They are not a live interruption channel and do not
require a daemon, broker, remote service, or real-time delivery.

Task-card events are appended to both
`.agents/mpi-kanban/tasks/<id>/events.jsonl` and
`.agents/mpi-kanban/events.jsonl`. The task log gives local card history; the
global log gives board-wide history.

Legacy Markdown boards are migration inputs only. `skills/mpi-lib/kanban-ops/`
was removed in 1.0 along with the ability to *operate* a Markdown board; the
one surviving path is adoption, through
`skills/mpi-lib/task-board-ops/migrate.md`. Once `board.json` exists, all board
creation, movement, and status updates use the JSON task board. A remaining
`kanban.md` is a tombstoned snapshot, never a second live board.

## 6. Coordination State

Canonical machine-readable coordination state lives at:

```text
<project-root>/.agents/mpi-kanban/state/
```

The state root contains:

- `index.json`
- `sessions/<uuid>.json`
- `tasks/<uuid>.json`
- `files/<uuid>.json`
- `messages/<uuid>.json`
- `handoffs/<uuid>.json`
- `archive/`

Agents read `state/index.json` first when it exists. Its `board` pointer should
refer to `.agents/mpi-kanban/board.json` for JSON-board projects and may refer
to `.agents/mpi-kanban/kanban.md` only for unmigrated legacy projects. File
claims with status `claimed` are active write locks. Completed or released file
ownership does not grant commit ownership; the closing or integrating session
must reread current state and Git state before committing.

`active_tasks` must not retain closed coordination task records. When a JSON
task card is moved to `done`, any coordination task record tied to that
`task_card` should be closed and removed from `active_tasks` unless it remains
explicitly unresolved, such as `needs_review`, `needs_verification`, or
`needs_integration`. Stale active coordination records for done cards are drift
to be repaired by `mpi-project-refresh`, `mpi-cleanup`, or session close-out;
normal continuation should report them without silently mutating unrelated
tasks.

Lifecycle references live in `skills/mpi-lib/coordination-ops/`.

### 6.1 Workspace Scope

The active Kanban root owns the coordination state for one work context:

- **single-folder context** - `.agents/mpi-kanban/board.json` lives directly
  under the project folder and paths are relative to that folder unless a
  record says otherwise;
- **VS Code workspace context** - a `.code-workspace` file is the primary scope
  map, and each `folders` entry is a member folder of the same board,
  coordination state, and message inbox;
- **peer workspace context** - a separate Kanban root may receive explicit
  same-machine messages, but it is not discovered or broadcast to implicitly.

Agents must not silently treat sibling folders as in scope. If the user asks an
agent to work in a related folder that is outside the active `.code-workspace`
scope, the agent should recommend adding that folder to the workspace before
treating it as part of the shared work context.

Workspace discovery references live in
`skills/mpi-lib/workspace-ops/discovery.md`. Workflow skills that need
folder-aware behavior should use that reference before deciding that a path
belongs to the active work context.

Active root selection follows this order:

1. Use an explicit root from the user's prompt, handoff, task card, or
   coordination record.
2. If the session is attached to a `.code-workspace`, parse that workspace file
   and treat its `folders` entries as the complete member list.
3. If exactly one member folder contains `.agents/mpi-kanban/board.json`, use
   that folder as the Kanban root.
4. If multiple member folders contain a board, ask the user or use an existing
   persisted project setting; do not pick silently.
5. If no board exists, initialize only the selected project folder through
   `mpi-init`, not every workspace member.

For `.code-workspace` parsing, resolve each `folders[].path` relative to the
directory containing the workspace file unless it is already absolute. Use
`folders[].name` as the member alias when present; otherwise use the final path
segment of the resolved folder. If a workspace file contains JSONC features,
use a JSONC-capable parser when available or inspect the `folders` entries
conservatively.

For example, `Mpi-Kanban.code-workspace` in this repository resolves:

| Alias | Resolved folder | Role |
|---|---|---|
| `Mpi-Kanban` | `C:/AI/Mpi/Plugins/Mpi-Kanban` | skill-pack source and active Kanban root |
| `mpi-kanban-vscode` | `C:/AI/Mpi/Plugins/mpi-kanban-vscode` | companion extension member folder |

No other `C:/AI/Mpi/Plugins/*` sibling is in scope unless it is added to the
workspace file or identified as a separate peer Kanban root.

Folder-aware coordination references must disambiguate files in multi-folder
workspaces. Message and claim records may use this shape when a plain
project-relative path is ambiguous:

```json
{
  "workspace_folder": "Website",
  "workspace_root": "C:/work/Website",
  "path": "src/App.tsx"
}
```

`workspace_folder` is the display alias from the workspace member entry when
available. `workspace_root` is the resolved folder root. `path` is relative to
that root. This lets records distinguish, for example, `Website/src/App.tsx`
from `App/src/App.tsx`.

### 6.2 Message Records

Same-filesystem async messages live under:

```text
<project-root>/.agents/mpi-kanban/state/messages/<uuid>.json
```

Messages are durable coordination records checked by agents at workflow
boundaries, claim conflicts, handoff, continue, parallel execution, cleanup,
and end-session. They do not interrupt running agents and do not require a
daemon, broker, remote service, global machine-wide broadcast, or live
subscription.

`state/index.json` may include `open_messages` pointing to message records with
status `open`, `acknowledged`, or `replied`. The index must remain small and
pointer-driven; message bodies and thread details stay in
`state/messages/<uuid>.json`.

Minimal message shape:

```json
{
  "schema": "mpi-kanban/message/v1",
  "id": "018f6e8a-7b9f-4f0b-85f3-6a11f6de2b1a",
  "status": "open",
  "created_at": "2026-05-31T12:00:00Z",
  "updated_at": "2026-05-31T12:00:00Z",
  "from": {
    "session": ".agents/mpi-kanban/state/sessions/source.json",
    "agent": "claude",
    "role": "implementer"
  },
  "to": {
    "selector": "file",
    "value": {
      "workspace_folder": "Website",
      "workspace_root": "C:/work/Website",
      "path": "src/App.tsx"
    }
  },
  "subject": "Request claim handoff for src/App.tsx",
  "body": "I need to edit this file for MPI-2. Can you release or hand off the claim?",
  "related": {
    "task_card": "MPI-2",
    "task": ".agents/mpi-kanban/state/tasks/task.json",
    "files": [
      {
        "workspace_folder": "Website",
        "workspace_root": "C:/work/Website",
        "path": "src/App.tsx"
      }
    ]
  },
  "thread": {
    "root": null,
    "parent": null
  },
  "recent_events": [
    {
      "at": "2026-05-31T12:00:00Z",
      "event": "created"
    }
  ]
}
```

Message statuses are `open`, `acknowledged`, `replied`, `resolved`,
`superseded`, and `closed`. Recipient selector values are `session`, `agent`,
`role`, `task`, `file`, `workspace`, and `user`.

Explicit same-machine peer routing writes a message record into the known peer
workspace root's `.agents/mpi-kanban/state/messages/` folder and records
provenance:

```json
{
  "from_workspace": "C:/work/Mpi-Kanban",
  "to_workspace": "C:/work/mpi-kanban-vscode"
}
```

Peer routing is opt-in and same-filesystem only. It must not scan every MPI
project on the machine, broadcast globally, deliver across machines, or start a
background delivery process.

### 6.3 Source Of Truth

The JSON task board and the coordination state under
`.agents/mpi-kanban/state/` are the source of truth. There is no pluggable
source-of-truth mode.

`state/interop.json` was the mode file for the removed Nimbalyst integration.
Skills must not read it, write it, or branch on it. `mpi-project-refresh`
reports an orphaned copy left by an older install and offers to delete it.

### 6.4 GPU Leases

A GPU is the one contended resource coordination state cannot arbitrate. File
claims live in one repo's `state/`, key on paths, and bind on writes; two agents
in two different repos running sweeps on the same card write no shared file at
all. So the GPU lease is machine-global and deliberately outside `state/`:

```text
~/.mpi-kanban/gpu/<index>.lock          the lock, one per NVIDIA device
~/.mpi-kanban/gpu/<index>.owner.json    display only, never liveness
~/.mpi-kanban/gpu/queue/<n>.ticket      one per waiter, first come first served
```

`skills/mpi-lib/scripts/gpu_lease.py run -- <command>` takes the first free
device with an OS exclusive lock (`msvcrt.locking` on Windows, `fcntl.flock`
elsewhere), sets `CUDA_VISIBLE_DEVICES` for the child, waits when every device
is busy, and returns 75 if the wait expires without running the command.
`status` lists each device as free or names its holder, then the waiters in
queue order.

Waiting is FIFO. A waiter takes a ticket numbered after every live one, and
only the lowest live ticket may try a device; it leaves the queue the moment it
holds one. Without this, every waiter re-polled the lock and the first retry
after a release won, so a holder chaining `run` calls starved everyone else. A
ticket is live while its owner holds a kernel lock on it, the same rule as the
device lock, so a killed waiter drops out without a pid check or heartbeat. A
short queue lock serialises ticket creation and probing, so no ticket is ever
probed between being created and being locked.

The OS lock is the whole design. It is what removes the heartbeat, the TTL, and
the stale-lease reclaim path that `state/` records need: the kernel drops the
lock when the holder exits, including on crash, Ctrl-C, and `TaskStop`. A lease
record with its own heartbeat would reintroduce every failure mode this avoids.
Liveness is therefore decided by trying the lock, never by reading the owner
file, which a killed holder leaves behind.

Devices come from `nvidia-smi`, so an onboard Intel or AMD adapter never becomes
a slot and no agent can be handed a device too weak to run on. A machine with no
NVIDIA device runs the command unleased rather than blocking work. Multi-GPU is
the same loop over more slots; a nested `run` inside an existing lease passes
through rather than deadlocking on its own parent's lock.

## 7. Project Knowledge

Durable project knowledge lives outside coordination state:

```text
<project-root>/.agents/mpi-kanban/project-profile.md
<project-root>/.agents/mpi-kanban/project-knowledge-index.md
```

The profile records project mode, summary, architecture, conventions, important
commands, files to read first, setup/refresh dates, and open gaps. The index
maps task topics to specific docs/rules/memory pointers.

Mode contracts and schemas live under `skills/mpi-lib/project-intent/` and
`skills/mpi-lib/project-knowledge/`.

`mpi-init` owns first-time project knowledge creation. `mpi-project-refresh`
owns maintenance and later project mode changes. Other skills consume project
knowledge without duplicating content.

## 8. Plan Model

Compact plans are created by `mpi-create-plan` and use one coherent
implementation flow with final verification.

Large plans are created by `mpi-create-large-plan` and may include:

- `## Current State`
- `## Phase N: ...`
- `## Parallel Batch: ...`
- `## Completed`
- `## Remaining Work`
- `## Plan Drift`
- `## Verification`
- `## Preservation Notes`

Parallelism is the default for eligible large-plan work. Parallel batches still
require disjoint `Ownership:`, per-task `**Verify:**`, no intra-batch
dependencies, and no active write claim conflict.

Plans are living documents. `mpi-continue` may update current state, drift,
completed work, and remaining work before implementation when reality no longer
matches the written plan.

## 9. Continue Model

`mpi-continue` is the normal implementation skill. It:

1. Finds active work from a handoff, task ID, plan path, `doing` task with
   attention, or legacy IMPLEMENTING/VALIDATING/PLANNING entry.
2. Reads project profile/index when present.
3. Reads coordination state when present.
4. Locates the task by task ID, plan link, active attention state, or legacy
   `Plan file:` during migration.
5. If a complete handoff identifies the task card, plan, and task workspace,
   uses those pointers as the primary route and reads `state/index.json` only
   for blockers such as active file claims, pending file states, open
   messages, and handoffs.
6. Moves `todo` to `doing` when needed through the shared begin-implementation
   flow, setting `maturity: "in-progress"`, `status: "active"`, active session
   context, derived checklist items, and task events together.
7. Adds stable checklist items in the task workspace.
8. Inspects current repo state.
9. Updates/annotates plan drift when needed.
10. Presents the brief before implementation and waits for a go (see Reports
    and stops below).
11. Self-verifies after implementation. An `auto` card whose check passed
    continues without stopping; a `user-ux` card or a failed check stops.
12. Moves fully implemented work toward `done` only after validation state is
    represented in the task workspace.

`mpi-continue` does not commit or push.

`mpi-continue` also owns direct JSON task-card state updates when the user asks
to move or set one visible card without asking for code implementation. That
path (`skills/mpi-continue/card-update.md`) takes legal values from the
skill's inline `## Card contract` and writes through the recipes in
`skills/mpi-lib/task-board-ops/implement.md`; it reads `_schema.md` before
writing any field the contract does not cover. It must not infer legal
`column`, `maturity`, or `status` values from existing cards.
Requests such as "set MPI-42 to validating" map to `column: "doing"` plus
`maturity: "validating"` only after `validation.md` exists or is written with
validation state. A card moves to done when `validation.md` records the
evidence that closes it - a check that ran and passed, or the user's own
confirmation. It asks first only when the verification needs human eyes that
have not seen it yet.

### Reports and stops

The user reads two messages per session: the brief and the report. The text of
both lives inline in each skill that prints it, not behind a pointer, and
`validate_report_contract()` in `scripts/validate_plugin.py` keeps the copies
in step.

- **Brief** (`mpi-continue`): exactly `Next:`, `How:`, `Risk:`, plus `Known:`
  only when the card has a findings file (how many findings were read, and the
  one that shapes the step), plus `Heads-up:` only when there is plan drift, a
  peer holding a needed file, or an open message. It stays a stop.
- **Mid-work stops** (`mpi-continue`, the `mpi-execute-parallel` worker
  briefing): a look-and-feel or product call, an eye-test, anything public,
  sent as the user, or irreversible, and anything that costs money. Money
  states the price and number of runs first; the yes covers only that. A
  worker never spends without a budget from the orchestrator. Everything else
  is the agent's pick, said in one line.
- **Report order** (step reports, `mpi-end-session`, batch integration): the
  breaker line (`BREAKS USERS: <what>` | `Nothing breaking` | `Not checked:
  <why>`), then `Changed from the brief:`, `Left before close:`, `Your call:
  <question> My pick: <answer>`, `Done: <what> - <proof>`, `Spent: <amount> of
  <approved>`, and a count of unrelated notes. The breaker line is always first;
  the rest appear when they apply. `Nothing breaking` requires that the step's
  verification ran and passed. A failed or unrunnable check leads with the
  failure instead.
- **Found work**: a breaker in any system is fixed on the spot when small and
  no other live session claims its files; otherwise it leads the report and
  gets a card, the only card an agent creates unasked. Unrelated finds go to
  the card's `brief.md` under `## Noticed`.
- **Close-out proposals** (rules, docs, profile, memory, umbrellas) are
  `Your call:` lines: nothing is written before a yes, and the close-out does
  not wait for one. `mpi-init` and `mpi-project-refresh` keep their one
  proposal stop.

## 10. Parallel Execution

`mpi-execute-parallel` runs from one of two batch sources:

1. **Plan batch** - an explicit `## Parallel Batch` section inside one card's
   plan. Each task must include unchecked task text, `Ownership:` with
   files/modules, disjoint ownership from every other task, optional
   `Briefings:` rule or bundle names, and `**Verify:**`.

2. **Board batch** - ready cards selected from `.agents/mpi-kanban/board.json`.
   Runs `python validate_board.py <root> --fix` first, which applies only the
   safe repairs, then requires a passing run before dispatch; a failure left
   after the fix stops selection entirely. A card is selectable when it is
   in `todo`, its `maturity` is exactly `planned`, its task workspace has a
   `plan.md`, it carries no `attention.state: "required"`, and its ownership is
   derivable and disjoint from every other selected card and every active write
   claim in `state/index.json`. A card's `plan.md` is the approval; dispatch
   does not stop to ask.

Both batch sources share the same coordination lifecycle, worker briefing, and
integration flow. The only worker-to-worker messaging case is a file-ownership
block: a worker that needs a file outside its ownership files one `mpi-message`
record pointing at the file and stops that line of work without waiting for a
reply.

The main agent spawns workers, integrates results, verifies the batch, and
updates plan/task-board state. Workers must not edit plan, board, task
workspace, handoff, rules, or memory files unless explicitly owned.

## 11. Handoff

`mpi-handoff` writes:

```text
.agents/mpi-kanban/state/handoffs/<uuid>.json
```

`docs/handoffs/` is legacy compatibility during migration. New canonical
handoffs live in `.agents/mpi-kanban/state/handoffs/`.

When a JSON task card is active, `mpi-handoff` also writes a lightweight
task-local pointer under `.agents/mpi-kanban/tasks/<id>/handoffs/` that
references the canonical state handoff. The canonical handoff remains under
`state/handoffs/`; task-local pointers are discovery aids for task lookup and
must not duplicate long handoff state.

A handoff carries the next step, not what the card has learned. Each one is
written fresh and replaced by the next, so a lesson only a handoff holds is
gone two sessions later. What has been learned lives in findings files: one
dated line per finding under `## Holds`, `## Ruled out`, `## Inconclusive`,
`## Decided`, or `## Traps`, added with `task_ops.py finding` and never rewritten.

Research is filed by subject, not by card, because several jobs lean on one
subject and a session on one job learns things another job needs. A subject is
a folder in the research tree, of two sorts: the job's own (its flow or model,
`flows/lipsync`), and under `techniques/` each technique or mechanism it uses
(`techniques/ksampler-windowing`, `techniques/reference-pruning`). What is true
of a technique is filed under the technique, never left inside one flow's
folder. Each subject is started with one line saying what it is; `task_ops.py
subjects` prints the map of them, which is how an agent recognises that its
work is already known ground. A subject's
findings live at `<research_root>/<subject>/findings.md` (`research_root` is
`docs/research` unless the project profile's frontmatter names another folder)
and are read by every card that lists the subject. A card's own file,
`.agents/mpi-kanban/tasks/<id>/research/findings.md`, holds its card-only
findings and, under `## Subjects`, the subjects it draws on.

`mpi-continue` reads the card's file and every subject it lists before its
brief (`task_ops.py findings <id>`) and adds a line after every attempt, a
failed one included; `mpi-handoff` tops them up and lists the card's file
first in `context.files_to_read_first`; `mpi-end-session` re-files a card-only
finding another card could use under its subject. `validate_board.py` fails an
open handoff that does not list its card's findings file, and `--fix` adds it.
The card's file sits in the existing `research/` folder, so the card schema is
unchanged.

The final chat output leads with the breaker line, then `Committed:`, `Card:`,
and `Handoff: <path> - <n> claim(s) released`, then the pasteable resume block
pointing the next session to `mpi-continue`. The resume block is always printed
in its own ```` ```text ```` fence, so the app shows a copy button; a link or a
path alone is never the handoff. When the harness exposes the tab's title and
it ends in a number, the block's first line names the next tab with that number
plus one.

## 12. Brief Rule Bundles

Project config lives at:

```text
<project-root>/.agents/mpi-kanban.local.md
```

It may define `rules:` and optional `bundles:`. `mpi-brief-rule <name>` returns
either one rule's `## Sub-Agent Briefing` or all rule briefings in a named
bundle.

The pack does not hardcode project rules.

`mpi-init` creates this file during adoption and is the only skill that does;
`mpi-project-refresh` reports it missing. A consumer that finds no config stops
and says so - it never auto-creates one. A project whose rules folder holds no
file with a `## Sub-Agent Briefing` heading gets a first rule seeded from what
adoption actually read, and `mpi-end-session` proposes further rules as real
work proves real conventions. Without any of this the skill answers every rule
name with a bootstrap notice and sub-agents dispatch unbriefed.

## 13. Cleanup

`mpi-cleanup` classifies workflow artifacts as active, completed, orphaned,
superseded, stale, or uncertain. It proposes cleanup and waits for approval.

It never deletes active files and never deletes archives by default.

Cleanup and refresh workflows should detect coordination task records listed in
`state/index.json` `active_tasks` that are already `closed`, missing, or tied
to a `done` JSON task card without an unresolved coordination status. Approved
repairs remove closed records from active index arrays and preserve or archive
the coordination record according to lifecycle rules.

## 14. Packaging And Validation

Mpi-Kanban is one Claude Code plugin: twelve workflow skills, the `mpi-lib`
support skill, six hooks, and two agents, all from
`.claude-plugin/plugin.json`. The install is all-or-nothing; a missing
`mpi-lib` is a broken install, not a supported configuration.

The plugin intentionally accepts a non-standard shared support skill rather
than duplicating the reference library into every workflow skill. That keeps
context use low: `mpi-lib` files load only when a workflow skill says to read
one.

`scripts/validate_plugin.py` must check:

- every `skills/*/SKILL.md` has valid frontmatter, and each skill name matches
  its folder;
- skill names and descriptions satisfy Agent Skills limits;
- `skills/mpi-lib/SKILL.md` exists;
- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` are valid,
  and the manifest `version` matches the latest released `CHANGELOG.md`
  heading (`validate_pack_version()`);
- every hook named in `hooks/hooks.json` exists and is registered;
- every agent a skill dispatches ships in `agents/`;
- every `${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/...` reference resolves to a real
  file (`validate_lib_references()`);
- the inline `maturity` lists in `mpi-continue` and `mpi-execute-parallel`
  match `TASK_MATURITIES` in `skills/mpi-lib/scripts/validate_board.py`
  (`validate_maturity_contract_docs()`);
- the surfaces removed before 1.0 stay removed (`REMOVED_PATHS`);
- stale-install detection stays wired: `pack_version` in the project-profile
  template, `mpi-init`, and `mpi-project-refresh`.

`scripts/smoke_hooks.py` runs every hook as a real subprocess, including the
no-board case for each.

## 15. Acceptance Criteria

- `/plugin marketplace add MadPonyInteractive/mpi-kanban` followed by
  `/plugin install mpi-kanban@mad-pony-interactive` installs skills, hooks, and
  agents together, and creates no `~/.claude/skills/mpi-*` entries.
- `/plugin list` reports the `version` from `.claude-plugin/plugin.json`.
- Agents can answer "what is MPI-5?" through `mpi-show`, which reads only the
  active board entry and direct linked task files and writes nothing.
- `${CLAUDE_PLUGIN_ROOT}` resolves in skill, agent, and hook content, and
  workflow skills read shared references successfully.
- Every hook is inert in a project with no `board.json`, and blocks with a
  printed reason in a project that has one.
- A destructive `git checkout -- <path>` is blocked; a code edit with no card
  in `doing` is blocked; a write to another live session's claimed path is
  blocked.
- Work that splits into disjoint, independently verifiable file sets is
  dispatched by `mpi-continue` without the user asking, with every excluded
  card reported.
- Two concurrent `createTask` calls never overwrite a card.
- Task board schema uses locked JSON columns `todo`, `doing`, and `done`.
- Task card IDs are system-assigned visible IDs such as `MPI-42`.
- Legacy Markdown boards remain readable for migration and compatibility.
- Migration validation warns when boot docs still route active work through
  `kanban.md` after `board.json` exists.
- Coordination state remains under `.agents/mpi-kanban/state/`.
- Project profile/index remain under `.agents/mpi-kanban/`.
- `mpi-init` can migrate legacy `.claude/mpi-kanban/` board files to
  `.agents/mpi-kanban/` with explicit approval and no silent overwrites.
- Validator passes.
