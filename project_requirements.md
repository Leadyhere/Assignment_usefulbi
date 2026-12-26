# PolicyGuard - Project requirements

## Current acceptance reconciliation — 26 December 2026

The detailed checklist below was drafted during earlier phases and retains its historical wording. Current implementation and evidence: FR-M01–07 implemented locally; 59 Python tests passed with 82.42% backend coverage, local Ruff/pip check/React build passed, RAG evaluation 18/18 with three unsupported abstentions, ten agent citation samples, and the user confirmed fresh clone startup on this 8 GB laptop in under 30 minutes excluding model download. AC-06 is local-only, with **no AWS IAM policy deployed/tested**. AC-07 is user-reported timing without a saved timer. AC-08 passed on the pre-review main (`1de30e5`, run `51926750753`) but requires exact-head CI for this final-review revision. AC-14 has a bounded read-only scan of 25 commits/141 blobs with no common secret patterns flagged, not an exhaustive guarantee. The Word runbook and README are drafted; slides, screenshots, student review/teach-back and final-revision CI remain pending. This paragraph supersedes stale statuses below.

Last updated: 24 December 2026.
Status: phases 1-9 implemented. The 24 December deep audit found 58 passing Python tests, 82.33% backend coverage, 18/18 local RAG evaluation answers, 15/15 retrieval hit@3 and 10/10 real agent samples with valid policy citations. Current revision CI and final documents remain pending; see docs/verification.md.

## 1. Problem, users and scope

PolicyGuard checks fictional cloud inventory against governance policies, shows compliance over time, answers policy questions with sources, and drafts proposed fixes or exceptions for human approval.
- Standard user (cloud engineer): inspect posture, filter violations, ask questions and request drafts.
- Approver (governance officer): review evidence and approve/reject proposals.
- All resource-changing outcomes remain simulated. No real cloud write APIs.
- Personal submission target: 31 December 2026. Official supplied deadline: 2 January 2027.
- Local Docker Compose execution is accepted; AWS is optional. Hardware target: 8 GB RAM with integrated graphics.
- All mandatory requirements stay in scope. Optional work cannot replace them.

## 2. Mandatory functional checklist

| ID | Requirement | Verification | Current status |
|---|---|---|---|
| FR-M01 | Seeded generator for 3,000 resources across fictional accounts for 30 daily snapshots | Counts, stable identities, seed and reproducibility evidence | Complete: 90,000 records; seed 42; 1-30 Nov 2026 |
| FR-M02 | Bronze raw snapshots, Silver normalized resources, Gold daily rule results and compliance scores | Trace sample resource through all layers; API consumes Gold | Complete: typed Silver, Gold results/counts and reproducible score |
| FR-M03 | At least 12 rules spanning tags, encryption, public access, idle and region restrictions | Rule catalog, applicability, positive/negative tests and matching written policy | Implemented: 24 rule cases pass |
| FR-M04 | Dashboard grouped by account, team and rule with trend | Filters and 30-day chart use actual pipeline results | Browser verified |
| FR-M05 | RAG over student-written cloud governance policy, tagging standard and exception procedure | Retrieved passages, citations and evaluation | Implemented; student must review AI-assisted policy drafts; 18/18 evaluation |
| FR-M06 | Remediation agent drafts fix steps or exception requests | Real bounded multi-step model/tool execution and trace | Implemented; ten real local citation samples passed |
| FR-M07 | Officer approval before Executed (simulated) or Granted | Backend role/transition tests and audit records | Implemented for manual and agent drafts; independent approval tested |

## 3. Frontend checklist (assignment section 6.1)

- [x] React (Vite) SPA with routing and login page.
- [x] Compliance dashboard, violation explorer, remediation workspace and approval view. Approval can be a separately routed view reusing the workflow page component.
- [x] Role-aware navigation; only approvers see approval controls.
- [x] Charts, search, multiple filters and paginated lists.
- [x] Conversational panel displays answer, citations and agent tool trace.
- [x] Loading, empty and error states on every data view.
- [x] Responsive checks at 375 px and 1280 px.
- [x] API base URL comes from environment configuration.

## 4. Backend and database checklist (sections 6.2-6.3)

- [x] FastAPI, routers per domain, Pydantic input/output schemas and service-layer business logic.
- [x] Baseline endpoints: posture, violations, remediation draft, chat and approval; see OpenAPI for implemented paths.
- [x] Token/login, rejection, draft/trace listing and quality-result endpoints; detailed contracts in architecture.md.
- [x] OAuth2 password flow with JWT; standard-user and approver roles.
- [x] Server-side authorization on every protected endpoint; 401 without valid authentication and 403 for the wrong role.
- [x] Consistent errors through a global handler; structured JSON logs with request IDs.
- [x] GET /health, pagination, OpenAPI/Swagger at /docs.
- [x] PostgreSQL tables: resources, snapshots, rules, rule_results, remediations, exceptions, users, audit_log.
- [x] Additional persisted quality results, policy chunks/vectors and agent-run traces as needed.
- [x] Primary/foreign keys, NOT NULL/CHECK constraints and indexes on common filters.
- [x] SQL initialization or migrations recreate schema; seed reference data and demo users.
- [x] pgvector embeddings with local Ollama all-minilm; index after policy edits.
- [x] Every approval, rejection and status change records authenticated user and timestamp.
- [x] Approval transition and corresponding audit write are transactional; agent cannot bypass permissions.
- [x] No credentials or raw sensitive content in logs.

