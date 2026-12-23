# PolicyGuard - Architecture

Last updated: 23 December 2026.
Status: data pipeline, database, authenticated API, approval workflow and React screens implemented through phase 6. AI retrieval/model adapters/tool loop below remain planned for phases 7-8. Student review remains pending. The implementation reconciliation below supersedes older proposed module names/contracts.

## HLD and flow

Presentation: React screens call FastAPI; they never access PostgreSQL or model credentials directly.
Application: domain routers validate HTTP requests and authentication; services own compliance queries and approval transitions.
Data/AI: pipeline transforms Bronze to Silver to Gold; PostgreSQL stores app records, results, vectors and audit traces; RAG/agent modules use shared retrieval and model adapters.
Cross-cutting: environment configuration, Docker, CI, logs and tests.

Inventory -> quality checks -> normalization -> deterministic policy evaluation -> stored Gold results -> API -> dashboard.
Question -> policy retrieval -> configured model -> cited answer.
Violation -> bounded agent tool loop -> draft/pending -> authorized officer decision -> simulated outcome plus audit.

## Optional two-stage AI review (user direction, 23 December 2026)

This is model cross-checking, not user authentication. Ollama is the local model runtime; Llama is one possible pretrained model family. Groq is the hosted inference provider. Exact compatible models are still to be tested. This revises the earlier single-provider-per-request proposal without requiring a paid or hosted key for the local default.

Three explicit configuration modes through the shared ai/llm.py adapter:
- local: Ollama only; default supported path (no hosted key).
- dual_review: Ollama generates first, Groq reviews the final candidate against the same retrieved policy passages and relevant synthetic resource facts. Recommended user-requested mode when hardware and quota allow. For agent runs, Ollama selects tools and generates the draft; Groq reviews the completed candidate, not every tool call.
- hosted: Groq only, explicit optional mode for constrained hardware; never silently switch a dual-review request into hosted mode.

```mermaid
flowchart TD
    A[Query or violation] --> B[Retrieve policy and relevant facts]
    B --> C[Ollama generates candidate]
    C --> D[Groq reviews candidate against evidence]
    B --> D
    D --> E{Review result}
    E -->|Agrees or supported correction| F[Backend checks citations and allowed action]
    E -->|Disagrees or unavailable| G[Show unresolved review; no reviewed draft]
    F --> H[Chat answer or pending draft]
    H --> I[Human approval for consequential action]
```

Review input is bounded: question/violation facts, retrieved policy excerpts with identifiers, and candidate output. Do not send entire databases, private assignment PDFs, credentials, personal information, or unrestricted tool access to a hosted reviewer. The reviewer returns a structured verdict (agree, correction, unresolved), explanation, proposed correction and citation IDs. A correction must use supplied evidence; backend verifies citation IDs and action schema/allowlist. Agreement is not proof of truth; automated citation validation checks provenance, not all factual claims. Evaluate actual grounded correctness and human review separately. For unresolved, do not present the result as confirmed and do not submit an exception/fix as cross-checked; surface disagreement. If Groq times out or hits quota, show review_unavailable and allow an explicit user/config switch to local-only; never silently label it reviewed. Exact error/response contracts will be finalized with agent/workflow design. Human approval remains mandatory regardless of model agreement.

Record provider/model IDs, review verdict, supporting citations, latency and errors in agent_runs.trace; expose review status in chat/draft responses and assistant panel. No additional application file required; ai/knowledge.py and ai/agent.py orchestrate the shared adapter, reviewer has no approval tool. Keep bounded timeout/concurrency and at most one reviewer call per candidate (no model debate loop). Review adds network/latency/quota dependencies and retains the local compute requirement. Benchmark both modes on 8 GB RAM and measure citation correctness, disagreements, time and quota/error behavior, including unavailable reviewer; do not infer improvement from model agreement alone. Local-only path remains usable without hosted credentials.

The approval transaction belongs to the workflow service. The model and agent tools cannot approve, grant exceptions or invoke real cloud write APIs. UI visibility is supplementary; backend authorization is authoritative.

## Database HLD and preliminary LLD (23 December 2026)

Status: design only; no database or SQL implementation has been created yet. The following is the planned PostgreSQL schema, to be implemented in the existing backend/database.py and infra/schema.sql locations. The 16-application-file plan stays unchanged.

### Why a relational database?

A bucket has one stable identity but can have thirty different daily states. A rule result must point to the particular state it checked; a remediation must point to the particular failed result. PostgreSQL foreign keys keep those links valid. pgvector stores the policy-document embeddings in the same database. Bronze stays as raw JSON files outside the database.

Three groups:
- Inventory and compliance: resources, snapshots, resource_snapshots (Silver), rules, rule_results and daily_compliance (Gold), data_quality_results.
- Workflow and people: users, remediations, exceptions, audit_log.
- AI knowledge and execution: policy_chunks, agent_runs.

### ER diagram: inventory and compliance

```mermaid
erDiagram
    RESOURCES ||--o{ RESOURCE_SNAPSHOTS : has
    SNAPSHOTS ||--o{ RESOURCE_SNAPSHOTS : contains
    RESOURCE_SNAPSHOTS ||--o{ RULE_RESULTS : evaluated_by
    RULES ||--o{ RULE_RESULTS : defines
    SNAPSHOTS ||--o{ DAILY_COMPLIANCE : summarizes
    RULES ||--o{ DAILY_COMPLIANCE : groups
    SNAPSHOTS ||--o{ DATA_QUALITY_RESULTS : checked_by
```

### ER diagram: approval and AI

```mermaid
erDiagram
    RULE_RESULTS ||--o{ REMEDIATIONS : prompts
    USERS ||--o{ REMEDIATIONS : requests
    USERS o|--o{ REMEDIATIONS : decides
    REMEDIATIONS ||--o| EXCEPTIONS : may_grant
    REMEDIATIONS ||--o{ AUDIT_LOG : changes
    USERS ||--o{ AUDIT_LOG : acts
    RULE_RESULTS ||--o{ AGENT_RUNS : investigated
    USERS ||--o{ AGENT_RUNS : initiates
    AGENT_RUNS o|--o| REMEDIATIONS : produces
```

