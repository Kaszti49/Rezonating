---
type: research
kind: paper
status: read
relevance: high
url: "https://doi.org/10.1016/j.ymssp.2023.110756"
---
# Open-world person ID paper

**One line:** Dong, Fagert, Noh 2023 (Stanford), *Mech. Syst. Signal Process.* 204, 110756: person ID from footstep floor vibration that also recognises newcomers.

**Takeaway for Rezonating:** The clearest recipe for our hardware: SM-24 geophones, 0–200 Hz, one feature per 5 Hz band per step, a few steps per decision. 95.6 % with 10 known people. One sensor instead of four costs only 5–10 %.

## Key numbers
- 4 SM-24, 2 m apart, amplified 100–1000×, NI DAQ at 25.6 kHz; wooden platform and concrete corridor; 10 people each, 10–15 walks
- Low-pass 200 Hz + adaptive Wiener filter; 90 % of the footstep signal is below 200 Hz
- Trigger: mean amplitude in 0.1 s above 10× the background; walks found as runs of steps
- Features: mean amplitude in each 5 Hz band, 0–200 Hz, per step (not per walk, so speed matters less)
- Where the step lands changes the signal more than who stepped (ball-drop test); a Fisher-criterion linear transform shrinks the within-person spread
- Dirichlet-process mixture model: 95.6 % closed-world, 88.4 % newcomer detection, 92.3 % open-world from 1 known person, about 3 steps per decision; wood 92.9 %, concrete 91.7 %; beats RBF-SVM and weighted k-NN on the same features
- Reducing 4 sensors to 1 costs 5–10 %

## Files
- [[Dong 2023 Open-world person ID MSSP.pdf]] (NSF public-access copy)

See [[Footstep person ID methods]].
