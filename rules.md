# PolicyGuard - Development rules

Current implementation note (26 December 2026): the old compact 16-file map below was an early design target, not a constraint on the completed source tree. Use the actual paths in `architecture.md`. After local review, the user authorized publication/final CI. These development principles do not replace the twelve executable policy rules in `pipelines/run_pipeline.py`.

Status: initial development rules recorded. This document is not the cloud-policy rule catalog.

## What to do

Use the compact 16-application-file proposal in architecture.md, readable code and established functions. This count excludes required tests, configuration and documents. Do not optimize for the fewest files or shortest code. Each module has one clear responsibility; related functions can share a module. Add a file when separation improves understanding, testing or maintainability. Explain each component in easy language, run it and check student understanding. Update these documents and memory.md after meaningful changes.

## SOLID and design boundaries

- Single Responsibility: separate HTTP handling, business transitions, persistence and model access.
- Open/Closed: extend rule/provider registries without rewriting unrelated application code.
- Liskov Substitution: provider implementations must honour the same supported contracts and errors; incompatible capabilities must fail clearly.
- Interface Segregation: give consumers only the narrow tools they need; the agent has no approval capability.
- Dependency Inversion: inject model and persistence dependencies into business workflows; keep SDK details in adapters.
- Apply these mainly in LLD, with clear dependency boundaries in HLD. Functions and library features are sufficient when classes/interfaces add no value.
- Related functions/classes/components can share a file: SOLID is not one-file-per-function. Keep domain router objects and business service functions separate even when several domains share a module.
- Avoid giant catch-all modules and excessive splitting. The architecture map is a proposal, not permission to create empty placeholders. Explain any future split when actual complexity justifies it.

## What to avoid

Avoid unnecessary abstractions, repeated code, manual fabrication of test results and claims that synthetic dates represent real observations. Never mark student review complete automatically.

## Libraries and reusable functions

<!-- Record actual dependencies, their purpose and relevant attribution. -->

Current generator uses Python standard-library argparse, copy, datetime, hashlib, json, pathlib and random; tests use unittest and tempfile. SHA-256 is used for file integrity/repeatability only. Seeded random is for synthetic data only, never credentials. No third-party dependencies added yet.

## Error handling and logging

Generator rejects nonpositive counts, inconsistent structures/dates and conflicting output directories. CLI returns a nonzero status and a readable message for expected value/IO errors. Do not mix a new dataset into an existing directory with different parameters. Full backend error schema and structured logging are pending.

## AI permissions and boundaries

No LLM is used to generate inventory. Later AI may retrieve student-written policy and draft recommendations; it must not approve actions or change real cloud resources. Every consequential action requires server-enforced human approval and is simulated.

User-requested dual_review mode: Ollama first, Groq reviews the candidate against the same evidence. This is cross-checking, not authentication. Keep local-only Ollama default and optional hosted-only mode for hardware constraints. Groq reviewer gets only relevant synthetic facts/policy excerpts, never unrestricted tools or credentials. Verify citations and action schema in backend; disclose disagreement/reviewer unavailability, never silently claim reviewed. No approval authority for either model; measure overhead and correctness before claiming benefits.

## Data privacy, credentials and human approval

Use fictional identities and accounts; exclude protected attributes from scoring. Keep credentials and confidential assignment files out of Git and runtime AI prompts. Historical synthetic state changes do not count as approval/audit evidence.

## AI assistance and student review

<!-- Record significant assistance honestly; student understanding and validation must be verified separately. -->

22 December 2026: ChatGPT/Codex generated the inventory generator, tests and supporting documentation. Six tests and full-data checks were run by the assistant. Student review, explanation and independent validation remain pending; disclose this assistance in README.md.

## Testing and documentation practices

Test repeatability, reruns, temporal consistency, deliberate policy examples and failure cases. Record actual outcomes; generator validation is separate from future persisted pipeline quality checks, compliance-rule tests and backend coverage.