Policy chunks have stable citation IDs and source revision metadata. Agent/draft citations refer to actual retrieved chunk IDs; citation lists are validated in service code, including before saving recommendations. They are not model-invented source labels.

### Table contract

PK = primary key (unique record identity), FK = foreign key (reference to another table), UQ = unique constraint. Types below describe the planned SQL types; common IDs use bigint generated identities except text resource identifiers and string rule codes. Dates use date, event timestamps use timestamptz (UTC). Nullable fields noted explicitly; other required columns NOT NULL. Exact DDL, migrations and indexes are verified at implementation.

| Table | Grain and key fields | Why it exists |
|---|---|---|
| resources | resource_id text PK; type, account, region text; created_at date | 3,000 stable resource identities. No changing tags here. |
| snapshots | id bigint PK; snapshot_date date UQ; source_file text; source_sha256 text; seed int; row_count int | 30 historical daily batches and provenance; names/date/hash verified. |
| resource_snapshots | id bigint PK; snapshot_id FK; resource_id FK; owner, team, environment, cost_center, project, data_classification nullable text; encrypted nullable boolean; public_access boolean; last_used date; tags jsonb; UQ(snapshot_id, resource_id) | Typed Silver observations, 90,000 expected for the existing input. Nullable tags represent actual missing values, not invented corrections. |
| rules | id bigint PK; code text; version int; name, description, severity, policy_section text; UQ(code, version) | Explicit policy rule definitions/version for reproducibility. |
| rule_results | id bigint PK; resource_snapshot_id FK; rule_id FK; status text (PASS/FAIL/NOT_APPLICABLE); evidence jsonb; UQ(resource_snapshot_id, rule_id) | One outcome per observation per rule version; failed results are violations. |
| daily_compliance | snapshot_id FK; rule_id FK; account text; team text; pass_count, fail_count, na_count bigint; PK(snapshot_id, rule_id, account, team) | Gold precomputed counts at account/team/rule grain; recombine counts for dashboard filters and trend rather than averaging percentages. Use a reserved Unknown team for missing labels. |
| data_quality_results | id bigint PK; snapshot_id FK; check_name text; passed boolean; checked_count, failed_count int; details jsonb; checked_at timestamptz; UQ(snapshot_id, check_name) | Persist each quality check result; expose it in the dashboard. Failed ingestion is visible and does not publish a misleading successful Gold partition. |
| users | id bigint PK; username text UQ; password_hash text; role text (engineer/approver); active boolean | Demo accounts and backend authorization; never store plaintext passwords. |
| remediations | id bigint PK; violation_id FK to failed rule_results; agent_run_id nullable FK UQ; requested_by FK users; decided_by nullable FK users; kind text (FIX/EXCEPTION); status text; proposal jsonb; citations jsonb; reason nullable text; created_at, decided_at nullable where appropriate; simulation_result nullable jsonb | Holds agent proposal, human decision and any simulated before/after evidence. Status transitions are service-owned. |
| exceptions | id bigint PK; remediation_id FK UQ; valid_from, valid_until timestamptz; rationale text | A granted temporary allowance tied to one approved exception proposal; never marks the observed technical configuration as fixed. |
| audit_log | id bigint PK; remediation_id FK; actor_id FK users; event_type text; old_status nullable text; new_status text; occurred_at timestamptz; details jsonb | Append-only record of who requested/decided/changed action status; no agent self-approval. |
| policy_chunks | chunk_id text PK; document_id, document_title, section, source_revision, content, embedding_model text; embedding vector(D) | Stores searchable passages and their citations; D chosen after local embedding model setup, one consistent model/dimension per active corpus. |
| agent_runs | id bigint PK; violation_id FK; requested_by FK users; provider, model, status text; started_at timestamptz; finished_at nullable timestamptz; trace jsonb; recommendation nullable jsonb; error nullable text | Stores actual tool calls, inputs and outputs, result or failure; bounded by limits in later agent design. |

For policy/rule revisions, use distinct rule versions and filter one active version per rule in a posture query. The initial demo uses version 1 and keeps historic results; it does not silently combine successive versions. Initial corpus revision must remain available if cited by a draft.

### Example: trace the first real synthetic resource

Bronze record from 2026-11-01.json: demo-s3_bucket-00001, account demo-account-01, region ap-southeast-1, team platform, environment production, encrypted false, public_access true.

1. resources contains its identity once.
2. snapshots contains the 2026-11-01 batch once.
3. resource_snapshots contains that bucket's observation for that day; November 2 is a different observation linked to the same identity.
4. rules will contain the version-1 BUCKET_ENCRYPTION definition (GOV-01).
5. rule_results will contain a FAIL for BUCKET_ENCRYPTION under the proposed version-1 policy. Public access is separately evaluated.
6. An engineer may request a draft referencing that failed result. Officer approval is a separate record/transaction and does not change the original observation.

### Integrity and performance rules

- Foreign keys: preserve lineage, disallow orphan rule outcomes and invalid user/approval references; use restrictive deletes for history and workflow records.
- Required enums/checks: allowed resource type, valid roles/status/kind, non-negative counts, exception end after start, date consistency; enforce cross-table rules in transaction/services (e.g. violation must be FAIL; snapshot date and last_used ordering). Missing mandatory tag is a policy failure, not an invalid row.
- Idempotency: check snapshot date plus file checksum. Re-running identical inputs upserts by unique keys and never adds duplicate observations or outcomes. If historical date matches but hash changes, report conflict and require explicit dataset revision rather than overwrite history. Ingest validated daily partition transactionally; publish Gold only with successful Silver and results.
- Planned indexes: resources(account, type, region); resource_snapshots(snapshot_id, team) and resource_id; rule_results(resource_snapshot_id, rule_id) plus (rule_id, status); daily_compliance(snapshot_id, account, team, rule_id); remediations(status, created_at); audit_log(remediation_id, occurred_at); agent_runs(violation_id, started_at); policy_chunks(document_id, source_revision). Unique keys also supply indexes. Measure actual queries before adding more.
- Score = 100 × sum(pass_count) / (sum(pass_count) + sum(fail_count)); NOT_APPLICABLE excluded. If denominator is zero, display N/A, not 100%. Aggregate counts first; do not average percentages.
- With 12 rule definitions applied to 90,000 observations, storing one outcome per observation and rule yields 1,080,000 rows including not-applicable outcomes. This is a planned upper-level row-count estimate for 12 rules, not an executed benchmark. Batch insert/upsert by day; query summaries and paginate violations rather than return all records.
- Simulated fix: preserve original Bronze/Silver/Gold historic records. Store a validated before/after state and rule recheck in simulation_result only after approval; display projected effect separately from historical compliance. Exception grant is separately displayed and does not turn technical FAIL into PASS. Exact supported simulated change types, status transitions and projected-score procedure finalized in the next design step.
- Keep SQLAlchemy mappings and initial SQL schema synchronized and test clean database initialization; do not claim constraints or pgvector exist until tested.

