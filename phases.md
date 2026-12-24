# PolicyGuard - Project phases

Last updated: 24 December 2026 (Asia/Kolkata).

Status: phases 1-9 implemented; latest local Python, RAG, agent and UI checks are recorded in docs/verification.md. Current-revision CI and phase10 deliverables remain. Student teaching is deferred at the user's request.

## Planned phases

| Phase | Goal | Target dates (December 2026) | Completion evidence | Status |
|---|---|---|---|---|
| 1. Requirements | Confirm users, features, mandatory criteria, deliverables and optional extras; fill project_requirements.md | Completed 22 | Seven FR-M items, fourteen AC items and technical/rubric/deliverable checklists recorded; implementation status kept separate | Complete: requirements baseline |
| 2. HLD and LLD | Design app flow, responsibilities, schema, API contracts, agent tools, approval states, balanced folder structure and stack; update architecture.md, decision.md and rules.md | 22-23 | HLD, SOLID boundaries, compact file map, database ER/table design, API contracts, 12-rule catalog, three draft policy documents, approval state design, RAG and agent tool contracts and decisions recorded | Complete: design baseline; student review/verification pending |
| 3. Project setup | Environment, Docker DB, model test, Git and CI | 23 | Ollama answer/tool-selection smoke tests passed; Python/PostgreSQL ready; GitHub upload and CI checks underway | Hosted full-stack checkpoint passed; final head tracked in Actions |
| 4. Data and policy rules | Bronze/Silver/Gold, twelve rules, quality and scores | Completed 23 | 90,000 Silver rows; 1,080,000 checks; 270 quality results; identical score checksum on rerun; positive/negative tests per rule | Implemented and locally verified |
| 5. Backend and database | Auth, APIs, schema, simulation/approval and audit | Completed 23 | Thirteen tables; JWT roles; independent approval; rollback/concurrency tests; 45 tests, 86% backend coverage | Implemented and locally verified |
| 6. Frontend | Login, dashboard/trend, violations, remediations, approvals, quality | Completed 23 | Production build and real browser engineer-to-approver flow passed; desktop 1280 and mobile 375 tested | Implemented and locally verified |
| 7. Policy chatbot (RAG) | Write/review the three synthetic policy documents; implement chunking, local embeddings, vector retrieval, provider configuration, cited answers and unsupported-question handling | 26-27 | Source-grounded answers, documented retrieval choices and evaluation questions ready | Implemented; 18-question evaluation passed; student review pending |
| 8. Remediation agent | Add model-selected tools, bounded multi-step runs, stored traces, drafts, exception requests, human approval/rejection and simulated outcomes | 27 | One complete end-to-end flow; agent cannot approve itself; trace and audit visible | Implemented; 10/10 local sampled citations valid |
| 9. Integration and evaluation | Close integration gaps, run full tests, RAG evaluation, citation checks, coverage, Git-history secret check and clean-clone startup test | 29 | At least 60% backend line coverage; 15+ RAG questions with 3+ unanswerable; 10-run citation sample; final gaps tracked | Local tests/evaluation pass; current CI and 8 GB clean-clone pending |
| 10. Final documents and submission | Finish README, Word runbook and 8-12-slide PowerPoint using supplied templates; screenshots, rehearsal, final CI, reviewer access and submission | 30-31 | Verified final revision, reproducible setup, measured results, 15-minute demo and all three deliverables | Not started |

## Work that continues across phases

- Current user direction: implement autonomously now; save detailed explanations in docs/implementation_notes.md for the later walkthrough. Student understanding remains unverified.
- Add tests with each feature; phase 9 is comprehensive verification, not the first testing day.
- Update documentation, acknowledgements, AI-assistance records and memory.md as work happens.
- Keep CI and Docker working throughout. Use meaningful commits and feature branches/PRs.
- Design and enforce backend approval early; do not postpone permissions until the agent UI exists.
- Keep dataset dates explicitly simulated. Do not present generated history as observations of real resources.
- Consider optional extras only after mandatory requirements pass; extras are not completion gates.

## Phase history

- Phase 3 setup checkpoint: Python/database/pgvector working; 10 tests and Ruff pass. Added initial CI, safe .env.example and dependency snapshot. Git init and Docker engine management denied in tool session; Ollama absent and winget unavailable. No model inference or hosted CI passed yet. Phase remains in progress.

- 23 December 2026: Completed phase 2 design baseline with RAG retrieval and bounded remediation agent tool contracts, ADR-32/33. Proceed to phase 3 setup; no new code, model runs or test evidence.

