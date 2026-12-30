# PolicyGuard – Cloud Governance and Compliance

> UsefulBI Pre-Onboarding Engineering Challenge 2027 · Assignment ID: `UBI-EC27-37` · Candidate: `Aviral Nirgun`

## 1. Overview

PolicyGuard helps engineers find cloud resources that breach policy and determine which settings caused each failure. An independent approver reviews proposed fixes and temporary exceptions, then records a decision and a reason. Approved fixes run on a copy of the resource, preserving the original compliance history.

| Measure | Result for 30 November 2026 |
|---|---|
| Compliance across applicable checks | 78.86% (20,765 of 26,330) |
| Resources with at least one failed check | 2,660 of 3,000 |
| Buckets that failed the encryption rule | 378 of 1,000 |

[View application screenshots](#11-screenshots) · [Run locally](#7-run-locally) · [Check the latest CI run](https://github.com/Leadyhere/Assignment_usefulbi/actions/workflows/ci.yml)

## 2. Architecture

![Architecture](docs/architecture.png)

| Tier | Technology | Folder |
|---|---|---|
| Presentation | React 19, React Router, Vite, Nginx | `frontend/` |
| Application | FastAPI, Pydantic, Psycopg, PostgreSQL 17, JWT, Argon2 | `backend/`, `infra/schema.sql` |
| Data & AI | Python, YAML rules, Ollama, pgvector, custom investigation agent | `pipelines/`, `backend/rag.py`, `backend/agent.py` |
| DevOps | Docker, Docker Compose, GitHub Actions | `infra/`, `.github/workflows/` |

The Python pipeline evaluates the rules and stores the results in PostgreSQL. FastAPI serves those results to React and enforces review permissions. Ollama supports policy questions and investigations. The dashboard and rule engine run independently of the models.

[Architecture and design decisions](architecture.md) · [Database diagram](docs/schema_er.png) · [Security controls](SECURITY.md)

## 3. Features

- [x] FR-M01 – Generate 30 daily snapshots of 3,000 fictional resources across three accounts.
- [x] FR-M02 – Preserve raw JSON in Bronze, validate and normalise observations in Silver, and store policy results and daily totals in Gold.
- [x] FR-M03 – Evaluate 12 rules covering tags, encryption, public access, permitted regions and idle resources.
- [x] FR-M04 – Explore a 30-day compliance trend and compare results by account, team or rule.
- [x] FR-M05 – Answer policy questions with document, section and revision citations. Decline questions the documents cannot support.
- [x] FR-M06 – Investigate a violation with a local agent and retain its tool calls, evidence and proposed action for review.
- [x] FR-M07 – Require a separate approver and record the decision, reason, reviewer and timestamp.
- [x] FR-G01 – Suggest an owner from the resource name and check available history for conflicts. Require manual confirmation.
- [x] FR-G02 – View upcoming, active, expiring and expired exceptions with review windows of 3, 7, 14 or 30 days.
- [x] FR-G03 – Validate [YAML rule definitions](pipelines/rules.yaml) and check their fingerprint before loading additional data.

See the [feature guide](docs/feature_guide.md) for screen-by-screen instructions.

## 4. Datasets

| Dataset | Source URL | Licence | Downloaded on | Volume |
|---|---|---|---|---|
| Synthetic cloud inventory | [Inventory generator](pipelines/generate_synthetic.py) | Project-generated data | Generated locally | 3,000 resources × 30 dates = 90,000 observations |
| Governance, tagging and exception policies | [Policy documents](docs/policies/) | Project-authored content | Included in the repository | 3 documents, 18 sections |

Docker Compose generates the inventory during the first load. To generate the same files separately from the repository root, run `python -m pipelines.generate_synthetic --seed 42`. The repository includes a [10-record sample](data/bronze/sample.json) and a [checksum manifest](data/bronze/manifest.json).

The snapshots cover **1–30 November 2026**. The pipeline produces **1,080,000 rule results** and runs nine quality checks per file. All **270 file checks** passed for this dataset. Each resource can fail more than one rule.

**Compliance score** = `100 × PASS / (PASS + FAIL)`. On 30 November, 20,765 checks passed and 5,565 failed, giving **78.86% compliance**. The calculation excludes 9,670 `NOT_APPLICABLE` results. The 5,565 failures affected 2,660 distinct resources.

## 5. Prerequisites

- Git and Python 3.14 for the setup commands below.
- Docker Desktop with Linux containers and Docker Compose v2.
- Ollama for Policy chat and agent investigations.
- Node.js 24 and npm for frontend development and browser tests outside Docker.

Start Docker Desktop and Ollama. Download the models once in PowerShell.

```powershell
ollama pull qwen3:1.7b
ollama pull all-minilm
```

## 6. Configuration

For a fresh installation, open PowerShell in the parent directory and run the following commands. If you already have a checkout, open its root directory and run only the last command.

```powershell
git clone https://github.com/Leadyhere/Assignment_usefulbi.git
Set-Location Assignment_usefulbi
python -m infra.setup_local
```

The setup helper creates a private `.env` from [`.env.example`](.env.example), generates random credentials and preserves any existing configuration. **Never commit `.env`.**

| Variable | Purpose |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database name and credentials. |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Host applications use `127.0.0.1:55432`. Compose services use `db:5432`. |
| `JWT_SECRET` | Signs and validates access tokens. Use at least 32 characters. |
| `ENGINEER_PASSWORD`, `APPROVER_PASSWORD` | Initial passwords for the `engineer` and `approver` accounts. |
| `ALLOW_INSECURE_DEMO_PASSWORDS` | Keep disabled to enforce the password length requirement for local accounts. |
| `FRONTEND_ORIGINS` | Browser origins permitted to access the API. |
| `OLLAMA_URL`, `CHAT_MODEL`, `EMBED_MODEL` | Ollama endpoint, chat model and embedding model. |
| `AGENT_REVIEW_MODE` | Defaults to `local`. Use `dual` to request an additional review through Groq before drafting a proposal. |
| `GROQ_API_KEY`, `GROQ_MODEL` | Hosted review credentials and model. Local mode requires neither setting. |
| `VITE_API_BASE_URL` | Optional frontend API base path. Defaults to `/api`. |

## 7. Run locally

Run these commands from the repository root with Ollama running.

```powershell
docker compose up -d --wait db
docker compose --profile data run --build --rm pipeline
docker compose up --build -d --wait api frontend
docker compose exec api python -m backend.rag
```

A fresh load processes 30 snapshots. An identical rerun reports `loaded: 0, skipped: 30` because the database already contains those dates. The final command indexes 18 policy sections.

Open the [website](http://127.0.0.1:8080), [API documentation](http://127.0.0.1:8000/docs) or [health endpoint](http://127.0.0.1:8000/health).

### Review a violation

1. Sign in as `engineer` using the corresponding password from this installation’s `.env`.
2. Open **Violations**, filter by **Bucket encryption** and select **Review**.
3. Check the resource settings against **GOV-01**. Select **Simulated fix**. Encryption changes require no tag value.
4. Choose **Submit for human review** or **Investigate with local agent**.
5. Sign out, sign in as `approver` and open **Approval queue**. Review the evidence and approve or reject the request with a reason.
6. Open **Remediations** to inspect the outcome and audit history.

### Restart or stop

For later sessions, start Docker Desktop and run the following command from the same folder. Start Ollama when using the AI features.

```powershell
docker compose up -d --wait db api frontend
```

Run `docker compose down` to stop the services and retain the stored data. Repeat the indexing command after changing the policy documents or embedding model.

## 8. Tests and CI

Use a separate test database because the browser tests create simulated decisions. Stop any development servers on ports `8000` and `5173`. Run these commands from the repository root in PowerShell using the default settings from section 6. The first command stops the local stack so the test database can use port `55432`.

```powershell
docker compose down
docker compose -p policyguard_test up -d --wait db

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m ruff check backend pipelines tests infra
.\.venv\Scripts\python.exe -m pipelines.generate_synthetic --seed 42
.\.venv\Scripts\python.exe -m pipelines.run_pipeline
$env:RUN_DB_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest -q --cov=backend --cov-report=term-missing --cov-fail-under=60
Remove-Item Env:RUN_DB_TESTS
.\.venv\Scripts\python.exe -m backend.auth

Push-Location frontend
npm ci
npm run build
npx playwright install chromium
$env:CI = "1"
npx playwright test
Remove-Item Env:CI
Pop-Location
docker compose -p policyguard_test down
```

After testing, use the restart command in section 7 to return to the demonstration database.

The [GitHub Actions workflow](.github/workflows/ci.yml) runs on pushes and pull requests. It checks dependencies and lint, runs the pipeline twice, tests the backend and browser workflows, builds three Docker images and verifies the running Compose stack.

[Run #59](https://github.com/Leadyhere/Assignment_usefulbi/actions/runs/52288902211) passed for commit [`de81fb1`](https://github.com/Leadyhere/Assignment_usefulbi/commit/de81fb18622bfd3617079cedd06f3348c9154a20). The workflow requires at least 60% backend line coverage. [GitHub Actions](https://github.com/Leadyhere/Assignment_usefulbi/actions) lists the result for each subsequent commit.

## 9. Deployment

The local deployment uses Docker Compose. Nginx serves the frontend and forwards `/api` requests to FastAPI. Named volumes retain the inventory and database between restarts. The API reaches Ollama on the host at `host.docker.internal:11434`.

A fresh clone started on an 8 GB Windows laptop in under 30 minutes, excluding model downloads. To verify the deployment after section 7, run the following commands.

```powershell
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

Confirm that the database, API and frontend are running. The health response should show `status: ok`, `database: connected` and `pgvector: enabled`. On **Overview**, select 30 November 2026 with all filters cleared and confirm the 78.86% score.

## 10. RAG evaluation results

The local evaluation used Ollama with `qwen3:1.7b` and `all-minilm`. It checked whether the assistant cited the expected policy section or declined a question outside the corpus.

| Metric | Result |
|---|---|
| Questions (unanswerable) | 18 (3) |
| Retrieval hit rate @3 | 15/15 supported questions (100%) |
| Answer correctness under the evaluation criteria | 18/18 expected citations or refusals (100%) |
| Unsupported questions declined | 3/3 |
| Agent drafts with valid citations | 10/10 sampled drafts |

[Evaluation results](docs/rag_evaluation.json) · [Evaluation code](infra/evaluate.py) · [Agent samples](docs/agent_sample.json)

The automated browser tests use controlled chat responses. The saved evaluation and the screenshots in section 11 used live local models. Automated tests checked that dual review stops when the Groq key is missing. The evaluation made no live Groq calls.

## 11. Screenshots

The following examples use the November 2026 inventory. The engineer and approver worked in separate sessions against an isolated demonstration database. Policy chat and the agent used local Ollama models.

### Compliance overview

On 30 November 2026, 20,765 of 26,330 applicable checks passed. The dashboard shows the 30-day trend and the breakdown by account.

![Compliance score of 78.86%, daily trend and account breakdown](docs/screenshots/02-overview.png)

### Policy answer with a citation

The engineer asks why a bucket needs encryption. Policy chat cites section GOV-01, revision 1, and displays the supporting passage.

![Policy chat citing GOV-01 for the bucket encryption requirement](docs/screenshots/06-policy-chat.png)

### Simulated outcome and audit history

After approval, the simulation projects an increase from 70% to 80% for the selected bucket. The audit history records both users, the decision and its reason. The original snapshot remains unchanged.

<img src="docs/screenshots/10-outcome-and-audit.png" alt="GOV-01 evidence, projected bucket score and timestamped approval history" width="540">

### Additional screens

| Screen | What to look for |
|---|---|
| [Sign-in](docs/screenshots/01-sign-in.png) | The engineer signs in with the credentials from the local setup. |
| [Violation explorer](docs/screenshots/03-bucket-encryption.png) | Filtering by **Bucket encryption** narrows the list to 378 failed checks. |
| [Resource evidence](docs/screenshots/04-violation-review.png) | The selected production bucket has encryption disabled and public access enabled. |
| [Owner suggestion](docs/screenshots/05-owner-suggestion.png) | For a missing owner, the engineer can copy the suggested value and must verify it before submitting the fix. |
| [Unsupported question](docs/screenshots/07-unsupported-question.png) | The assistant declines a leave-policy question because the indexed documents do not cover it. |
| [Agent investigation](docs/screenshots/08-agent-trace.png) | The agent checks the policy and bucket settings, then submits proposal #1 for independent review. |
| [Approval queue](docs/screenshots/09-approval-queue.png) | The approver receives a proposed fix and a separate request for a temporary exception. |
| [Remediations](docs/screenshots/11-remediations.png) | The workspace distinguishes the simulated fix from the granted exception. |
| [Exception expiry](docs/screenshots/12-exception-expiry.png) | The three-day exception appears in the seven-day expiry window with its owner and dates. |
| [Data quality](docs/screenshots/13-data-quality.png) | Nine checks assess the daily inventory file separately from resource compliance. |
| [Mobile view](docs/screenshots/14-mobile-violations.png) | The violation filters and results are shown at a 375-pixel viewport width. |

## 12. Acknowledgements and AI assistance

I used ChatGPT and Codex extensively for requirements analysis, architecture, implementation, test design, debugging and documentation, including the fictional policies and browser capture scripts. The project generates its inventory locally and uses no external dataset.

The project uses [React](https://react.dev/), [FastAPI](https://fastapi.tiangolo.com/), [PostgreSQL](https://www.postgresql.org/docs/), [pgvector](https://github.com/pgvector/pgvector) and [Ollama](https://docs.ollama.com/). The tests use [pytest](https://docs.pytest.org/) and [Playwright](https://playwright.dev/). [Docker Compose](https://docs.docker.com/compose/) runs the local stack. The [Python](requirements-lock.txt) and [frontend](frontend/package-lock.json) lockfiles record dependency versions.

## 13. Known limitations

- The inventory covers 30 fixed dates. Loading new dates requires new input files and an explicit pipeline run.
- Approved fixes are simulations. Region and idle-resource proposals produce review plans only.
- Refreshing the browser clears the session. Editing `.env` does not reset passwords for existing accounts.
- The Exceptions page recalculates expiry when opened or refreshed. It does not send reminders.
- The evaluation covers a small, fixed policy corpus. Results can vary with new questions, policy revisions or model changes.