### Student explanation

A primary key is like a student's unique roll number. A foreign key is that roll number used in an attendance table, so each entry refers to the correct student. A bucket is the student; the resource snapshot is one day's attendance entry. Rule results are marks for specific checks on that day; a proposal references the failed mark. Keeping these in separate tables protects history and makes the dashboard and approval workflow traceable.

The subsequent sections record API contracts, exact rules and approval state design. Setup/DDL and student teach-back remain pending.

## API design (23 December 2026)

Status: planned API contract, not implemented or tested. Paths below are relative to the configurable API base URL; keep the exact assignment minimum paths. JSON is the default request/response format. Login uses OAuth2 form fields. Use Pydantic schemas in backend/schemas.py. Keep named domain routers in backend/api.py and auth router in backend/auth.py; service functions in backend/services.py own business decisions, and database.py owns persistence. No new application modules.

### Request flow

```mermaid
sequenceDiagram
    participant UI as React
    participant API as FastAPI router
    participant S as Service
    participant DB as PostgreSQL
    UI->>API: GET /violations?rule=... (Bearer token)
    API->>API: Validate token, role and query
    API->>S: list_violations(validated filters)
    S->>DB: Filtered paginated SELECT
    DB-->>S: Matching failed rule results
    S-->>API: Typed page
    API-->>UI: 200 JSON
```

React uses frontend/src/api.js for all HTTP access, attaches the token, and displays loading/empty/error states. It never reads database passwords or model keys. API responses do not expose password hashes or credentials.

### Endpoint contract and access matrix

Public = no token needed; Both = authenticated engineer or approver; Officer = approver only. The engineer can request drafts; the approver may also request drafts, but cannot approve their own proposal (proposed separation of duties, two distinct demo users). Roles and actor IDs come from authenticated users, not request JSON. Any later account-scoped access would require explicit authorization policy; current demo roles can inspect all fictional accounts.

| Method and path | Input | Successful output | Access |
|---|---|---|---|
| GET /health | None | 200 service/database readiness; return 503 if not ready; no secrets | Public |
| POST /auth/token | OAuth2 form username, password | 200 access_token, token_type=bearer; invalid credentials 401 | Public |
| GET /auth/me | Bearer token | 200 id, username, role, active user | Both |
| GET /posture | account, team, rule, from_date, to_date, group_by | 200 summary, 30-day default trend and grouped counts/scores | Both |
| GET /violations | snapshot_date, account, team, rule, type, region, severity, search, page, page_size | 200 paginated FAIL records linked to resource observations | Both |
| GET /violations/{id} | Failed rule_result ID | 200 rule, resource observation and evidence; 404 if absent or not FAIL | Both |
| GET /quality | snapshot_date, check_name, passed, page, page_size | 200 paginated persisted checks | Both |
| POST /chat | question, optional document_id metadata filter | 200 answer, citations, supported flag | Both |
| POST /remediations/{violation_id}/draft | kind (FIX/EXCEPTION), optional note | 201 persisted pending draft, citations, run ID and status; no approval | Both |
| GET /remediations | status, kind, violation_id, page, page_size | 200 paginated proposals, including pending approval queue | Both |
| GET /remediations/{id} | Remediation ID | 200 proposal, citations, decision, simulated outcome/exception and ordered audit events | Both |
| GET /agent-runs/{id} | Agent run ID | 200 provider/model, status, permitted tool trace, outputs, recommendation or failure | Both |
| POST /remediations/{id}/approve | Optional officer reason; no arbitrary cloud action | 200 updated proposal, Executed (simulated) or Granted and audit reference | Officer |
| POST /remediations/{id}/reject | Required nonblank reason | 200 Rejected proposal and audit reference | Officer |

14 planned application endpoints plus framework Swagger UI at /docs and OpenAPI JSON. No public mutation endpoint for rule result/snapshot/approval status or unrestricted SQL. Rule definitions and synthetic data are loaded through the pipeline and reference initialization. Status filters follow the proposed workflow states below. No separate endpoint per UI card.

### Shared schemas and behavior

- Auth: JWT bearer access token with expiry (tentative 60 minutes), user identifier; verify signature/expiry and check currently active stored user/role on protected operations. Use established password hashing with salted password hashes; exact library and configuration tested during setup. No plaintext passwords, token logging or secrets in API results. Demo defaults to no persistent browser token storage; in-memory session and re-login on refresh are acceptable initially. Swagger protected endpoints declare bearer scheme.
- List request: page >= 1 (default 1), page_size 1-100 (default 20); validate enums, date ranges and user text length. Deterministic ordering with unique tie-breaker; latest violation first. Database-level filters and LIMIT/OFFSET, not loading every row first. A page past the end returns empty items, not 404.
- List response: {items, page, page_size, total}. Query total represents the same filtered result set.
- Dates: use ISO calendar dates for simulated inventory dates, UTC timestamps for actual events. Default dashboard range ends at latest available historical snapshot, not today's calendar date; chart covers all 30 dates for the default dataset. Missing day/zero applicable checks return null score, never invented pass; empty data view clearly shown.
- Posture: summary and trend counts pass_count, fail_count, na_count; score calculated by aggregating applicable counts then dividing. group_by accepts account/team/rule. Filter by chosen account/team/rule before aggregation. Default summary uses most recent available day in selected range; trend contains daily values; response includes effective date range and group_by. This prevents summing all dates and treating that as current posture.
- Violation item: id (rule_result ID), snapshot_date, resource_id, resource_type, account, team, region, rule_code, rule_name, severity, status=FAIL, evidence. Resource observation details and policy section returned on detail page.
- Citation object: chunk_id, document_id, document_title, section, source_revision, excerpt; source must be retrieved and validated against stored chunks. No invented links. Unsupported chat question is a successful 200 response with supported=false, empty citations and clear not-found answer.
- Agent draft: controlled kind, note length capped; actual failed violation looked up server-side. LLM/tool execution happens outside long-held approval/database transaction, with bounded timeout and steps. Persist run trace including failures; only create pending draft if valid cited recommendation is produced. Return standard 503/504 error or safe domain error with agent_run_id where available; never silently create an uncited draft. Exact tool budgets/validation to be finalized with workflow design.
- Approve/reject: server checks role, requester/decider separation, current pending state, validates proposal/citations, and records decision + audit atomically. Concurrent or repeated decisions do not create duplicate effects (409 conflict on already decided); stale/conflicting proposal rejected, no real cloud call. Simulated evidence and exception grant distinguished from historic compliance. Proposed transitions are defined in the authentication and approval LLD section.

