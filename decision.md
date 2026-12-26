# PolicyGuard - Decision register (ADR log)

## Current decision reconciliation — 26 December 2026

This file preserves historical proposals and their original dates; **their old Planned or pending labels are not current status**. The source and current `architecture.md` supersede tentative names and paths below. The implementation uses Psycopg and explicit SQL (not SQLAlchemy), `backend/rag.py` and `backend/agent.py` (not a separate `ai/` package), local Ollama by default and optional agent-only Groq dual review (not hosted-only chat). Seventeen original policy sections became eighteen after TAG-08. The local setup/CI evidence is in `docs/verification.md` and the current delivery status is in `phases.md`.

ADR-43 (implemented locally, final CI pending): reject manual tag FIX drafts with no human-confirmed replacement value before creating a pending row. Configuration fixes need no value. This matches the agent's earlier guard and avoids dead-end approvals; a regression test checks no draft was persisted. Agent-created proposals now have accurate audit wording instead of being labelled manual.

ADR-44 (documented): the project remains a local, synthetic simulation with immutable historical Gold scores. A reported fresh setup under 30 minutes on the user's 8 GB laptop supports AC-07, but the exact timer was not captured. The user authorized publication and final CI after local review. Optional Groq dual mode has no real-key evidence.

Last updated: 23 December 2026 (Asia/Kolkata).

Purpose: record significant project decisions and why they were made. ADR means Architecture Decision Record. Read this alongside architecture.md (how the system is designed), project_requirements.md (what must be built) and memory.md (actual progress).

Status meanings: Implemented = code/data exists; Verified = actual checks recorded; Planned = chosen design, not yet built; Proposed = detail still to finalize; Superseded = earlier choice replaced. Student review and understanding are tracked separately. A decision recorded here is not proof of implementation or student approval.

## Decisions to date

All entries below were recorded on 22 December 2026 from the assignment, project discussion and verified generator work. Choices proposed by the assistant are identified as such; no unperformed experiments or student approvals are claimed.

