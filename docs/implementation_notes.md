# PolicyGuard: implementation walkthrough to study later

**Current note, 26 December 2026:** This is a cumulative learning log. Early paragraphs describe the phase-6 manual-only state and are historical; phases 7–9 below describe implemented RAG and the agent. The source, current `architecture.md` and Word runbook define the present behavior. The local final-review revision additionally rejects manual tag-fix drafts without a human-confirmed value, gives agent-created drafts the correct audit label, and passes 59 Python tests with 82.42% backend coverage. The user confirmed fresh setup under 30 minutes on the actual 8 GB laptop. Publication/current-revision CI and student teach-back are pending.

Updated 23 December 2026. This records substantial ChatGPT/Codex assistance. Implementation and student understanding are separate: the student still needs to review, practise, and explain this code. Do not describe generated code as independently authored.

## 1. What the application does

Imagine a company has storage buckets, disk volumes and virtual machines. Its fictional rules say every resource needs an owner, buckets must be private and encrypted, and only two regions are approved. PolicyGuard reads fictional daily inventories, checks those rules, and lets an engineer ask an independent officer to review a proposed correction. All effects are simulated.

Example: a November 30 bucket has encrypted=false. Bronze preserves that original JSON. Silver stores its fields in typed PostgreSQL columns. Gold records BUCKET_ENCRYPTION=FAIL. The dashboard shows the failure. An engineer submits a proposal with the corresponding governance-policy section. An approver reviews it. The application copies the observation in memory, sets encrypted=true in the copy, reevaluates the rules, and stores that projected result alongside an audit record. The actual November 30 observation still says false.

At the phase-6 checkpoint the proposal was a **manual policy template**. The current application also supports local policy retrieval/chat and an actual bounded model-selected agent. Manual and agent drafts share the same independent approval service; the UI labels their source.

## 2. High-level flow and boundaries

```mermaid
flowchart TD
  A[Seeded generator] --> B[Bronze JSON]
  B --> C[Validation and normalization]
  C --> D[(Silver and Gold tables)]
  D --> E[FastAPI services]
  E --> F[React workspace]
  F --> G[Independent human review]
  G --> H[Simulated copy and audit]
```

The generator and policy checks do not call a model. PostgreSQL is the source of truth. React displays API responses and collects input. FastAPI validates identity, roles, request values and transitions. Browser buttons are convenience controls; the backend enforces the real boundary.

## 3. File responsibilities and code chunks

### pipelines/generate_synthetic.py

1. Constants describe the fictional resource types, regions and tags.
2. `make_resources` creates stable resource identities. `random.Random(seed)` makes fake data reproducible; it is never used for passwords.
3. `advance_day` simulates some daily corrections and regressions. `iter_snapshots` copies each day's records so later edits cannot change earlier days.
4. `validate_snapshot` rejects malformed fields, types and dates. A known but disallowed region is valid input and becomes a policy failure later.
5. `generate` writes one day's JSON at a time and a manifest containing checksums. Matching partial output can be restored after cloning; conflicting parameters and unexpected files are refused.
6. The command-line parser exposes resource count, days, seed, start date and output folder.

### pipelines/run_pipeline.py

1. `RULES` is the twelve-rule catalog: code, human title, severity and source section. The written policy and this catalog must agree.
2. `normalize` trims tag whitespace and lowercases environment/classification. It does not invent missing owners or teams.
3. `evaluate` returns PASS, FAIL or NOT_APPLICABLE for every rule. Example: volume encryption is not applicable to a bucket. Idle age uses snapshot date, not today's clock, so rerunning historical data is stable.
4. `score` computes `100 * passed / (passed + failed)`, rounded to two decimals. Not-applicable checks are excluded. No applicable checks produces null, not a misleading 100%.
5. `quality_checks` checks counts, duplicates, fields, file dates, recognized types/regions and schema/date consistency. The runner adds JSON-array validity, source checksum and stable identity: nine checks per day.
6. The runner records quality results before rejecting bad input. It checks the stored partition checksum: identical history is skipped; changed history is refused rather than overwritten.
7. One transaction loads a day's resource identities, Silver snapshots, Gold rule results and daily aggregate counts. Psycopg COPY batches records efficiently. A failed transaction leaves no half-loaded day.
8. Gold aggregates hold counts rather than rounded group averages. APIs sum counts before calculating percentages, so a small account does not get the same weight as a much larger account accidentally.

