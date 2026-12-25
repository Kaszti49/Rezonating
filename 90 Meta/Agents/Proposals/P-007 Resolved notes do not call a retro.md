---
type: proposal
id: P-007
status: applied
target: .claude/scripts/ledger.py
date: 2026-12-25
applied: 2026-12-25
flags: [F-261207-2891, F-261215-697a]
---
# P-007 Resolved notes do not call a retro

**Evidence:** the session start on 2026-12-25 said "a person corrected Claude (F-261207-2891, F-261214-63e8, F-261214-323b)". The first one was resolved on 2026-12-07 as "Not a correction (logged as note by mistake)". The list stops at three, so it hid a real correction, F-261214-87d1. F-261215-697a is my own note about a slow script, not a correction by a person. `retro_due` counts every `note` flag, open or resolved, and calls all of them corrections.

**Change:** only open notes trigger a retro, all of them are listed, and the text says "correction or note".

```diff
--- a/.claude/scripts/ledger.py
+++ b/.claude/scripts/ledger.py
@@ -196,10 +196,11 @@
     new = [f for f in flags() if f.get("ts", "") > since]
     if not new:
         return False, "no new flags since the last retro"
-    notes = [f["id"] for f in new if f.get("kind") == "note"]
+    # A resolved note was fixed or logged by mistake: it no longer asks for a retro by itself (P-007).
+    notes = [f["id"] for f in new if f.get("kind") == "note" and f.get("status") == "open"]
     highs = [f["id"] for f in new if f.get("severity") == "high"]
     if notes:
-        return True, f"a person corrected Claude ({', '.join(notes[:3])})"
+        return True, f"{len(notes)} open correction or note flag(s): {', '.join(notes)}"
     if highs:
         return True, f"high-severity flag(s) {', '.join(highs[:3])}"
     if len(new) >= 3:
--- a/.claude/tests/test_agent_system.py
+++ b/.claude/tests/test_agent_system.py
@@ -342,12 +342,23 @@
         self.run_ledger("add", "--playbook", "vault", "--kind", "note", "--summary", "Kaszti corrected the Log line")
         r = self.run_ledger("retro-due")
         self.assertEqual(0, r.returncode)
-        self.assertIn("corrected", r.stdout)
+        self.assertIn("correction", r.stdout)
         _, out, _ = self.sb.hook("session_start", {"source": "startup"})
         self.assertIn("Retro due", out["hookSpecificOutput"]["additionalContext"])
         self.run_ledger("retro-done", "--note", "2026-W46")
         self.assertEqual(1, self.run_ledger("retro-due").returncode)
 
+    def test_resolved_note_does_not_make_a_retro_due(self):  # P-007
+        add = lambda s: self.run_ledger("add", "--playbook", "ml", "--kind", "note", "--summary", s).stdout.strip()  # noqa: E731
+        first = add("logged by mistake")
+        self.run_ledger("resolve", first, "--how", "not a correction")
+        self.assertEqual(1, self.run_ledger("retro-due").returncode)
+        second = add("a real correction")
+        r = self.run_ledger("retro-due")
+        self.assertEqual(0, r.returncode)
+        self.assertIn(second, r.stdout)
+        self.assertNotIn(first, r.stdout)
+
     def test_retro_due_on_three_flags(self):
         for _ in range(3):
             self.run_ledger("add", "--playbook", "ml", "--kind", "review", "--severity", "low", "--summary", "x")
```

**Check:** in a scratch copy on 2026-12-25 all 23 tests pass, one of them new. On the real ledger the new code lists F-261214-63e8, -323b, -87d1 and F-261215-697a, without F-261207-2891.

**Risk:** a real correction that is resolved before a retro no longer triggers one by itself. It still counts towards the "three new flags" and "seven days" rules. **Rollback:** revert the two files.