| ID | Decision and status | Why we chose it / alternative and trade-off | Origin / next verification |
|---|---|---|---|
| ADR-01 | Complete all mandatory features; personal target 31 Dec, official deadline 2 Jan. Planned | Meet the company's full rubric. Optional features must not displace required work; compressed 25-41 hour schedule risks delays. | User direction and brief; track actual progress in phases.md. |
| ADR-02 | Local Docker Compose deployment; no real AWS scan initially. Planned | Brief accepts local execution; avoids cloud cost and credentials. Alternative real AWS adds integration and operational effort; no live-cloud demo in initial scope. | Assistant proposal aligned with brief; verify clean-clone startup on 8 GB RAM. |
| ADR-03 | Python seeded synthetic generator, 3,000 stable identities × 30 daily snapshots. Implemented/verified | Generates reproducible fictional history in one run without real resources, AI calls or waiting 30 days. Seed 42; 1-30 Nov 2026 chosen as simulated dates. Trade-off: simplified fixed population and configuration changes. | User requested immediate generation; assistant chose seed, dates, schema details and simulation probabilities. Counts, checksums and full rerun verified; six generator tests passed. |
| ADR-04 | One Bronze JSON file per day; small sample and manifest; raw snapshots ignored by Git. Implemented/verified locally | Daily partitions are easy to inspect and process on limited RAM. Alternative single 90k-row file is less convenient for partition reruns. Manifest supports integrity checks; generator recreates raw data. | Assistant design; 30 dated files, 90,000 records, 36,681,023 bytes including sample/manifest; Git history check still pending. |
| ADR-05 | Bronze -> typed Silver -> deterministic Gold; process daily partitions. Planned (Bronze exists) | Separate original inputs, clean records and business results; preserve lineage. Avoid invalid data being confused with policy violations. Idempotent loading prevents duplicates. | Assignment and assistant design; verify at least five persisted quality checks, data lineage and pipeline reruns. |
| ADR-06 | Evaluate policies using ordinary Python rule functions, not LLM scoring. Planned | Predictable, auditable and cheaper than 90,000 model requests. Alternative LLM-based scoring could vary across runs. Trade-off: maintain explicitly defined rules and applicability. | Assistant design; implement/test at least 12 rules and reproducible score calculation. |
| ADR-07 | React/Vite UI + FastAPI/Pydantic backend + SQLAlchemy/PostgreSQL. Planned | Matches assignment and familiar backend tools. UI handles display, routers handle HTTP, services handle business logic, database stores state. Alternative Angular is allowed but React selected for this project. | Assistant recommendation; versions and build not tested. |
| ADR-08 | PostgreSQL with pgvector for both app data and policy vectors. Planned | One database reduces services and memory overhead versus an additional vector database. Trade-off: configure vector schema/indexes correctly. | Assistant design; verify retrieval and relational constraints. |
| ADR-09 | Three original synthetic policy documents; RAG embeds policy chunks only. Planned | Retrieval provides citations and allows policy updates without training. Query resource records through SQL tools instead of embedding every inventory row. Alternative fine-tuning is unnecessary for this requirement. | Assignment and assistant design; choose chunk strategy, local small embedding model, evaluate 15+ questions including 3+ unsupported. |
| ADR-10 | One configurable model adapter, Ollama local default and optional Groq hosted development provider. Planned | Meets local-default guidance and accommodates 8 GB integrated-graphics laptop. Both can receive chat/tool requests through adapters; exact model capability depends on selection. Alternative only hosted would omit the local default path. Local model trades RAM/latency for offline inference; hosted trades local compute for network/quota/key dependency. | User discussed and accepted dual-provider direction; no installation or inference test yet. Select models after compatibility, tool-calling and resource benchmarks. Do not require paid key or call both per request. |
| ADR-11 | Pretrained LLM and pretrained local embeddings; no training/fine-tuning. Planned | Assignment evaluates grounding, architecture and evaluation; existing models suffice as a starting point. RAG provides context at request time. Trade-off: model quality still affects output and must be tested. | Brief and discussion; verify citations, refusal and tool selection; not a claim that models are installed. |
| ADR-12 | RAG chatbot and one separate remediation agent with LangGraph or equivalent. Planned | Chat answers policy questions; agent selects multiple permitted tools and creates a draft. Alternative single LLM call does not meet agent requirement. Trade-off: step/time limits, trace and errors need handling. | Brief and assistant design; actual framework/version and bounded tool-loop tests pending. |
| ADR-13 | Server-enforced approver role, transactional approval/audit, simulated actions only. Planned | AI must not approve itself or change real cloud resources; frontend hiding alone cannot enforce security. Preserve historical observations and distinguish exceptions from technically compliant states. | Mandatory brief requirement; verify 401/403, audit, legal transitions and bypass prevention. |
| ADR-14 | Compact 16 application-file map, grouped by cohesive responsibility. Planned; earlier ~30-file proposal superseded | User requested fewer files. Combine related route objects, services, pipeline functions and UI components; preserve separate model adapter, API/service boundary and schemas/persistence. Trade-off: longer modules need named functions/classes and clear sections. SOLID is about responsibilities/dependencies, not file count. | User correction; exact merge map in architecture.md; no placeholder implementation files created. |
| ADR-15 | Use established libraries, simple functions and SOLID principles where useful. Planned | Avoid reinventing authentication, ORM or framework functionality and unnecessary abstractions. OCP rule registry, LSP provider contract, ISP restricted agent tools, DIP injected dependencies, SRP clear functions. | User direction; review as implementation progresses. |
| ADR-16 | Keep environment credentials outside Git; CI secrets; synthetic inputs only. Planned (initial .gitignore exists) | Protect secrets and assignment material; no real/protected attributes or confidential policy PDF sent to runtime models. Alternative committing a real .env would expose credentials. | Mandatory brief requirement; secret-history check and final CI pending. |
| ADR-17 | Tests during each phase, final real evaluation and learning/AI assistance records. Planned (generator tests run) | Supports reproducibility and reviewer questions; distinguish assistant-generated, assistant-tested and student-validated code. Do not fabricate coverage, correctness or learning. | User and brief; generator six tests passed; student teach-back pending, final 60% backend coverage and AI evaluations pending. |
| ADR-18 | Six living Markdown project records, including this decision log. Implemented documentation | Separate requirements, design, development rules, phases, progress and decision rationale; update only relevant files. Reuse this log in the final technical runbook rather than create one file per ADR. | User requested decision.md; keep prior decision history when a choice changes. |

## Proposed details to finalize during HLD/LLD

Database design decisions added 23 December 2026 (assistant proposals, planned; not implemented):

