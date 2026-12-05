# task-board-ops/findings - what has been learned, and who reads it

A handoff is written fresh by each session and replaced by the next; a plan's
`## Current State` is overwritten after every step. Neither can carry what
session A learned to session C. Findings files can: they are only added to.

Measured on a real board before they existed (719 handoffs, 2026-12-05): only
17% of the decisions and constraints in one handoff were still in the next, and
68 lessons across 20 cards dropped out for three or more handoffs and were then
written again by a session that had to learn them a second time.

---

## Two sorts of subject

**Research is filed by subject, not by card.** A subject is a folder in the
project's research tree, and there are two sorts:

```text
flows/lipsync                       the job's own folder: this flow, this model
techniques/ksampler-windowing       our KSampler that windows the upscale phase
techniques/forced-window-cuts       generate 2 s at a time when a run eats system RAM
techniques/reference-pruning        dropping reference images a step does not need
techniques/references/turntables    turntable renders used as references
```

- **The job's own folder** holds what is true of that flow or model only.
  Whoever works on the flow reads it.
- **A technique** is a mechanism or component more than one job uses. Name it
  for what it IS, so an agent about to work on windowing sees it in the map.
  Two neighbours get two subjects and a description each that tells them apart.

**What is true of a technique is filed under the technique**, never left
inside one flow's folder. The same technique turns up under several flows, and
a finding filed under one of them reaches none of the others. A session
documents both: its flow, and every technique it learned something about.

| File | Holds | Read by |
|---|---|---|
| `<research_root>/<subject>/findings.md` | what is known about one flow, model, or technique | every card that lists the subject |
| `.agents/mpi-kanban/tasks/<id>/research/findings.md` | the card's own findings, and under `## Subjects` the subjects it draws on | every session on that card |

`<research_root>` is `docs/research` unless the frontmatter of
`.agents/mpi-kanban/project-profile.md` carries `research_root: <folder>`. A
subject is a folder path under it, up to three levels deep.

## The map

```text
python "${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/scripts/task_ops.py" subjects
```

prints one line per subject: its path, its one-line description, and how many
findings it holds. It is built from the files, so it cannot go stale. This is
how an agent recognises its own work: read the map against the step, open the
subjects that match, and see what was tried, what worked, what failed, and what
is still inconclusive - before trying anything.

## Shape

```markdown
# techniques/ksampler-windowing findings

> our KSampler that windows the upscale phase

What every card working on this subject has learned. ...

## Holds

- 2026-12-02 16-frame overlap removes the seam at 1080p - bench row 12, commit 4f2169d (MPI-42)

## Ruled out

- 2026-12-02 blending latents across the seam: ghosts on fast motion - bench row 9 (MPI-57)
- ~~2026-11-13 the seam score can judge a join (MPI-42)~~ - 2026-11-14 it reads ~0 for every clip

## Inconclusive

- 2026-12-04 8 vs 16 overlap on slow pans: no visible difference on 2 clips; needs a fast-motion clip (MPI-42)

## Decided

- 2026-12-03 window only the upscale pass, never the base pass - the user, 2026-12-03 (MPI-42)
- ~~2026-11-20 window both passes (MPI-40)~~ - 2026-12-01 reversed: base pass runs whole

## Traps

- 2026-11-12 the system Python has no cv2; use the engine's own python.exe (MPI-42)
```

The `> ` line under the title is the description the map prints. A card's file
has the same five headings, plus `## Subjects` first: one `- <subject>` line
per subject the card draws on.

| Heading | `finding` kind | Holds a line when |
|---|---|---|
| `## Holds` | `holds` | it was tried and worked, or was proved true |
| `## Ruled out` | `ruled-out` | it was tried and failed |
| `## Inconclusive` | `inconclusive` | it was tried and gave no clear answer; say what would settle it |
| `## Decided` | `decided` | the user made a call: what, in their words, and the date |
| `## Traps` | `trap` | a tool, path, or environment quirk cost time |

