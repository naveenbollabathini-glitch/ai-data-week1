# Week 1 — Pipeline-grade Python basics

**Focus:** Write Python the way you'd write a pipeline: structured, logged, re-runnable.

**Deliverable:** A small ingestion script that pulls API data into Parquet, safely re-runnable.

This starter kit gives you a working skeleton. Your job in Week 1 is to run it, understand it, break it, and extend it — not to write everything from a blank page.

> **v2 (21 Dec 2026):** plain `pytest -q` now works too (v1 could fail with `ModuleNotFoundError: No module named 'src'` — fixed by `conftest.py` + `pyproject.toml`), GitHub Codespaces now auto-creates the virtualenv and installs requirements on first open (`.devcontainer/`), and `check_session1.sh` is a one-command safety net if setup stalls. Use this v2 kit for Session 1.

## The five Week 1 tasks

1. Set up a proper project: virtualenv, requirements, src/ layout, .env for secrets
2. Call a REST API with requests: auth, pagination, retries with backoff
3. Read and write JSON and Parquet files; flatten nested JSON into rows
4. Add structured logging and proper error handling — no ad-hoc debug output
5. Make a script idempotent: running it twice produces the same result

Tick each task in your roadmap tracker only when you can explain what the code does and have run it yourself.

## Setup

### Option A — On a laptop you control

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Option B — No suitable laptop yet (GitHub Codespaces)

If your office laptop is restricted, push this folder to a personal GitHub repository, then open it in GitHub Codespaces (Code → Codespaces → Create codespace). This keeps personal learning off your office machine entirely.

Upload **everything inside the unzipped folder** — `src`, `tests`, `data`, `.devcontainer`, `README.md`, `requirements.txt`, `pyproject.toml`, `conftest.py`, `check_session1.sh`, `.env.example`, `.gitignore` — not the zip itself, and not a `.env` or `.venv` folder if one exists.

On first creation, Codespaces uses `.devcontainer/devcontainer.json` to create `.venv`, install the requirements, and copy `.env.example` to `.env` for you. That first creation takes a few minutes; the wait is setup, not study time. In the terminal you then only need:

```bash
source .venv/bin/activate
```

If the auto-setup did not run (no `.venv` folder), run the macOS/Linux commands from Option A instead.

**Stuck at any point?** Run `bash check_session1.sh` — it sets up anything missing, runs the sample twice, verifies the output is identical, and runs the tests. Paste its output in chat and we fix it from there; do not burn the session debugging alone.

## Run it

First, run with bundled sample data (no network, no token needed):

```bash
python -m src.ingest --sample --output data/issues.parquet
```

Run it a second time. The row count and contents should be identical — that is idempotency in action.

Then run it against the live GitHub API:

```bash
python -m src.ingest --owner apache --repo spark --max-pages 3 --output data/issues.parquet
```

GitHub works without a token for small runs, but rate limits are low. To use auth, create a personal access token on GitHub, put it in `.env` as `GITHUB_TOKEN=...`, and re-run.

Run the tests:

```bash
python -m pytest -q
```

(Plain `pytest -q` also works in v2.)

## Your Week 1 sessions

Session 1 sets the pace: how it actually goes decides what fits your week, rather than any fixed hours-per-week assumption.

### Session 1 — Project setup (45-minute taster, or 90 minutes in full)

- Create the virtualenv, install requirements, copy `.env.example` to `.env` (in Codespaces, confirm the auto-setup did this, then activate the venv).
- Run the sample command twice and confirm identical output; run the tests (`2 passed`).
- **45 minutes stops here and counts as Session 1 done.** The full 90 adds: read `src/ingest.py` top to bottom, note every function and what it returns, and write the at-work note below. Decide at the 45-minute mark, not before.
- ✅ Task 1 done when: the sample run produces `data/issues.parquet` (3 rows), the re-run is identical, and the tests pass.

### Session 2 — API calls done properly (90 minutes)
- Run the live GitHub command. Watch the log lines: pages fetched, rows returned.
- Find the retry configuration (`build_session`) and the pagination loop (`fetch_issues`). Explain in your own words why retries use backoff and why pagination stops.
- Exercise: add a log line showing the remaining GitHub rate limit from the response headers (`X-RateLimit-Remaining`).
- ✅ Task 2 done when: you can explain auth, pagination and retries without looking at the code.

### Session 3 — JSON in, Parquet out (90 minutes)
- Open `src/sample_issues.json`. Find the nested `user` object and the `labels` list.
- Trace how `flatten_issues` turns those into flat columns (`author`, `label_names`).
- Exercise: add one more flattened field of your choice (for example `assignee.login` or a label count) and extend the test in `tests/test_ingest.py` to cover it.
- ✅ Task 3 done when: your new field appears in the Parquet output and the tests pass.

### Session 4 — Logging, errors, idempotency (60 minutes)
- Run the script twice with the same input and compare the outputs (the test suite does this too).
- Deliberately break something: use a non-existent repo name, and read the error log. Notice there are no stray `print` calls — everything goes through the logger.
- Exercise: make the script fail fast with a clear log message if `--owner` or `--repo` is empty.
- ✅ Tasks 4 and 5 done when: errors are logged clearly, and two runs produce identical output.

## At work this week

Pick one manual or fragile step in an Azure pipeline and prototype it in Python. Write a short note (no company data, no credentials) describing: what the step does today, how your Python version would work, and how you'd make it idempotent. This note is the seed of your Weeks 1–3 project.

## What "done" looks like

- `data/issues.parquet` produced from live API data
- `python -m pytest -q` passes, including your new test
- Running the script twice gives the same result
- You can explain: virtualenv, .env secrets, retries with backoff, pagination, flattening nested JSON, structured logging, idempotency
- All five Week 1 tasks ticked in your roadmap tracker
