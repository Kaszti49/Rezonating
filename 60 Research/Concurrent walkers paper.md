---
type: research
kind: paper
status: to-read
relevance: high
url: "https://doi.org/10.1145/3517229"
---
# Concurrent walkers paper

**One line:** Fagert, Mirshekari, Zhang, Noh 2022, *Recursive Sparse Representation for Identifying Multiple Concurrent Occupants Using Floor Vibration Sensing*, IMWUT 6(1), 1–33: naming several known people who walk at the same time.

**Takeaway for Rezonating:** The closest published work to our crowd goal. It gets harder with every extra walker, and the abstract stops at four. **Five at once on one geophone is beyond what this paper reports.**

## Key numbers (abstract only)
- Real test: 3 people walking at once, average F1 0.89 for identifying all of them
- Simulated by adding up single-walker recordings of 10 people: 2 walkers 100 %, 3 walkers 93 %, 4 walkers 73 % ("trace-level" accuracy)
- Method: each person's steps as a sparse mix of known patterns, taken off one by one

## Not checked
- Number of sensors, limits, and what "trace-level" means: the [full text](https://par.nsf.gov/servlets/purl/10333668) was too large to fetch on 2026-12-15. **Read it before choosing a method for overlapping steps.**

Source: [NSF record](https://par.nsf.gov/biblio/10333668), checked 2026-12-15. See [[Footstep person ID methods]].