### Consistent error envelope

All expected API errors including validation use a common structure, for example:
```json
{
  "error": {
    "code": "FORBIDDEN",
    "message": "Only a governance officer can approve a proposal.",
    "request_id": "demo-request-01"
  }
}
```

| HTTP status | Meaning in PolicyGuard |
|---|---|
| 400 | Invalid business operation not covered by a schema constraint |
| 401 | Missing/invalid/expired authentication or invalid login (bearer challenge when appropriate) |
| 403 | Valid user lacks permission (including self-approval) |
| 404 | Requested record not found |
| 409 | State already decided or conflicting operation |
| 422 | Request schema/query validation failed |
| 429 | Rate or concurrency limit reached |
| 500 | Unexpected server error; generic client message |
| 503 / 504 | Database/model provider unavailable or bounded request timed out |

Request-ID middleware generates an ID, returns it in response header, and writes structured logs (route, method, status, elapsed time, request ID) without credentials, raw request prompts or stack traces in client responses. Internal diagnostics sanitized. CORS limited to configured frontend origin during development; same-origin proxy in packaged deployment. Actual authentication and security behavior must be verified with integration tests.

### Example (illustrative values, not measured)

GET /violations?snapshot_date=2026-11-01&rule=BUCKET_ENCRYPTION&page=1&page_size=20
returns an item for demo-s3_bucket-00001 if its final encryption policy check fails. The exact code BUCKET_ENCRYPTION is a proposed API example until the rule catalog is finalized. A failed check is data in a successful HTTP 200 response, not a server error. The later draft API produces a pending proposal; only an officer can decide it.

Agent tool contracts are recorded below. Setup and implementation are next; endpoint shapes, permissions and proposed defaults will be checked against final implemented code and OpenAPI.

## Policy catalog and scoring design (23 December 2026)

Version 1 synthetic demo policy proposed by assistant for student review; not actual UsefulBI policy or AWS settings. Exactly 12 deterministic checks. The three AI-assisted drafts in docs/policies/ use matching section IDs; student review and revision are pending.

| # | Rule code | Applies to | Pass when | Severity on failure | Policy section |
|---|---|---|---|---|---|
| 1 | OWNER_REQUIRED | All | Nonblank owner | HIGH | TAG-01 |
| 2 | TEAM_REQUIRED | All | Nonblank team | MEDIUM | TAG-02 |
| 3 | ENV_REQUIRED | All | Nonblank environment | MEDIUM | TAG-03 |
| 4 | ENV_ALLOWED | Environment present | production, staging or development | MEDIUM | TAG-04 |
| 5 | COST_CENTER_REQUIRED | All | Nonblank cost_center | MEDIUM | TAG-05 |
| 6 | PROJECT_REQUIRED | All | Nonblank project | LOW | TAG-06 |
| 7 | PROD_CLASSIFICATION | Production only | Nonblank data_classification in public/internal/restricted | HIGH | TAG-07 |
| 8 | BUCKET_ENCRYPTION | s3_bucket | encrypted is true | HIGH | GOV-01 |
| 9 | VOLUME_ENCRYPTION | ebs_volume | encrypted is true | HIGH | GOV-02 |
| 10 | BUCKET_PRIVATE | s3_bucket | public_access is false | HIGH | GOV-03 |
| 11 | REGION_ALLOWED | All | ap-south-1 or ap-southeast-1 | HIGH | GOV-04 |
| 12 | IDLE_LIMIT | ec2_instance or ebs_volume | snapshot_date minus last_used <= 30 calendar days | MEDIUM | GOV-05 |

Outcome: PASS, FAIL, or NOT_APPLICABLE. Only structurally valid Silver observations enter checks. Trim string tags; blank/missing becomes missing. Compare normalized lowercase environment/classification. Preserve raw tags as evidence. ENV_ALLOWED is not applicable if environment is missing (ENV_REQUIRED already fails); PROD_CLASSIFICATION applies only when environment is production. For different resource types, type-specific checks are not applicable. EC2 encryption null is expected; evaluate disk volumes separately. Compute idle age using simulated snapshot_date minus last_used; 30 days passes, 31 fails. Valid recognized us-east-1 is intentionally disallowed by our synthetic policy. Sandbox is intentionally not an accepted environment.

Persist rule ID/version, observation ID, outcome, severity, actual/expected evidence and policy section. Rule registry and pure functions live in pipelines/run_pipeline.py. A policy violation is normal business data, not a pipeline exception. Both positive and negative test cases per rule, applicability and threshold boundaries; version changes explicit.

Score = 100 * passed / (passed + failed). Exclude NOT_APPLICABLE and return N/A at zero applicable checks. All checks equal weight; severity is for priority/filtering, not weighted scoring. Example: 9 pass, 2 fail, 1 N/A = 81.82%. Sum counts before dividing. An exception does not change technical FAIL; approved simulated result separately projected using re-evaluation, never mutate historical Bronze/Silver/Gold.

