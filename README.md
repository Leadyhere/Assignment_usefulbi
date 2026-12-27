# PolicyGuard

Cloud governance demonstration for assignment UBI-EC27-37. The inventory, dates, accounts and policies are fictional. Every approved action is simulated; the application has no cloud write integration.

## Overview and objectives

1. Detect policy violations in a seeded 30-day cloud inventory and show compliance by date, account, team and rule.
2. Explain policies through a local assistant that cites the supplied project policy sections and declines unsupported questions.
3. Investigate violations with a bounded local agent, then let an independent human approver decide on a simulated fix or temporary exception.

An engineer explores and proposes. An approver reviews evidence and decides. A successful data-quality check says a daily input file is usable; it does not mean all resources comply.

## Architecture

The seeded Python generator writes daily Bronze JSON. The pipeline validates each file, loads normalized Silver tables, evaluates twelve deterministic rules, and persists Gold rule results and aggregates in PostgreSQL/pgvector. FastAPI exposes authenticated read and workflow APIs to a React/Vite SPA. Ollama embeds three policy documents into pgvector and selects source-backed sentences for chat. The agent asks local `qwen3:1.7b` to select only allowed, server-scoped tools; it stores a trace and can create only a pending proposal. Separate authenticated approval writes the simulated result and audit atomically. See [architecture.md](architecture.md) and [technical runbook](docs/PolicyGuard_Technical_Runbook.docx).

## Features

- Overview: 30-day chart, chosen snapshot, score and account/team/rule breakdown.
- Violations: search, filters, pagination, resource facts and policy evidence.
- Data quality: nine persisted input checks per day, separately from policy failures.
- Policy chat: document filter, section citation and explicit unsupported response.
- Remediations: manual/agent drafts, policy citations, optional tool trace, independent decision reason and audit. Tag fixes require a human-confirmed replacement value. Temporary exceptions require an owner, controls, reason and bounded duration.
- Owner suggestions: missing-owner violations can suggest an owner from a demo ID and corroborating historical tags; a person must confirm before proposing a fix.
- Exception expiry: the Exceptions page shows approved allowances as active, upcoming, expiring or expired; it refreshes on demand and does not send alerts.
- Rule as code: twelve deterministic checks are defined in validated `pipelines/rules.yaml`; a rule set fingerprint prevents silent changes to existing Gold history.
- Authentication: `engineer` and `approver` demo roles; Argon2 hashes; one-hour JWT in browser memory; backend role enforcement and no self-approval.

The [feature guide](docs/feature_guide.md) records every feature in simple words, where to try it, where its code lives and a six-step learning path.

## Dataset

Seed 42 produces 3,000 stable fictional resources across three fictional accounts for 1–30 November 2026: 90,000 observations and 1,080,000 rule results. The 30 daily JSON files are regenerated locally; a compatible sample and manifest are committed. Bronze is raw JSON; Silver is `resources`, `snapshots`, `resource_snapshots`; Gold is `rule_results`, `daily_compliance`. Nine quality checks per day yield 270 results. An identical second load skips all partitions; a conflicting historical partition is rejected.

Score = 100 × PASS / (PASS + FAIL); NOT_APPLICABLE is excluded. On the latest generated date, 20,765 checks passed, 5,565 failed, 9,670 were not applicable: 78.86%. These are checks, not distinct resources. No external dataset was downloaded; external dataset URL/licence does not apply. No public repository licence is assigned. The three [project policies](docs/policies) are AI-assisted fictional drafts, not company or official AWS policy.

## Prerequisites and configuration

Windows PowerShell, Python 3.14, Node.js 24, Docker Desktop/Linux containers and Git. For AI demonstrations also install Ollama and pull `qwen3:1.7b` and `all-minilm`. Deterministic rules and dashboard do not require a model. The user confirmed a fresh clone ran on this actual 8 GB laptop in under 30 minutes, excluding model download; an exact stopwatch trace was not retained.

Run `python -m infra.setup_local` in a fresh clone to create a private `.env` with random demo passwords and secrets. It never replaces an existing `.env`; [.env.example](.env.example) lists the settings. Sign in as `engineer` or `approver` using their respective values in that folder's private `.env`. An isolated local demo can opt into the exact role-name passwords (`engineer` and `approver`) with `ALLOW_INSECURE_DEMO_PASSWORDS=1` in its private `.env`; this is intentionally unsuitable for any shared or deployed instance. Seeding uses `ON CONFLICT DO NOTHING`: editing `.env` does not update an already-seeded database account. Do not commit or screenshot credentials. Ollama is the default and needs no Groq key. Optional dual review requires a private `GROQ_API_KEY`; it has not been tested with a real key and cannot replace human approval.

## Run locally