## Writing

```text
python "${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/scripts/task_ops.py" finding <id> holds|ruled-out|inconclusive|decided|trap "<what - why - where the evidence is>" [--subject <subject> [--other] [--new "<what it is>"]]
python "${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/scripts/task_ops.py" subject <id> <subject> [--new "<what it is>"]
```

- **`--subject` is the usual case.** A line about a technique goes under the
  technique; a line only about this flow or model goes under the job's own
  folder. The line is signed with the card id, the subject is listed on
  the card, and the command prints which other cards read that subject.
- **No `--subject`** keeps the line on the card: its own decisions, a dead end
  in its own design.
- **`--other`** is for a session on job A that learns something about job B.
  The line is filed under B's subject, where B's sessions read it; A's card
  does not start reading B's file.
- **`--new "<one line>"`** starts a subject nobody has yet. The line says what
  it is and what tells it from its neighbours; the map prints it. Without it an
  unknown subject is refused and the map is shown, so a typo or a near-miss
  name cannot fork one technique into two folders.
- **`subject`** lists a subject on a card without writing a finding: do it for
  every technique the card's work touches.
- **`--date YYYY-MM-DD`** is for a line distilled from older notes or an old
  handoff: the day it was learned, not the day it was filed. Without it the
  line is dated from the clock.

The commands create files on first use, date each line from the clock, put it
under the right heading, refuse to write the same text twice, and lock the file
while writing, because several sessions on one subject is the normal case. A
file another program holds for a moment (a scanner, a peer's `git add`) is
waited out; `findings.md.lock` and `findings.md.new` are the write in progress.
Editing a file by hand is fine; it is plain Markdown.

- **One line per finding.** What, why, and where the evidence is: a run id, a
  log row, a commit, a file. The evidence stays where it is; this file points.
- **Write it when it happens**, not at the end. `mpi-continue` records one
  line per attempt before it prints its gate block, a failed attempt included.
  `mpi-handoff` only tops up what is missing.
- **Strike, do not delete.** A line that stops being true becomes
  `~~old line~~ - <date> <why>`. The next session needs to know it WAS believed.
- **A changed mind is two lines.** Strike the old `## Decided` line with the
  date it was reversed and add the new one. Work built on the old call is then
  visibly stale instead of quietly defended by the next session.
- **An inconclusive line gets settled.** When a later run answers it, strike it
  and add the `holds` or `ruled-out` line.
- **Not progress.** "Phase 2 done" belongs in the plan. A finding is something
  a later session would otherwise have to work out again.

## Reading

```text
python "${CLAUDE_PLUGIN_ROOT}/skills/mpi-lib/scripts/task_ops.py" findings <id>
```

prints the card's file and every subject file it lists, whole, then the count,
then the map of every other subject. `mpi-continue` runs it at Start, before
the brief, and the brief's `Known:` line says how many findings were read, from
where, and which one shapes the step. Never read a tail only: the oldest line
is as likely to save a day as the newest. An approach under `## Ruled out` is
not tried again unless the brief says what is different this time.

A session reads at Start. A line written to a subject while another session is
mid-work reaches that session at its next Start, not sooner; when it cannot
wait, send an `mpi-message` as well.

## Size

Past 150 lines `task_ops.py finding` says so. Merge lines that say one thing,
and move run-by-run detail into the subject's other docs, leaving a pointer.
A file has to stay short enough to be read whole on every pickup. A subject
that keeps growing is two subjects.

## After the card

A subject file lives in the project's own tree and outlasts every card. A
card's own file lives in the card's folder, which can be archived or deleted:
`mpi-end-session` re-files each card-only finding another job could use under
its subject. A handoff never does that: it is a commit and a file write.

## The check

`validate_board.py` fails an `open` handoff whose card has a findings file that
its `context.files_to_read_first` does not name; `--fix` puts the path first.
