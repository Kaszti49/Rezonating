---
type: research
kind: paper
status: read
relevance: high
url: "https://doi.org/10.1016/j.ymssp.2023.110756"
---
# Footstep person ID methods

**Takeaway for Rezonating:** Person ID from floor vibration works with exactly the hardware we already have. The main published systems (Stanford/CMU: FootprintID, the open-world work, ReVibe) all use **SM-24 geophones**, the same part as ours, and FootprintID sampled at **1000 Hz**, our pack rate. Their amplifiers (100–1000×) were needed for 10-bit and 16-bit converters; our 24-bit ADS131M02 with its programmable gain covers that (inferred). So **starting is software only**. The method in every paper is the same: detect each step → frequency features per step (amplitude in narrow bands from 0 to 200 Hz, plus cadence) → a classifier (SVM, k-NN or a Bayesian model) → combine several steps of one walk → reject when unsure. Two things decide whether it works: **where on the floor the step lands** (it changes the signal more than who stepped) and **walking speed**. Our `footstep_v1` features are coarser than the published ones (6 wide bands up to 400 Hz against 40 bands of 5 Hz up to 200 Hz, no cadence), and nothing combines the steps of a walk yet. The FootprintID dataset (SM-24, 1000 Hz, 10 people) lets us test the whole chain before we record anyone.

## The papers

| Work | Sensors | People, floor | Method | Result |
| --- | --- | --- | --- | --- |
| **FootprintID**, Pan et al. 2017, IMWUT (Stanford/CMU) | SM-24, 10-bit ADC at 1000 Hz | 10 people, concrete hallway | Step = windows with energy above μ + 3σ of the noise; features: step frequency (cadence) and normalised spectrum; only steps from about the same area are compared; SVM, and an iterative transductive SVM when the walking speed was not in the training data; one vote per walk | Up to 96 % when trained on normal-speed walks; uncontrolled walking 67 %, **90 % when the unsure half is rejected as unknown** |
| **Open-world person ID**, Dong, Fagert, Noh 2023, *Mech. Syst. Signal Process.* 204, 110756 (Stanford) | 4 SM-24, 2 m apart, amplified 100–1000×, NI DAQ at 25.6 kHz | 10 people on a wooden platform and 10 in a concrete corridor, 10–15 walks each | Low-pass 200 Hz + adaptive Wiener filter; trigger when the mean amplitude in 0.1 s is above 10× the background; features = **mean amplitude in each 5 Hz band, 0–200 Hz, per step**; a linear transform (Fisher criterion) that shrinks the within-person spread; Dirichlet-process mixture that adds newcomers on the fly | **95.6 % closed-world** (10 known people; beats RBF-SVM and weighted k-NN on the same features); 92.3 % open-world starting from 1 known person, about 3 steps per decision; wood 92.9 %, concrete 91.7 %; **one sensor instead of four costs 5–10 %** |
| Continual person ID, Dong & Noh 2025, arXiv 2502.15632 | 4 SM-24, 25.6 kHz | 20 people, 2 structures | Same features and transform, online learning | About 90 % online, within-person spread reduced by 70 % |
| **ReVibe**, Dong, Zhu, Noh 2022, BuildSys | 4 SM-24 | 11 people (dataset), wood + concrete | Trigger at 3× noise, 10 Hz bands 0–200 Hz, optimal transport to carry a person's model to another floor | F1 0.9 with 4 people across floors |
| Mukhopadhyay, Anchal, Kar 2021, *IEEE IoT J.* 8(17) (IIT Delhi) | Geophone | 8 people, concrete tile, carpet, wood | Features from 7 footsteps; compressed for a low-power node | 93 %, 98 %, 96 % on the three floors (abstract only; classifier not checked) |
| Chakraborty et al. 2025, *Scientific Data* 12, 1617 (IIT Delhi / Roorkee) | **One** geophone | 100 people; wood, carpet, cement; 1.5, 2.5 and 4 m | Dataset paper, 96 h of walking | Baselines not checked (full text behind a login) |

What all of them say:
- **90 % of the footstep signal is below 200 Hz** (Dong 2023). Higher bands carry mostly noise, and concrete damps 100–200 Hz more than wood.
- **Where the step lands matters more than who stepped.** Dong 2023 measured this with ball drops: the spread between landing spots is larger than the spread between one person's steps. FootprintID therefore compares only steps from about the same area. Our Locate side and distance band could pick those steps (inferred).
- **One step is weak, a walk is strong.** Every system votes or accumulates over several steps (3 in Dong 2023, 7 in the IIT Delhi work, a whole walk in FootprintID).
- **Walking speed and shoes shift the features.** FootprintID needed transductive learning for unseen speeds; Stanford's ShoeVibe dataset (9 people, 8 shoe types) studies shoes.
- **An "unknown" answer buys accuracy.** FootprintID went from 67 % to 90 % by refusing half the walks.