| ID | Decision | Reason and trade-off | Verification pending |
|---|---|---|---|
| ADR-19 | Separate resource identity, daily snapshot batch and daily resource observation | Preserve history and avoid duplicating stable identity columns; alternative flat daily table is simpler but repeats identity and weakens lineage. More joins required. | 3,000 identities, 30 batches, 90,000 observations; unique keys and FK tests. |
| ADR-20 | Store versioned rule definitions/outcomes and precomputed account/team/rule daily counts | Reusable Gold queries; count aggregation gives mathematically correct filtered scores. Alternative recomputes on every request; extra storage and batch load time are trade-offs. | Two-run deterministic scores, zero-applicable group, filter/pagination and actual query performance. |
| ADR-21 | Store draft, exception, audit and agent-run records separately | Preserve who acted, source-linked violations and bounded model traces. Alternative single mutable status field loses evidence. Keep trace/citation payloads JSONB for simpler schema while validating them in the service layer. | Role/transition/audit tests, valid citation and trace tests. |
| ADR-22 | Keep raw/observed history unchanged; simulated impact is separate evidence | Approval cannot retroactively fix historical observations or grant real access. Alternative overwrite would misrepresent compliance. Projected impact has to be clearly labeled and independently computed. | Approved fix recheck, no history mutation, exception separate from technical PASS. |
| ADR-23 | Use unique daily partition keys and source checksums; reject conflicting historical inputs | Replays of identical data are safe, and changed inputs cannot silently replace evidence. Trade-off: deliberate revisions require explicit handling. | Rerun idempotency; conflict and failed-ingestion tests. |

- Rule catalog thresholds and policy text, pass/fail/not-applicable semantics, exception duration and score denominator.
- ER diagram, table responsibilities, grain, key fields and indexes are now proposed in architecture.md; SQL schema and database tests remain pending.
- API request/response contracts, authorization matrix, common error shape and pagination now proposed in architecture.md. Implementation and tests pending.

| ID | Decision (23 December 2026; proposed by assistant, not yet implemented) | Reason and trade-off | Verification pending |
|---|---|---|---|
| ADR-24 | Use 14 planned REST endpoints and reusable domain routers/services | Covers required screens and actions without separate endpoints per widget. Typed responses make the frontend predictable; grouped modules need clear functions. | OpenAPI contracts, frontend integration and status tests. |
| ADR-25 | Paginate lists (20 default, max 100), filter in database, use latest historical date by default | Avoid transferring 90k observations; simulated November data should display despite current calendar date. Offset pagination is simple; measure if very deep pages need improvement. | Count/filter/empty page and 30-day trend tests. |
| ADR-26 | Bearer JWT, server-side stored active role, distinct approver from requester; shared error/request-ID envelope | UI alone cannot authorize; separate duties prevent self-approval and predictable error handling aids troubleshooting. Extra permission/atomic transition checks required. | 401, 403, 409, audit, concurrent decision and log redaction tests. |
| ADR-27 | Bounded synchronous draft API with persisted agent trace and validated citations | Simple demo interaction; failed model requests visible and no uncited draft created. Trade-off: frontend must show loading and handle timeout; background jobs can be considered if measured latency requires them. | Timeout, failure trace, grounded draft and no-bypass tests. |
- Draft, pending, approved simulated execution, granted exception and rejection transitions; transactional audit and concurrent approval handling.
- Precise model IDs, local embedding selection, tool-call compatibility, timeout/step/context budgets, Docker and dependency versions. These require actual setup/verification; do not claim a specific model fits laptop yet.

## ADR-29 — Version-1 policy catalog and equal-weight score (23 December 2026)

Proposed, assistant-drafted; student review pending. Seven tagging and five configuration checks using existing dataset fields, stable policy IDs, explicit applicability and severity. Allow ap-south-1/ap-southeast-1, production/staging/development; 30-day idle cutoff for instances/volumes. Equal-weight applicable check score is explainable and reproducible; severity remains a separate priority indicator. Alternative weighted scoring would require justified weights; inferring missing tags could hide violations. Verify 12 positive and negative rule tests, applicability, boundary values, aggregate count correctness and exact policy-document alignment. No implementation or score computed.

## ADR-30 — Temporary exception baseline (23 December 2026)

Proposed assistant choice, fictional policy: maximum 30 calendar days, documented scope/owner/reason/controls, public website exception considered only for explicit public classification and documented need, no missing-owner waiver, no automatic renewal. Officer approval required. Technical FAIL stays visible; any simulated fix's projection stays separate from history. Alternative overriding score would misrepresent compliance. Verify role/state/date conditions, expiry, audit and immutable history in workflow tests. State machine subsequently proposed in ADR-31.