## 5. Data and rule checklist (sections 6.4 and 9)

- [x] Synthetic JSON fields: resource_id, type, account, region, tags, encrypted, public_access, created_at, last_used; snapshot_date added.
- [x] Dataset: 3,000 stable identities, 30 days, three fictional accounts; deterministic seed.
- [x] No real account IDs or personal records; no model calls used to generate history.
- [x] Generator and small sample retained; full raw snapshots excluded from Git.
- [x] Parameterized pipeline for dates/entities, executable with one command or a scheduled job.
- [x] Silver typed records with flattened tags; Gold daily results and scores loaded into PostgreSQL.
- [x] Rerun pipeline without duplicates via upsert/partition replacement.
- [x] At least five quality checks persisted and displayed. Include uniqueness per snapshot, recognized region and file/date agreement, plus required fields and valid types.
- [x] Separate malformed data from policy violations: a recognized region can still be disallowed by policy.
- [x] Document data lineage, generator provenance, seed and generation date. External download URL/licence are not applicable to internally generated data; do not invent them.
- [x] Define rule applicability, severity, pass/fail/not-applicable and score denominator. Exclude not-applicable checks; handle empty groups.
- [x] Keep observed compliance separate from exception status. Approval alone cannot fabricate score improvements.
- [x] Preserve historical snapshots. A simulated fix must produce evidence in a new simulated state and be reevaluated if displayed as improved compliance.

Proposed rule catalog: owner, team, environment, valid environment value, cost centre, project and production classification tags; bucket encryption; volume encryption; public bucket access; allowed regions; idle resources. Version-1 conditions, severities, score and exception baseline now proposed in architecture.md; three AI-assisted synthetic drafts under docs/policies/ await student review. Not a real-company policy. Twelve rules are implemented and tested; student review of the fictional policies remains pending.

## 6. RAG and agent checklist (sections 6.5-6.6)

- [ ] Three policy documents drafted with AI assistance; student review and authorship explanation still required.
- [x] Heading-based chunks, local all-minilm embeddings, pgvector, top-k and document filter documented.
- [x] Answers use selected source sentences and section/document/revision citation; no free-form unsupported claims displayed.
- [x] Unsupported questions receive a clear not-found response.
- [x] 18 questions, 15 supported retrieval hit@3, 18 correct/source-valid and three unsupported abstentions in local evaluation.
- [x] Three example questions about production tags, public website buckets and exception duration tested.
- [x] Equivalent bounded model-selected tool loop, with server-controlled arguments and deterministic final remaining choice.
- [x] get_violation, get_resource, search_policy and draft_remediation, including database and retrieval.
- [x] Maximum steps/timeout, allowlist, validation and error traces.
- [x] Persist tool names, inputs, outputs and recommendation; display trace in app.
- [x] Agent only creates drafts/pending records; approval remains in authenticated backend logic.
- [x] Remediation and exception routes require independent approval; all effects simulated.

## 7. DevOps, responsible AI and learning checklist

- [ ] Repository has frontend/, backend/, pipelines/, ai/, infra/, docs/ and tests/.
- [ ] Meaningful commits, feature branches and pull requests.
- [ ] Dockerfile per service; docker-compose.yml starts PostgreSQL/pgvector, backend, frontend and pipeline runner. Model setup documented.
- [ ] CI installs, lints, tests and builds images on every push and pull request; final commit passes.
- [x] Environment-based configuration; .env ignored; .env.example contains dummy values; CI secrets use GitHub Actions secrets.
- [ ] Application logs in each tier; setup/run/test/deployment commands verified.
- [ ] Default supported small local Ollama model; optional Groq free-tier configuration for this laptop. No training or paid key required. Provider capability/limits and local setup verified during setup.
- [ ] Local embeddings; no real personal, confidential or proprietary data sent to models.
- [x] No protected attributes in compliance scoring. Consequential decisions remain simulated and human-approved.
- [x] Significant AI assistance and external code/datasets/articles acknowledged in README.
- [ ] Student reviews, tests and can explain every submitted component; understanding tracked separately from implementation.
- [ ] Explain each change simply with examples; apply SOLID and cohesive modules without unnecessary files or abstractions.
- [ ] If AWS is added: read-only access, budget alert before deployment, resource cleanup, shared local/cloud storage interface and no committed real-account outputs.