Silver and Gold are **database tables**, not missing JSON directories. Their main tables are `resource_snapshots`, `rule_results` and `daily_compliance`. Bronze remains in `data/bronze`.

### infra/schema.sql and infra/setup_local.py

The SQL initializes thirteen tables with primary keys, foreign keys, uniqueness rules, allowed statuses and filter indexes. `policy_chunks` and `agent_runs` reserve storage for later phases; they do not imply those features already work. `CREATE TABLE IF NOT EXISTS` is a version-1 initializer, not a migration framework for future schema changes.

The local setup script creates `.env` from the example, replacing credential placeholders with random secrets. It never overwrites an existing configuration or prints credentials. Existing seeded passwords are not changed by rerunning seeds. Losing `.env` does not reset database users.

### backend/database.py

`connect_database` loads local configuration, accepts process-environment overrides, and opens a connection with a timeout. Using `with connect_database()` commits successful work and rolls back exceptions. `initialize` applies SQL; `check_database` verifies the database and vector extension without modifying records.

### backend/schemas.py

Pydantic models are contracts. `Draft` limits lengths and validates exception owner/reason/controls and timezone-aware dates of at most 30 days. `Decision` requires a reason. Typed responses describe violations, quality checks, scores and remediations in Swagger. `Page[T]` shares pagination structure while preserving item types. Password hashes are never response fields.

### backend/auth.py

1. `PasswordHash.recommended()` uses the established Argon2 library. The application does not invent password hashing.
2. `/auth/token` accepts OAuth2 form input, verifies a hash, and issues a signed JWT valid for 60 minutes. An unknown username still performs a dummy hash check.
3. `current_user` validates signature, issuer and expiry through PyJWT, then reloads the active user and role from PostgreSQL. A role change therefore affects the next request.
4. `approver` adds a role check. Identity failures return 401; role failures return 403.
5. A small per-process login limiter allows 20 attempts per minute per peer. It is a local-demo guard, not distributed production rate limiting.
6. `seed_users` creates engineer and approver accounts using environment passwords. Rerunning does not replace existing hashes.

### backend/services.py

This is the business layer, separated from HTTP routes. `query` shares safe parameterized SQL handling. Dynamic column names come only from hardcoded allowlists; user values are bound parameters.

`posture` reads Gold summaries; `violations` joins rule results to their snapshot, resource and rule evidence. `citation` extracts an exact section from a local synthetic policy. Exceptions also cite their duration, approval and expiry procedure.

`make_draft` checks eligibility and atomically creates a pending proposal and its audit entry. `simulate` applies a correction to a copy, reevaluates all applicable rules and rejects invalid replacement values. Region migrations and idle-resource removal are plan-only: no cloud migration/deletion or invented score gain is claimed.

`decide` locks the proposal row with `FOR UPDATE`, checks role and requester separation, verifies it is still pending, rechecks policy evidence and eligibility, and writes the outcome and audit in one transaction. Two simultaneous approvals produce one success and one conflict. A failed simulation leaves the proposal pending, with no approval audit entry.

### backend/api.py and backend/main.py

The compliance and workflow routers translate validated HTTP requests into service calls. The main module assembles routers, CORS, readiness, JSON request logging and safe error handlers. Logs use request IDs and status/duration, not authorization headers or passwords. `/docs` is the generated API reference.

### frontend/src/api.js

One small adapter owns the API base URL, in-memory bearer token, request handling and error conversion. `VITE_API_BASE_URL` can override the default `/api`. The development proxy and nginx forward that prefix to FastAPI. A 401 ends the browser session. Refreshing the page also ends it because the token is deliberately not persisted in localStorage.

### frontend/src/main.jsx

The application owns the authenticated user, login/logout, role-aware navigation and route layout. Engineers see overview, violations, remediations and quality; approvers additionally see the approval queue. Route checks improve usability but do not replace backend permissions.

### frontend/src/pages.jsx

Shared `useData`, `Feedback`, `Select`, `Pager` and `Pill` keep related UI behavior together. Requests ignore stale responses when filters change. Each page has loading/error/empty handling. Dashboard counts are checks, not distinct resources. A resource can fail several checks.

The violation drawer collects a manual correction or exception. The review drawer shows policy excerpts and the full decision audit. Only an independent approver sees decision controls. The server still validates every decision. The quality page shows the persisted ingestion checks.

### frontend/src/styles.css