## In Japan
- **University of Tokyo** (Prof. Ken Tsuji's team, announced January 2026, Nikkei xTECH): seismometers plus machine learning **count pedestrians** outdoors. It does not identify who is walking. This is the only University of Tokyo work found.
- **Sugimoto, Kim, Nakajima 2018**, *Trans. SICE* 54(6), 533–537: "歩行による床振動特徴を用いた個人識別" (person ID from walking floor-vibration features) on a **wooden floor**. J-STAGE returned errors, so the sensor, method, numbers and affiliation are not checked.
- **NAIST**, Umakoshi et al. 2020 (IPSJ DPS workshop): one piezo sensor, identifying people from the first one to three steps. The PDF's text did not extract cleanly, so its numbers are not checked.

## Open data and code
| What | Content | Licence | Use for us |
| --- | --- | --- | --- |
| [FootprintID dataset](https://zenodo.org/records/4691144) | 10 people × 5 SM-24 × 8 speeds, 1000 Hz, walks of 10–12 per set at 3 amplifier gains, one 216 MB `People.mat` (`People{i}.Sen{j}.S{k}`) | CC BY 4.0 | **First test bed**: same sensor and rate as our pack |
| [ReVibe dataset](https://zenodo.org/records/14575371) | 11 people, wood + concrete, 4 SM-24, `.mat`, 1.4 GB | CC BY 4.0 | Second floor type, cross-floor test |
| GaitVibe (Zenodo 18345014) | 42 people, 4 geophones on a 7 m walkway, MATLAB scripts | CC BY 4.0 | More people |
| ShoeVibe (Zenodo 14575148) | 9 people × 8 shoe types | CC BY 4.0 | Shoe effect |
| [Terra](https://github.com/Mainak1792/Terra) | Starter code of the 2025 *Scientific Data* set: MATLAB event extraction, Python wavelet spectrograms | No licence file | Read only; no classifier inside |

No public repository implements FootprintID or the Stanford method end to end. The methods are fully described, so we write our own in `ml/`.

## What it means for our rig
- **Hardware:** nothing new to start. SM-24 × 2 at 2 kSPS → 1 kSPS. The rig runs at gain 4 (±300 mV); raising the gain for steps 2–4 m away is a setting, not a part (inferred). Later the 4-channel PCB lets geophones sit apart, which Dong 2023 puts at 5–10 % (1 vs 4 sensors).
- **Software we have:** STA/LTA trigger and `footstep_v1` in `rezonating_ml` (synthetic data only so far), a step detector and side/distance in the Lab's Locate page, the `walk-pass-v1` protocol and the Lab's protocol runner.
- **Software we lack:** finer spectral features (5 Hz bands, 0–200 Hz) and cadence, grouping the steps of one walk and voting, an "unknown" reject threshold, and a FootprintID loader. Changing the features is Tier 1 (`ml/` shared code + firmware twin) and needs a decision.

## Sources
One note per source, with its PDF where we have one: [[FootprintID paper]], [[FootprintID dataset]], [[Open-world person ID paper]], [[Continual person ID paper]], [[ReVibe dataset]], [[GaitVibe dataset]], [[ShoeVibe dataset]], [[IIT Delhi footfall person ID paper]], [[Structural vibration gait dataset 2025]], [[SICE 2018 floor vibration person ID paper]], [[NAIST piezo person ID paper]], [[University of Tokyo seismometer pedestrian counting]].

- Dong, Fagert, Noh 2023, MSSP 204, 110756: full text read (NSF public-access copy).
- FootprintID: Pan et al. 2017, IMWUT 1(3) 89, [doi](https://dl.acm.org/doi/10.1145/3130954); read through the SNU MMLab seminar slides (2021) and the dataset page.
- Dong & Noh 2025, [arXiv 2502.15632](https://arxiv.org/abs/2502.15632).
- ReVibe: dataset instructions and BuildSys 2022 paper from the Zenodo record.
- IIT Delhi 2021 and 2025: abstracts on [research.ucc.ie](https://research.ucc.ie/en/publications/person-identification-using-structural-vibrations-via-footfalls-f/) and [Scientific Data](https://www.nature.com/articles/s41597-025-05517-4).
- University of Tokyo: [Nikkei xTECH](https://xtech.nikkei.com/atcl/nxt/column/18/00142/02516/); SICE 2018: [J-STAGE](https://www.jstage.jst.go.jp/article/sicetr/54/6/54_533/_pdf/-char/ja).
- Checked 2026-12-07.
