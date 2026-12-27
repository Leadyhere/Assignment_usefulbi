# Verification record

## Local final-review revision — 26 December 2026 (pre-publication checks)

The user confirmed that a fresh clone of the latest published project ran on their actual 8 GB laptop in **under 30 minutes**, excluding model download. The exact stopwatch time was not supplied or captured; this is user-reported AC-07 evidence. The local review did not change either folder's private passwords. Pre-review main was `1de30e5cab6db91bd7c7bf5d26977b50aa751d6b`, whose hosted run `51926750753` passed lint, 58 Python tests, browser integration, three image builds and Compose HTTP smoke. The user then authorized publication and final CI for this revision. Historical red runs refer to older commits; verify the exact final commit separately.

| Current check | Observed result / scope |
|---|---|
| Python suite against populated fresh-clone DB | 59 passed; backend line coverage 82.42%; one upstream Starlette/httpx deprecation warning |
| Ruff / dependency consistency | Passed / no broken requirements |
| React production build | Passed: Vite 7.3.8, 42 transformed modules |
| Backend fix | Manual tag correction with empty value now rejects before a pending record; configuration fixes still accept blank value |
| Agent audit | Local agent-created pending proposal now says agent submission, not manual; regression assertion added |
| Public Git history | Read-only scan of 25 commits and 141 distinct blobs for common credential/private-key patterns and sensitive filenames found zero flagged; bounded scan, not an exhaustive proof |
| RAG/agent samples | Prior 18-question RAG result and ten citation-valid agent samples retained; not rerun for this service/doc change |
| Word runbook | Supplied template filled; 18 Heading 1 sections, seven tables, two diagrams and no guidance placeholders detected |
| Word visual layout | Rendering blocked: LibreOffice `soffice.exe` and Word COM unavailable in this tool session; open locally for final page review |
| Local Docker | Engine named pipe unavailable to this tool session; user ran fresh setup and earlier published CI Compose smoke was green |

The college field in the runbook explicitly awaits candidate confirmation because candidate context and the assignment pack disagree. Slides, screenshots and student teach-back remain pending. This section records local pre-publication evidence; exact-head hosted result must be reported after it finishes.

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

Audit merge checkpoint: PR3 head0e9703a85f75c732a73315225da5c16ca9feebdc passed complete hosted CI51428676645 (47 tests,86.97% coverage, browser, all three images and complete Compose smoke) and merged as aa56a4f00a231dd214f2f352833270e5cb429975. Post-merge workflow is checked separately. https://github.com/Leadyhere/Assignment_usefulbi/actions/runs/51428676645

Final audit result: main aa56a4f00a231dd214f2f352833270e5cb429975 passed Python47 tests/86.97% coverage, frontend production build, expanded browser integration, all three Docker image builds and complete Compose smoke in run51429993157. https://github.com/Leadyhere/Assignment_usefulbi/actions/runs/51429993157 . PR run51428676645 also passed before merge. No phase7 changes. Local Docker named-pipe restriction and local Git metadata reconciliation remain environment limitations, not test failures.

Phase7 PR run51525810995 passed (51 tests,82.72% backend coverage, browser,3 images, Compose smoke), merged to main8bafa4146806214259060cd48b189ccfd7dfcfe3. Live local query: GOV-01 supported; absent vacation policy abstained. CI mocks model calls and does not download an Ollama model, so host RAG integration evidence is local. The Compose DB requires one explicit `docker compose exec api python -m backend.rag` indexing command after model install. Post-merge CI run51526418822 pending at note time.

Phases 8-9 checkpoint (25 December): PR5 merged at 78a121902dbf746710006e197c2bed626a03cfbe after full hosted run51586703947: 56 Python tests,82.44% backend coverage, browser, all three Docker image builds and full Compose smoke. Local RAG evaluation:15/15 expected,15/15 source-valid,3/3 unsupported abstentions (docs/rag_evaluation.json). Two actual local Ollama agent runs yielded pending synthetic drafts and traces; one after supplying prior evidence to the model. Optional Groq dual mode was only tested for missing-key fail-closed, not called with a real key. Private-value scan of proposed source yielded zero matches; read-only scan of12 earlier public commits found no obvious key patterns or private-key filenames. Post-merge main run51587365024 remains the final gate. Deep testing and final documents follow in the next session.
# Deep assignment audit, 24 December 2026

Publication checkpoint: PR #6 passed every hosted CI step at head `9f97e8eac7796ec7edfbf19b4e583452beba24b7` (run 51593510528) and merged as `4b59965f3b96bdd855454d917e791835a5cbb6b2`. The main push workflow also passed all steps (run 51594137602). The local Windows browser assertion passed, but its Playwright command hung during teardown and was interrupted; hosted browser integration completed successfully. This post-merge note is local until the next documentation publication.

