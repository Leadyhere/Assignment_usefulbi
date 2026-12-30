# PolicyGuard architecture — current implementation

PolicyGuard evaluates dated resource snapshots and keeps review decisions separate from the original observations. The [database schema](infra/schema.sql) defines the storage model. The [feature guide](docs/feature_guide.md) follows a finding from detection to review.

## Responsibilities

| Layer | Implementation | Owns |
|---|---|---|
| Browser | React Router/Vite, `frontend/src/main.jsx`, `pages.jsx`, `api.js` | Routes, forms, filters, in-memory token and accessible result states |
| HTTP | FastAPI `backend/main.py`, `api.py`, `auth.py`, `schemas.py` | Validation, JWT and role guards, OpenAPI, safe structured errors/logs |
| Workflow | `backend/services.py` | Queries, policy evidence, pending drafts, copied-state simulation, row-locked decisions and audit |
| Policy AI | `backend/rag.py`, `agent.py` | Source retrieval, local model tool selection, bounded trace and draft-only operation |
| Data | `pipelines/generate_synthetic.py`, `run_pipeline.py` | Reproducible fictional history, ingestion quality, normalization, deterministic rules |
| Storage | PostgreSQL 17 + pgvector; `infra/schema.sql` | Silver/Gold, users, proposals, audit, policy chunks and agent traces |
| Deployment | Compose DB/API/frontend and one-shot data-profile pipeline | Named volumes, health checks, localhost-bound ports |

## Data flow and score

```mermaid
flowchart TD
    A["Seed 42 generator"] --> B["30 Bronze JSON days"]
    B --> C["Checksum and nine quality checks per day"]
    C --> D["Silver typed observations"]
    D --> E["12 deterministic checks per observation"]
    E --> F["Gold results and daily aggregates"]
    F --> G["Authenticated API and dashboard"]
```

3,000 stable resources × 30 simulated dates (1–30 November 2026) = 90,000 Silver observations. Twelve rule results each = 1,080,000 Gold results. `PASS / (PASS + FAIL) × 100` excludes NOT_APPLICABLE; an empty denominator yields null. Latest generated date: 20,765 PASS, 5,565 FAIL, 9,670 NA, 78.86%. The quality table describes input usability, not policy compliance. Identical re-ingestion skips existing days; conflicting history is rejected. The raw files can be regenerated from the committed sample/manifest and code.

## Rule applicability

| Rule | Condition / applicable resource |
|---|---|
| OWNER_REQUIRED, TEAM_REQUIRED, ENV_REQUIRED, COST_CENTER_REQUIRED, PROJECT_REQUIRED | Required nonempty tags on all resources |
| ENV_ALLOWED | Present environment is production, staging or development |
| PROD_CLASSIFICATION | Production requires public, internal or restricted classification |
| BUCKET_ENCRYPTION, BUCKET_PRIVATE | Buckets encrypted and nonpublic |
| VOLUME_ENCRYPTION | Volumes encrypted |
| REGION_ALLOWED | Region ap-south-1 or ap-southeast-1 |
| IDLE_LIMIT | Instance/volume last used within 30 days of snapshot |

Nonapplicable types/conditions are recorded NOT_APPLICABLE. Policy sections TAG-01..08, GOV-01..05 and EXC sections in `docs/policies` explain the fictional requirements. TAG-08 summarizes production tags, not a thirteenth executable check.

## Schema

The fourteen tables are `users`, `resources`, `snapshots`, `resource_snapshots`, `rules`, `ruleset_history`, `rule_results`, `daily_compliance`, `quality_results`, `remediations`, `exceptions`, `audit_log`, `policy_chunks`, `agent_runs`. The ruleset history stores a fingerprint to prevent a changed rule set from silently replacing earlier results. A resource ID and snapshot uniquely identify each observation. Each observation and rule have one result. A remediation references a failed result and requester; exception and audit reference remediation. Each policy chunk stores its section, revision and embedding. The schema defines foreign keys, constraints and indexes. The additive initializer is version 1 and does not replace explicit migrations for future changes.

## Policy chat and agent

The three synthetic Markdown documents are split into section chunks and embedded locally with Ollama all-minilm into pgvector. A question retrieves the nearest three, filters by similarity and keyword overlap, and the small local qwen3:1.7b selects a supported section. The response copies a source sentence and cites document, section and revision; unrelated topics abstain. Reindex after policy edits. The index currently includes 18 sections, including TAG-08.

The agent selects from `get_violation`, `get_resource`, `search_policy`, `draft_remediation`. The server scopes arguments to the chosen violation, records inputs/outputs/errors and limits a run to six selections and 170 seconds. A valid result creates only a pending draft. A human-confirmed value is mandatory for a tag correction; exceptions need owner, controls, note and bounded dates. Local review requires no hosted key. The optional Groq review was not tested with a live key. Neither model can approve or change a cloud resource.

## Decision state and security

```mermaid
stateDiagram-v2
    [*] --> PENDING: Validated manual or agent draft
    PENDING --> REJECTED: Different approver rejects
    PENDING --> EXECUTED_SIMULATED: Different approver approves copied-state fix
    PENDING --> GRANTED: Different approver approves eligible exception
```

Backend checks role and requester identity; the approval transaction locks the row, checks pending state and current evidence, applies the simulation or bounded exception, and writes one audit outcome. A repeated/concurrent decision conflicts. The original observation and Gold score remain unchanged. Region/idle fixes yield plan-only results without invented improvement. Browser tokens expire in one hour and live only in memory; local .env secrets are ignored by Git. The application has no cloud write integration.

## HTTP and deployment

Routes include `/auth/token`, `/auth/me`, `/health`, `/filters`, `/posture`, `/violations`, `/quality`, `/chat`, `/agent-runs`, `/remediations` and approval/rejection actions. The API also exposes `/exceptions/expiry` and `/violations/{ident}/owner-suggestion`. See `/docs` for the request and response schemas. Host ports: DB 55432, API 8000, Vite 5173, container UI 8080; Compose peers use `db:5432`. The local Ollama endpoint is 127.0.0.1:11434 for host API or host.docker.internal:11434 in Docker.