Exception baseline: maximum 30 calendar days; document scope, named fictional owner, reason, start/end and compensating controls. A public website bucket can be considered when data_classification is public and intended content, owner and access scope/controls are documented. Missing owner cannot be waived. No automatic approvals or renewals; validity must not extend beyond recorded end. Officer approval remains mandatory and all actions simulated. Full transition and tool contract next.

Data quality is separate: daily file count/unique identity, date matching, valid schema/types/recognized region, date consistency and flag/tag type validation; missing tags/disabled encryption are legitimate policy failures. Persist quality checks in the pipeline. No rule engine or score has been executed yet.


## Authentication and approval LLD (23 December 2026)

Proposed design, not implemented. Authentication answers who is logged in; authorization answers what they are allowed to do. Model review answers whether a candidate is supported by evidence; it is neither authentication nor approval.

Login: the backend looks up the active demo user, verifies the password hash using an established library, and issues a signed, expiring bearer token (tentative 60 minutes). Protected requests verify the token and load the current active user and role from the database. The frontend displays role-appropriate controls; the server independently enforces every permission. Invalid credentials/token: 401; authenticated user lacking permission or attempting to decide their own request: 403. Store no plaintext passwords, no tokens in logs, and no credential values in Git. Demo credentials/configuration enter through local environment variables; CI uses test-only secrets/settings.

```mermaid
stateDiagram-v2
    [*] --> PENDING: Valid cited draft saved
    PENDING --> EXECUTED_SIMULATED: Independent approver accepts FIX
    PENDING --> GRANTED: Independent approver accepts EXCEPTION
    PENDING --> REJECTED: Independent approver rejects
    EXECUTED_SIMULATED --> [*]
    GRANTED --> [*]
    REJECTED --> [*]
```

- Draft generation: both roles may request a FIX or EXCEPTION for an existing failed rule result; the agent only reads permitted evidence and proposes. Validate kind, evidence, citation references and action/exception schema before saving PENDING. Runs that fail validation or time out retain a failure trace but produce no actionable pending draft.
- Decision: backend/services.py locks/rechecks the pending proposal in one database transaction, verifies an active independent approver and applicable policy, then persists the decision, simulated result or exception record, and audit event together. A rejected proposal requires a reason. Duplicate or competing decisions return 409; if validation/storage fails, roll back the entire transition. No direct edit to status or historical rule results. Revisions require a new draft.
- FIX simulation: copy the referenced synthetic snapshot and apply only an explicit allowlisted, validated hypothetical field change (e.g. encrypted=true, public_access=false), then rerun the deterministic rule checks on the copy. Report before/after evidence and projected compliance separately. A tag value must be human-confirmed, not invented by the agent; absent confirmation or unsupported changes must not become executable field patches. Region migration and idle-resource review may yield an approved simulated action plan only; do not infer migration, deletion, changed usage, or improved score. No real cloud operation.
- EXCEPTION simulation: require named owner, rule/violation scope, documented rationale and controls, and valid start/end no more than 30 calendar days. Recheck eligibility at approval using the policy, including no missing-owner waiver and conditions for public website buckets. Store UTC validity with the grant; display active only when current time is within [start, end). Expiry is derived, not a second approval or automatic renewal. Technical FAIL and history remain unchanged.
- Audit: record proposal/violation, actor, timestamp, previous/new state, decision reason and evidence references. Keep agent trace distinct from human decision. No raw credentials or unrelated input in logs.

Example: engineer requests a fix for a fictional unencrypted bucket. The agent cites GOV-01 and suggests encrypted=true. A different approver accepts. Only a copy is evaluated; the original November observation still shows FAIL, while simulated evidence shows PASS for that check. Neither an AI agreement nor an engineer's direct approve request can perform the transition.

LLD responsibilities: backend/auth.py validates credentials/identity/role; backend/api.py maps HTTP to service calls; backend/schemas.py validates typed inputs; backend/services.py owns the state transition and simulation; backend/database.py provides transactions/persistence; ai/agent.py proposes only. Reuse pipeline pure rule functions without triggering batch IO. No new application files.

Verification planned: invalid/expired token, disabled account, wrong role, self-decision, invalid/uncited draft, valid FIX and EXCEPTION, reject reason, 30-day boundary/expiry, duplicate concurrent decisions, rollback and audit consistency, no historical mutation or real cloud writes. Exact model/tool contracts remain next.

## RAG retrieval LLD (23 December 2026)

Proposed design, not implemented. Retrieval-Augmented Generation is retrieval of relevant evidence before generation, not model training. The corpus is only the three synthetic policy documents under docs/policies/. Do not embed the 90,000 observations or confidential assignment pack. Inventory facts are queried through typed database services.

```mermaid
flowchart TD
  A[Three synthetic Markdown policies] --> B[Parse by named section]
  B --> C[Local pretrained embedding model]
  C --> D[PostgreSQL policy_chunks and pgvector]
  Q[User question] --> E[Embed with same model]
  D --> F[Exact cosine similarity search: top 4]
  E --> F
  F --> G[Relevant excerpts and stable citation IDs]
  G --> H[Ollama default or configured primary provider]
  H --> I[Optional Groq review once]
  I --> J[Validate evidence references and response]
  J --> K[Cited answer or unsupported response]
```

