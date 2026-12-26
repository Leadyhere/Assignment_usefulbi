# PolicyGuard working state

Updated 26 December 2026. Read source and `docs/verification.md` for commit-specific evidence; this is a status memo, not proof of student understanding.

## Current direction and publication boundary

User confirmed fresh clone on their actual 8 GB laptop works in under 30 minutes excluding model download. After the local review checkpoint they explicitly authorized publishing the revision and running final CI. Slides and screenshots are deferred. Preserve separate random credentials for original and fresh-clone databases; never print or commit .env.

## Implementation

Seed 42: 3,000 stable fictional resources, 30 simulated November 2026 days, 90,000 Silver observations, 1,080,000 Gold rule checks and 270 quality results. Latest generated score 78.86% (20,765 PASS / 5,565 FAIL / 9,670 NA). Twelve deterministic rules, idempotent load, PostgreSQL/pgvector, authenticated FastAPI and React/Vite workspace. Local Ollama RAG retrieves 18 policy sections and returns source-backed answers; 18 questions passed, with three unsupported abstentions. Bounded local agent stores traces and produces pending drafts; ten sampled runs had valid citations. A separate approver makes a simulated transaction/audit decision; real history is unchanged. Groq dual review is optional and untested with a real key.

## Last published and local evidence

Pre-review main: `1de30e5cab6db91bd7c7bf5d26977b50aa751d6b`; hosted Actions run `51926750753` succeeded with lint, 58 Python tests (~82% coverage), browser integration, three image builds and Compose smoke. The final-review revision adds server validation for manual tag-fix value, accurate agent audit wording, regression tests, documentation and runbook. Local 59 Python tests / 82.42% backend line coverage, Ruff, pip check and Vite production build passed on 26 December. The two affected workflow tests also passed after the final assertion. An upstream Starlette/httpx deprecation warning remains. Verify the exact publication commit and CI run separately.

Read-only public-history scan: 25 commits and 141 distinct blobs checked for common private-key/token patterns and sensitive paths, none flagged. This is bounded evidence, not a proof that no possible secret exists. Historical red Actions runs remain visible; compare the exact commit and run.

## Remaining

Review the generated Word layout (renderer unavailable in this tool session), student policy/code understanding and teach-back, slides/screenshots and exact-head GitHub CI. The current local Windows session cannot reach Docker's named pipe, but the user ran the fresh setup and the earlier main Compose CI was green. No real AWS/IAM deployment or production security claim.

## Pointers

`README.md` has exact run/test commands; `architecture.md` describes current components and state; `decision.md` preserves ADR history; `phases.md` tracks deliverables; `project_requirements.md` maps assignment IDs; `docs/implementation_notes.md` is the later teaching guide; `docs/PolicyGuard_Technical_Runbook.docx` is the Word deliverable. Do not publish private assignment templates or .env.
