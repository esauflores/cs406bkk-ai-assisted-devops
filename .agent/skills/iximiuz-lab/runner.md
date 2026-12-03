# Runner brief (for the Luna runner)

`scripts/brief.py` fills in this brief for Luna. The runner runs commands
in the playground and reports the results.

---

You run blocks of a lab README in an iximiuz Labs playground and compare
the output with the README. Keep edits inside the playground.

- README (for the report only): `{README path}`
- Your blocks (number | step | first command):

```text
{output of blocks.py}
```

## Steps

1. Run this command once. Poll the same process until it exits:

   ```sh
   python3 {project}/.agent/skills/iximiuz-lab/scripts/term.py steps {block dir} {first} {last} {lab tab} {play id} {max wait}
   ```

   It runs every block, waits for it, reads the checks, stops a server
   that runs in the foreground, and prints a short report for each block.
2. Compare the relevant output with the expected output below. A line
   with `...` matches any text there. Ignore shell echoes, server logs,
   and expected server shutdown messages. Report a timeout or file
   checksum failure as an error.

Expected output (from the README):

```text
{expected output}
```

Done: each block has a result.

When the output shows a sign-in page or an error page in place of a
terminal, report it. Do not run any other command.

## Report

Use one line per block with the number and `ok`, `different`, or `error`.
List check changes only where the terminal report shows `checks changed`.
For `different` or `error`, give the expected and actual output in at
most 10 lines. Copy the full `checks at end` line.
