---
type: proposal
id: P-006
status: applied
target: .claude/skills/ml-training/SKILL.md
date: 2026-12-25
applied: 2026-12-25
flags: [F-261214-63e8, F-261214-323b, F-261214-87d1]
---
# P-006 Rules for guiding a live recording

**Evidence:** three corrections from Kaszti in one recording session (2026-12-14, all med). I started `office_lab_03` on "lets re record it now" although Kaszti had said there would be an explicit "go" (F-261214-323b). I started the R7 retake on "retake r7. delete the previous. go" after the delete had failed (F-261214-87d1). I wrote "the countdown never started" while the recording was running (F-261214-63e8). One cause: no playbook says how to guide a live recording. The session was logged under `research`, which says nothing about it. The rule for "go" is only in the [[Handoff]], which is rewritten every session.

**Change:** a short section in the `ml-training` playbook, next to the recording rules from [[P-003 Record before a real-floor test]], and the playbook's description names live recordings so that it gets loaded.

```diff
--- a/.claude/skills/ml-training/SKILL.md
+++ b/.claude/skills/ml-training/SKILL.md
@@ -1,6 +1,6 @@
 ---
 name: ml-training
-description: Playbook for ml/, tools/ and data/ manifests (Python signal processing, dataset loaders, segmentation, features shared with firmware, test vectors, training, evaluation, export, experiment logging). Load before writing Python in ml/ or tools/, designing an experiment, or reporting a model result.
+description: Playbook for ml/, tools/ and data/ manifests (Python signal processing, dataset loaders, segmentation, features shared with firmware, test vectors, training, evaluation, export, experiment logging). Load before writing Python in ml/ or tools/, designing an experiment, guiding a live recording on the rig, or reporting a model result.
 ---
 
 # Playbook: ML and tools
@@ -35,6 +35,12 @@
   spot, shoes, floor and order as labels (protocol `locate-spots-v1` for sides), and write the order in the
   experiment note. The Lab's 10-minute ring buffer is not a record. No labels → no accuracy figure.
 
+## Guiding a live recording
+- **Start only on a fresh, literal "go".** "Let's record it now" is not a go: ask. If any step before the start
+  fails (a delete, the gain, the form), report it and wait for a new "go", even if the message already had one.
+- **Before the start,** say what the walker must do and what must have focus (for a timed silence: the Record page).
+- **While it runs,** lead with what is happening ("recording, 20 s in"), then what is missing.
+
 ## Splits (the most common way to fool yourself)
 - Person identification: split **by session or day**, never by window from the same walk.
 - Report the split explicitly: train people/sessions, test people/sessions.
```

**Check:** the frontmatter tests pass in a scratch copy (2026-12-25). The real check is day 2 of the recordings: every start follows a fresh "go", and the next retro finds no new correction about starting or reporting a recording. A hook can't check this, because it can't judge what a person meant.

**Risk:** one extra message when a "go" was meant but not written. **Rollback:** remove the section and the added words in the description.
