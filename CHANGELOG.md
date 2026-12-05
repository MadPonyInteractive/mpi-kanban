# Changelog

All notable changes to this plugin are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.11.1] - 2026-12-05

### Fixed

- **`commit-card` works while another session has `board.json` or
  `events.jsonl` staged.** It refused, so on a busy shared board, where a
  peer having those two files staged is normal, a card's board entry could
  stay uncommitted indefinitely. The peer's staged copy never entered the
  commit; the refusal was there so the step that brings the shared index in
  line would not overwrite it. Now that step rebuilds the peer's staged copy
  as their bytes plus your cards' entries: it stays staged and uncommitted,
  and when the peer commits it, your entry is not reverted. A staged file
  inside one of your card folders is still refused, and the message now says
  how to unstage it.

## [1.11.0] - 2026-12-05

### Added

- **Sessions now keep what they learn, and share it by subject.** A finding
  is one dated line under `## Holds`, `## Ruled out`, `## Inconclusive`,
  `## Decided`, or `## Traps`, added with
  `task_ops.py finding <id> holds|ruled-out|inconclusive|decided|trap "<what - why - evidence>" --subject <subject>`
  and never rewritten. It lands in `docs/research/<subject>/findings.md` (or
  the profile's `research_root`), and every card that lists the subject reads
  it at its next start, so what one session works out reaches the others
  without the user relaying it. A subject is a folder in the research tree:
  the job's own (its flow or model) and, under `techniques/`, each technique
  it uses (`techniques/ksampler-windowing`, `techniques/reference-pruning`), so
  what is learned about a technique is filed once instead of inside each flow
  that uses it. A subject is started with one line saying what it is, and
  `task_ops.py subjects` prints the map of them so an agent can recognise that
  its work is already known ground. An unknown subject name is refused with
  the map, so a near-miss cannot fork one technique into two folders. `--other` files a finding under another job's
  subject without the writing card starting to read that file. Without
  `--subject` the line stays in the card's own `research/findings.md`, which
  also lists the card's subjects. A decision that is reversed is struck, not
  deleted, so work built on the old call shows as stale. `mpi-continue` reads
  the card's file and its subjects before its brief (`task_ops.py findings <id>`),
  shows that on a new `Known:` brief line, and records one line after every
  attempt, a failed one included. `mpi-handoff` tops the files up and lists the
  card's file first to read. `mpi-end-session` re-files card-only findings
  under their subject. Until now a lesson lived only in the handoff, and each handoff is
  written fresh: across 719 handoffs on one real board, only 17% of the
  decisions and constraints in one handoff were still in the next, and 68
  lessons on 20 cards were dropped for three or more handoffs and then written
  again.
- **`validate_board.py` checks that an open handoff points at its card's
  findings file**, and `--fix` adds the path. The session-start report shows it
  like any other board problem.
- **Findings writes are locked, replace the file in one step, and wait out a
  file another program is holding.** Several sessions writing one subject is
  the normal case. The first run on a real research tree (366 writes into 33
  technique folders) lost one write to a file a scanner or a peer's `git add`
  held for a moment; that is now retried for two seconds and, past that, is a
  plain "run it again" error instead of a traceback.
- **`finding --date YYYY-MM-DD`** dates a line distilled from older notes or an
  old handoff by the day it was learned.

### Changed

- **`mpi-handoff` no longer suggests three constraints.** The line "three
  constraints it would rediscover beat fifteen it knows" was read as a limit:
  608 of those 719 handoffs carry exactly three. `context` is now for the next
  step only, with no fixed size, and a lasting lesson goes in the findings
  file.
- **A failed step is written down.** `mpi-continue` updated its notes only
  after a verified step, so a failed attempt was recorded nowhere unless the
  agent chose to.

## [1.10.2] - 2026-12-01

### Added

- **`guard-shell` blocks `find` on a whole drive.** A `find` started on `/`,
  `/c`, `C:/`, `C:\` (or their `/*` globs) is refused, from Bash or
  PowerShell, including inside `bash -c '...'` and `$(...)`. In Git Bash `/`
  mounts every drive, and when the tool call times out the `find` is not
  killed: on 2026-11-30 an orphaned `find / -maxdepth 6 -name gpu_lease.py`
  held 1.44 million handles by midnight and froze File Explorer's
  drag-and-drop, as one had on 2026-11-14. The block points the agent to the
  Glob tool or a named folder. `find .`, a repo path, `/tmp`, any start point
  below a drive root, and `find / -maxdepth 0` or `1` (which cannot walk) are
  still allowed. Replayed over 3,224 past `find` commands from local
  transcripts, it blocks 144, all of them walks of a whole drive.

## [1.10.1] - 2026-11-26

### Fixed

- **A GPU job waiting for RAM no longer freezes everyone behind it.** A job
  that declared `--ram 30` on a guess sat first in line for 2.5 hours with the
  GPU free, because 38 GB was never Available, and five other sessions waited
  behind it. Now a job short of RAM keeps its place while the jobs behind it
  that fit go ahead, and it is first again the moment its RAM is there. It still
  never starts short of what it declared plus the floor.

### Added

- **The lease takes idle RAM back before it calls RAM short.** At its turn with
  the GPU free, a job short of RAM has Windows trim the memory other programs
  are not using (nothing is closed), and asks an idle ComfyUI engine to unload
  its cached models when one is named in `MPI_KANBAN_COMFYUI` or
  `~/.mpi-kanban/gpu/config.json` (`{"comfyui": [url]}`).
- **A job that cannot get its RAM says so and stops.** Still short after
  `--ram-wait` seconds with the GPU free (300 by default), it exits 75 with one
  sentence: how much RAM is missing and which apps hold the most. An ask bigger
  than the machine's RAM is refused at once.
- **Every leased run prints the RAM it really took**, so the next `--ram` is a
  measurement.
- **`gpu_lease.py status` says why a job waits and who holds the RAM**: a plain
  sentence per job that waits for RAM, and the biggest RAM holders by app.
  `status --json` carries `ram_short` per waiter and `ram.holders`.

## [1.10.0] - 2026-11-22

### Added

- **A cheap `investigator` agent for large-plan research.** It runs on Haiku, is
  told never to edit (it keeps read-only shell, not a hard block), and returns a findings report capped at about 60 lines instead of writing to
  `/tmp/investigation/`. `mpi-create-large-plan` asks for Sonnet when an area asks
  "why does this happen" rather than "where is X".
- **A `Model:` line for parallel workers.** A task in a large plan's `## Parallel
  Batch` may say `Model: haiku`, `sonnet` or `opus`, and `mpi-execute-parallel`
  tells the orchestrator to pass it as that worker's model. No line, or any other value, keeps the default.
- **`task_ops.py commit-card <id>... -m "<subject>"` commits your cards without
  a peer's board moves.** On a board other sessions share, `board.json` and the
  root `events.jsonl` hold their uncommitted moves too, so
  `git commit --only board.json` published them under your message. The new
  command commits the named card folders plus only those cards' entries in the
  two shared files: each card goes to the top of the column it holds on disk,
  and the committed lines of both files keep their bytes and line endings. The
  commit is built in a private index, then the shared index is pointed at it
  for exactly those paths. It refuses if another session has one of those
  paths staged, and leaves the peer's edits in the working tree. It never
  pushes. The board's very first commit takes `board.json` whole.
- **The handoff paste block suggests a model** for the next session: Opus medium
  for a mechanical step, Opus high for a tricky one, Fable only to plan or review.

### Changed

- **`dispatcher` and `claim-auditor` are pinned to Sonnet at medium effort.** Before,
  they ran on whatever model and effort the calling session used.
- **`mpi-create-large-plan` investigates inline by default.** It used to start a
  sub-agent for every investigation area. Now an area goes to an `investigator`
  only when it means reading more than about 10 files or long logs, because on a
  small area the brief and the report cost more than the cheap model saves.
- **Parallel workers get a done-state and an "if stuck" rule.** The brief now says
  the verify instruction must pass before a worker reports done, and that after two
  failed attempts it stops and reports instead of widening its ownership or
  weakening the check.
- `validate_plugin.py` now rejects an unknown `model` or `effort` in an agent's
  frontmatter and keeps the worker `Model:` values the same in both skills.

- **`continue` no longer starts workers on cards you did not name.** With two or
  more other ready cards on the board, `continue MPI-x` used to dispatch up to
  four workers on them unasked, before its brief. Now it lists them on one
  `Ready cards:` line; say "run the ready cards" to dispatch. A
  `## Parallel Batch` in the named card's own plan still runs without asking.
- **Large plans use sequential phases by default.** Writing a
  `## Parallel Batch` was the default for any splittable work, and the plan and
  brainstorm skills switched to a large plan just because work could split. A
  batch buys wall-clock time, not tokens, and its workers share one uncommitted
  tree with no guard between them. Now a batch is written only when every task
  is big (about 10+ files or a long run), has disjoint ownership, and names a
  `Model:`; umbrellas get one phase per member card. A batch task without a
  `Model:` falls back to a sequential brief instead of dispatching.

### Fixed

- **Creating or moving a card no longer reports failure in a new session.** The
  session hook writes a session's record but not its `state/index.json` line, so
  `task_ops.py create|move` did the work, then printed `Board validation FAILED`
  and exited 1 - and a model that trusted the exit code made the card again.
  `task_ops.py` now repairs the derived index before it validates, and
  `mpi-end-session`'s board check runs with `--fix`, which was red at every
  close-out for the same reason.
- **A new session no longer starts with a red board.** The session hooks now keep
  `state/index.json` `active_sessions` in step with the record they write: the
  start hook adds the session's line, and the end hook removes it when it closes
  the record. Before, every session start warned `active_sessions is missing 1
  record(s)`, every ended session left a `lists 1 record(s) whose status no longer
  qualifies` line, and `validate_board.py` stayed red until someone ran `--fix`.
  The index write has no lock, so two sessions starting in the same instant can
  still lose a line; the next guarded write by that session puts it back.
- **The claim and card guards now see PowerShell writes.** They were registered
  on the PowerShell tool but only knew POSIX writers, so `Set-Content`,
  `Add-Content`, `Out-File`, `New-Item`, `Copy-Item` and `Move-Item` (and their
  aliases) walked past them. PowerShell commands are also no longer split with
  POSIX rules, which ate the backslashes of `src\a.py` and could block a write
  on a path no claim covers. A target starting with `$`, `~` or `%` is read as
  unknown rather than as a repo path.
- **Starting work on a card succeeds first time.** `task_ops.py move --to doing`
  refused a card with no `checklist.md`, while `beginImplementation` writes the
  checklist after the move and the card guard blocks that write while no card is
  in doing - two stops on every start. The move now writes a header-only
  checklist, as `create` already did. A move to `done` still refuses without
  `validation.md`.

## [1.9.1] - 2026-11-22

### Fixed

- **A resumed handoff is no longer picked up twice.** `mpi-continue` now marks the
  handoff it resumes `accepted`. Before, it stayed `open`, so a second bare
  `continue` in the same Desktop tab, with no newer handoff, resumed the old one
  and its old next step again.

## [1.9.0] - 2026-11-22

### Added

- **The GPU lease can wait for system RAM, not just a free GPU.** Pass what the job
  will use: `gpu_lease.py run --ram 45 -- <command>`. It starts only when that much
  plus a floor (8 GB, `MPI_KANBAN_RAM_FLOOR_GB`) is Available; at the front of the line
  it waits there and says it is waiting for RAM. It keeps its place in line, so smaller jobs behind it
  cannot overtake it. A job without `--ram` runs as before and warns when RAM is under
  the floor. `status` shows free RAM and each job's declared RAM; `status --json` adds a
  top-level `ram` object and a `ram` field on every holder and waiter. A leased video job had driven free RAM from 29 GB to 2.9 GB.
- **A handoff can clear its own tab in Claude Desktop.** After writing the handoff,
  `mpi-handoff` asks "Clear this tab and continue here?"; on yes it clears the tab,
  and typing `continue` there picks the handoff up. That replaces opening a new tab,
  pasting the resume block, and going back to archive the old one. The handoff now
  records the Desktop tab id (`session.tab`), which survives a clear while the Claude
  session id does not, so `mpi-continue` finds that tab's newest open handoff even with
  other tabs handing off too. Outside Desktop the paste block works as before.

## [1.8.0] - 2026-11-13

### Added

- **A person can take the GPU over without chasing agents.** `gpu_lease.py run --front`
  waits first in line, ahead of every agent; `gpu_lease.py interrupt --by <name>`
  stops the leased command, and its `run` exits **76** ("taken over") instead of the
  command's code, printing that finished work is kept and only the rest needs a
  re-run; `pause <ticket>` / `unpause <ticket>` hold a waiter in place without losing
  its turn. Built for the Cubric-Vision GPU desk, which only interrupts a job that is
  early and otherwise waits for it.
- `gpu_lease.py status --json`: every slot and waiter as data, with the agent
  `session` that holds or waits, a `reason` (`run --reason`), the holder's
  `progress`, and each waiter's `ticket` and `paused`. An app an agent launched uses
  the session to tell its own lease from a peer's.
- A leased command may report progress (0..1) to the file named by
  `$MPI_KANBAN_GPU_PROGRESS`; `status --json` shows it.

## [1.7.1] - 2026-10-23

### Added

- **Archive done cards in place.** `task_ops.py archive MPI-7 MPI-9` or
  `task_ops.py archive --all-done` takes done cards off the board and leaves
  each `tasks/<id>/` folder where it is, so the docs, commits, and memory notes
  that link into it keep working. Before this neither route worked on a board
  with hundreds of done cards: dropping the ids made `validate_board.py` call
  every folder an orphan and `--fix` put them all back, and moving the folders
  broke every link. The command refuses any card not in `done`, stamps
  `status: "archived"` on each card (an existing field's value, not a new
  field), removes the ids from `done` without reformatting the rest of
  `board.json`, and appends `task.archived` to each task log and, in one write,
  to the global log. `mpi-archive` now uses it and never moves a folder.

### Fixed

- A folder whose card says `status: "deleted"` - what the VS Code extension's
  Delete writes - is no longer an orphan, so `--fix` stops putting deleted
  cards back on the board. A card that a column still lists while carrying
  `archived` or `deleted` is now a validator error.
- CI runs the `task_ops.py` selftest, which covers create, move, archive, and
  release.

## [1.7.0] - 2026-10-23

### Changed

- **`mpi-continue` costs a third of what it did; `mpi-handoff` and
  `mpi-end-session` shrank too.** A skill body
  stays in context for the rest of the session once invoked, so every byte is
  re-sent on every later request; measured on one heavy repo, `mpi-continue`
  ran in 230 of 400 sessions and `mpi-handoff` in 218. Each is now a short
  router that keeps the every-session path inline and names its rare branches
  as sibling files with a "read only when" trigger. No rule was dropped; rules
  moved, and restated duplicates went.
  - `mpi-continue/SKILL.md` 28.7 KB -> 10.1 KB. Direct card moves
    (`card-update.md`), batch and board dispatch (`dispatch.md`), and peer
    coordination (`peers.md`) moved out. The card contract, discovered-work
    rule, brief, stop list, and verify gate stay inline, as CLAUDE.md requires.
  - `mpi-handoff/SKILL.md` 8.8 KB -> 6.8 KB, by removing restated rules.
  - `mpi-end-session/SKILL.md` 20.3 KB -> 13.2 KB. The non-solo coordination
    branch (`peers.md`), the growth loop (`growth-loop.md`), and the card
    auto-corrects (`repairs.md`) moved out.
  - `task-board-ops/mutate.md` 13.8 KB -> 6.8 KB. The recipes the
    implementation path calls (`moveTask`, `writeTask`, `ensureLinkedFiles`,
    `beginImplementation`, `appendEvent`) moved to `implement.md`, so
    `mpi-continue` no longer loads `createTask`, `attachPlan` and the
    preflight its inline card contract already carries.
- **Less chatter while the skills run.** `mpi-end-session` no longer prints the
  changed-file list or a separate line per pass; the outcomes of the knowledge,
  memory, board, audit and coordination passes share one `Passes:` report line,
  and each `validating` card gets one `Validating:` line. A direct card move
  reports one line, and `beginImplementation` reports ownership as a count and
  its source, not a file list.
- `validate_plugin.py` fails when a skill's sibling `.md` file is not named by
  its `SKILL.md`, or when a router points at one that does not exist: a
  sub-file nothing names is a rule no agent reads. `mpi-continue` is now under
  the 200-line budget and leaves the grandfathered list.

- **`mpi-message` names sessions by their desktop title.** Agents reported a
  peer as "MPI-1084" or a session id, which the user cannot map to a window,
  and a session moves between cards. The report and the subject now use the
  session title, with a card ID in brackets at most.

## [1.6.2] - 2026-10-11

### Fixed

- **The GPU lease sees Ollama.** Ollama keeps a model in VRAM for its
  keep-alive (5 minutes by default) after whatever asked for it is gone, and
  the lease could not see it: on 2026-10-10 a 7.4 GB model an app had loaded
  sat on a 16 GB card while `gpu_lease.py status` read `GPU 0 free`, and the
  leased job that started on top of it failed streaming weights and took
  Claude Code down twice. Now a model Ollama holds in VRAM makes every device
  busy: `status` names it and `run` waits for it. When a leased command exits,
  the lease tells Ollama to unload every model it holds and waits up to 15 s for
  them to go before releasing the device, so a model the command loaded,
  directly or through an app, does not outlive its lease. If one is still
  loaded after that, the next waiter keeps waiting for it rather than starting
  on top of it. Ollama is
  found at `OLLAMA_HOST`, default `127.0.0.1:11434`. Ollama does not say which
  GPU it loaded onto, so on a machine with several cards one loaded model holds
  them all.
- **`guard-gpu` blocks a direct unleased Ollama call in every project.**
  `ollama run`, or an HTTP call to `:11434/api/generate`, `/chat` or `/embed`,
  is refused unless wrapped in the lease, even in a project with no
  `gpu_command_patterns`. Every other pattern stays opt-in.

## [1.6.1] - 2026-10-09

### Fixed

- **The GPU lease is a queue now.** `gpu_lease.py run` waited by re-polling a
  non-blocking lock, so whoever retried first after a release won. A session
  running batches as back-to-back `run` calls re-took the GPU within moments of
  each release, and on 2026-10-08 a recording polling every 20 s, then 2 s,
  waited 70+ minutes behind one. Each waiter now takes a numbered ticket in
  `~/.mpi-kanban/gpu/queue/` behind every live one, and only the first in line
  may try a device, so a holder that re-queues goes to the back. The device
  lock is still the kernel's and still the only exclusion; a ticket is live
  while its owner holds a kernel lock on it, so a killed waiter leaves the line
  the way a killed holder frees its device, with no pid check or heartbeat.
  `status` lists the line after the devices. `--poll` now only sets how fast
  the first waiter notices a release. A copy of 1.6.0 or older still running
  in another session does not queue and can take a free device ahead of the
  line until that session picks up this release.

## [1.6.0] - 2026-09-28

Fewer stops, shorter reports. The user reads two messages per session - the
brief and the report - and was reading every word of both, because anything
that broke the release could hide anywhere in a report, usually under
"Noticed, not actioned". Meanwhile most of the stops asked for a yes the user
always gave.

### Changed

- **Reports lead with whether anything breaks users.** Step reports,
  `mpi-end-session`'s final report, batch integration and the handoff report
  open with one line: `BREAKS USERS: <what>`, `Nothing breaking`, or
  `Not checked: <why>`, word for word so it can be scanned for, and with no
  bullets or extra paragraphs around the report. `Nothing breaking` is
  earned - the step's check ran and passed. Then, only when they apply: what changed from the brief, what is left
  before close, `Your call:` lines each carrying the agent's pick, `Done:` with
  its proof, money spent against the approved amount, and a count of unrelated
  notes, which now go to the card's `brief.md` under `## Noticed` instead of
  the report.
- **The brief is three lines**: `Next:`, `How:`, `Risk:`, plus `Heads-up:` only
  when there is plan drift, a peer holding a file, or an open message. It
  replaces the ten-field Continue Brief, and it is still a stop.
  `mpi-continue/brief-template.md`, a stale copy of the old brief, is deleted.
- **Mid-work stops are a fixed list**: a look-and-feel or product call, an
  eye-test, anything public, sent as the user, or irreversible, and anything
  that costs money. Everything else is the agent's pick, said in one line. A
  money yes is capped: the agent states the price and the number of runs first
  and asks again before going past them, and a worker never spends without a
  budget from the orchestrator.
- **A breaker found in any system is handled, not listed.** Small and on
  unclaimed files -> fixed on the spot. Otherwise it leads the report and gets
  a card - the only card an agent creates unasked.
- **Close-out approvals no longer wait.** Rule, doc, profile, memory and
  umbrella proposals in `mpi-end-session` print as `Your call:` lines; nothing
  is written before a yes, and the close-out finishes without one.
  `mpi-init` and `mpi-project-refresh` keep their one proposal stop.
- A stop audit cut the rest: the planning skills find or reopen the card, pick
  the plan size and chain into the plan themselves and say so; a genuinely
  unclear "finished or continuing?" defaults to `mpi-handoff`; a topic miss in
  the knowledge index becomes a bounded search; safe board repairs apply
  without asking.
- `mpi-handoff` prints the resume note in its own fenced block, so the app
  shows a copy button, and never a bare link or path. When the tab's title ends
  in a number, the note's first line names the next tab with the number plus
  one.

### Fixed

- `mpi-execute-parallel` stopped "run the ready cards" in every new session:
  the session hook writes the session record but not its `state/index.json`
  line, so the board validator was red until someone ran `--fix`. Dispatch now
  runs `validate_board.py --fix` (safe repairs only) before its gate.
- `mpi-end-session` releases the session's file claims with
  `task_ops.py release`, as `mpi-handoff` has since 1.5.1. A closed-out
  session left them `claimed`.

### Added

- `validate_report_contract()` in `scripts/validate_plugin.py` checks the
  inline report copies: the brief's exact lines, the breaker line and its
  word-for-word rule in every report template, the fenced handoff paste block,
  and the capped money rule.
  `mpi-continue/brief-template.md` joins the removed-paths list.

## [1.5.1] - 2026-09-28

### Fixed

- `mpi-handoff` now releases the session's file claims. It never did, so a
  handed-off window kept them: the next session was locked out of its own
  card, and a window the user came back to weeks later renewed its heartbeat
  on its first tool call, which re-armed every claim it ever held. The release
  is one command, `task_ops.py release`, which reads the session id from
  `CLAUDE_CODE_SESSION_ID`, sets each `claimed` record the session owns to
  `complete`, and reconciles `state/index.json`. It is a script and not a step
  list because it is two writes per claim, the shape agents stop between.
- `coordination-ops/lifecycle.md` § Record Handoff no longer tells agents to
  set file claims to `handoff_ready`. That is a SESSION status; the file-claim
  set never had it, so every handoff that followed the recipe left a claim
  `validate_board.py` rejects - seen twice in a row on Cubric-Vision. The
  validator now says so, and `--fix` sets an existing one to `complete`.
- `task_ops.py` accepts `--root` and `--actor` after the subcommand as well as
  before. `task-board-ops/mutate.md` has documented them after it all along,
  and that form exited 2.

## [1.5.0] - 2026-09-22

Six findings from a Claude Code usage report covering 2026-08-15 to 2026-09-21
(4,952 messages, 493 sessions), each verified live against this repo and against
the pack's heaviest consumer before it was fixed. The minor rather than a patch
is for the guards: they now bind to a tool they never bound to before, which
changes what gets blocked.

### Fixed

- The PreToolUse guards now bind to the `PowerShell` tool. The desktop app on
  Windows drives a `PowerShell` tool separate from `Bash` and makes it the
  primary shell, and every guard was registered against `Bash` alone - so the
  whole enforcement layer was off on the default path. Proved before the fix:
  `git restore --bogus-flag` was blocked through Bash and ran clean through
  PowerShell. Three layers each kept the guards off on their own: the matcher,
  a tool-scoped `if` condition on `guard-git`, and a hard-coded `tool_name`
  test in `guard-git` and `guard-gpu`, now a shared `_mpi.is_shell()`. This is
  the same class as the 1.0.0 edit-tool matcher bug fixed in 1.0.1, and it is
  why a green `scripts/smoke_hooks.py` is not evidence: the harness builds the
  payload itself, so it proves a guard's logic and never its registration.
- `guard-git` no longer fires in repositories that have no board. It never
  imported `_mpi` and never checked for `board.json`, so it enforced itself in
  every repository on the machine - both halves of a hard constraint, missed
  since 1.0.0.
- `guard-shell` now catches an expandable PowerShell here-string (`@"..."@`),
  where `$` and the backtick expand. Literal here-strings (`@'...'@`) stay
  allowed: nothing expands inside them, so they are the PowerShell equivalent
  of the single-quoted `python -c` the guard already sanctions.
- Two git rules that had been stated in prose for several releases, and fired
  again anyway, now have a check behind them: `git add -A`, and a backtick
  inside `git commit -m`. Each gets its own block message, because staging the
  whole tree and command substitution fail differently from discarding a peer's
  work. Both rules stop scanning at a command separator rather than running to
  the end of the line, so `git add x.py && grep -A2 foo` is not blocked; the
  cost is a miss on a message containing `&` or `|`, taken deliberately,
  because a wrong block is worse than a miss - an agent cannot tell a guard bug
  from a rule.
- The commit recipe the skills ship no longer causes the swallow it warns
  about. The `--only` recipe now lives in `skills/mpi-lib/git-ops/commit.md`,
  `behaviour-rules.md` no longer bans `--only`, and the untracked-abort,
  silent-directory-skip and `git status --short`-after rules are stated where
  the commit is actually made.
- `state/index.json` is now reconciled by `validate_board.py` instead of
  drifting. The five index arrays are derived from the records on disk, `--fix`
  rewrites them whole from memory rather than by byte surgery, and a
  `--selftest` covers both. It found and repaired real drift in this repo and
  in a copy of another project's state, including two classes the design had
  not predicted: entries inlined as whole objects, and a duplicate entry that
  trips neither the missing nor the extra check.
- A handoff writes `from_session` again. A handoff does not release the
  outgoing session's file claim, and nothing linked a stranded claim back to
  the session that walked away, so the next session could be refused every
  write to its own card. The field is restored at the top level, where the
  pre-1.1 records already kept it, so a reader that handles the old shape needs
  no change.

### Added

- A session now says when the project has drifted off the installed pack
  version. `session-start.py` compares the project's recorded `pack_version`
  against the installed plugin's and prints the difference, outside the
  resume block, so a quiet but drifted project is not told to resume nothing.
- `mpi-show`, a skill that owns the read-only card lookup - "what is MPI-5?",
  "show MPI-5" - and stops. The lookup is the cheapest thing anyone asks of the
  pack and it used to load `mpi-continue` whole, dispatch and verify gates
  included, to do four bounded reads. `mpi-continue` drops from 601 lines to
  559 behind a routing stub, and `mpi-show` reads no `mpi-lib` file of its own,
  which would put the loading cost straight back. This reverses a 2026-05-31 decision that merged a
  standalone lookup skill away; that failure was trigger coverage rather than
  ownership, so the split shipped only after a fresh session proved the new
  skill actually triggers, and the stub is there so a future miss is handed on
  instead of improvised.

### Also in this release

- Two non-functional commits made just after the v1.4.2 tag and carried in this
  range: the pre-JSON-board plans and a legacy handoff were archived under
  `docs/archive/` with their inbound links repointed (f23f02b), and the
  file-claim schema literal was written into `CLAUDE.md` as a hard constraint
  (9b5240a).

## [1.4.2] - 2026-08-31

### Fixed

- A file claim written by hand no longer arrives with the wrong `schema` and
  gets rejected by the plugin's own validator. `coordination-ops/lifecycle.md`
  told an agent to "create a file record with status `claimed`" and named every
  field except the schema string, which lived one file away in
  `docs/coordination/schemas.md`. An agent that skipped that read invented the
  value from the `state/files/` directory name and wrote
  `mpi-kanban/file/v1`, which `validate_board.py` rejects because the contract
  is `mpi-kanban/file-claim/v1`. The literal is now inline in the step, along
  with the wrong string it gets confused for. v0.10.0 repaired five records
  that had already failed this way without fixing the prose that produced them.

## [1.4.1] - 2026-08-28

### Fixed

- One repo no longer shows up as two tabs on the browser board. The registry
  compared paths as raw strings, and Windows supplies two spellings of the same
  directory: `board_server.py` registers a resolved path, whose drive letter
  comes back upper-cased, while `session-start.py` registers the hook payload's
  `cwd` verbatim and that arrives lower-cased. Both landed in the registry, and
  `names()` dutifully de-collided them into `Mpi-Foo` and `Mpi-Foo-2` - two
  identical tabs onto one project. `register()` now resolves before it writes
  and compares on a normalised key, and `read_registry()` collapses duplicates
  so a registry that already grew one heals on read.
- Clicking a repo tab moves the highlight. `drawTabs` only ran when the
  registry itself changed, so the `on` class stayed on whichever tab was
  current when the page loaded: the board switched, the URL switched, and the
  buttons said nothing had happened.

## [1.4.0] - 2026-08-27

### Fixed

- A card create can no longer half-write. `createTask` was a six-step prose
  recipe with four separate file writes, and on 2026-08-27 two agents in two
  repos stopped after the second: `task.json` on disk, `next_id` bumped, the id
  never inserted into a `board.json` column. Nothing errored - `next_id` had
  already moved, so no later create collided - and the card was invisible in the
  VS Code extension, in the board server, and to everything else that reads the
  board. The only symptom was a human saying the board was empty, which reads as
  a stale viewer and cost a round of debugging the server instead.
  `skills/mpi-lib/scripts/task_ops.py` now performs a create as ONE command:
  atomic `mkdir` id claim, `task.json` written with mode `x`, the column insert,
  `next_id`, both event logs, timestamps from the clock, and `validate_board()`
  before it exits. A failure removes the task folder, so a create lands whole or
  leaves nothing.
- The same command performs a move, which has the same four-write shape and the
  same failure - `board.json` saying `doing` while the card says `todo`. A move
  into a column whose linked file is missing (`checklist.md` for `doing`,
  `validation.md` for `done`) is refused before anything is written, rather than
  producing a board that fails its own validator.
- Typed timestamps go with it. Both 2026-08-27 cards carried authored values
  (`09:25:00Z`, `09:05:00.000Z`) against an accurate machine clock; the create
  path never read a clock because no step told it to. It does now. No hook
  rejects `:00` seconds - an offset like `+01:00` ends that way, so the check
  would have blocked correct writes.

### Added

- `validate_board.py --fix` repairs an orphaned task folder: it lists the id in
  the column its own `task.json` names and appends the missing `task.created` to
  both event logs, preserving the file's own indent and line endings. That is
  exactly the repair both 2026-08-27 orphans needed by hand. Deliberately
  narrow - it does not touch maturities, columns, links or claims.
- `session-start` now reports board validation failures, so a half-written card
  is named at the next session rather than found by reading `board.json` by
  hand. The detection already existed; nothing ran it on the write path.
- `session-start` also registers its repo in `~/.mpi-kanban/boards.json`, so
  every project you open a session in becomes a tab on the browser board with no
  per-repo command to remember. The registry stays what it was: a machine-global
  list of paths, no heartbeat, no claim.
- The browser board labels each project with the branch its working tree has
  checked out, read straight from `.git/HEAD` - no subprocess on a two-second
  poll, and a linked `git worktree` reports its own branch. It is a label, not a
  filter: `.agents/` is gitignored in an adopted project, so the board belongs
  to the working tree and a branch switch changes no cards.

## [1.3.1] - 2026-08-26

### Fixed

- `session-start` really does name the board server now. 1.3.0 appended that
  line after `summarize()`'s early `return None` for an empty board state, so a
  quiet adopted project - no `doing` cards, no claims, no messages, no handoffs
  - emitted nothing and never showed it. That is exactly the fresh repo with no
  other way to learn the server exists, which was the point of the line. It now
  sits outside that gate; a project with no board is still silent, from
  `main()`, so the never-fire-without-a-board constraint is untouched, and a
  quiet project is no longer told to resume work it does not have.
- The hook smoke gained the two cases that would have caught it: a quiet
  adopted project is offered the board, and is not told to resume anything. The
  existing session-start case stayed green through the defect because its
  fixture always had state to report - the same shape as the matcher blind spot
  behind the 1.0.0 guard bug. Verified by running v1.3.0's own `summarize()`
  against a quiet project: it returns `None`.

## [1.3.0] - 2026-08-26

### Added

- A read-only board server, so the board is visible in a harness with no
  webview: `python skills/mpi-lib/scripts/board_server.py <project-root>` serves
  every registered project at one pinned address, viewable in the Claude Code
  browser pane and an ordinary browser at the same time. Stdlib only, no build
  step, no dependency. It never writes to a board - moving a card stays
  `mpi-continue`'s job, which also keeps `guard-card` in the loop.
- One server holds every project, one tab each, rather than one server per repo
  on a port you have to remember. The registry is `~/.mpi-kanban/boards.json`,
  machine-global for the reason the GPU lease is: a record that spans repos
  cannot live inside one. Like the lease it is not a coordination record - no
  heartbeat, no `index.json` entry, no claim. Running the command from a second
  project registers it into the running server and exits; `--forget` drops one
  registered by mistake, since only a DELETED project drops itself and a
  boardless one is kept on purpose so its tab can say to run `/mpi-init`.
- `scripts/smoke_board_server.py` covers the assembly, both failure modes that
  would otherwise be invisible (a card whose `task.json` is missing becomes a
  stub rather than vanishing from its column; a project with no board reports
  itself instead of 500ing), the `/api/task/` path guard, and a second launch
  joining a live server.
- `session-start` now names the board server in its context block, so a session
  in any adopted project can open the board without being told where the script
  lives. One line rather than a skill, whose description would load every
  session whether or not anyone wanted to look at a board.
- `validate_plugin.py` now checks the board page carries a colour for all ten
  maturity values. A missing one renders as the invalid red, which reads as a bad
  card rather than a stale copy of the enum, so only a check catches it.

### Fixed

- The board server binds before asking who holds a port, rather than probing
  first. A closed loopback port does not always refuse - on Windows it can drop,
  and the connect times out - which made the probe report a free port as taken.
  The server also disables `allow_reuse_address` on Windows, where the
  `HTTPServer` default does not mean "reuse a dead socket" but "silently hijack
  a port that is already serving", turning a second project's launch into a
  process that steals the port and then blocks forever.

## [1.2.0] - 2026-08-19

### Fixed

- `guard-card` no longer demands a task card for a write outside the project
  root. Saving a throwaway script to the session scratchpad returned the whole
  card contract, which reads as a broken plugin rather than as enforcement -
  the file is not project work and no card could ever own it. The test
  `guard-claim` already used for the same case is now shared as
  `_mpi.outside_workspace()` and both guards call it.
- File claims had gone inert. `guard-claim` only ever blocked a CONTESTED
  path, so once sessions stopped registering themselves there was nothing to
  contest and the guard fired at nothing - a project ran eight days of daily
  work with an empty `state/files/`, an empty `state/sessions/`, and no signal
  that the coordination layer was off.
- Session registration moved out of skill prose and into the hooks.
  `session-start.py` writes `state/sessions/<claude-session-id>.json`, and
  `guard-claim.py` renews the heartbeat on any guarded write (at most once
  every 15 minutes). An agent can no longer skip it, and `mpi-continue` now
  enriches that record instead of minting a second one.
- `guard-claim` gained a second rule: while another session is live, a write to
  a path this session holds no claim on is blocked. Alone in the workspace it
  costs nothing and stays silent, so the common single-agent session pays no
  coordination tax - the guard turns itself on exactly when two agents are
  writing at once. Writes under `.agents/` and outside the workspace are exempt,
  or claiming (itself a write) could never happen.
- New `SessionEnd` hook. Nothing in the pack had ever written `status: closed`
  on a session record - it was a step in prose - so a window closed with the X
  button left an `active` record behind, and the unclaimed-write rule then
  charged every later session in that repo for the full heartbeat window while
  it was genuinely alone. `session-end.py` closes the record; the peer window
  is also now 30 minutes, twice the renewal interval, so a hard kill that
  outruns the hook costs the next session half an hour rather than two. Claim
  expiry stays at 120 minutes - a claim should survive a pause.

### Known limitations

- `guard-claim` does not bind between sub-agents dispatched from one session.
  They share the parent's `session_id` in the hook payload, so rule 1 reads a
  sibling's claim as "my own claim" and rule 2 counts zero peers. That shared id
  was established 2026-08-19 by a PEER agent's probe and not independently re-verified here. Both rules do
  bind between separate Claude sessions. Parallel-batch isolation therefore
  rests on the plan's disjoint ownership alone, and the docs that said
  otherwise have been corrected. Closing this needs a payload field that
  distinguishes a worker from its parent.

### Added

- Cross-repo GPU leases. `skills/mpi-lib/scripts/gpu_lease.py run -- <command>`
  takes a free NVIDIA device, sets `CUDA_VISIBLE_DEVICES` for the child, and
  waits when every device is busy; `status` names the holder of each. Agents in
  different repos were running sweeps on the same card at the same time and
  quietly corrupting each other's results, which file claims cannot prevent -
  they live in one repo's `state/`, key on paths, and bind on writes, and two
  agents in two repos share no file at all.
- The lease is machine-global (`~/.mpi-kanban/gpu/`) and its lock is an OS
  exclusive lock held for the lifetime of the wrapped command. That is the
  design, not an implementation detail: the kernel drops the lock when the
  holder exits, including on crash or kill, so there is no heartbeat to tune, no
  TTL, and no stale-lease reclaim path. It is also a real lock across sessions,
  repos, and windows, which a file claim can never be.
- `guard-gpu` (`PreToolUse`/`Bash`) blocks a GPU command that is not routed
  through the lease. Opt-in per project via `gpu_command_patterns` in
  `.agents/mpi-kanban.local.md`: the plugin is installed globally, and blocking
  every `pytest` in every adopted repo on the chance it touches a GPU would cost
  more than the collisions it prevents. It never checks whether a device is free
  first, because free at check time is not free at run time.
- `mpi-project-refresh` reports a project whose agents run GPU work with no
  `gpu_command_patterns` set, so the opt-in does not have to be remembered per
  repo. Updating the plugin already ships the lease and the guard everywhere;
  only the enforcement line is per-project. Absorbed into the existing line
  budget: the new drift category cost 3 lines and paid for them by compressing
  the pack-install and 1.0-migration bullets, so the skill ends at 335 lines and
  its grandfathered ceiling did not move.
- Multi-GPU is the same loop over more slots. Devices come from `nvidia-smi`, so
  an onboard Intel or AMD adapter never becomes a slot and no agent can be
  handed a GPU too weak to run the work; a machine with no NVIDIA device runs
  the command unleased rather than blocking. A nested `run` inside an existing
  lease passes through instead of deadlocking on its own parent's lock.

## [1.1.1] - 2026-08-13

### Fixed

- `mpi-continue`'s autonomous dispatch now authorizes its own agent, the same
  way `mpi-end-session` § 7 does. 1.1.0 fixed only one of the two call sites
  MPI-29 named, so `dispatcher` was still losing to a standing "do not call
  agents unless the user asked" instruction while the claim auditor no longer
  did. The skill also states which path it took when the agent is absent or
  deliberately skipped, so a silent inline fallback stops looking like a
  dispatch.
- Absorbed into the existing line budget: the dispatcher fix cost 5 lines and
  paid for them by compressing prose in the same sections, so `mpi-continue`
  ends at 601 lines - the same count 1.1.0 shipped - and its grandfathered
  ceiling did not move. (Across both releases it went 592 -> 601; the growth is
  1.1.0's running-notes rule, and 601 is where the budget's ceiling was set.)

A week of real use showed the v1.0 close-out merge was a mistake. Median
session cost rose 56% (149.6k -> 233.3k tokens) and median session length rose
50% (84 -> 126 minutes) after 1.0, and nearly half of all sessions started from
a handoff. Every one of those switches was paying for a full close-out.

### Added

- `mpi-handoff` is back as its own skill, and this time it is cheap. It commits,
  pushes per `push_policy`, writes the handoff JSON, prints the resume block,
  and leaves the card in `doing`. Budget: under two minutes, ~20k tokens. It
  runs no rule/doc pass, no knowledge healing, no memory pass, no board
  validation, no consolidation sweep, no `validating` sweep, and spawns no
  sub-agent - the skill says so explicitly, with the reason, so the passes do
  not creep back in.
- `validate_skill_sizes()` in `scripts/validate_plugin.py` enforces a 200-line
  budget per `SKILL.md`. A skill body is loaded in full on every invocation, so
  its length is a recurring token cost rather than a one-off. The five skills
  already over the budget carry a grandfathered ceiling that may only shrink;
  the check fails both on growth and on a ceiling left unlowered after a
  shrink, so the ratchet cannot quietly slip.
- `skills/mpi-lib/close-out/consolidation.md` holds the umbrella-clustering
  sweep, which `mpi-end-session` now reads only when the board has 8+ `todo`
  cards.
- `mpi-umbrella` makes that sweep something you can ask for. Name the cards, or
  point it at the board and let it propose the clusters. It was previously
  reachable only as something close-out offered, gated at 8+ `todo` cards - so
  "evaluate the cards and make an umbrella", a thing users actually say, matched
  no skill in the pack at all.

### Changed

- The handoff body is read from the active plan's `## Current State`,
  `## Plan Drift`, and `## Preservation Notes` instead of being reconstructed
  from the session. Summarising a large context was the expensive half of a
  handoff, and it produced a worse answer than notes written while the details
  were fresh. When the notes are stale `mpi-handoff` still falls back to
  reconstructing, and says so in the report rather than hiding it.
- `mpi-continue` keeps `## Current State` handoff-ready after every verified
  step: where the work stands, the next action, and any decision or gotcha not
  obvious from the diff.
- `mpi-end-session` is close-out only. The `resume` exit, the handoff JSON
  template, and the two-exit framing are gone; it routes to `mpi-handoff` when
  the work is not finished. 582 -> 394 lines.
- `precompact-handoff` now offers `/mpi-handoff` before compaction drops the
  context, and `session-start` names all three skills.

### Fixed

- The claim auditor now actually gets dispatched. `mpi-end-session` § 7 said
  only "run it here too", which lost every time against a harness instruction
  like "do not call agents unless the user requested it" - so in one repo it
  ran twice in a month, and the two runs it did get caught a false claim about
  a release that would have shipped. The step now states that invoking the
  skill IS the request, mirroring the wording § 8 already uses for the commit,
  and records that the auditor's findings are evidence to re-verify rather than
  edits to apply.
- A skipped close-out step is now visible. The four-bullet report gained a
  `Did not run:` slot, because a silent skip read identically to a clean pass -
  which is exactly how the auditor went unnoticed.

## [1.0.1] - 2026-08-09

The first live install pass found that two of the three enforcement hooks were
enforcing nothing against a shell write. This release closes that.

### Fixed

- `guard-card` and `guard-claim` now watch `Bash` as well as `Edit`, `Write` and
  `NotebookEdit`. Registered against the edit tools alone they enforced nothing
  against a shell write: with a live claim armed, `sed -i` rewrote the claimed
  file with exit 0 one call after the same write through the Edit tool was
  blocked. Harness modes that instruct the agent to prefer `sed`/redirects over
  the edit tools made that bypass the default path, not a corner case. Found by
  the first live install pass; `smoke_hooks.py` could not see it, because a
  synthetic payload never shows which tool calls the harness routes to a hook.
- Both guards now take a list of written paths rather than a single one.
  `_mpi.written_paths()` reads `>`/`>>` redirects, `sed -i`, `tee`, `cp`, `mv`,
  `truncate` and `install` out of a command with `shlex` in `punctuation_chars`
  mode, so a quoted `grep 'x >> y'` is not mistaken for a redirect. A write
  hidden inside `python -c` or an interpreted script is still not seen.

### Removed

- The root `docs/coordination/` copy, a stale fork of the shipped
  `skills/mpi-lib/docs/coordination/`. Nothing referenced it; it is now in
  `REMOVED_PATHS` so it cannot come back.

## [1.0.0] - 2026-08-09

Mpi-Kanban is a Claude Code plugin. It ships hooks and agents, which a skills
pack could not, and it enforces the rules it used to merely state.

**Upgrading is not automatic.** Remove the 15 pre-1.0 skill folders before
installing, or every request matches two skills and one of them runs the old
contract. `docs/install.md` leads with the removal commands, and
`docs/migrating-to-1.0.md` covers the local scaffolding a repo should now drop.

### Added

- **Six enforcement hooks**, registered on install. `guard-git` refuses
  destructive git (`checkout -- <path>`, `checkout .`, `restore` without
  `--staged`, destructive `stash`, `reset --hard`, `clean -f/-d/-x`) while
  letting branch operations through. `guard-card` refuses a code edit when no
  card is in `doing`, with the card contract inline and the edited file named
  so ownership seeds from the first real touch, and refuses a second card in
  one session so the finding folds into the active card. `guard-claim` refuses
  a write to a path another live session claimed. `guard-shell` refuses
  heredocs and multi-line escaped strings. `session-start` reports open claims,
  unresolved messages, active handoffs, and `doing` cards. `precompact-handoff`
  offers a handoff before auto-compaction. Every hook is inert in a project
  with no board, and every block prints its reason.
- **Two read-only agents.** `dispatcher` plans the parallel split; being
  read-only it cannot clobber a worker. `claim-auditor` runs at close-out and
  classifies every factual assertion in the changelog, release notes, and cards
  closed this cycle as PROVEN, UNPROVEN, FALSE, or OVERSTATED, with the commit
  and source line that proves it, worst first, capped at 40 lines.
- **Dispatch without being asked.** `mpi-continue` evaluates every start: when
  ready work splits into two or more disjoint, independently verifiable file
  sets, it dispatches up to four workers and announces the split instead of
  waiting to be asked. It greps the real file footprint rather than trusting
  `files.json`, and reports every card it excluded with the reason.
- **Ownership written at `todo -> doing`**, where it is knowable, rather than
  at card creation, where it was a guess. Board dispatch had never fired
  because no card declared ownership.
- **Umbrella cards are reachable.** `mpi-continue` recognises a large-plan card
  carrying `## Parallel Batch` sections and dispatches its batch. A
  consolidation sweep at close-out and in `mpi-project-refresh` clusters `todo`
  cards by shared file footprint and proposes umbrellas. No new card field: a
  `parent` key would break the VS Code board.
- **`push_policy`** in the project profile - `auto`, `ask`, or `never` - asked
  once by `mpi-init`. Close-out pushes accordingly, retrying a rejected push
  once with `fetch` + `merge --ff-only`, and never rebasing a shared tree.
- **`.agents/mpi-kanban/close-out.md`**, a project extension point close-out
  runs at a defined slot, so a repo keeps its own release or propagation steps
  without forking the pack skill.
- **A shipped behaviour-rules template** covering claims discipline, shell
  style, changelog restraint, multi-agent isolation, and reporting style;
  `mpi-init` writes it and `mpi-project-refresh` keeps it current.
- **Worker archetype stubs** scaffolded from the bundles a project already
  declares in `.agents/mpi-kanban.local.md`.
- **Stale-install detection.** The project records `pack_version` in its
  profile; `mpi-project-refresh` compares it against the installed plugin
  version, reports the installed version every run, and raises a stale-install
  finding above all others. It detects a downgrade or a second machine on an
  old install. It cannot detect a newer upstream release - that needs a network
  call the plugin deliberately does not make - and it never reinstalls itself.
- **`docs/migrating-to-1.0.md`** plus a matching `1.0 migration` drift category
  in `mpi-project-refresh`, so a repo is audited by the skill it already runs.
  Every finding is proposed with its diff, one at a time. Refresh never edits
  the plugin.

### Changed

- **Distribution is the Claude Code plugin marketplace.** Install with
  `/plugin marketplace add MadPonyInteractive/mpi-kanban` then
  `/plugin install mpi-kanban@mad-pony-interactive`. Skills, hooks, and agents
  ship from one manifest.
- **Shared references resolve through `${CLAUDE_PLUGIN_ROOT}`.** The four-path
  discovery probe is gone from every skill, and with it the symlink class of
  bug it caused.
- **Close-out is one skill with two exits.** `mpi-handoff` merged into
  `mpi-end-session`: **resume** writes the handoff JSON, **done** closes the
  card. Both commit, heal project knowledge, run the claim auditor, and resolve
  every card parked in `validating` - evidence closes a card, and genuine human
  judgement is asked for in the same session rather than deferred.
- **Close-out reports are capped at four bullets**: CHANGED, VERIFIED with the
  command that proved it, STILL OPEN, NEXT AGENT NEEDS.
- **Close-out skips the coordination step-0 reads** when the state index shows
  no active sessions, tasks, claims, pending states, or messages, and says so
  in one line.
- **The version stamp moved to `version` in `.claude-plugin/plugin.json`.** It
  is the field Claude Code uses as the plugin update cache key. Still exactly
  one stamp; `validate_pack_version()` binds it to the latest released
  changelog heading.
- Three rules that guaranteed zero dispatch were softened: ownership may be
  inferred by grep as long as the inference is reported, provably disjoint
  footprints may be parallelised whatever produced the plan, and evidence may
  close a card. Workers still never commit or push, `mpi-init` still never
  overwrites project knowledge without approval, and the dispatcher stays
  read-only.

### Removed

- The `npx skills` / skills.sh install channel, and `skills.sh.json`.
- `mpi-nimbalyst-sync`, `state/interop.json` handling, and every
  source-of-truth mode gate. `mpi-project-refresh` offers to delete an orphaned
  `interop.json`.
- Markdown board *operation*. `skills/mpi-lib/kanban-ops/` and the board
  templates are gone, along with the legacy fallbacks in `mpi-continue`,
  `mpi-archive`, `mpi-cleanup`, and close-out. Adoption still migrates a legacy
  `kanban.md` into JSON through `task-board-ops/migrate.md`.
- Codex and Kilo residue: manifests, marketplace bundles, the generated skill
  tree, and the three-runtime acceptance criterion.
- `kanban_entry` from newly written handoff and coordination records. Nothing
  read it. Existing records keep the field.

Skill count is 12 workflow skills plus `mpi-lib`.

### Fixed

- **The `next_id` race that silently overwrote cards.** Two agents creating a
  card at once could both take the same ID, and the writer opened the file in
  write mode, so the loser's card vanished without an error - three overwrites
  in 90 minutes in one repo. `createTask` now claims the ID with
  `os.mkdir(tasks/<id>)` as an exclusive lock, creates `task.json` with
  exclusive-create mode, and retries at the next free ID, up to ten times. The
  cap is ten rather than five because every loser retries at the same ID, so a
  herd of N creators clears one ID per round; at five, an eight-way race
  starved a claimant. `validate_board.py` also asserts `next_id` exceeds every
  card id on the board.
- The version stamp had sat at `0.8.4` through the 0.9.0 and 0.10.0 releases
  because nothing checked it - the exact silent staleness it exists to detect.
  `validate_pack_version()` now fails the release when the stamp does not match
  the latest released changelog heading, and `/release` bumps it after
  promoting the changelog.

### Known limitation

File claims are enforced locally. Within one session and the workers it
dispatches, `guard-claim` is a real lock on every edit. Across two
independently launched Claude Code windows it stays advisory: there is no
native cross-session file lock on any platform, so both windows see the claim
and neither can stop the other's process. Prefer one session dispatching
workers over several windows on one repo.

## [0.10.0] - 2026-08-08

### Fixed

- Coordination could be silently off in an installed pack. `scripts/new_uuid.py`
  lived at the repo root, and only `skills/` ships, so it reached no install -
  and its four references used the project-relative path `scripts/new_uuid.py`
  rather than `<mpi-lib-root>/scripts/new_uuid.py`. Generating a UUID is step 2
  of *Register Or Renew Session*, the first mechanical action in the whole
  coordination lifecycle, so agents hit a missing script at the first write of
  the first record and skipped coordination entirely: no session records, no
  file claims, concurrent sessions overwriting each other. The helper now ships
  at `skills/mpi-lib/scripts/new_uuid.py`, every reference is anchored to
  `<mpi-lib-root>`, and `lifecycle.md`, `messages.md`, `uuid-helper.md`, and
  `mpi-handoff` all carry the dependency-free fallback
  `python -c "import uuid; print(uuid.uuid4())"` so a future packaging slip
  degrades instead of stopping the lifecycle. Regression-guarded in
  `scripts/validate_plugin.py`.
- Nothing created `.agents/mpi-kanban.local.md`, so `mpi-brief-rule` stopped
  with its bootstrap notice for every rule name and every sub-agent dispatched
  from a project started with `mpi-init` received no briefing at all. `mpi-init`
  now scaffolds the config during adoption via `scaffoldConfig()`, filling the
  `rules` list by scanning `rules_dir` for files with a `## Sub-Agent Briefing`
  heading. `mpi-project-refresh` reports a missing or drifted config as a
  finding so projects adopted earlier are told rather than left silent, and the
  bootstrap notice now names the fix and states plainly that a sub-agent
  dispatched right now would run unbriefed. `mpi-brief-rule` still refuses to
  auto-create the file.
- `mpi-project-refresh` and `task-board-ops/read.md` still carried the
  pre-0.9.0 five-value `maturity` enum, so a card legitimately marked
  `research`, `needs-decision`, `blocked`, `deferred`, or `rejected` was read as
  board drift by the reader and by the skill whose job is detecting drift.
  `validate_maturity_contract_docs()` only checked a hand-kept file list and
  missed both. It now also scans every shipped skill doc that enumerates the
  enum and fails on any stale subset, so the next widening cannot leave a copy
  behind.
- Nothing validated `.agents/mpi-kanban/state/files/`, and it had drifted three
  separate ways in this repo's own state: five records used
  `schema: "mpi-kanban/file/v1"`, two carried a UTF-8 BOM, and 16 of 44 stored
  `paths` while the schema documented only `path`. `validate_board.py` now
  checks every claim record - schema, exactly one of `path`/`paths`, a known
  status, and no BOM - and `mpi-project-refresh` reports the same shapes as
  drift.
- Multi-file claims were undocumented. All 16 `paths` records covered 3 to 18
  files each, which is what "module ownership" in `coordination-ops/lifecycle.md`
  means in practice, so this was a gap in the schema rather than sloppy writing:
  a reader following `schemas.md` and matching only `path` silently missed every
  multi-file claim. `paths` is now first-class alongside `path`, an entry ending
  in `/` explicitly claims that subtree, and `lifecycle.md` and `messages.md`
  tell readers to match both fields.

### Added

- Rules bootstrap. A project with no rule file carrying a `## Sub-Agent
  Briefing` heading now gets a first one instead of an empty `rules: []`:
  `seedFirstRule()` in `mpi-lib/config-ops.md` writes `<rules_dir>/project.md`
  from the new `mpi-lib/templates/rule.md`, drafted only from what adoption
  actually read, with `TODO:` lines where evidence is thin. `mpi-init` proposes
  it during adoption and `mpi-project-refresh` proposes it for projects that
  never had one. Both need per-file approval like any rule file.
- `mpi-end-session` now proposes a new rule file when a session established or
  enforced a convention no existing rule covers, and registers it in
  `.agents/mpi-kanban.local.md`. Rules grow from work that proved them rather
  than from a one-time guess at adoption. Capped at one or two per session and
  gated on the same per-file approval.

## [0.9.0] - 2026-07-31

### Fixed

- `mpi-continue` now carries the task-card contract inline: the `column` and
  `maturity` enums, the column/maturity coherence rules, and the reject-list of
  common non-maturity words. The enum previously lived only in `mpi-lib` behind
  a "read these two files first" preflight that agents skipped when a value
  looked obvious from neighbouring cards, so invalid maturities kept reaching
  the board through the pack's most-used skill.

### Added

- A `## Discovered work` rule in `mpi-continue`. Work found while implementing
  the active card now folds into that card by default (checklist item, plan
  edit, validation note) instead of becoming a new card. Genuinely separate
  work is reported under `Noticed, not actioned:` for the user to decide, and a
  card is created only when the user asks in the current request. `mpi-continue`
  had no card-creation path at all, so agents improvised both the card and its
  maturity, producing card sprawl that had to be repaired with umbrella cards.
- `mpi-end-session` reports a `Noticed, not actioned:` list in its final report
  so deferred findings surface instead of dying with the session.
- Widened the task-card `maturity` enum from 5 values to 10. New `todo`
  values: `research` (needs investigation before planning), `needs-decision`
  (understood but a user/product decision is outstanding), `blocked` (ready but
  waiting on another card or an external dependency), `deferred` (deliberately
  postponed). New `done` value: `rejected` (closed without being built; kept as
  a record of the decision). `deferred` was previously treated as an invalid
  value and is now a first-class maturity for the `todo` column. Updated
  `SPEC.md`, `skills/mpi-lib/task-board-ops/`, `skills/mpi-continue/SKILL.md`,
  `skills/mpi-execute-parallel/SKILL.md`, and `scripts/validate_plugin.py`.
- `skills/mpi-lib/scripts/validate_board.py`, a runnable check that validates a
  live JSON task board in any project: board schema and column set, card/column
  and maturity coherence, required fields, link containment, orphaned task
  folders, and event logs. Run it as
  `python <mpi-lib-root>/scripts/validate_board.py <project-root>`; exit 0 means
  consistent, exit 1 prints one line per violation. `mpi-end-session` runs it
  before committing, and it is the gate a board batch must pass before
  dispatch. Nothing an agent ran had previously checked a real board.
- A board batch source in `mpi-execute-parallel`. A batch can now come from
  ready cards on `board.json`, not only from a `## Parallel Batch` section
  inside one plan, so work can be split across cards instead of only within
  one. A card is selectable when it is in `todo` with `maturity: "planned"`, has
  a `plan.md`, carries no required attention, and has ownership derivable from
  `files.json` or a plan `Ownership:` line that is disjoint from every other
  selected card. Every excluded card is reported with its reason. Dispatch
  proceeds without asking, because the plan is the approval.
- A single worker-to-worker messaging case: a worker that needs a file outside
  its ownership files one `mpi-message` record and stops that line of work
  rather than editing or negotiating. No read-receipt loop.
- Board-dispatch routing and trigger phrases in `mpi-continue` ("run the ready
  cards", "dispatch ready cards", "work the board"). `mpi-continue` still never
  spawns workers itself.

### Changed

- `scripts/validate_plugin.py` now imports the maturity enum, the JSON and
  event-log helpers, and the whole board-tree check from
  `skills/mpi-lib/scripts/validate_board.py` instead of keeping its own copy.
  The enum has one code-level source of truth rather than two that had to be
  kept comparable by hand.
- The release-time maturity contract check now also covers the deliberate
  inline enum copies in `mpi-continue` and `mpi-execute-parallel`. Those copies
  are duplicated on purpose; this is what keeps them honest as they multiply.

## [0.8.5] - 2026-06-20

### Changed

- Made the `mpi-continue` post-implementation gate conditional. Plans now
  declare `**Verify mode:**` (`auto` or `user-ux`) in their `## Verification`
  section. For an `auto` card whose self-verification passed, `mpi-continue`
  reports the passing result and continues without stopping for the user; it
  stops only when the card has a `user-ux` surface to judge in the running app,
  or when self-verification failed or could not run. Untagged or legacy plans
  default to `auto`. This removes the per-step "press 1 to verify" prompt for
  work the agent has already verified.
- Taught `mpi-create-plan` and `mpi-create-large-plan` to set `Verify mode:` on
  the plan and, in `scalable-foundation` mode, to front-load architecture,
  pattern, and library decisions and push back before a card is implementable,
  so implementation does not stop mid-flight to ask.
- Added a proactive engineering bar to the `scalable-foundation` mode contract:
  enforce strong patterns where they pay off and proactively name
  future-proofing concerns at planning time.
- `mpi-end-session` now treats its own invocation as the user's explicit request
  to commit the session's touched files, so it commits without deferring to a
  general "ask before committing" instruction. It still never pushes and still
  will not commit over a contested file claim or in `nimbalyst` mode.

## [0.8.4] - 2026-06-10

### Changed

- Added direct task-card state update triggers to `mpi-continue` so requests
  such as `set MPI-42 to validating` load the right workflow instead of
  relying on agents to rediscover board rules from memory or grep.
- Promoted the card-write preflight into the card-writing workflows and
  `task-board-ops/mutate.md`: agents must read `_schema.md` and `mutate.md`
  before writing `column`, `maturity`, or `status`, and must write
  `validation.md` before setting `maturity: "validating"`.
- Clarified that `mpi-lib` reference files are safe for agents to read
  directly, even though `mpi-lib` itself is not a user workflow.

## [0.8.3] - 2026-06-08

### Changed

- Tightened the task-card maturity contract for labels agents were still
  inventing, including `Validated`, `validated`, `validation`, `spec`, and
  other process words. `moveTask` now documents column movement as maturity
  reconciliation, `read.md` reports invalid maturity drift, and refresh/repair
  guidance calls these out as board repair findings.
- Added validator coverage to keep the maturity enum and common invalid
  examples documented in the spec, shared task-board references, and default
  project profile template.

## [0.8.2] - 2026-06-05

### Changed

- Surface the `maturity` enum at write time so agents stop guessing it.
  `mpi-lib/task-board-ops/mutate.md` now opens with the allowed values
  (`idea`, `planned`, `in-progress`, `validating`, `complete`), the column
  coherence rules, and an explicit reject-list: `active`, `accepted`, `done`,
  `deferred`, `implementing`, and `implementation` are not maturity values.
- `mpi-lib/templates/project-profile.md` gains a "Task Board Card Contract"
  section with the maturity-by-column table, so the enum is visible in a
  read-first doc without opening the shared library.
- `mpi-end-session` now auto-corrects an invalid or column-incoherent
  `maturity` on a touched card before any board move, printing a one-line note.

### Fixed

- Cards that agents marked with non-enum maturity values (for example
  `deferred`, `active`, or `implementation`) rendered as red invalid cards in
  the VS Code board. The guidance above prevents those writes; a `doing` card
  under active work is `in-progress` (yellow), not `implementation` or `idea`.

## [0.8.1] - 2026-06-05

### Changed

- `mpi-create-plan`, `mpi-continue`, and `mpi-lib/task-board-ops/mutate.md` now
  enforce the `To do -> Doing -> Done` lifecycle: implementation must run through
  `mpi-continue`/`beginImplementation`, which moves a card into `Doing` before
  any edit. Inline implementation from a `todo` card is no longer allowed
  (MPI-18).
- `mpi-end-session` auto-corrects a `todo` card that carries real implementation
  work through `Doing` (with a one-line warning) before moving it to `Done`,
  instead of skipping the `Doing` phase (MPI-18).
- Retired legacy Markdown from the main product surface: `README.md`, `SPEC.md`,
  and `mpi-init` now present `kanban.md` only as a brief migration/compatibility
  note, not a primary workflow (MPI-15).

## [0.8.0] - 2026-05-31

### Added

- Added `mpi-message` for same-filesystem async coordination messages between
  agents, sessions, roles, tasks, files, users, and explicit peer workspaces.
- Added shared `mpi-lib` message and workspace-discovery references for
  `.agents/mpi-kanban/state/messages/` and VS Code `.code-workspace` scope.
- Added a message-bus smoke harness and validator checks for message records,
  open-message index pointers, claim negotiation, peer routing, and resolved
  message archival.

### Changed

- Workflow skills now check relevant open messages only at safe async
  boundaries such as continue, parallel execution, handoff, cleanup, and
  end-session.
- Documentation now describes the v0.8.0 model: one Kanban root per work
  context, with separate roots communicating through explicit same-machine
  peer messages.

## [0.7.2] - 2026-05-31

### Changed

- Folded read-only card lookup into `mpi-continue` instead of shipping a
  standalone `mpi-show` skill, keeping the installable pack at 14 skills for
  `npx skills`.

## [0.7.1] - 2026-05-31

### Changed

- Tightened post-migration cleanup so JSON-board projects treat legacy
  `kanban.md` files as moved/tombstoned compatibility artifacts, and refresh
  validation flags boot docs that still route active work through Markdown.

### Added

- `mpi-show` read-only workflow for natural board-card lookup requests such as
  "what is MPI-5?" or "show the <title> card".

## [0.7.0] - 2026-05-31

### Added

- JSON task board contract with `.agents/mpi-kanban/board.json`,
  `.agents/mpi-kanban/events.jsonl`, and task workspaces under
  `.agents/mpi-kanban/tasks/<id>/`.
- Shared `mpi-lib/task-board-ops/` references for JSON board schema, read,
  mutation, migration, and validation behavior.
- `mpi-nimbalyst-sync` for Nimbalyst source-of-truth mode, detection, and
  explicit import/export snapshot boundaries.
- Validator coverage for JSON board templates and live board/task workspace
  consistency.

### Changed

- `mpi-init` is now the single project onboarding/adoption skill. It owns JSON
  board bootstrap or migration, profile/index creation, project mode selection,
  interop mode initialization, and freeform backlog import.
- `mpi-project-refresh` is now the existing-project maintenance skill. It owns
  project knowledge drift checks, board/state consistency, and later project
  mode changes.
- Workflow skills now treat `board.json` as the primary human board once it
  exists, with fixed `To do`, `Doing`, and `Done` columns.
- Legacy Markdown boards remain readable as migration inputs or snapshots, not
  competing live sources of truth after JSON-board migration.
- Nimbalyst interop docs and workflow references map tracker state into the
  JSON board model instead of restoring legacy MPI lifecycle columns.
- Validator interop checks now use tracked templates rather than ignored local
  `.agents/` state, so release validation is reproducible from a clean checkout.

### Removed

- Retired separate `mpi-project-setup` and `mpi-project-mode` skills before
  release; their behavior is folded into `mpi-init` and `mpi-project-refresh`.

## [0.6.1] - 2026-05-24

### Changed

- Documentation updates and project migration housekeeping.

## [0.6.0] - 2026-05-23

### Added

- `mpi-lib` support skill carrying shared reference docs for the all-or-nothing
  Agent Skills pack.
- `skills.sh.json` pack metadata and `docs/install.md` npx install docs.

### Changed

- Distribution is now npx-only through skills.sh:
  `npx skills add MadPonyInteractive/mpi-kanban --all -y -g`.
- Workflow skills now resolve shared references through the sibling `mpi-lib`
  skill instead of plugin-root variables.

### Removed

- Removed Claude Code plugin manifest and Codex plugin/marketplace bundle.
- Removed Kilo-specific generated skill packaging, install docs, marketplace
  runbook, and template. Existing users should reinstall with:
  `npx skills add MadPonyInteractive/mpi-kanban --all -y -g`.

## [0.5.1] - 2026-05-23

### Changed

- Clarified that `mpi-project-setup` and `mpi-project-refresh` may propose new
  `.claude/rules/*.md` files, not only edits to existing rules, when reusable
  project-specific conventions need dedicated briefable rule files.

## [0.5.0] - 2026-05-23

### Added

- Durable project knowledge layer so fresh sessions stop rediscovering
  architecture, conventions, and intent each session. New reference docs under
  `lib/project-knowledge/` cover profile schema, index schema, adoption,
  context-budget indexing, and update/approval rules. Templates added for
  `project-profile.md` and `project-knowledge-index.md`.
- Project mode contract and intentional-engineering guardrails at
  `lib/project-intent/modes.md`. Default mode is `scalable-foundation`.
- Three new skills bringing the surface to 14:
  - `mpi-project-setup` — builds an adoption map and waits for approval before
    writing profile/index.
  - `mpi-project-mode` — records mode-change rationale and migration notes
    without rewriting code.
  - `mpi-project-refresh` — audits drift and runs lightweight mode reassessment.
- Phase 4 plan documents project-knowledge architectural intent and parallel
  implementation strategy.

### Changed

- Existing skills now consume project knowledge when present:
  - `mpi-brainstorm` routes new-project ideas to `mpi-project-setup`.
  - `mpi-create-plan` and `mpi-create-large-plan` read profile/index.
  - `mpi-continue` reads profile/index before the Continue Brief; brief gains
    Project mode and Conventions-in-play fields.
  - `mpi-handoff` records `project_knowledge` pointers in canonical JSON.
  - `mpi-end-session` runs a lightweight refresh on session-touched files.
  - `mpi-cleanup` treats profile/index as active by default and defers drift
    cleanup to `mpi-project-refresh`.
- SPEC, README, AGENTS, PLAN, plugin manifests, and marketplace description
  updated to reflect the 14-skill surface. Kanban schema unchanged.

## [0.4.3] - 2026-05-22

### Changed

- Parallel agents are now the default for eligible large-plan work rather than
  an opt-in extra, with ownership and verification safety gates intact. SPEC and
  README describe parallel investigation and disjoint-ownership parallel batches
  as the default.
- `mpi-brainstorm` and `mpi-create-plan` route parallel-capable work to
  `mpi-create-large-plan`; compact plans never carry parallel batches.
- `mpi-create-large-plan` defaults to parallel investigation sub-agents and to
  writing Parallel Batch sections when ownership is disjoint and verification is
  batch-safe.
- `mpi-continue` routes a valid next batch to `mpi-execute-parallel` instead of
  running it sequentially, and still never spawns workers itself.
- `mpi-execute-parallel` reworded from opt-in to default-for-eligible with
  refusal gates intact.

## [0.4.2] - 2026-05-21

### Added

- Shared coordination lifecycle reference docs under `lib/coordination-ops/`
  covering session registration, task records, file claims, pending file state,
  handoffs, stale reclaim, cleanup, and commit ownership.
- Phase 2 plan documenting local lifecycle automation and the decision to keep
  VS Code visualization deferred while using existing kanban tags as
  display-only summaries.
- README now shows the VS Code companion extension board screenshot.
- GitHub Actions workflow `validate.yml` runs on push/PR to main. Validates plugin
  manifest, marketplace manifest, every `skills/*/SKILL.md` frontmatter, and
  flags any symlink that would break Windows install.
- GitHub Actions workflow `release.yml` runs on `v*` tag push. Re-runs the
  validator, confirms the tag matches `plugin.json` version, extracts the
  matching CHANGELOG section, and creates a GitHub Release.
- `scripts/validate_plugin.py` — local equivalent of the CI validator. Run before
  pushing if you want to catch issues without waiting on CI.
- Native Codex plugin manifest at `.codex-plugin/plugin.json`, pointing to the
  shared `skills/` tree and exposing `$mpi-*` starter prompts.
- `scripts/register_codex_plugin.py` registers a local checkout in a Codex
  marketplace using Python 3.8+ standard-library APIs.

### Changed

- `mpi-continue`, `mpi-execute-parallel`, `mpi-handoff`, `mpi-end-session`, and
  `mpi-cleanup` now reference the shared `.agents/mpi-kanban/state/` lifecycle
  model.
- Codex local registration now rejects plugin paths outside the marketplace root
  instead of writing a marketplace entry Codex will skip.
- `update_live.py` now mirrors the plugin to `~/plugins/mpi-kanban`, registers
  that home-local path, and runs `codex plugin add` so Codex installs the
  current local plugin build.
- README now explains the multi-agent coordination workflow in user-facing
  terms: roles, file claims, pending state, integration, and display-only tags.
- README now documents that local Codex plugin paths must resolve under the home
  directory so the generated marketplace path starts with `./`, and that users
  must run `codex plugin add mpi-kanban@mad-pony-interactive` after registration.
- AGENTS and CLAUDE project instructions now describe the current dual Claude
  cache and Codex install behavior of `update_live.py`.
- Codex direct invocation docs and starter prompts now use the actual
  plugin-prefixed skill names, such as `$mpi-kanban:mpi-continue`.
- Shared coordination docs now distinguish active write claims from pending file
  provenance, and separate file ownership from commit ownership.
- Skill descriptions and docs now distinguish Claude Code slash commands from
  Codex `$mpi-*` skill invocation.

## [0.4.1] - 2026-05-13

### Changed

- Marketplace renamed from `mpi-local` to `mad-pony-interactive` so future
  MadPonyInteractive plugins can live under the same marketplace.
- README rewritten to lead with the public GitHub install path
  (`/plugin marketplace add MadPonyInteractive/mpi-kanban`) instead of local
  directory install.
- `update_live.py` now reads the destination version from `plugin.json` rather
  than hardcoding `0.2.0`, so the cache directory always matches the declared
  plugin version.

### Documented

- VS Code extension fork (`MadPonyInteractive.mpi-kanban`) and its publish
  sequence relative to this plugin.

## [0.4.0] - earlier

### Changed

- Workflow skills redesigned. `mpi-write-plan` split into `mpi-create-plan` and
  `mpi-create-large-plan`. `mpi-execute-next` split into `mpi-execute-parallel`
  and `mpi-continue`. New skill `mpi-cleanup` added for workflow artifact
  garbage collection.

[Unreleased]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.11.1...HEAD
[1.11.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.11.0...v1.11.1
[1.11.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.10.2...v1.11.0
[1.10.2]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.10.1...v1.10.2
[1.10.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.10.0...v1.10.1
[1.10.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.9.1...v1.10.0
[1.9.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.9.0...v1.9.1
[1.9.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.8.0...v1.9.0
[1.8.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.7.1...v1.8.0
[1.7.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.7.0...v1.7.1
[1.7.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.6.2...v1.7.0
[1.6.2]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.6.1...v1.6.2
[1.6.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.4.2...v1.5.0
[1.4.2]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.3.1...v1.4.0
[1.3.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.1.1...v1.2.0
[1.1.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.10.0...v1.0.0
[0.10.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.8.5...v0.9.0
[0.8.5]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.8.4...v0.8.5
[0.8.4]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.8.3...v0.8.4
[0.8.3]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/MadPonyInteractive/mpi-kanban/compare/v0.7.2...v0.8.0
[0.7.2]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.7.2
[0.7.1]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.7.1
[0.7.0]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.7.0
[0.6.1]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.6.1
[0.6.0]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.6.0
[0.5.1]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.5.1
[0.5.0]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.5.0
[0.4.3]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.4.3
[0.4.2]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.4.2
[0.4.1]: https://github.com/MadPonyInteractive/mpi-kanban/releases/tag/v0.4.1
