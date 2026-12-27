# PolicyGuard feature guide

This is the running record of what the project does. Read it from top to bottom when you are ready to learn the code. All resources, accounts and policies in this demonstration are fictional. Nothing changes a real cloud resource.

## The story in simple words

A daily file says what the fictional cloud looked like on one date. The pipeline checks the file and applies twelve policy rules. A failed check becomes a violation. An engineer can investigate and propose a fix or temporary exception. A *different* person with the approver role decides. The original observation remains unchanged.

For example, a bucket has `encrypted=false`. Its encryption check fails. An engineer proposes a simulated fix; an approver reviews it. The proposal can store a simulated `encrypted=true` outcome, but the historical violation remains in the audit data.

| Word | Meaning |
| --- | --- |
| Bronze | Original daily JSON files. |
| Silver | Validated, typed observations stored in PostgreSQL. |
| Gold | Stored PASS, FAIL and NOT_APPLICABLE results and daily totals. |
| Violation | A FAIL for one resource, one rule and one date. Users do not manually mark these. |
| Exception | An approved, time-limited allowance. It does not turn FAIL into PASS. |

## Complete feature record

| Feature | What it does and how to see it | Code to learn |
| --- | --- | --- |
| Fictional inventory | Generates 30 days with 3,000 stable resources per day. Run `python -m pipelines.generate_synthetic`. | `pipelines/generate_synthetic.py` |
| Data quality | Nine input checks per date reject unusable files. Open **Data quality**. PASS here means the input passed a file check, not that all resources comply. | `pipelines/run_pipeline.py`, `frontend/src/pages.jsx` |
| Bronze → Silver → Gold pipeline | Loads typed resource observations, evaluates rules and saves results and summaries. An identical rerun skips old data; conflicting historic files are rejected. | `pipelines/run_pipeline.py`, `infra/schema.sql` |
| Twelve deterministic rules | Each resource gets PASS, FAIL or NOT_APPLICABLE for each rule. The pipeline marks violations, not users or AI. | `pipelines/rules.yaml`, `pipelines/run_pipeline.py` |
| **YAML rule definitions** (new) | Open `pipelines/rules.yaml` to inspect a rule's title, severity, policy section, type, allowed values or day limit. A safe loader rejects unknown operations. Changed logic requires a fresh database and complete reload, so old Gold results cannot be silently relabeled. | `pipelines/rules.yaml`, `pipelines/run_pipeline.py` |
| Overview | Choose a date; see scores and group by account, team or rule. Score is 100 × PASS / (PASS + FAIL); NOT_APPLICABLE is excluded. | `backend/services.py:posture`, `frontend/src/pages.jsx:Dashboard` |
| Violations | Search and filter by date, rule, account, team, resource type, region and severity. Resource-ID search treats typed characters literally, including `%` and `_`. Open a row to see its stored facts. | `backend/services.py:violations`, `frontend/src/pages.jsx:Violations` |
| **Owner suggestion** (new) | Open an OWNER_REQUIRED violation. A generated `demo-type-00001` ID can suggest `demo-owner-001`; earlier owner tags must agree. Conflicts cause abstention. Copying the suggestion asks for explicit verification before proposing a fix. It never sets a tag automatically. | `backend/services.py:owner_suggestion`, `frontend/src/pages.jsx:OwnerHint` |
| Manual remediation | Engineer proposes a simulated fix or exception with citations. Tag fixes require a verified value. Exceptions require owner, controls, reason and dates, up to 30 days. | `backend/services.py:make_draft`, `frontend/src/pages.jsx:DraftPanel` |
| Local agent | Ollama chooses bounded read/draft tools and stores its trace; it can only create a pending proposal. | `backend/agent.py`, `backend/rag.py` |
| Human approval and audit | A different approver reads evidence and approves or rejects with a reason. Self-approval is blocked. Simulated outcomes and exceptions are separate from original observations. | `backend/services.py:decide`, `frontend/src/pages.jsx:ReviewPanel` |
| **Exception expiry** (new) | Open **Exceptions**. Filter not started, active, expiring soon or expired; choose a 3/7/14/30-day window. See responsible owner, end date and proposal. Refresh recomputes the dates. It does not send alerts. | `backend/services.py:exception_expiry`, `frontend/src/pages.jsx:Exceptions` |
| Policy chat | Ask about fictional project policies; supported responses cite sections and unsupported questions abstain. Requires local Ollama and policy indexing. | `backend/rag.py`, `docs/policies/`, `frontend/src/pages.jsx:PolicyChat` |
| Engineer and approver login | Role checks run on the server; passwords are hashed, tokens expire after an hour, and no approver may approve their own proposal. An isolated local demo can explicitly opt into role-name passwords in its private `.env`; existing account hashes must be changed separately. | `backend/auth.py`, `frontend/src/main.jsx` |
| Setup, Docker and CI | Run locally or in Compose. CI checks seeded data, backend tests, UI build, browser flow, Docker images and a stack smoke test. | `infra/setup_local.py`, `docker-compose.yml`, `.github/workflows/ci.yml` |

## Learn it in this order

1. Generate daily JSON and inspect one resource's tags, region and encryption.
2. Read one YAML check, then find its FAIL on the Violations page.
3. See how stored Gold counts reach the Overview score.
4. Sign in as engineer; inspect an owner suggestion and create a pending proposal.
5. Sign in as a *different* approver; inspect evidence, decide, then view Exceptions.
6. Try one supported and one unsupported policy question; inspect an agent trace. Explain why neither AI component approves.

## Honest demo boundaries

- These three additions are a cautious suggestion, an on-screen expiry view and validated rule configuration. There is no automatic owner assignment, scheduled alert, AWS integration or automatic historic reprocessing.
- Default AI is local Ollama. Optional Groq dual review has not been validated with a live key and never replaces human approval.
- The YAML grammar recognizes the existing twelve codes. A changed rule set after history exists must be tested against a new isolated database; keep the old one for audit.
- Do not claim extra marks for optional features without a scoring rubric that says so.

Update this guide when features change, including the exact UI path, code path and limits.