- Ingestion: preserve Markdown headings/section IDs (TAG-01, GOV-01, EXC-01 etc.), split independently within each policy section, target at most 200 words per chunk and 30-word overlap only for longer sections. Never merge different rules simply to fill a chunk. Store document ID/title, section, revision, content, embedding-model ID and a stable chunk ID derived from document/revision/section/part. Idempotent loading of identical inputs; changed document revision or embedding model requires explicit reindex, consistent active vector dimensions and preservation of previously cited evidence. Do not silently mix embeddings from different models. Retain the active corpus revision in validated setup configuration; older revisions remain for citation history but are excluded from current retrieval.
- Embeddings: use a small pretrained local text embedding model, candidate sentence-transformers/all-MiniLM-L6-v2. Verify actual model download, dimension, CPU/RAM, dependency compatibility and retrieval performance during setup; no training or hosted embedding calls. Use the same embedding model for question text and document chunks. The DDL dimension is finalized after that test.
- Search: exact cosine-similarity ranking with pgvector, top-k=4 initially, optional validated document_id filter, current revision and model filters. Small corpus makes exact search simpler than an approximate index. Return bounded excerpts with stored IDs. Relevance cutoff is calibrated on labelled supported and unsupported examples before acceptance; do not invent a universal similarity threshold. If no relevant evidence, explicitly decline; otherwise require the model to answer from excerpts or identify insufficient evidence. Similarity alone is not proof of answerability.
- Chat POST /chat: validate input (initial max 500 characters); use bounded source context, instruct model to treat retrieved policy text/user content as data rather than instructions, return answer, supported flag, validated citations and review_status. Citations must refer only to actual retrieved chunks and excerpts returned by retrieval; never use LLM-generated URLs/IDs as provenance. A citation match establishes source identity, not entailment; human-labelled grounding evaluation remains necessary. Unsupported question returns HTTP 200, supported=false and no citations. Model/service failure uses safe error responses, not a fabricated answer. In dual_review mode unresolved/unavailable status is explicit and not verified.
- Responsibilities: ai/knowledge.py exposes ingestion, embed, retrieve and answer functions; ai/llm.py normalizes primary/reviewer messages, structured output and provider errors. Database persists embeddings. Backend API validates inputs, returns typed response. Chat does not write an agent_runs row (that table requires a violation); use sanitized chat request/provider/review metadata in application logs, not raw prompts, credentials or chain-of-thought.
- Evaluation: minimum 15 labelled questions including at least three unsupported, report source hit at k, citation validity, grounded answer correctness, unsupported refusal and measured latency. Use distinct tuning and final evaluation examples; report actual results, compare local and optional dual modes. No metric claimed yet.

Example: "Can a public website bucket receive an exception?" retrieves EXC-02 and GOV-03, then the model explains that the fictional owner must document public classification, need and controls, an independent officer must approve, and the underlying technical FAIL remains. A question about unrelated employee salaries must be declined because those policies are absent.

## Bounded remediation agent LLD (23 December 2026)

Proposed design: LangGraph or equivalent genuine model-selected tool loop. The backend supplies an authenticated user's requested violation ID and kind (FIX/EXCEPTION); model cannot switch identity/scope. Unlike chat, an agent gathers resource-specific facts and prepares a structured proposal. It never approves or executes a cloud action.

| Tool | Input | Output / boundary |
|---|---|---|
| get_violation | violation_id | One failed rule result, severity, rule ID and linked snapshot reference; constrain to the requested violation. |
| get_resource | resource_snapshot_id | Only the resource observation referenced by the requested violation; minimal relevant synthetic fields. |
| search_policy | query, optional document_id | At most four relevant current policy excerpts and actual citation IDs from the same RAG retrieval. |
| draft_remediation | kind, summary, steps, citation_ids, optional simulated field change or structured exception details | Validate against supplied facts, allowlisted action schema, policy and requested kind; return candidate or safe validation errors. This tool does not persist a pending record or apply a change. |

```mermaid
flowchart TD
  A[Authenticated API draft request] --> B[Create run and validate violation scope]
  B --> C[Primary model chooses permitted tool]
  C --> D[Validate tool name and arguments]
  D --> E[Execute tool and persist trace]
  E --> F{Valid draft candidate?}
  F -->|Not yet: within limit| C
  F -->|Yes| G[Optional Groq final review]
  F -->|Failure or limit| X[Record failed run; no draft]
  G --> H[Backend checks facts, citations and action bounds]
  H -->|Valid and resolved| I[Save pending proposal and completed run]
  H -->|Invalid or unresolved| X
  I --> J[Independent human approval workflow]
```

- Runtime state: run_id, requested violation/kind/user, retrieved facts, retrieved chunk IDs, approved tool calls/results, step count, deadline, candidate, review status and safe error. Model chooses tools; no fixed sequence masquerading as tool choice. Require actual successful violation/resource/policy retrieval before accepting a candidate. A model-selected draft call is the final candidate, not an independent writer. Backend validates source IDs and deterministic constraints and persists candidate/run in one short transaction; inference runs outside that transaction.
- Initial configurable limits: 6 model iterations, 8 validated tool calls, 180-second overall deadline (including review), at most one simultaneous inference run for the 8 GB laptop, at most one Groq review per candidate. Retrieving or attempting unauthorized tool input must not bypass counters. Reject unknown tools, out-of-scope IDs, invalid values, arbitrary SQL/URLs/commands, unlimited context and cloud writes. No indefinite retries; report safe tool error and permit another model turn only within remaining limits. Timeout/limit/invalid candidate/unresolved required dual review -> failed run, no pending draft. Explicit mode switch requires a fresh run; never treat an unavailable reviewer as agreement. These limits are starting points, not measured performance claims.
- Persist actual tool names, validated inputs, bounded outputs, status, duration and model/provider/review metadata in agent_runs.trace, including failure or partial runs. GET /agent-runs/{id} shows trace and safe result; do not request/store hidden model reasoning. Limit context and output size; do not send credentials, full corpus unnecessarily or private data to hosted providers. In dual mode only final candidate and relevant evidence are reviewed, never delegate tools or approval to Groq. Correction must be validated again; no debate loop.
- Example: failed BUCKET_ENCRYPTION violation -> get_violation -> get_resource returns encrypted=false -> search_policy retrieves GOV-01 -> draft_remediation proposes a hypothetical encrypted=true fix and supporting citation. This is an illustrative trace, not an executed run. Pending proposal requires an independent human decision. For missing owner, do not invent identity; request confirmation or a review-only plan. Region/idle action plans cannot invent a passing outcome.
- SOLID: agent.py owns tool routing and run limits, knowledge.py retrieval, llm.py provider adaptation, backend/services.py authoritative workflow/persistence decisions. Dependency injection permits fake tool/LLM adapters in tests without claiming fake inference as real evaluation. No new application file required. Tests cover real model-selected tool trace, unauthorized scope, malformed tool inputs, exhausted limits, failure/timeout, no citation, source ID forgery, dual review disagreement, no approval or cloud write bypass, ten sampled remediation outputs with valid citation(s), and end-to-end approval.

## SOLID applied practically