### ADR-29 rationale per rule (23 December 2026)

The assignment requests coverage of tags, encryption, public access, region and idle resources. The assistant proposed these specific fictional checks because they use generated fields and produce explainable, testable failures. They are not actual company policies or universal cloud requirements.

| Rule | Why chosen |
|---|---|
| OWNER_REQUIRED | High: identify the accountable owner who can review a problem. |
| TEAM_REQUIRED | Medium: route reviews to a team and group results by team. |
| ENV_REQUIRED | Medium: distinguish production from testing/development and establish context for other rules. |
| ENV_ALLOWED | Medium: standardized production/staging/development labels prevent inconsistent filters. Sandbox demonstrates a present but noncompliant value; missing is caught separately. |
| COST_CENTER_REQUIRED | Medium: link inventory to a budget category without claiming actual spending. |
| PROJECT_REQUIRED | Low: identify the project using each resource for inventory grouping. |
| PROD_CLASSIFICATION | High: require explicit handling category (public/internal/restricted) in production, rather than guessing sensitivity. |
| BUCKET_ENCRYPTION | High: verify required stored-data protection flag for buckets. |
| VOLUME_ENCRYPTION | High: separately verify disk protection; instance encryption is not a meaningful field in the dataset. |
| BUCKET_PRIVATE | High: public access may expose data unintentionally; private-by-default with a documented website exception option. |
| REGION_ALLOWED | High: demonstrate an organizational deployment boundary. India/Singapore choices fit the fictional APAC scenario; recognized us-east-1 can be structurally valid but noncompliant. Not a legal residency claim. |
| IDLE_LIMIT | Medium: unused instances or volumes may waste resources. A 30-day cutoff is explainable and tests sustained inactivity; no automatic deletion or cost claim. |

Alternatives: more checks, different thresholds or severity-weighted scoring. Start with 12 clear rules to meet the requirement, keep scoring transparent and simplify evaluation. The thresholds, region/environment labels, classifications and severity are assistant-proposed choices pending student review. Exception duration is independently chosen as a short review window. Verify each rule against policy text, positive/negative examples and boundary tests.

## ADR-31 - Independent human approval and explicit simulation (23 December 2026)

Proposed assistant design expanding ADR-13/22/26/30. Expiring signed bearer tokens and stored active roles authenticate users; restrict decisions to an independent approver even in dual-model review. Both roles can request drafts. One terminal decision per pending proposal, with row-level concurrency control and atomic audit/effect persistence. Frontend-only checks or automatic AI decisions cannot enforce separation of duties. A synchronous decision transaction avoids duplicate grants and partial audit records; approval remains distinct from model inference. Only validated hypothetical changes can produce projected scores. Region migration and idle cleanup remain simulated plans without invented outcomes. This protects historical evidence and avoids misleading compliance. Recheck expiry at display; no automatic renewal. Trade-offs: sign-in, human review and revision workflow, with transaction tests needed. Verify auth, self-decision prevention, concurrent decisions, rollback, no-history-mutation and expiry. No implementation or test yet.

## ADR-32 - Section-based local RAG and exact retrieval (23 December 2026)

Proposed assistant design. Embed the three original fictional policy documents by named section, at most 200 words per chunk, 30-word overlap only for long sections. Keep citation IDs/revisions stable and retrieve four passages using exact cosine similarity plus optional document metadata filtering. Small corpus makes exact pgvector search sufficient as a starting point; approximate indexes, separate vector service and embedding 90,000 structured observations introduce unnecessary complexity. Query resource facts through database tools instead. Candidate small local pretrained embedding model: sentence-transformers/all-MiniLM-L6-v2; confirm compatibility/actual dimension and hardware before choosing. No model training. RAG answers only from retrieved evidence, declines unsupported questions and validates citation provenance; relevance cutoff/tuning and actual grounded correctness are empirical. Verify minimum 15 questions including three unsupported, retrieval hits, citations, measured latency and local/dual mode behavior. Chunk size/top-k/model candidate are proposals, not measured optima.

## ADR-33 - Model-selected bounded tools and validated draft boundary (23 December 2026)