Shared colors, spacing, table scrolling, cards, chart bars and responsive breakpoints produce one consistent workspace. On narrow screens the sidebar becomes horizontal navigation; wide data tables scroll inside their panel. The chart uses CSS bars and real API percentages, avoiding a chart library for this simple series.

### Containers, tests and CI

Each runtime has a Dockerfile. Compose starts database, API and frontend; the pipeline is an explicit one-shot `data` profile. Database data persists in a named volume. Container-generated Bronze uses its own named volume, avoiding Linux host UID mismatches. `docker compose down` stops services; **do not use `down -v` unless deliberately deleting the database**.

Python tests cover generator determinism, positive/negative cases for each rule, score/quality boundaries, auth, independent approval, transaction rollback, concurrency and exception validation. Integration fixtures create temporary users/proposals and remove their own records. The browser test exercises a real engineer-to-approver flow and leaves one clearly named simulated demo approval. It checks desktop and mobile sizes and browser runtime errors.

CI uses a disposable PostgreSQL service and intentionally disposable test credentials. These are not the laptop's `.env` values. CI regenerates history, runs the pipeline twice, tests with coverage, builds React and builds all three images. Hosted outcomes must be recorded from actual runs, not inferred from the existence of YAML.

## 4. Why these choices fit this laptop

- No model call for 90,000 records or 1,080,000 deterministic checks: lower latency, reproducible results and no API-token cost.
- Database COPY and daily batches: avoid one insert round trip per rule result.
- Plain functions and cohesive modules: each responsibility is visible without dozens of empty abstractions. SOLID is applied through boundaries rather than unnecessary classes.
- Psycopg plus explicit SQL: schema, transactions and joins are easy to trace. Trade-off: queries and future migrations must be maintained manually.
- Small Ollama model setup was tested separately. Keep it unloaded when not needed on 8 GB RAM. Groq remains optional; dual-model review cannot guarantee correctness or approve a change.

## 5. Learning order and teach-back questions

1. Trace one bucket from JSON to Silver to a Gold FAIL. Why is an unencrypted bucket not malformed JSON?
2. Calculate one score manually. Why are not-applicable checks excluded?
3. Follow login from form to hash check to JWT to database role lookup. What is 401 versus 403?
4. Submit a proposal, then review it as a different user. Why is hiding a button insufficient security?
5. Explain row locks and the atomic audit transaction. What happens if simulation validation fails?
6. Compare observed and projected scores. Why must yesterday's observation remain unchanged?
7. Read each React helper and follow one filter request. What happens when the session expires?
8. Regenerate a cloned dataset and run the pipeline twice. Why do the second run's counts stay fixed?
9. Read the tests and change one policy in a separate experiment. Which tests should fail and why?
10. Explain the implemented RAG and agent paths. Why is a policy excerpt in a manual draft different from a model-selected tool trace or retrieval evaluation?

Record student answers and unresolved questions here after the walkthrough; none are marked understood yet.

## CI follow-up (24 December 2026)

The initial hosted browser test selected a Rules field while React was still leaving the overview page. The test now waits for the destination heading before interacting, and Playwright manages API/UI readiness. This distinguishes navigation completion from a completed click. Python/data/build checks passed in that run. Full CI is rechecked after this change; no assertion is removed to hide the failure.

### Why the CI run failed and how to read ports

A completed browser click does not always mean a React route has finished rendering. The old test could change the overview's Rules field, then inspect the unfiltered violations page. It now waits for the violation heading and exact rule-filtered response, checks that all returned rows have that rule, then checks rendered content. No assertion was removed and no retry is used to hide failures.

Port mapping is host:container. Laptop55432 forwards to PostgreSQL5432. Container services use db5432 directly. GitHub has its own disposable service database on5432, and its separate full-Compose test uses55432; the two do not collide. A failed old workflow remains red after a code fix. Look at its commit and use the new revision's run.

The additional infra/smoke_stack.py script tests HTTP across the real stack boundary rather than importing FastAPI directly. It checks readiness, authentication, roles, real Gold counts and UI fallback. CI cancels obsolete same-branch work, enforces timeouts/coverage and retains failure reports. These controls detect regressions; no CI design can guarantee that all future changes or external service outages will never fail.

## Phase 6 audit learning notes

The audit caught a copy-consistency bug: normalize() updates nested tags only. simulate() now also copies the corrected normalized value into its flattened field. The before object and database observation remain unchanged. A regression test uses a padded uppercase environment value to verify trimming, normalization, both after-values and immutable history.

