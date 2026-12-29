---
type: project
---
# Workstations

Where we work and what each machine has. The SessionStart hook finds this machine's row by its
name (Windows: `echo %COMPUTERNAME%`), so keep the first column exact.

| Machine | Who | Where | Role | ESP-IDF v6 | Ollama | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| desktop-db0e1qv | Kaszti | home | vault manager; only machine with local models | not yet | to set up | used rarely for project work, and that's an off-day; Lab `.venv` and desktop shortcut since 2026-11-29 |
| pc-10 | Kaszti, Viktor | company | main machine on Monday and Tuesday | v6.0 (`C:\esp\v6.0`) | no | set up 2026-10-05; repo in `Desktop\EP_RezonatingProject\Rezonating`; Python 3.12 per user; build from PowerShell, not Git Bash (idf.py refuses MSYS) |
| ep-laptop | Kaszti | ? | demos and floor tests since 2026-11 | v6.0 (`C:\esp\v6.0`) | no | a real clone since 2026-11-24 (`C:\Users\enterpartner\Rezonating-main`); Python 3.12 for the Lab (`python` on PATH is Espressif's 3.11); Windows symlinks are not allowed (two Lab tests fail) |
| desktop-pesf02l | Kaszti | home | home recordings since 2026-12-29 | v6.0 (`C:\esp\v6.0`) | no | Python 3.12, Lab `.venv`, data root `C:\Users\Dell\Rezonating-recordings`; build from PowerShell with `eim run`; Windows symlinks are not allowed (two Lab tests fail) |
| (Viktor's PC, if used) | Viktor | home | optional | ? | no | add a row when it's used |

## Setting up a machine
1. Git for Windows, Python 3.12 (tick "Add python.exe to PATH"), Node.js LTS, Claude Code.
2. `git clone https://github.com/Kaszti49/Rezonating.git C:\Work\Projects\Enterpartner\Rezonating`, then
   `git submodule update --init` and `git config core.hooksPath .githooks`.
3. `pip install -r tools/requirements.txt ruff`.
4. Firmware machines: ESP-IDF v6.0+ with the ESP-IDF Installation Manager (EIM), with the `mcp` feature.
5. Run `claude` in the repo folder, trust the folder, approve the two MCP servers, then `/doctor`.
6. Obsidian: open the folder as a vault; turn on Templater → "Trigger Templater on new file creation".
7. Add the machine's row above.