In PowerShell from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m infra.setup_local
docker compose up -d db
.\.venv\Scripts\python.exe -m backend.database --init
.\.venv\Scripts\python.exe -m pipelines.generate_synthetic
.\.venv\Scripts\python.exe -m pipelines.run_pipeline
.\.venv\Scripts\python.exe -m backend.auth
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

In another PowerShell terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173; API documentation http://127.0.0.1:8000/docs; readiness http://127.0.0.1:8000/health. Host DB is 127.0.0.1:55432; containers use db:5432. For a container-only app after `.env` exists:

```powershell
docker compose up -d db
docker compose --profile data run --build --rm pipeline
docker compose up --build -d --wait api frontend
```

Open http://127.0.0.1:8080. Stop a separate Uvicorn on port 8000 first. `docker compose down` keeps the database volume; `down -v` removes it. Container Bronze is a named volume; host Python writes `data/bronze`.

### Start again after the first setup

Run these commands from the repository root. The database keeps its already-loaded snapshots, so there is no need to rerun the pipeline or rebuild unchanged images.

**Docker website:**

```powershell
docker compose up -d --wait db api frontend
```

Open http://127.0.0.1:8080. When source code changes, rebuild the affected image once, for example `docker compose up -d --build --wait api frontend`. A separate clean-check copy cannot use the same host ports at the same time.

**VS Code development website:** start the database, then use two terminal tabs for the API and frontend:

```powershell
docker compose stop api frontend
docker compose up -d db
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

In a second terminal, from the repository root:

```powershell
cd frontend
npm.cmd run dev
```

Open http://127.0.0.1:5173. Leave the two terminal processes running while you use this mode; stop them with Ctrl+C. Use one mode at a time to avoid port 8000 conflicts. For either mode, `docker compose stop` stops containers without deleting the database volume.

For AI, run `ollama pull qwen3:1.7b`, `ollama pull all-minilm` and `.\.venv\Scripts\python.exe -m backend.rag` with Ollama and DB running. Reindex after policy/model edits. For the container DB, instead run `docker compose exec api python -m backend.rag`; the API reaches host Ollama at `host.docker.internal:11434`.

## Tests and CI

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m ruff check backend pipelines tests infra
$env:RUN_DB_TESTS='1'
.\.venv\Scripts\python.exe -m pytest -q --cov=backend --cov-report=term-missing --cov-fail-under=60
cd frontend
npm run build
npx playwright test
```

DB tests need initialized/populated tables. Browser tests need seeded users and Chromium, and leave a labelled simulated approval. [CI](.github/workflows/ci.yml) runs on push/PR: installs, lints, loads data twice, tests coverage and browser, builds UI and three images, and checks the full Compose stack via authenticated HTTP. See [verification](docs/verification.md) for commit-specific evidence.

RAG evaluation recorded 18/18 correct/source-valid responses, 15/15 supported retrieval hit@3 and 3/3 unsupported abstentions. Ten local agent samples had valid citations; these bounded samples do not guarantee future model accuracy. Results: [RAG](docs/rag_evaluation.json), [agent](docs/agent_sample.json).

## Deployment and security

Local Compose is the supported assignment deployment. Its health check checks PostgreSQL and pgvector. The SQL initializer is additive version 1, not a migration framework. The YAML rule set is fingerprinted; an edited rule set needs a new isolated database and full reload, preserving previous historical results. No AWS deployment or IAM test was performed, so no AWS permission claim is made. The generated history remains immutable when a fix is simulated; exceptions are separate from compliance. The agent has six selections and 170 seconds, no approval tool, scoped reads and persisted trace. Login rate limiting is process-local and the audit is transactional application data, not an external tamper-proof log.

## Screenshots, demonstration and acknowledgment

Slides and submission screenshots are pending at the user's direction. Demo: show Overview/date, a bucket violation and citation, a supported/unsupported chat question, an agent pending proposal, then independent approver review. Keep private `.env` out of screenshots.

ChatGPT/Codex substantially assisted with requirements, architecture, policy drafts, source, tests and documentation. Student review, understanding and teach-back remain outstanding. Established packages are installed from their managers, with versions pinned in `requirements-lock.txt` and `frontend/package-lock.json`; upstream licences apply. Primary references: [FastAPI](https://fastapi.tiangolo.com/), [PostgreSQL](https://www.postgresql.org/docs/), [pgvector](https://github.com/pgvector/pgvector), [Ollama](https://docs.ollama.com/api/), [Docker Compose](https://docs.docker.com/compose/), [React](https://react.dev/), [Playwright](https://playwright.dev/).

## Limitations and future work

Fixed synthetic population, no real cloud telemetry/actions, local-only accounts, no registration/password reset, limited model evaluation, and no hosted dual-review validation. Region and idle proposals are plan-only, without claimed score improvement. The expiry page refreshes on request; scheduled notifications remain future work. Future work could add migrations and a separately authorized read-only cloud adapter. Presentation, screenshots and student review remain outstanding.