- 23 December 2026: Recorded individual policy rationales, proposed authentication and independent approval state machine, simulated outcomes and audit boundaries. RAG/agent contracts remain next; no code implemented or tested in this design step.

- 23 December 2026: Proposed twelve rule definitions, score and exception baseline; draft synthetic policy documents. Student review and rule implementation pending.

- 23 December 2026: Added planned optional Ollama-first/Groq-review mode at user request. Verify local hardware and compare single/dual modes during setup and AI evaluation. No change to mandatory local/no-paid-key path or human approval.
- 23 December 2026: Proposed 14 API endpoints, request/response schemas, permissions, pagination and error conventions documented. No API implemented; policy rules and approval workflow next.
- 23 December 2026: Proposed database schema and ER diagrams documented, including Silver and Gold grains, workflow and AI storage. No database created; API and state design next.
- 22 December 2026: Rechecked and closed phase 1; all seven FR-M and fourteen AC IDs are mapped. Revised the proposed architecture to 16 application files by merging related modules; support artifacts remain additional. No application source files were moved or created.

<!-- Add a dated entry when a phase starts, changes or finishes. Record what actually happened. -->

- 22 December 2026: Completed the requirements baseline and started application architecture. Replaced minimum-file-count preference with balanced, cohesive SOLID modules. Proposed file map documented; no application placeholders created.

- 22 December 2026: Project explanation and initial discussion completed; documentation outlines created; ten-phase plan recorded. Phase 1 remains in progress because the detailed requirement checklist has not yet been entered.
- 22 December 2026: Completed the generator/Bronze portion of phase 4 ahead of schedule at the user's explicit request. Six generator tests passed; 30 files and 90,000 records validated; full rerun was byte-identical. No complete implementation phase is finished yet.

## Dependencies and blockers

- Availability: one planning hour on 22 December, then 3-5 hours on each listed working day; no work planned for 28 December.
- Hardware: 8 GB RAM and integrated graphics. Test a small local model path early and support Groq through environment configuration; no model training required.
- Exact dependency versions, models and provider limits remain to be verified during setup.
- The calendar is compressed. If a phase slips, record the gap and revise dates openly; do not drop mandatory criteria or invent test results.
- Policy text must agree with the rule catalog before chatbot/agent evaluation.

## Changes to the plan

- 22 December 2026: User requested dataset generation immediately. Implemented the dataset contract and generator first; requirements checklist and full HLD/LLD are still pending. This does not mark the whole data pipeline complete.
- 22 December 2026: Expanded the earlier daily schedule into ten trackable phases at the user's request. Personal submission target remains 31 December; the supplied PDFs state 2 January 2027 as the official deadline.

## Accelerated delivery checkpoint - 23 December 2026

User requested phases 3-6 today. Data, backend and UI were implemented together and tested. RAG chat and model-selected tool execution remain phases 7-8; manual policy-based drafts are not relabelled as agents. See docs/verification.md for current checks and limitations. Older phase-history entries below/above describe past states and are superseded by this checkpoint.

24 December final checkpoint: phases4-6 implemented and verified; hosted setup/full CI passed on main441cc494, run51425364128. Ollama smoke test already passed. Local Git metadata synchronization still requires the user terminal because this session cannot write.git; commands are in README. Proceed to phase7 RAG after this checkpoint.

24 December audit: phase6 regression fixes and edge-case checks completed locally (47 Python tests,86.97% coverage, expanded browser flow, HTTP smoke). Fresh hosted Docker/CI verification is the remaining merge gate for this audit. Phase7 remains scheduled for tomorrow; do not start it during this audit.

Audit gate cleared: PR3 merged; post-merge main51429993157 passed Python/browser/image-build/Compose verification. Phases through6 are ready for the next implementation phase. Phase7 starts tomorrow as requested.

Phase 7: local policy RAG implemented; verify live cited answer, frontend and CI before marking complete. Ollama all-minilm downloaded and 17 sections indexed. Phase 8 pending.

24 December phase7 checkpoint: local Ollama RAG,17 pgvector policy sections, cited extractive answer and abstention implemented; PR4 green and merged. Main run51526418822 pending. Phase8 next.

25 December: phases8-9 implementation in progress. Agent live local smoke passed, 15/15 RAG evaluation and three abstentions, 53 Python tests passing before final new review tests; browser workflow passed. Await final CI and Docker run before marking complete. Phase10 deliverables next.

25 December delivery: phases8-9 code merged after full green PR CI. Main post-merge run51587365024 pending; deep testing requested next, then phase10 documentation/submission. The evaluation report is docs/rag_evaluation.json. Optional Groq review requires private key and has no live result.