Compared the application with the confidential assignment and student guidelines in the ignored local pack. This section supersedes earlier phase-specific pending statements. The assignment pack and personalized notes remain outside the public repository.

| Requirement | Current evidence | Limit |
|---|---|---|
| FR-M01–04, data/dashboard | 3,000 synthetic resources x 30 dated snapshots; 90,000 Silver observations, 1,080,000 Gold checks, 270 quality results; 24 positive/negative policy cases; Gold-backed dashboard/trend | Simulated dates, not real collection |
| FR-M05 / AC-12 | Local Ollama/pgvector, 18 evaluation questions; 18/18 expected/source-valid answers; retrieval hit@3 15/15 supported; unsupported 3/3 abstained; three assignment example topics included | Small fixed evaluation set; student policy authorship review pending |
| FR-M06 / AC-03,13 | Ten actual local agent runs: 10/10 valid source citations and pending simulated drafts; persisted trace includes tool name, bounded input/output and recommendation | Model run variability; Groq cross-check has no live-key test |
| FR-M07 / AC-04,11 | Role checks, independent approver and audit tested in API and real browser; exception approval remains human-controlled | Does not change cloud resources |
| AC-09 | 58 Python tests passed, 82.33% backend coverage; Ruff passed | Coverage is line coverage, not exhaustive behavior |
| Frontend | Production Vite build and Playwright engineer/approver workflow passed at desktop/mobile widths | No live browser flow for AI chat yet; API and local evaluation cover AI |
| DevOps / AC-07,08 | Previous main 78a1219 full hosted CI passed; Compose maps host 55432 to DB 5432 | Current revisions need fresh hosted CI; named-pipe permission prevents local Docker run; 8 GB clean-clone duration unmeasured |

Trace fix: agent tool inputs are stored with outputs, and proposed fix/exception steps are now visible to the officer. The production-tags example revealed a source gap: the existing six checks were correct but the RAG answer cited only classification. TAG-08 is an explicit summary of those six mandatory production tags, not a thirteenth executable rule. Reindexing produced 18 chunks, and the exact example now cites TAG-08.

Remaining acceptance/documentation: AC-06 is not applicable to the local-only build (no IAM policy used); document that clearly in the runbook. AC-07 must be measured on an 8 GB clean clone. AC-08 requires a green workflow on the eventual final commit. AC-14 needs final history scanning. The deliverable screenshots, Word runbook, 8–12 slide deck, 15-minute demonstration and student review/teach-back remain phase 10. Do not treat generated historical Gold or an exception approval as a real improvement; the UI labels projected outcomes as simulated.

## Final edge verification — 27 December 2026

This checkpoint tests the first three optional features and the rest of the application against the populated clean-check database. It does not alter the original folder's private credentials.

| Area | Result and boundary |
| --- | --- |
| Python/database | 65 tests passed, 83.38% backend line coverage. The tests cover invalid ID/page/date inputs, both roles, revoked tokens and changed roles, independent decisions and concurrent approval, exceptions and expiry states, owner inference conflicts, malformed data and stable identity, and rule evaluation. One upstream Starlette/httpx deprecation warning remains. |
| Historical load safety | A changed old partition is rejected before it can overwrite the accepted date's quality record. A new partition with a changed resource identity records a failed quality check and creates no snapshot. Two identical pipeline reruns loaded 0 and skipped 30 dates each. |
| Resource search | Literal `%` and `!` return no matching resource IDs rather than acting as wildcard operators. Inputs remain parameterized. |
| Live local AI | Ollama responded with GOV-01 and a citation for the bucket encryption question; a vacation-leave question produced no unsupported citation. A real agent run selected scoped tools and created a pending proposal, then the disposable user/run/proposal were removed. This is one local smoke sample, not a guarantee of future model responses. |
| Browser | Three Playwright tests passed twice: engineer proposal and independent approval; exception expiry and state filtering at desktop/mobile widths; expired-session sign-out; supported and unsupported policy-chat rendering. The chat UI test uses controlled HTTP responses; the live backend AI checks above are separate. |
| Build/config | Ruff, `pip check`, Vite production build and `docker compose config --quiet` passed. GitHub CI supplies the full image and Compose runtime check. |

The Windows Playwright process remained open after all three assertions passed and needed interruption during local web-server teardown. It did not report a failing test; hosted CI must confirm clean process exit. No real cloud resource or IAM policy was exercised. Optional Groq dual review was not tested with a live key.

