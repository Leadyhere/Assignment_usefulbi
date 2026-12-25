# PolicyGuard

Synthetic cloud-governance dashboard with deterministic checks and human-approved simulations.

**Implemented through phase 9 baseline:** seeded Bronze/Silver/Gold history, 12 policy rules, quality checks, PostgreSQL/pgvector, authenticated FastAPI, cited local policy chat, bounded local remediation agent, independent approval/audit and React workspace. Both manual and agent proposals remain simulated and require human review. Final deep testing, runbook, presentation and student teach-back are still pending.

## Run locally on Windows

Prerequisites: Python 3.14, Node 24, Docker Desktop with Linux containers. This project uses PostgreSQL host port **55432**, because port 5432 was unavailable on the development laptop.

From the repository folder in PowerShell:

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

In another PowerShell window:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. API documentation: http://127.0.0.1:8000/docs. Readiness: http://127.0.0.1:8000/health.

Login names are `engineer` and `approver`. Their passwords are the `ENGINEER_PASSWORD` and `APPROVER_PASSWORD` values in your private `.env`. The setup script generates random credentials only when `.env` is absent. Existing environments must contain all keys listed in `.env.example`. Seeding preserves existing database accounts; editing a password in `.env` does not reset an existing user. Never commit `.env` or paste its contents into issues or screenshots.

Bearer tokens expire after 60 minutes, stay only in browser memory, and are cleared on refresh/sign-out. An engineer can request a draft; a different authenticated approver must approve/reject it. The UI never changes a real cloud resource.

## Container path

After creating `.env`, the intended complete-container startup is:

```powershell
docker compose up -d db
docker compose --profile data run --build --rm pipeline
docker compose up --build -d api frontend
```

Open http://127.0.0.1:8080. Stop the locally running Uvicorn process first if port 8000 is already occupied. The database remains on 55432 for host tools; containers use `db:5432`. The container pipeline regenerates Bronze in the named `bronze_data` volume, avoiding host bind-mount ownership issues; the local Python pipeline uses `data/bronze`. Ollama runs separately on the host and is not needed for phases 4-6.

`docker compose down` stops the stack. Avoid `down -v`: that deletes the database volume. The schema is an additive version-1 initializer; future schema changes need explicit migrations. Container build/run verification status is recorded in `docs/verification.md` rather than assumed from Dockerfiles.

## Data and policies

- Seed 42; 3,000 stable fictional resources over 1-30 November 2026: **90,000 observations**. Dates are simulated, not real collection dates.
- Three fictional accounts; four named teams plus missing-team cases; buckets, volumes and instances. No real customer, employee, patient or cloud account records.
- Bronze: dated JSON files, sample and checksum manifest in `data/bronze`.
- Silver: PostgreSQL `resources`, `snapshots`, `resource_snapshots` with normalized typed fields and original tag evidence.
- Gold: **1,080,000** `rule_results` and daily aggregate counts in `daily_compliance`. There are no separate Silver/Gold JSON folders.
- Nine stored quality checks per day (**270 results**) cover counts, duplicates, required fields, file dates, recognized regions/types, field/date validity, JSON arrays, checksums and stable identity.
- Identical partitions are skipped on rerun. Conflicting history is refused. Scores are computed from stored aggregate counts and remain unchanged by approvals/exceptions.
- Compliance = passed / (passed + failed) x 100. Not-applicable checks are excluded; an empty denominator returns null. A resource may contribute multiple failures.
- Policies in `docs/policies` are original fictional project policies with disclosed AI assistance, not company policy or official AWS requirements.

Rule families: owner, team, environment presence/value, cost centre, project, production classification, bucket encryption, volume encryption, private buckets, approved regions and idle age. See `architecture.md` for thresholds and applicability.

On Overview, select **Snapshot date** (for example `2026-11-23`) or click a bar in the 30-day chart. The score, passed/failed counts and account/team/rule breakdown use that selected day; the full chart stays visible for comparison. **Latest snapshot** restores the most recent stored date. This does not create new observations.