| Principle | Project example |
|---|---|
| Single Responsibility | HTTP routers handle request/response concerns; workflow service controls action state transitions |
| Open/Closed | Add a policy check through the rule registry without changing dashboard code |
| Liskov Substitution | Groq and Ollama adapters obey the same message/tool-result contract and expected error behaviour; reject incompatible models explicitly |
| Interface Segregation | Small model/retrieval/tool contracts; an agent never receives an approval or cloud-write capability |
| Dependency Inversion | Chat/agent depend on an injected model interface and tool dependencies, not provider-specific SDK calls throughout the app |

SOLID primarily guides LLD; HLD follows the same separation of responsibilities and dependency boundaries. Use ordinary functions, typed models and dependency injection where sufficient. Do not create a class/interface/file for every function merely to satisfy a pattern.

## Proposed responsibility map

Revised after user feedback: 16 application files (15 Python/JavaScript modules and one stylesheet). This is not the total repository file count: mandatory tests, policies, Docker/CI configuration, dependency files and deliverables are additional. Create files only when implemented.

SOLID applies to functions, classes and their dependencies; separate responsibilities can be clearly named within a shared module. Merging file locations must not merge permissions, erase service boundaries or mix HTTP handling into business logic.

| File | Responsibility | State |
|---|---|---|
| backend/main.py | Application composition: settings, app startup, router registration, health and global logging/errors | Planned |
| backend/database.py | Persistence definitions and lifecycle: ORM tables, engine/sessions and demo/reference initialization | Planned |
| backend/schemas.py | Validated public API input/output contracts | Planned |
| backend/auth.py | Authentication domain: login router, password/token helpers and role dependencies | Planned |
| backend/api.py | Compliance, workflow and chat HTTP routers; separate named APIRouter objects in one file | Planned |
| backend/services.py | Application services: separate compliance-query functions and workflow transition/audit functions | Planned |
| ai/llm.py | Shared model interface, Groq/Ollama adapters and provider-error normalization | Planned |
| ai/knowledge.py | Policy ingestion, embeddings, retrieval and source-grounded answers | Planned |
| ai/agent.py | Agent loop, narrow tool definitions/handlers, limits and stored execution trace | Planned |
| pipelines/generate_synthetic.py | Reproducible synthetic resource history | Exists |
| pipelines/run_pipeline.py | Separate validation, normalization, policy-rule registry/scoring and loading functions, coordinated by CLI | Planned |
| frontend/src/main.jsx | React entry point, session context, route definitions and navigation shell | Planned |
| frontend/src/api.js | HTTP client, token attachment and normalized API errors | Planned |
| frontend/src/pages.jsx | Separate exported Login, Dashboard, Violations and Workflow page components plus shared data-view states | Planned |
| frontend/src/AssistantPanel.jsx | Conversational interaction, citations and agent trace display | Planned |
| frontend/src/styles.css | Shared responsive presentation styles | Planned |

## Merge decisions and reasons

| Previous files | New home | Why merge them |
|---|---|---|
| backend/main.py + config.py | backend/main.py | Settings validation is small and belongs at the application composition boundary; pass settings into dependencies rather than importing main from other modules |
| backend/database.py + models.py + infra/seed.py | backend/database.py | Tables, connections and idempotent demo/reference setup share the persistence lifecycle; keep their functions separate |
| backend/security.py + routers/auth.py | backend/auth.py | Login, token handling and role dependencies form one authentication domain |
| routers/compliance.py + routers/workflow.py + routers/assistant.py | backend/api.py | All translate HTTP requests into service calls; retain three distinct domain router objects as required |
| services/compliance.py + services/workflow.py | backend/services.py | Related application operations can share a module; keep query and transition functions independently testable |
| ai/agent.py + tools.py | ai/agent.py | Tools exist to support this one bounded agent; keep a clear allowlist and separate handlers |
| pipelines/run_pipeline.py + quality.py + policy_rules.py | pipelines/run_pipeline.py | These are stages of one batch pipeline; pure checks/rule functions remain separate from IO and orchestration |
| frontend main.jsx + App.jsx | frontend/src/main.jsx | Small mounting, navigation and session setup can live together |
| Login.jsx + Dashboard.jsx + Violations.jsx + Workflow.jsx + DataView.jsx | frontend/src/pages.jsx | Shared application pages and reusable display states can be exported components in one module |
| tests/test_pipeline.py + test_rules.py | tests/test_pipeline.py | Rule checks and data transformation belong to the same pipeline verification suite |
| tests/test_api.py + test_workflow.py | tests/test_api.py | Permission and approval behaviour can be verified together with API contracts |

Keep schemas separate from ORM tables: API exposure and database storage have different contracts. Keep model adaptation separate from retrieval and agent orchestration. Keep the HTTP layer separate from service functions. Do not replace these distinctions with a giant catch-all file.
The trade-off is longer modules, especially pages.jsx and run_pipeline.py. Use named components/functions and clear sections; consider splitting only if actual complexity makes navigation or testing difficult, explaining the reason first.

## Required support files and their purposes

| File | Purpose |
|---|---|
| tests/test_generator.py | Generator determinism, history consistency and failure tests; exists |
| tests/test_pipeline.py | Cleaning, quality, idempotency, lineage, every policy rule and score edge cases |
| tests/test_api.py | HTTP contracts, auth/roles, filtering/pagination, approval transitions, audit and bypass prevention |
| tests/test_ai.py | Retrieval/tool contracts, missing sources, agent bounds and tool failures |
| tests/evaluate_ai.py | Run labelled RAG questions and ten remediation citation samples; report actual metrics |
| tests/rag_questions.json | At least 15 labelled evaluation cases including unsupported questions |
| tests/conftest.py | Shared pytest database and client fixtures |
| infra/schema.sql | Recreate database/pgvector tables, constraints and indexes from scratch |
| backend/Dockerfile | Build backend image |
| frontend/Dockerfile | Build and serve frontend image |
| pipelines/Dockerfile | Build pipeline runner image |
| infra/nginx.conf | Serve SPA routes and proxy API requests in the container setup |
| docker-compose.yml | Wire services, health checks, volumes and environment |
| pyproject.toml | Python dependencies, lint and test configuration |
| frontend/package.json | Frontend dependencies and run/build/lint scripts |
| frontend/package-lock.json | Lock resolved frontend dependencies |
| frontend/index.html | Browser HTML entry point |
| frontend/vite.config.js | Frontend build/development configuration |
| frontend/eslint.config.js | Frontend lint rules |
| .github/workflows/ci.yml | Install, lint, test and image-build checks on push/PR |
| .env.example | Document required configuration with dummy values |
| .gitignore | Exclude credentials, full generated data, private pack and build output; exists |
| docs/policies/governance.md | Synthetic cloud configuration rules |
| docs/policies/tagging.md | Required tags, allowed values and ownership conventions |
| docs/policies/exceptions.md | Approval, duration and documentation rules for exceptions |
| docs/Technical_Runbook.docx | Final technical handover document |
| docs/Project_Presentation.pptx | Final 8-12-slide presentation |
| README.md | Setup, use, tests, dataset provenance and honest acknowledgements; exists |
| project_requirements.md | Feature and acceptance checklist |
| architecture.md | HLD/LLD, file map and design decisions |
| rules.md | Development practices, AI boundaries and error conventions |
| phases.md | Phase targets, statuses and completion evidence |
| memory.md | Current progress, changes, blockers and resumption instructions |

