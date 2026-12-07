---
type: proposal
id: P-004
status: applied
target: .claude/hooks/session_start.py
date: 2026-12-07
applied: 2026-12-07
flags: [F-261126-26b1]
---
# P-004 Session start warns about a stale Lab UI

**Evidence:** F-261126-26b1. Kaszti: "What you started is not the most recent web". I ran `rzlab serve` with a UI build older than the last pull (no Home dashboard). The static build is not in git, so every pull on any machine can leave it behind. The Handoff has carried "After any pull: `rzlab build-ui`" as a watch-out since 2026-11-26. A watch-out is something I have to remember; a check isn't.

**Change:** the SessionStart hook compares the newest file in `tools/lab/src/rezonating_lab/static/` with the last commit touching `tools/lab/web/`. If the build is older (or missing), it adds one line: "Lab UI build is older than the last tools/lab/web commit (<date>): run `rzlab build-ui` (or the launcher's setup) before serving the Lab."

```diff
--- a/.claude/hooks/session_start.py
+++ b/.claude/hooks/session_start.py
@@ def git_summary() -> str:
+def lab_ui_note() -> str | None:
+    """One line when the Lab's static UI build is missing or older than the last tools/lab/web commit."""
+    static = rzlib.ROOT / "tools" / "lab" / "src" / "rezonating_lab" / "static"
+    rc, out = rzlib.git(["log", "-1", "--format=%ct %cs", "--", "tools/lab/web"])
+    if rc != 0 or not out.strip():
+        return None
+    ts, day = out.split()
+    files = [p for p in static.rglob("*") if p.is_file()] if static.is_dir() else []
+    if not files:
+        return "Lab UI is not built here: run `rzlab build-ui` (or the launcher's setup) before serving the Lab."
+    if max(p.stat().st_mtime for p in files) < int(ts):
+        return (f"Lab UI build is older than the last tools/lab/web commit ({day}): run `rzlab build-ui` "
+                "(or the launcher's setup) before serving the Lab.")
+    return None
@@ def main() -> int:
     lines.append(git_summary())
+    ui = lab_ui_note()
+    if ui:
+        lines.append(ui)
```

**Check:** a test in `.claude/tests/test_agent_system.py`: in the sandbox repo, commit a file under `tools/lab/web/`, give the static build an older mtime, and expect the line; touch the build newer and expect no line. Then run the hook on pc-10 by hand.

**Risk:** a `git log` call adds a few milliseconds to session start. A fresh checkout's build gets the checkout's mtime and may look newer than it is: a missed warning, never a false one in the other direction. **Rollback:** remove the function and its two call lines.
