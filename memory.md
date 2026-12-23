# PolicyGuard - working memory

Last updated: 24 December 2026. Read this first when resuming, then verify actual files and current tests. This replaces stale setup-only summaries; decision.md retains decision history.

## Current user direction

Complete setup and phases 4-6 autonomously now. Defer teaching; save detailed code explanations for later. Do not ask the user to type source code. Preserve mandatory requirements, clear HLD/LLD/SOLID boundaries, cohesive modules and honest AI-assistance disclosure. Student review/understanding is not yet complete.

## Implemented and verified

- Deterministic Bronze generator: seed42, 3,000 stable fictional resources x30 simulated days (1-30 November2026). Full raw files are local/ignored; manifest/sample committed. Compatible partial clones can regenerate missing daily files.
- PostgreSQL host127.0.0.1 port55432; database policyguard, pgvector1.0.0. Thirteen tables initialized from infra/schema.sql.
- Pipeline: 90,000 Silver observations, 1,080,000 Gold rule checks, twelve rules, nine quality checks/day =270 successful quality results. Repeated pipeline run loaded0/skipped30. No duplicate history.
- Latest score78.86%: 20,765 passed /5,565 failed /9,670 not applicable. Full posture JSON SHA256 7c823020a9e0624c504ef9a9e8383fab29d32968b0973a63dd3e0be8c8d233ff identical across rerun.
- Backend: JWT/Argon2 login, active DB roles engineer/approver, bounded/paginated filters, dashboard/violations/quality APIs, manual cited fix/exception proposals, independent human decisions, transactional audits, copied-state simulation. Row locks prevent double approval. Historical FAIL remains unchanged.
- Frontend: React/Vite routed login, overview/trend/groups, searchable/filterable violations, remediation and approval drawers, audit/evidence, data quality, mobile375/desktop1280 layouts. Manual proposal source is clearly labelled; no AI agent claimed.
- Latest Python suite: 45 passed, backend85.89% (rounded86%) coverage. Positive/negative cases separately parameterized for all12 rules. Additional tests cover expired auth, unauthorized/self approval, concurrency, rollback, exceptions and no historical mutation. Ruff passed. One TestClient/httpx deprecation warning remains.
- React production build passed. Real Playwright browser flow passed in23.2s: engineer login/filter/submit, approver login/approve, screenshots and mobile no horizontal page overflow. One clearly labelled browser-test simulated approval remains in the local DB. Temporary Python test users/proposals are cleaned up.
- Ollama0.40.25 with qwen3:1.7b verified previously: answer5.61s and structured get_violation(42) selection2.65s. think=false, context2048, output100; model unloaded afterward. No agent tool executed. No training. Groq key absent/optional.

## Current files and configuration

- backend: main.py, api.py, schemas.py, auth.py, services.py, database.py, Dockerfile.
- pipelines: generate_synthetic.py, run_pipeline.py, Dockerfile.
- frontend: Vite config/package+lock, src/api.js/main.jsx/pages.jsx/styles.css; nginx/Dockerfile; browser tests.
- infra/schema.sql, infra/setup_local.py. Compose db/api/frontend and data-profile pipeline.
- requirements-lock.txt pins installed Python dependencies; pyproject includes app and pipeline packages.
- .env is private, ignored, and contains randomized JWT/engineer/approver secrets; never print/upload. Existing database users are preserved by seeds; changing .env does not reset their password.
- docs/implementation_notes.md contains later teaching walkthrough, file/function responsibilities, decisions/trade-offs and teach-back questions. README documents setup, commands, boundaries and external sources.
- docs/verification.md records delivery checks; consult latest version before stating CI/container status.

## Git and execution status

User configured origin https://github.com/Leadyhere/Assignment_usefulbi.git. The repository is public and explicitly authorized for project upload. Local branchmain has no commits; tool cannot write .git metadata. Initial remote .gitignore commit created through the connected GitHub API (c1589c92c572396da9865faa75909f9bba2d4ecd). Source published at3d046412. PR#1 fix/ci-readiness addresses a browser navigation race; checkpoint303d644 passed full hosted CI run51422968884, including Docker builds and Compose startup. PR#1 was merged after its exact head passed; use the Actions link in docs/verification.md for current revision status. User explicitly requested stronger CI after observing old failed runs; do not dismiss the failure or claim future builds cannot fail.

Docker engine named-pipe access is denied in this tool session, although the user's already-running database is accessible. Full local Compose/image verification is not claimed. API and Vite were started by the assistant for browser tests on8000/5173. Check live readiness before reusing them; sessions may stop between chats.

## Next work

Finish delivery evidence, hosted CI and documentation consistency. Then phase7 implements local policy embeddings/retrieval, cited chatbot and evaluation; phase8 implements real bounded model-selected tools and traces, with optional explicit Groq review. AI tables exist but features/endpoints do not. Phase9 comprehensive evaluation/clean-clone check; phase10 Word runbook, slides, demo and student walkthrough. User target31December. No false claim that the whole assignment is complete at phase6.

## Rules for resuming

Inspect actual files, never print credentials, use only synthetic/public data, keep consequences simulated and independently approved. Record significant decisions with alternatives and evidence. Do not overwrite history to make compliance look better. Keep AI code disclosure accurate. Existing Git project files remain in this repository rather than duplicating evolving copies into Library.

## Latest reliability changes

CI now cancels obsolete branch runs, checks dependency consistency, limits job duration, retains machine-readable test reports and verifies container logins/roles/data through infra/smoke_stack.py. Browser regression waits for the intended route and filtered API result, without retries that would hide flakes. Laptop55432 and container5432 are correct; CI's separate service uses5432 so it can coexist with the Compose smoke DB on55432. PR#1 merged at dfe9870b843142cd2225de2a57510725eba2ca3b after its exact head804fc182 passed full CI run51423462347. Main now includes the browser fix. Additional user-requested CI hardening is being finalized separately. Local Git metadata remains unsynchronized due tool write restrictions; README provides safe initial fetch/mixed-reset commands for the user.

The strengthened browser test passed three consecutive local runs without retries (49.7seconds total). Additional HTTP stack smoke script is restricted to loopback hosts and ignores external proxy settings for these local requests.
