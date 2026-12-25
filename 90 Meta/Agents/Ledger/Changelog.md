---
type: log
---
# Agent system changelog

Append-only. One line per change to agents, skills, rules, hooks or routing, newest at the bottom.
Format: `- YYYY-MM-DD · P-### or "setup" · file · what changed · how to roll back`.

- 2026-10-03 · setup · `.claude/` · Agent system v1: orchestrator in CLAUDE.md, 8 agents, 6 skills, 2 rules, 7 hooks, ledger, evals ([[D-013 Agent system]]) · roll back by reverting the commit "Add agent system"
- 2026-10-13 · Kaszti (chat) · `.claude/agents/*.md`, `CLAUDE.md`, [[Agent system]] · Agents pinned to exact 5.5 model ids. firmware-dev and ml-dev move from Sonnet to **Opus 5.5** (Kaszti: too many mistakes and re-runs on Lab 3 cost more than a stronger model); verifier, deep-engineer and curator `claude-opus-5-5`; researcher and writer `claude-sonnet-5-5`; vault-keeper `claude-haiku-5-5`. Effort and maxTurns unchanged · roll back by setting `model:` back to `sonnet`/`opus`/`haiku` in the agent files and the two tables
- 2026-11-15 · Kaszti (chat) · `.claude/`, `CLAUDE.md`, [[Agent system]] · Agent system v2: the 8 agents, `agent-scopes.json`, `subagent_gate.py`, `agent_report.py` and the evals are removed. One agent with playbooks (new: `firmware`, `research`, `writing`, `verify`, `root-cause`; `ml-training`, `vault-conventions`, `retro`, `wrap-up` reworked). The L0 gate moves to the Stop hook. The retro is triggered by evidence (`ledger.py retro-due`) and stays proposal + approval ([[D-025 One agent with playbooks]]) · roll back by reverting the commit "Replace agents with playbooks"
- 2026-11-24 · P-001 · `ml-training/SKILL.md`, `verify/SKILL.md` · Simplest rule first, held-out data before a claim ([[P-001 Baseline and held-out data before a claim]]) · roll back by removing rule 7 and the added words in verify
- 2026-11-24 · P-002 · `stop_gate.py`, `session_start.py`, `rzlib.py`, tests · The Stop gate also checks uncommitted files touched since the session started (edits through Bash) ([[P-002 Stop gate sees every changed file]]) · roll back by reverting these files
- 2026-11-24 · P-003 · `ml-training/SKILL.md` · A real-floor test is a recording first ([[P-003 Record before a real-floor test]]) · roll back by removing the three lines
- 2026-12-07 · P-004 · `.claude/hooks/session_start.py`, `.claude/tests/test_agent_system.py` · Session start warns when the Lab UI build is missing or older than the last `tools/lab/web` commit ([[P-004 Session start warns about a stale Lab UI]]) · roll back by removing `lab_ui_note` and its call
- 2026-12-07 · P-005 · `CLAUDE.md` · A failed command or tool call: say what failed and why before retrying; the same call failing twice is a stop ([[P-005 Say what failed before retrying]]) · roll back by deleting the three lines under Escalation ladder
- 2026-12-25 · P-006 · `ml-training/SKILL.md` · New section "Guiding a live recording": start only on a fresh, literal "go", instructions before the start, lead with what is happening; the description names live recordings ([[P-006 Rules for guiding a live recording]]) · roll back by removing the section and the added words in the description
- 2026-12-25 · P-007 · `.claude/scripts/ledger.py`, `.claude/tests/test_agent_system.py` · Only open notes make a retro due, and all of them are listed ([[P-007 Resolved notes do not call a retro]]) · roll back by reverting the two files