Proposed assistant design. LangGraph or equivalent runs four scoped tools (get_violation, get_resource, search_policy, draft_remediation), selected by primary model. The draft tool produces a validated candidate only; service persists final pending record after evidence/action checks and any required second review. Separate draft generation from human decision because LLM output is untrusted. Alternatives: fixed pipeline lacks genuine model choice; unrestricted SQL/cloud actions undermine safety; repeated Groq review increases latency/quota without guaranteeing truth. Starting limits six model iterations, eight tool calls, 180-second total deadline, one concurrent inference and one optional review. Measure performance on actual laptop and adjust openly. Persist real tool trace incl. failures (not hidden reasoning); validate scope, citation IDs and allowed actions; no automatic approval, real writes or unverified draft on timeout/disagreement. Verify normal and failing tool runs, ten cited samples, role separation, measured latency and provider capabilities. No inference/implementation yet.

## How to add or revise a decision

### ADR-28: Optional Ollama-first, Groq-second review (23 December 2026)

- Status: planned, user-requested; no model calls or benchmarks performed. Supersedes the single-provider-per-request limitation in ADR-10 for dual_review mode only. Preserve single-provider local and hosted modes, with Ollama default to satisfy company guidance.
- Problem: one model may return a wrong or unsupported policy answer/proposal. The user suggests a second model checks the original answer.
- Choice: use Ollama as primary generator/agent in dual_review mode, then ask Groq to independently compare the final output with the same retrieved policy evidence and synthetic facts. Validate citations and supported actions using backend code; unresolved/disagreement or unavailable reviewer is explicit, not confirmation. No model vote replaces actual tests or human approval. A model reviewer is not authentication.
- Alternatives: single local provider (low network dependency, limited hardware); single hosted provider (less local compute, quota/Internet); dual review (additional check, higher latency/cost/quota and still requires local inference). Neither guarantees correctness.
- Why: respects user preference, preserves the no-paid-key local path and gives a testable second review signal. Reviewer sees only student-written synthetic policy context/facts, no secrets or private company material. Reviewer only checks final candidate, never executes tools or approves actions.
- Verification: compare local-only vs dual review with grounded RAG questions and remediation samples; measure factual correctness, citations, disagreements, latency, reviewer failure handling and 8 GB workload. Final model selection and configuration after setup and actual tests. No additional application modules required.

Record ID/date, problem or requirement, decision, who requested or proposed it, alternatives, reason/trade-off, status and verification or next step. Record later changes as a new entry referencing the superseded ID; do not silently rewrite history. If an earlier statement disagrees with actual code, check code and update the record. Keep credentials and private company material out of this file.

## Sources

### Local model smoke-test result

qwen3:1.7b retained as the initial local candidate after two successful actual calls: short answer 5.61 seconds; structured get_violation call with integer ID 42 in 2.65 seconds. These are single-call measurements, not average latency or agent accuracy. Bounded context 2048/output 100, temperature 0, thinking disabled; model unloaded after tool test to release memory. Tool function was not executed. Provider settings saved locally; full model adapter/RAG/tool-loop implementation remains later work. GitHub target confirmed public; no confidential pack, credentials or unreviewed project files uploaded. Local remote setup blocked by .git/config permissions.

### Setup candidate: qwen3:1.7b through Ollama

Assistant selected the small qwen3:1.7b model as a candidate for the 8 GB laptop because the official Ollama listing advertises tool support and approximately 1.4 GB download size. Runtime memory is larger than download size; suitability is unverified until response, latency and tool-call checks run. Download started through the local API; no inference result claimed. Use think=false and bounded context/output for initial smoke tests. This does not require model training or change the optional Groq reviewer plan. Source: https://ollama.com/library/qwen3:1.7b and https://docs.ollama.com/api/chat.

Current project_requirements.md, architecture.md, rules.md, phases.md, memory.md and README.md; supplied assignment/guidelines and the project conversation. Detailed acceptance IDs and module roles remain in their respective documents. No new implementation was performed for this log.

## ADR-34 - Accelerate phases 3-6 and defer teaching (23 December 2026)

User explicitly authorized autonomous implementation through frontend today. Assistant writes and tests code now; explanations are saved in docs/implementation_notes.md. Student understanding remains pending and substantial AI assistance is disclosed. Earlier run-every-command-yourself learning instructions are superseded for this task. No mandatory AI/evaluation/submission requirements are removed.

## ADR-35 - Explicit SQL, shared pure rules and PostgreSQL layers