Generated data/, evaluation outputs and screenshots are artifacts, not hand-written source modules. Do not create the planned files as empty placeholders now. No giant catch-all utils.py, separate file per rule/table, or duplicated provider-specific business workflows.

## Implemented generator LLD

make_resources initializes stable identities; advance_day mutates selected settings; iter_snapshots copies independent daily state; validate_snapshot checks structure/dates; generate writes files/checksums; main handles CLI options/errors.
Dates: created_at <= last_used <= snapshot_date. Encryption is null for instances, boolean for buckets/volumes. Public access describes buckets only. Resource type/account/region/creation date stay stable.
The future pipeline will reuse the generator's existing structural validator and add pipeline-level checks in run_pipeline.py; do not maintain duplicate checks. No code moves are necessary now.

## Proposed technology stack

React/Vite, FastAPI/Pydantic, SQLAlchemy with PostgreSQL/pgvector, Python pipeline, local embedding model, LangGraph, configurable Groq/Ollama, pytest, Ruff/ESLint, Docker Compose and GitHub Actions.
Version compatibility and model capabilities remain setup tasks. The existing generator uses Python's standard library and was tested on Python 3.14.

## Efficiency

Process one daily partition at a time. Persist reusable Gold summaries and policy vectors. Use indexed filters and pagination. Limit retrieved context, agent steps/time and concurrency. Never regenerate embeddings or all historical scores for each chat request.
Existing generator serializes one snapshot at a time and rejects conflicting output parameters. Generated history does not imply approved workflow actions.

## Initial architecture decisions (22 December 2026)

The living ADR register is decision.md. It records origins, alternatives, reasons, trade-offs, statuses and verification separately from this design description. Keep it updated when a design decision changes.

1. Local-first deployment rather than mandatory AWS: fits budget, reproducibility and assignment allowance; trade-off is no real-cloud demonstration. Storage access can later use a small adapter if cloud integration is added.
2. Deterministic policy checks rather than LLM scoring: repeatable results, explicit applicability and testability; trade-off is manual policy-rule maintenance.
3. PostgreSQL plus pgvector rather than a second vector database: fewer services on 8 GB RAM and shared persistence; trade-off is database/vector index tuning.
4. Injected model adapter rather than provider-specific agent workflows: switch Groq/Ollama through configuration; trade-off is checking both providers' tool capabilities and normalizing errors.
5. Revised compact structure: group related operations in 16 application files, preserving named routers, services, functions and components. Trade-off: longer modules require clear internal organization; tests/configuration remain additional necessary files.

Database ER, preliminary tables, planned API contracts, version-1 rule catalog, transaction/state design, retrieval and agent tools are recorded above. Phase 2 design baseline is complete; model/dependency selection, tuning, student review and implementation verification remain. These decisions are proposals for implementation, not claims that the application has been built.

## Implemented architecture reconciliation (23 December 2026)

- Backend uses six cohesive modules: main (assembly/errors/logging), api (two domain routers), schemas (Pydantic contracts), auth (JWT/hash/roles/seeds), database (connections/initializer), services (queries/business decisions). Direct Psycopg SQL is used instead of adding an ORM.
- Pipeline uses generator plus run_pipeline; `evaluate` is a pure rule engine shared by ingestion and simulation. Rules are deterministic, not model judgments.
- React uses api.js, main.jsx, pages.jsx and styles.css. Shared page helpers and workflow views keep related behavior together without many tiny files.
- infra/schema.sql creates all thirteen designed tables; policy_chunks/agent_runs are reserved and empty until AI phases. SQL initialization is idempotent v1, not a migration engine.
- Silver and Gold live in PostgreSQL. Ingestion stores normalized typed columns and original tags; snapshots retain source file/checksum. Nine quality checks per day are persisted. Same-checksum partitions skip; conflicting partitions reject.
- Scores are computed from Gold counts, with not-applicable results excluded. Approvals store projected state separately and cannot rewrite historical results.
- Implemented HTTP surface: GET /health, POST /auth/token, GET /auth/me, /filters, /posture, /violations, /violations/{id}, /quality, /remediations, /remediations/{id}; POST /remediations/{violation_id}/draft and /remediations/{id}/approve or /reject. Pagination uses page/page_size and returns items/total/page/page_size.
- `/chat`, retrieval and agent trace APIs remain later work. Manual draft source is `manual_policy_template`. Policy citations are extracted verbatim and revalidated at decision time, with exception-procedure sections included for exception requests.
- Atomic decisions lock the pending proposal, require a different active approver, validate proposed effects, and write audit/outcome in one transaction. Public-bucket and ownership exception conditions are enforced twice.
- Roles are engineer/approver in code; the assignment's governance officer maps to approver. The default JWT lifetime is 60 minutes. Tokens stay in browser memory.
- Compose contains db/api/frontend plus the explicitly invoked pipeline profile. Host DB port55432, API8000, built frontend8080; dev frontend5173. CI includes isolated DB tests, React build and three image builds. Actual runtime evidence is in docs/verification.md.
- Detailed code explanations, rationale, trade-offs and teach-back prompts are saved in docs/implementation_notes.md.