Date selection example:

```powershell
.\.venv\Scripts\python.exe -m pipelines.run_pipeline --from-date 2026-11-01 --to-date 2026-11-05
```

Full daily data is ignored by Git and regenerated after cloning. The committed compatible manifest/sample can be restored by the generator. External dataset URL/licence: not applicable; no external dataset was downloaded. No public distribution licence is assigned yet.

## Tests and builds

```powershell
.\.venv\Scripts\python.exe -m ruff check backend pipelines tests infra
$env:RUN_DB_TESTS='1'
.\.venv\Scripts\python.exe -m pytest -q --cov=backend --cov-report=term-missing --cov-fail-under=60
cd frontend
npm run build
npx playwright test
```

Database integration tests require initialized, populated tables. Without `RUN_DB_TESTS=1`, DB tests are skipped. Browser tests require the two seeded local accounts and Chrome. Playwright starts the API/UI when absent and waits for readiness, or reuses healthy existing servers. They exercise a real simulated approval and leave that clearly labelled demo record in the local database. Screenshots are written to ignored `frontend/test-results/`. CI uses an isolated disposable database, runs the pipeline twice, tests Python with a coverage gate, builds React and all service images, and checks the complete Compose stack through authenticated HTTP requests. Obsolete same-branch runs are cancelled; JUnit/coverage/browser evidence is retained. See docs/verification.md for root causes, fixed revisions and the port map.

## Ollama and AI setup

Ollama with `qwen3:1.7b` was verified on the development laptop: a short answer and a structured tool-selection request succeeded. No training is needed. Policy RAG and the bounded tool loop are implemented. Pull `all-minilm` for embeddings and run `python -m backend.rag` against the target database. Model settings are environment-configured. Groq review is optional and requires a private key; the default local path needs no hosted key. A second model review never substitutes for human approval.

## Project map

| Location | Responsibility |
|---|---|
| backend/ | HTTP contracts, authentication, database access and workflow services |
| pipelines/ | Reproducible synthetic generation, ingestion and deterministic rules |
| frontend/src/ | API adapter, routes/pages and shared responsive styles |
| infra/ | SQL initializer and private local configuration setup |
| docs/policies/ | Three fictional policy documents with section identifiers |
| tests/ and frontend/tests/ | Unit, database integration and browser verification |
| docs/implementation_notes.md | Detailed explanation of every component for later learning |
| memory.md, phases.md, decision.md | Current status, roadmap and decision history |

## AI assistance and external acknowledgements

ChatGPT/Codex substantially assisted with requirements analysis, HLD/LLD, policy drafts, generator/pipeline, backend, frontend, tests, configuration and documentation. **Student review, understanding and teach-back remain pending.** This is not presented as independently written code. Maintain this disclosure as the project changes.

Established packages are installed through their package managers, not copied into the repository: FastAPI/Starlette/Uvicorn, Pydantic, Psycopg, python-dotenv, PyJWT, pwdlib/Argon2, PostgreSQL/pgvector, React, React Router, Vite, pytest/coverage, Ruff, Playwright and Prettier. Versions are in `requirements-lock.txt` and `frontend/package-lock.json`; upstream licences remain applicable. The UI uses optional Google Fonts (DM Sans and Manrope), with system-font fallbacks.

