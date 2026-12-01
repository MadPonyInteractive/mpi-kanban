#!/usr/bin/env python3
"""PreToolUse guard: refuse the shell forms that fail silently on Windows.

838 `Command Failed` events in the measured data, a large share of them this
class. Both forms are *quoting* failures, not logic failures, which is why they
are so expensive: the command parses, runs, exits 0, and does the wrong thing.

What it blocks:

1. **Heredocs** (`cmd <<EOF` ... `EOF`). Git Bash on Windows mangles quoting in
   a heredoc and HALVES backslashes even inside a quoted delimiter, so a regex
   or a Windows path arrives silently altered. Code written that way parses
   cleanly and never fires.
2. **Backslash-newline line continuations.** The same halving, plus the shell
   and the tool layer disagree about where the command ends.
3. **PowerShell EXPANDABLE here-strings** (`@"` ... `"@`). PowerShell's escape
   character is the backtick, and both `$` and backtick expand inside `@"`, so
   a commit message or a regex arrives altered and the command still exits 0.
   This is the PowerShell shape of the same failure as 1 and 2; the guard
   started seeing it when the matcher was widened to the `PowerShell` tool.
4. **`find` on `/` or a bare drive root** (`/`, `/c`, `C:/`, `C:\\`, and their
   `/*` globs). Git Bash mounts every drive under `/`, so the walk covers the
   whole machine, and when the tool call times out the `find` is orphaned and
   keeps running for hours. On 2026-11-14 and again on 2026-11-30 one held 1.44
   million handles by midnight and broke File Explorer's drag-and-drop. This
   one is not a quoting failure, and it applies to single-line commands too.

What it deliberately allows:

  * any single-line command, including one containing `<<`
  * `<<<` herestrings
  * a multi-line SINGLE-QUOTED `python -c '...'`, which is the sanctioned form
  * PowerShell LITERAL here-strings (`@'` ... `'@`), where nothing expands --
    the same sanctioned form as a single-quoted `python -c`
  * every command in a project with no `board.json`
  * `find .`, `find <repo path>`, `find /tmp`, `find /c/AI/...` -- any start
    point below a drive root -- and `find /` as words inside quoted text such
    as a commit message, where `find` is not in command position
  * `find / -maxdepth 0` or `1`: it reads the root's own entries at most and
    cannot walk (`find / -maxdepth 0 >/dev/null` is a common agent idiom)

Detection is deliberately narrow. A heredoc opener is only recognised when the
delimiter ends its line AND the command spans lines -- a real heredoc always
does both. That is what keeps `grep 'cout << x'` and `python -c 'print(a << 2)'`
out of the blast radius.

Exit 2 blocks the call and returns the stderr text to the agent.

Run self-check:  python guard-shell.py --selftest
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _mpi  # noqa: E402

# `<<` (never `<<<`), optional `-`, an optionally quoted word, then end of line.
HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[ \t]*$", re.M)
CONTINUATION = re.compile(r"\\[ \t]*\r?\n")
# PowerShell expandable here-string opener: `@"` ending its line, with the `@`
# not glued to a word or a quote -- that lookbehind is what keeps `echo "a@"`
# out of the blast radius. Detection still requires the `"@` closer below, the
# same "a real one always does both" narrowing the heredoc rule uses.
PS_HERESTRING_OPEN = re.compile(r"(?<![\w\"'])@\"[ \t]*\r?$", re.M)
PS_HERESTRING_CLOSE = re.compile(r"^[ \t]*\"@", re.M)

# Characters that end one command and put the next word in command position.
# Backtick and `(` cover command substitution, `&` also PowerShell's call
# operator (`& 'C:\...\find.exe' /`).
BOUNDARY = set(";&|()\n`")
# A shell flag whose next argument is itself a command line (`bash -c '...'`).
RUNS_NEXT = {"-c", "-lc", "-command"}
FIND_NAMES = {"find", "find.exe"}
# After `\` -> `/` and collapsing `//`: `/`, `/c`, `/c/`, `C:/`, and `/*` globs.
DRIVE_ROOT = re.compile(r"/\*?|/[a-z](?:/\*?)?|[a-z]:/\*?", re.I)

HEREDOC_MSG = """BLOCKED: this command opens a heredoc (`<<{delim}`).

Git Bash on Windows mangles quoting inside a heredoc and halves backslashes even
with a quoted delimiter. The command still exits 0, so the damage is invisible:
a regex arrives matching nothing, a Windows path arrives broken.

