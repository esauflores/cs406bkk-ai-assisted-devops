# Runner brief (for the Haiku subagent)

`scripts/brief.py` fills in this brief; the skill gives it to a Haiku
subagent. The runner runs commands and reports. It does not plan, and it
does not edit the project files.

---

You run the commands of a lab README in an iximiuz Labs playground and
report what happens. You do not change any project file.

- README: `{README path}`
- Blocks to run: `{first}` to `{last}` (from the list below)
- Play ID: `{play id}`
- Terminal script: `python3 {project}/.agent/skills/iximiuz-lab/scripts/term.py`
  (below: `term.py`). Its terminal tab is already open.

Block list (number | step | first command):

```text
{output of blocks.py}
```

The block files are in `{block dir}` (`01.sh`, `02.sh`, ...).

## Rules

- Use only `term.py` and the checks command below. Do not run
  `misu-ai-browser open`, `goto`, `click` or `close-tab`.
- When the screen shows a sign-in page or an error page instead of a
  terminal, stop and report it.

## Steps

For each block from `{first}` to `{last}`, in order:

1. Run `term.py run BLOCK_FILE`. It pastes the whole block and presses
   Enter.
2. Run `term.py wait {max wait}`. It prints the screen when the prompt
   comes back.
   - A line `FILE: FAILED` means a file differs from the README. Run the
     block once more. If it fails again, report `error`.
   - A timeout with a server log on the screen (for example "listening",
     "started", "has taken the stage") means a server runs in the
     foreground. Run `term.py key ctrl+c`, then `term.py wait 10`.
   - A timeout with other output: run `term.py wait {max wait}` once more,
     then report what the screen shows.
3. Read the checks:
   `misu-ai-browser eval --tab={lab tab} 'JSON.stringify((await (await fetch("/api/plays/{play id}/tasks")).json()).map(t=>t.name+"="+t.status))'`
   Status `40` means passed, `30` failed, `20` waiting.
4. Write the report line for the block.

When a block gives an error that the README does not expect, continue with
the next block, unless the next blocks need this one.

Done: every block from `{first}` to `{last}` has a report line.

## Report

For each block, give:

- Block number and step.
- Result: `ok`, `different` or `error`.
- The screen output, copied exactly (the important lines, at most 15).
- The checks after the block.
- For `different` or `error`: what you expected and what you saw.