FastAPI Query and Path constraints reject unsupported numeric ranges before a query reaches PostgreSQL. A huge OFFSET previously produced a misleading database-unavailable response. New tests check422 responses, empty searches and empty posture. Exception tests cover missing timezone, zero/negative duration, over30 days and blank controls.

Select now accepts an optional emptyLabel so violation dates say Latest snapshot while other controls retain All values. Browser tests check the label, empty searches, disabled next-page control, clearing search and zero failed-quality results. No AI agent was added in this audit.

## Phase 7 implementation (24 December 2026)

backend/rag.py reads headings from three synthetic policy files, indexes 17 chunks using Ollama all-minilm and pgvector, retrieves by cosine distance, applies a similarity/term gate and asks qwen3:1.7b for a policy-section selection. The model's free-form prose is not shown: a live test added a claim about confidentiality and integrity that the policy did not state. Instead the API returns the matching source sentence and precise document/section/revision citation. Unsupported queries return supported=false with no citation. The endpoint requires a valid login. The frontend presents a question box, document filter, loading/error/abstention states and citations. Docker API uses host.docker.internal to reach laptop Ollama. No training or hosted API key.

Local model installation: all-minilm 45 MB; qwen3:1.7b was already present. Indexing succeeded with 17 sections. The first parser failed on an em dash in the source heading, so section IDs now come from the heading's first token. Run `python -m backend.rag` after any policy or embedding-model change; old chunks are replaced. Phase 8's agent is separate.

## Phases 8 and 9 (25 December 2026)

backend/agent.py runs a bounded model-selected tool loop: the model emits only a tool name; server maps that name to scoped, parameterized reads and a draft call. The trace is persisted in agent_runs; the draft links its run ID. The independent approval and audit service is unchanged. A simulated FIX is evaluated before draft creation, so an invalid or absent human-confirmed tag cannot become pending. Exceptions still follow server eligibility, date and owner checks. Dual mode optionally calls Groq once for JSON agreement; no hosted credentials are stored in Git and the default is local. Failures retain a trace and create no pending proposal. Frontend shows the trace in proposal review.

infra/evaluate.py defines 15 source-linked questions with three unsupported topics. Initial14/15 exposed an ambiguous exception question; after specifying public website bucket scope, the corresponding EXC-02 answer passed. Final local result15/15 expected,15/15 source-valid,3/3 unsupported abstentions. See docs/rag_evaluation.json. Real agent smoke: a fictional unencrypted bucket yielded search_policy,get_violation,get_resource,draft_remediation and one pending proposal. Model selected actual tool names; test integration uses injected choices. Full CI and Docker evidence are recorded in docs/verification.md.

Agent step context includes the bounded outputs of prior allowed tools (selected violation, synthetic resource fields and policy excerpts), so the model sees the evidence it is acting on before choosing the next tool. The server still supplies all actual tool inputs and validates the pending proposal.
# 24 December deep-audit teaching notes

The company asks for evidence, not only a working screen. Follow one fictional bucket from dated Bronze JSON through normalized Silver into twelve Gold rule checks; check PASS/FAIL/NOT_APPLICABLE before interpreting the score. The date is a simulated snapshot date. The dashboard reads Gold, so its 30-day chart is reproducible.

The policy assistant embeds each policy heading with local all-minilm, retrieves likely sections from pgvector, then returns an exact source sentence with its document and section. It declines unrelated questions. The new TAG-08 summary answers all six production-tag names in one source section without changing the number of executable rules. `infra/evaluate.py` compares source sections and answerability across eighteen questions, including three that should be declined.

The remediation agent asks the small local model to choose from an allowlist of tools. The server supplies scoped arguments, records each tool's input and output, then creates only a pending proposal. After search, violation, resource and review steps, the final allowed action is a draft; a repeated invalid model choice cannot escape the bounded loop. The proposal shows concrete suggested steps, but authenticated officer approval alone can make a simulated decision. `infra/agent_sample.py` ran ten actual synthetic cases and checked each resulting source citation.

For your later explanation: show why a missing production tag is a policy failure rather than corrupt JSON; why a model answer is checked against the source; how the trace differs from hidden model reasoning; and why approval does not rewrite historical scores. Read the relevant code in `pipelines/run_pipeline.py`, `backend/rag.py`, `backend/agent.py`, `backend/services.py` and `frontend/src/pages.jsx` with these examples. Student understanding has not yet been verified.