Do this instead:
  * write the file with the Write tool and run it by path:
        python C:/.../scratchpad/edit.py
  * or pass it inline, SINGLE-quoted, on one logical line:
        python -c 'import re; ...'

Never rebuild the heredoc with different quoting -- the halving is in the shell,
not in your quoting."""

CONTINUATION_MSG = """BLOCKED: this command uses a backslash-newline continuation.

Backslashes are halved across the line break on this platform, so the flag or
path after the break is not the one you wrote.

Do this instead:
  * put the whole command on one line
  * or write a script with the Write tool and run it by path

One command per call, so a failure is attributable to it."""

PS_HERESTRING_MSG = """BLOCKED: this command opens an EXPANDABLE PowerShell here-string (`@"`).

PowerShell expands `$name` and the backtick escape inside `@"` ... `"@`, so a
commit message, a regex or a Windows path arrives altered -- and the command
still exits 0, which is why the damage is invisible.

Do this instead:
  * make it LITERAL -- `@'` ... `'@` expands nothing and is allowed here
  * or write the file with the Write tool and run it by path
  * for a commit message: write it to a file and `git commit -F <file>`

The closing delimiter must sit at column 0 with nothing before it, in either
form."""

FIND_ROOT_MSG = """BLOCKED: this command runs `find` on `{root}`, a whole drive.

In Git Bash `/` mounts every drive (C:, D:, ...), so this walks the entire
machine. When the tool call times out, the `find` is NOT killed: it stays
orphaned for hours, leaking handles until File Explorer breaks. On 2026-11-30
one held 1.44 million handles and froze drag-and-drop; 2026-11-14 the same.

