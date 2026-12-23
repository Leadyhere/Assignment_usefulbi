# Verification record

23 December 2026. Results below are actual local observations, not claims of student understanding or full-assignment completion.

| Check | Observed result |
|---|---|
| Bronze/Silver counts | 3,000 resources, 30 daily partitions, 90,000 Silver records |
| Gold rule results | 1,080,000 = 90,000 x 12 |
| Quality | 270 results; all passed; nine checks per day |
| Idempotent rerun | Loaded 0, skipped 30; no duplicate partitions |
| Score reproducibility | Entire posture JSON identical across rerun |
| Latest snapshot | 2026-11-30: 20,765 PASS, 5,565 FAIL, 9,670 NOT_APPLICABLE; 78.86% |
| Python | 45 tests passed; backend 85.89% line coverage; one TestClient/httpx deprecation warning |
| Ruff | Passed for backend, pipelines, tests and infra |
| React | Production build passed |
| Real browser | Engineer login, rule filter, draft, different approver login/approval, audit/evidence and projected result passed |
| Responsive | Dashboard at 1280 and 375 px; 375 px has no horizontal page overflow; tables scroll inside panels |
| Compose syntax | `docker compose config --quiet` passed |
| Ollama | qwen3:1.7b response 5.61s; structured tool selection 2.65s; separate smoke checks, not RAG/agent evaluation |

Posture SHA256: `7c823020a9e0624c504ef9a9e8383fab29d32968b0973a63dd3e0be8c8d233ff` (sorted JSON with ISO date strings). Quality-check timestamps may change on rerun; compliance evidence does not.

The browser test left one clearly labelled simulated approval using seeded demo users. Python integration tests clean up their own temporary users/proposals. Local screenshots are in ignored `frontend/test-results/` and CI is configured to upload browser evidence as an artifact.

## Hosted and environment checks

Source published at commit 3d0464129436542d94a497c8129fdf0b534ffb3d. First Actions run51364985643 passed installation, lint, complete data generation/loading/rerun, Python tests and React build, but browser verification failed: the test selected the previous page's Rules control before SPA navigation completed. The test now waits for the Violation explorer heading, and Playwright manages server readiness. The fixed checkpoint303d644 passed the complete hosted run51422968884, including browser verification, all three images and Compose startup. Newer revisions are validated independently; consult the current Actions result below. Container pipeline storage was also changed to a named Bronze volume to avoid Linux bind-mount ownership problems.

The tool session cannot access the local Docker engine named pipe. It can access the already-running PostgreSQL database and run API/UI processes. Full local image builds/Compose startup are therefore not claimed. CI includes actual image builds and a complete Compose smoke test to verify on its runner; this is distinct from measuring clean-clone startup on the user's 8 GB laptop.

## Scope still outside phases 3-6

Policy RAG and embeddings, model-selected remediation tools/traces, dual-provider review, RAG/agent evaluation, final Word/PPT deliverables and student walkthrough remain later work. Reserved SQL tables and manual policy citations are not evidence that those AI features exist.

## CI reliability follow-up - 24 December 2026

- Failed runs51364985643 and51422851054 stopped at the same browser filter assertion on the earlier revision. Backend/data tests and React builds passed. Rerunning an old failed commit does not apply code from a fix branch.
- The test waits for the destination page, the exact filtered API response and the selected rule value, then checks both returned rule codes and rendered rows. Assertions remain strict; retries are zero.
- Playwright owns server readiness and fresh servers in CI. The job has a20-minute deadline, dependency consistency checks, a coverage gate and persistent JUnit/coverage/browser evidence. Concurrency cancels obsolete runs for the same branch.
- `infra.smoke_stack` verifies the built stack via HTTP: readiness, unauthorized401, both logins/roles, engineer403, actual30-day Gold scores, twelve rules, policy filtering,270 quality checks and SPA route fallback. It never logs passwords/tokens.
- Browser test artifacts are excluded from both Git and Docker build context. Submitted password fields clear promptly.
- Current workflow results: https://github.com/Leadyhere/Assignment_usefulbi/actions . Historical red runs remain visible; inspect the branch and commit before comparing results.

### Database ports

| Connection | Host / port | Reason |
|---|---|---|
| Laptop Python to Docker DB | 127.0.0.1:55432 | Host5432 was unavailable on this laptop |
| API/pipeline container to DB | db:5432 | PostgreSQL's internal listening port |
| GitHub Python tests to isolated service DB | 127.0.0.1:5432 | Fresh runner's separate test service |
| GitHub Compose smoke stack DB | 127.0.0.1:55432 | Same mapping as the laptop; avoids collision with service DB |

`55432:5432` means host port55432 forwards to container port5432. Changing internal API settings to55432 would break container networking. The logs show database readiness and passing DB tests, so the reported browser failure was not a database-port error.

24 December checkpoint: exact PR#1 head804fc182d38f701ef927e78f3176c29fbf0bfe52 passed full CI run51423462347 and was merged into main at dfe9870b843142cd2225de2a57510725eba2ca3b. The subsequently strengthened browser regression passed three consecutive local runs with retries disabled (49.7seconds total).

Final hardening checkpoint: https://github.com/Leadyhere/Assignment_usefulbi/actions/runs/51424561619 passed all steps at d5a9d39e8aed31a7aca0850042e45a3e620679f5. PR#2 merged to main as441cc494375dd72448997ba0d4a8a2d351d6a1a9. This local post-publication entry records the actual resulting commit; the post-merge run is verified separately.

Final observed result (24 December 2026): main commit441cc494375dd72448997ba0d4a8a2d351d6a1a9 passed the entire post-merge workflow: https://github.com/Leadyhere/Assignment_usefulbi/actions/runs/51425364128. Python45 tests/85.89% coverage, browser integration, all three images and authenticated Compose smoke checks passed. Local database connection was verified on55432 and POSTGRES_HOST/POSTGRES_PORT were made explicit in the private.env without changing credentials. Next implementation work is phase7; local Git metadata reconciliation remains the documented user-terminal step.

## Phase 6 edge-case audit - 24 December 2026

Reproduced and fixed: oversized pagination returned misleading503 database errors; simulated tag corrections updated normalized tags but left the flattened evidence field stale; the violation date default was labelled All dates although the API returns the latest snapshot.

API pagination now has a finite upper bound and record IDs match PostgreSQL bigint bounds. Invalid inputs return422 before SQL. Simulated copies keep both tag representations consistent while original history remains unchanged. The UI default says Latest snapshot.

Fresh local checks:47 Python tests passed,86.97% backend coverage; pip check and Ruff passed; React production build and expanded browser integration passed (16.2seconds, zero retries). Added checks cover extreme IDs/pages, invalid enum/date inputs, nonexistent filters, normalized simulation evidence, timezone/duration/blank-controls exception validation, empty violation and quality screens, and recovery after clearing filters. Existing tests cover independent approval, concurrent decisions, rollback, expired tokens and unchanged history.

Compose configuration validates; authenticated development-stack HTTP smoke passed. Local Docker engine access remains unavailable to this tool session. New hosted image builds and complete Compose smoke are required before merging this audit. No phase7 RAG work was implemented. CI verifies local deployment; no production CD destination is configured. These checks reduce regressions and do not establish that all possible bugs are absent.