Primary references for learning and implementation:
- [FastAPI OAuth2/JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- [Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html) and [COPY](https://www.psycopg.org/psycopg3/docs/basic/copy.html)
- [PostgreSQL constraints](https://www.postgresql.org/docs/current/ddl-constraints.html)
- [pgvector](https://github.com/pgvector/pgvector)
- [React](https://react.dev/learn), [React Router](https://reactrouter.com/), [Vite](https://vite.dev/guide/)
- [Docker Compose](https://docs.docker.com/compose/), [Playwright](https://playwright.dev/docs/intro)
- [Ollama chat API](https://docs.ollama.com/api/chat) and [qwen3:1.7b](https://ollama.com/library/qwen3:1.7b)

## Current limits

Local demonstration, not a production multi-tenant service. Fixed resource population and simplified cloud settings; no real cloud operations. No public registration or password-reset UI. Login limiting is per API process. Tokens are not persisted across refresh. Region/idle remedies are plan-only. Audit is application-enforced and transactional, not an externally tamper-proof audit service. The schema reserves AI tables, but RAG/chat/agent evaluation, final runbook/slides and student walkthrough remain later phases. See `docs/verification.md` for actual evidence and outstanding environment checks.

## Initial local Git reconciliation

Source publication used the authorized GitHub connector because this assistant session cannot write local `.git` metadata. On this initial local repository, which has no local commits, run the following **in your own terminal after the fix is merged** to associate the existing files with remote history. `--mixed` updates Git metadata/index and preserves working files; do not substitute `--hard`.

```powershell
git fetch origin
git reset --mixed origin/main
git status
```

If you have since made your own commits or staged changes, inspect/save them before following these initial-repository instructions. Future work should use a feature branch and PR, with the exact PR head green before merging. A rerun of an old failed workflow still tests that old commit.

## Phase 7: policy retrieval and cited chat

Run `ollama pull all-minilm` and retain `qwen3:1.7b`. With PostgreSQL running, run `\.venv\Scripts\python.exe -m backend.rag` to index the 17 sections. This is idempotent. Start API/UI as usual, sign in, open Policy chat. Ask `Why must an s3 bucket be encrypted?` and try `What is the vacation leave policy?`. The API and Ollama must run on the laptop; Docker API reaches laptop Ollama at `host.docker.internal:11434`. Configure `OLLAMA_URL`, `EMBED_MODEL`, `CHAT_MODEL` through environment only. No hosted provider is required.

The index stores each section as one chunk, source revision 1, model name and a vector in PostgreSQL. A question gets an embedding, retrieves three nearest sections, then applies similarity and keyword overlap gates. The local chat model selects cited sections. The returned answer is copied from the cited source, rather than trusting unchecked generated wording; unsupported questions return an explicit abstention. Sources are fictional AI-assisted drafts, pending student review. The user must not treat the chat as a real company policy oracle.

Docker users: after `docker compose up -d db api frontend`, run `docker compose exec api python -m backend.rag` once to populate that Compose database. Keep Ollama running on the host with `all-minilm` and `qwen3:1.7b` downloaded. The CLI index command outside Docker populates the laptop's existing PostgreSQL database instead. Re-run indexing after policy edits.

## Phase 8: bounded remediation agent

From a violation, choose **Investigate with local agent**. The model selects among get_violation, get_resource, search_policy and draft_remediation. The server scopes every input to the selected synthetic violation, requires the three evidence tools before the draft, checks policy citations and validates a proposed FIX on a copy. No action touches real cloud infrastructure. One local run at a time, at most six turns and a 170-second budget. Every run stores tool outputs, errors, status, requester and linked pending proposal. Open the proposal in Remediations to see its trace; a different approver must decide it.

Default `AGENT_REVIEW_MODE=local` needs Ollama. Optional `AGENT_REVIEW_MODE=dual` requires `GROQ_API_KEY` (and optional `GROQ_MODEL`) in the private `.env`; Groq sees only synthetic rule, cited policy and proposed content, returns JSON agreement and a source ID. Missing key, reviewer error or disagreement fails the run without a draft. Dual mode has not been tested with a real Groq key. Use only synthetic text in proposals.

## Phase 9 evaluation checkpoint

Run `\.venv\Scripts\python.exe -m infra.evaluate` with local Ollama and the indexed policy DB. The 15-question results are in `docs/rag_evaluation.json`; 12 supported and three absent-policy questions, with exact source/citation checks. Browser, Python, CI and clean runner Compose checks remain required for each revision. This checkpoint is a baseline; the later deep testing session can add harder prompts and failure injection.
