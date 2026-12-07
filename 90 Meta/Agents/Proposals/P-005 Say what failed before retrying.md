---
type: proposal
id: P-005
status: applied
target: CLAUDE.md
date: 2026-12-07
applied: 2026-12-07
flags: [F-261129-3435]
---
# P-005 Say what failed before retrying

**Evidence:** F-261129-3435 (med). Kaszti: "you are in a loop reading a file with a permission denied". Two scripts failed before they ran: auto mode refused a `\u` escape, then a relative path broke after the working folder moved. I retried without saying so. The escalation ladder covers failed *gates* and *checks*, not a failed command or tool call. On 2026-12-07 the same situations came up (Git Bash crashed twice, the auto-mode classifier gave no verdict twice, a script stopped on a reformatted line); each was said in the reply before the retry, so the rule matches what worked.

**Change:** one sentence in `CLAUDE.md`, under **Escalation ladder**, before the L0 line:

```diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ **Escalation ladder.** Log each step: `python .claude/scripts/ledger.py add --playbook <p> --kind <k> --summary "…"`.
+- **A command or tool call fails:** say in one line what failed and why before trying again, and change something
+  (an absolute path, a script file instead of a long one-liner). The same call failing twice is a stop: tell the
+  person.
 - **L0 gate** (Stop hook, automatic): …
```

**Check:** replay the flagged case in the next session that hits a failing command: the reply names the failure before the retry, and no identical call runs a third time. The next retro reads the ledger for new "loop" corrections.

**Risk:** none beyond one more line in a long file. **Rollback:** delete the three lines.