## 8. Acceptance checklist

| ID | Acceptance criterion and evidence | Status |
|---|---|---|
| AC-01 | Positive and negative case per rule | 24 cases pass; broader function tests included |
| AC-02 | Identical compliance across repeated runs | Verified identical posture checksum; loaded0/skipped30 |
| AC-03 | All ten sampled remediation outputs have at least one valid policy citation | 10/10 real local model runs; see docs/agent_sample.json |
| AC-04 | Non-approver403 and approved audit | Verified API integration and browser workflow |
| AC-05 | Thirty-day trend | Verified API and real browser |
| AC-06 | IAM policy used has zero write/delete actions; include evidence in runbook | Local-only: no IAM policy used; document this and a read-only reference policy, without claiming an AWS test |
| AC-07 | Clean clone starts via documented Compose steps within 30 minutes on 8 GB RAM, excluding model download | User confirms success under 30 minutes on this laptop; exact stopwatch output not saved |
| AC-08 | Final-revision CI lint/tests pass on pushes and PRs | Previous main green; final-review revision CI to be verified |
| AC-09 | Backend coverage at least60% | 82.42% with 59 Python tests at latest local revision |
| AC-10 | Swagger request/response schemas | Implemented including AI endpoints |
| AC-11 | Authentication401 and wrong-role403 | Verified, including expired tokens |
| AC-12 | At least 15 RAG questions, three or more unsupported, all unsupported declined | 18/18 answers, retrieval hit@3 15/15, 3/3 unsupported abstentions locally |
| AC-13 | Every agent run has a stored, viewable tool trace | Stored tool inputs/outputs and final recommendation; API/UI tests; actual runs sampled |
| AC-14 | No secrets anywhere in Git history | Bounded read-only scan of 25 commits/141 blobs found no common secret patterns; exhaustive guarantee not claimed |

## 9. Deliverables and rubric-specific evidence

- [ ] Accessible reviewer GitHub repository: all code, schema/initialization, tests, Docker/CI, generator/sample, .env.example, README, screenshots and setup instructions.
- [ ] 8-12-slide .pptx using supplied template: candidate, problem, objectives, solution, architecture, stack, data, AI/agent, demo, impact, challenges/learnings and future work.
- [x] .docx technical runbook drafted from supplied template with executive summary, requirements, HLD/LLD, architecture/ER diagrams, component design, schema, APIs, pipeline, RAG/agent, security, setup/deployment, testing/results, troubleshooting, limitations and future work; visual page review remains pending.
- [x] At least three architecture decision records with alternatives and trade-offs, stored in architecture.md initially.
- [ ] Business KPIs and outcomes linked to required features; impact measured in our tests or clearly labelled estimates.
- [ ] Document assumptions, exclusions and data lineage. Keep diagrams consistent with final code.
- [ ] Rehearse a 15-minute integrated demo and explanation of design decisions.
- [ ] Keep confidential assignment pack/templates outside a public code repository.
- [x] README rewritten with the supplied 13-section submission structure; final revision CI to be verified.

## 10. Optional features and remaining design decisions

Good-to-have from assignment: owner inference, exception expiry tracking, YAML rules.
Stretch: real read-only AWS scan and drift detection.
Additional suggestions: CSV export and before/after simulated comparison. None is required for scope completion.

Design choices still to finalize: policy thresholds/exception duration, exact API and database schema, compatible package/model versions, measured small-model performance and final UI details. These are design tasks, not omitted requirements.
Administrative detail to confirm before final documents: assignment pack says RVCE; prior student context says RVITM.

## 11. Sources and changes

Source: UBI-EC27-37_Aviral_Nirgun_Assignment.pdf (sections 4-6, 9-13, appendices) and Student_Guidelines.pdf. The supplied PDFs govern if a transcription discrepancy is found.
22 December 2026: Completed the baseline checklist, preserved honest implementation statuses and replaced minimum-file-count preference with balanced SOLID design.

## 12. Phase 1 closure

Completed and rechecked on 22 December 2026: problem/users, seven mandatory features, fourteen acceptance criteria, technical expectations, data/AI boundaries, deliverables, optional scope and verification methods are recorded. All IDs are present; status distinguishes specification from implementation.
The compact 16-file application proposal preserves domain router objects and a separate service layer. No mandatory feature or acceptance criterion was removed to reduce files.
Phase 1 is complete. ER/API/state design and policy thresholds belong to phase 2. Working acceptance, student code review and final testing remain pending as recorded above.

Implementation checkpoint (24 December): phases7-9 are implemented and locally evaluated. Current-revision CI, 8 GB clean-clone measurement, student review/teach-back and phase10 submission documents remain. Hosted CI and Compose evidence are in docs/verification.md.
