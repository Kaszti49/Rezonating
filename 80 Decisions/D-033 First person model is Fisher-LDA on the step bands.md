---
type: decision
id: D-033
status: accepted
date: 2026-12-14
decided_by:
  - kaszti
  - viktor
tier: 1
supersedes:
---
# D-033 First person model is Fisher-LDA on the step bands

**Decision:** The first `footstep-id` person model is a **linear Fisher discriminant (LDA)** over each step's fingerprint. The steps of a walk vote, and a walk below the confidence threshold is `unknown` (D-029). It lives in `rezonating_ml.footprint`; the Lab shows it live on the Locate page.

- **Step fingerprint:** `footstep_v2` (D-028) of each channel's step window (anchored as in D-031), bands 0–39 averaged over the two channels. 40 numbers, free of the step's loudness.
- **Model:** standardise each band (enrolment mean and standard deviation), then LDA with Ledoit-Wolf shrinkage, one class per enrolled walker (pseudonyms). Per step: class probabilities from the linear scores (a logistic for two walkers, a softmax for more). That is 40 multiply-adds per walker on the node.
- **Walk:** `walk.vote_walk` on the step probabilities. Confidence below the threshold → `unknown`. The threshold is `walk.fit_unknown_threshold` (keep 0.9) on held-out walk confidences: leave one recording out within the enrolment day, never the strangers.
- **Enrolment:** `python -m rezonating_ml.footprint enrol` reads the `walk` labels (person, pace) of the `walk-pass-v2` recordings under a data root. Folders starting with `_` and `bad` labels are skipped. It writes `footprint.json` (the person model) and `pace.json` (D-032) to the Lab's state folder. Pseudonyms only; names stay in a list kept on each machine.
- **Live check:** the Locate page shows who is walking, with the confidence and the pace. A check mode keeps score while a person says who is walking: right, unknown and wrong per walk, by walker and pace. Every scored walk goes to `footprint_check.jsonl` next to the model.

**Why:** In [[EXP-007 Day-1 footprint on our floor]] (leave-one-round-out, one day) the linear models matched or beat the RBF SVM on our floor: LDA 88 % and logistic regression 91 % of walks, against 86 % for the SVM. A linear model is tiny on the ESP32-S3: an SVM keeps hundreds of support vectors. Fisher's criterion is also Stanford's transform, which shrinks one person's spread against the gap between people ([[Footstep person ID methods]]). The landing-shape features added nothing, so the fingerprint is the shared `footstep_v2` with no new feature code. A live check on the page lets the team see the claim hold or fail on their own feet, walk by walk.

**What it does not settle:** rejecting strangers. With two people, the one-walker proxy worked only one way (EXP-007), and socks fell to chance when held out. The D-029 targets are judged on day 2 and on real strangers. A Dirichlet-process or per-walker template model stays open for that.

**Rejected alternatives:**
- **RBF SVM:** no better on our floor, and too large for the node.
- **Logistic regression:** as good (91 %). LDA is kept because its shrinkage comes from the data and it is Stanford's step; both are linear on the node.
- **Footstep_v2 plus landing shape** (rise, decay, double impact): no gain (90 % against 88 %), and new feature code in two languages.
- **Per-walker distance templates for `unknown`:** failed one way in the proxy (AUC 0.34).

**Affects:** `ml/src/rezonating_ml/footprint.py` (new, Tier 1) and `footprint_v1.json`, `packs/footstep-id/pack.json` (`model` later: the JSON weights instead of `model.tflite`), the Lab's Locate page and WEB_API.md section 15, [[footstep-id]] (method), firmware (twin later). Flip `status` to `accepted` and fill `decided_by` in Obsidian.