Assistant implementation choice: Psycopg parameterized queries, COPY daily batches, a v1 SQL initializer and shared evaluate/score functions. Alternatives: ORM and separate services. Current scope benefits from visible SQL/transactions and fewer abstractions. Trade-off: future migrations and queries must be maintained explicitly. Silver/Gold are tables, not additional large JSON copies. Identical input partitions skip; changed historical input rejects. Checksums and stable identities protect lineage. Tests show identical Gold scores on rerun and no duplicates.

## ADR-36 - Manual proposal workflow before agent integration

Phase 5 implements the final approval boundary using human-entered, policy-cited templates. This allows UI/auth/audit testing before models exist. Templates are explicitly labelled manual; no fake AI reasoning or traces. Fixes reevaluate a copied observation, exceptions retain FAIL, region/idle actions remain plans only. Alternative automatic mutation was rejected because history and human approval must remain intact. Tests cover independent roles, self-approval, repeated/concurrent decisions and rollback.

## ADR-37 - Compact React workspace and in-memory sessions

Assistant chose React Router, one API adapter, shared page helpers and CSS charts for the single 30-day series. No heavyweight chart or UI library is needed. JWT stays in memory instead of persistent browser storage; refresh requires login, an intentional convenience trade-off. Pages show server data, loading/empty/error states and responsive tables. Real browser tests cover the two roles and 375/1280 widths.

## ADR-38 - Remote publication without bypassing local Git restrictions

User authorized the specified GitHub repository. Local .git writes and Docker engine pipe access are restricted in this tool session. Use the connected GitHub API for authorized source publication and hosted CI, while excluding .env, full raw data, installed dependencies and confidential assignment files. A local terminal Git commit/push may still be needed to reconcile local history; never claim it happened if only remote publication succeeded. Docker image build/runtime evidence must come from actual hosted checks or later local execution.

## ADR-39 - CI readiness, exact-response checks and isolated ports (24 December 2026)

User requested robust CI after repeated red runs. Root cause in inspected runs: test navigation raced with a similarly named overview filter; data/auth/Python/build checks had passed. Use destination-page assertions plus the exact filtered HTTP response and UI rule value, not sleeps or automatic test retries. Playwright starts fresh ready servers in CI. Keep a20-minute job timeout, dependency checks, JUnit/coverage/browser reports and concurrency cancellation for superseded branch runs. Add authenticated HTTP smoke checks of the built Compose stack. CI's service DB5432 and Compose host DB55432 intentionally coexist; containers always use db5432. Alternative of changing every5432 to55432 would break internal connections. Old red runs are preserved as history; final completion is tied to a specific green revision, not an arbitrary successful run.

## ADR40 - Consistent simulation evidence and bounded HTTP inputs

A simulated tag correction must update both its normalized tags and its flattened evidence field. Otherwise an approved environment change reports two different after-values despite a correct rule result. Keep history immutable and test both representations. Bound pagination and identifiers before SQL so invalid extreme input is a422 client error rather than a misleading503. Label the violation date default Latest snapshot to match the actual API contract. Changes verified with regression tests during the24 December phase6 audit.

ADR41: Use one policy section as a chunk because the corpus has 17 short, individually cited clauses. Use pgvector and small Ollama all-minilm for local embeddings; qwen3:1.7b selects a cited section. Require vector similarity plus lexical overlap and display exact policy wording to prevent unsupported model additions. Retain a clear abstention for absent topics. No real company policies or records are indexed. Re-index explicitly after edits.

ADR42: Bound the local agent to a single synthetic violation, four allowlisted tool names, six model turns, 170 seconds, and one concurrent local inference. The model selects names; the server supplies inputs and validates cited evidence and draft eligibility. Persist failures and tool traces. An optional Groq second opinion is strict: no key, timeout or disagreement creates a draft. Human approval remains separate from either model's agreement.
# ADR 41 — Evidence-first assignment audit (24 December 2026)

The company example asks for all mandatory production tags. The individual TAG-01–07 rules existed, but the policy retriever answered with classification only. Add a documented TAG-08 summary section that names the six mandatory tags and explicitly says it is not a new executable check. Reindex the existing local policy store. Preserve twelve deterministic rules and a non-fabricated history.

Record allowlisted agent tool inputs alongside outputs so the stored trace is useful for review, without recording model hidden reasoning. Offer concrete proposed steps as advisory text; only the authenticated officer can approve a simulated result. Verify ten real local runs and eighteen RAG questions. Withhold clean-clone and final CI claims until measured.