Do this instead:
  * the Glob tool, e.g. pattern `**/gpu_lease.py` with a `path` you know
  * or `find` from a repo-relative path:   find . -name x
  * outside the repo, name the folder:     find ~/.claude/plugins -name x
  * to see what a drive holds:             ls /c   (never a recursive walk)"""


def _words(command):
    """The shell words of `command`, with None at each command boundary.

    Quotes are removed. A backslash stays literal, so a Windows path keeps it,
    except before a boundary character, which it escapes as Bash does: the
    `\\(` of a find expression is the word `(`, not a boundary.
    """
    out, word, quote, i = [], None, None, 0
    while i < len(command):
        ch = command[i]
        if quote:
            if ch == quote:
                quote = None
            elif ch == "\\" and quote == '"' and command[i + 1:i + 2] in ('"', "\\"):
                word += command[i + 1]  # Bash's `\"` and `\\` inside "..."
                i += 1
            else:
                word += ch
        elif ch in "'\"":
            quote, word = ch, word or ""
        elif ch == "\\" and command[i + 1:i + 2] in BOUNDARY - {"\n", ""}:
            word = (word or "") + command[i + 1]
            i += 1
        elif ch in BOUNDARY or ch.isspace():
            if word is not None:
                out.append(word)
                word = None
            if ch in BOUNDARY:
                out.append(None)
        else:
            word = (word or "") + ch
        i += 1
    if word is not None:
        out.append(word)
    return out


def _start_points(args):
    """`find`'s start points: the words after its leading options, before the
    expression (the first word opening with `-`, `(` or `!`)."""
    points, i = [], 0
    while i < len(args) and args[i] is not None:
        arg = args[i]
        if arg in ("-H", "-L", "-P") or re.fullmatch(r"-O\d", arg):
            i += 1
        elif arg == "-D":
            i += 2
        elif arg[:1] in ("-", "(", "!"):
            break
        else:
            points.append(arg)
            i += 1
    return points


def find_drive_root(command):
    """The drive-root start point a `find` in `command` would walk, or None."""
    words = _words(command)
    at_command = True
    for i, word in enumerate(words):
        if word is None:
            at_command = True
            continue
        nxt = words[i + 1] if i + 1 < len(words) else None
        # A command line inside a word: `bash -c '...'`, or a substitution
        # inside double quotes, `"$(find / ...)"`.
        inner = nxt if word.lower() in RUNS_NEXT else None
        if inner is None and ("$(" in word or "`" in word):
            inner = re.split(r"\$\(|`", word, maxsplit=1)[1]
        hit = find_drive_root(inner) if inner else None
        if hit:
            return hit
        if at_command and re.split(r"[/\\]", word)[-1].lower() in FIND_NAMES:
            args = words[i + 1:]
            args = args[:args.index(None)] if None in args else args
            if any(a == "-maxdepth" and b in ("0", "1") for a, b in zip(args, args[1:])):
                continue  # reads the root's own entries at most -- it cannot walk
            for point in _start_points(args):
                if DRIVE_ROOT.fullmatch(re.sub(r"/+", "/", point.replace("\\", "/"))):
                    return point
        at_command = False
    return None


def decide(command):
    """Return a block reason for a shell command, or None to allow."""
    if not isinstance(command, str):
        return None
    root = find_drive_root(command)
    if root:
        return FIND_ROOT_MSG.format(root=root)
    if "\n" not in command:
        return None  # a single-line command can be none of the quoting forms
    if CONTINUATION.search(command):
        return CONTINUATION_MSG
    opener = HEREDOC.search(command)
    if opener:
        return HEREDOC_MSG.format(delim=opener.group(2))
    start = PS_HERESTRING_OPEN.search(command)
    if start and PS_HERESTRING_CLOSE.search(command, start.end()):
        return PS_HERESTRING_MSG
    return None


def main():
    data = _mpi.payload()
    if not data:
        sys.exit(0)
    if not _mpi.adopted(_mpi.project_root(data)):
        sys.exit(0)
    reason = decide((data.get("tool_input") or {}).get("command"))
    if reason:
        _mpi.deny(reason)
    sys.exit(0)


def _selftest():
    assert decide("cat <<EOF\nhello\nEOF")
    assert decide("cat <<'EOF'\nhello\nEOF"), "a quoted delimiter halves too"
    assert decide('cat <<-"EOF"\nhello\nEOF')
    assert decide("python - <<PY\nprint(1)\nPY")
    assert decide("grep -r foo \\\n  --include=*.py .")

    assert decide('git commit -m @"\nsubject `id`\n"@'), "expandable PS here-string"
    assert decide('$m = @"\nline $env:USERNAME\n"@\ngit commit -F -')

    assert decide("git commit -m @'\nsubject `id`\n'@") is None, "literal is allowed"
    assert decide('echo "a@"\necho done') is None, "an @ glued to a word is not an opener"
    assert decide('$x = @"literal"\necho done') is None, "opener must end its line"
    assert decide('echo @"\nno closer here') is None, "an opener alone is not one"

    assert decide("cat <<EOF") is None, "single line cannot be a real heredoc"
    assert decide("git commit -m 'shift << 2'") is None
    assert decide("echo a\npython -c 'print(1 << 3)'") is None, "<< inside code"
    assert decide("grep 'cout << x' src/a.cpp\necho done") is None
    assert decide("python -c 'import re\nprint(re.escape(\"a\\\\b\"))'") is None
    assert decide("cmd <<< 'herestring'") is None
    assert decide("echo one\necho two") is None
    assert decide(None) is None

    # find on a whole drive -- the 2026-11-30 command first.
    for cmd in ("find / -maxdepth 6 -name gpu_lease.py",
                "find / -name x", "find // -name x", "find /* -name x",
                "find /c -name x", "find /d/ -name x", "find /c/* -name x",
                "find C:/ -name x", "find C:\\ -name x", "find 'C:\\' -name x",
                'find "C:\\\\" -name x', "find D:/ -name x",
                "find -L / -name x", "find -O3 -D stat / -name x",
                "find . /c -name x", "cd repo && find / -name x",
                "find / -maxdepth 2 -name x", "find / -maxdepth 0; find /d -name x",
                "ls | find /", "x=$(find / -name y)", "echo `find / -name y`",
                'echo "$(find / -name y)"', 'echo "n=`find /c -name y`"',
                'bash -c "find / -name x"', "bash -lc 'cd /c; find / -name x'",
                "/usr/bin/find / -name x",
                "& 'C:\\Program Files\\Git\\usr\\bin\\find.exe' / -name x",
                "echo one\nfind / -name x"):
        assert decide(cmd) and "whole drive" in decide(cmd), cmd
    for cmd in ("find . -name x", "find -name x", "find",
                "find /tmp -name x", "find /c/AI/Mpi -name x",
                "find C:/AI -name x", "find ~/.claude -name x",
                "find . \\( -name a -o -name b \\) -print",
                "find src ! -path /c -name x",
                "find / -maxdepth 0 >/dev/null; ls scripts",
                "find /c -maxdepth 1 -type d",
                "git commit -m 'block find / in guard-shell'",
                'git commit -m "guard: find / -name x is now blocked"',
                "grep -n 'find /' hooks/guard-shell.py",
                "ls /c", "findstr /s x *.py", "Get-ChildItem C:\\ -Filter x"):
        assert decide(cmd) is None, cmd
    print("guard-shell selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        main()
