# Verification summary

## Reproduce the checks

Use the [test instructions](../README.md#8-tests-and-ci) with a separate database. The browser tests create simulated proposals and decisions. The [CI workflow](../.github/workflows/ci.yml) runs on pushes and pull requests. Open [GitHub Actions](https://github.com/Leadyhere/ubi-ec27-37-policyguard/actions/workflows/ci.yml) and select the commit under review to see its result.

| Check | Evidence |
|---|---|
| Inventory generation | [Generator tests](../tests/test_generator.py) cover reproducibility, identity stability, dates and malformed records. |
| Rules and loading | [Pipeline tests](../tests/test_pipeline.py) cover rule outcomes, scoring, validation and repeat loads. |
| Access control | [Security tests](../tests/test_security.py) cover login, token validation, request limits and role checks. |
| Human review | [Workflow tests](../tests/test_workflow.py) cover independent decisions, concurrent requests, exceptions and historical records. |
| Browser | [Playwright tests](../frontend/tests/workspace.spec.js) cover proposal review, exception filters, session expiry and controlled chat responses. |
| Deployment | The [Compose smoke test](../infra/smoke_stack.py) checks the running services over HTTP. |

## Recorded results

The 30 November 2026 snapshot contains 20,765 passed, 5,565 failed and 9,670 inapplicable checks. The 26,330 applicable checks give a compliance score of 78.86%. The failures affected 2,660 distinct resources.

The [saved local evaluation](rag_evaluation.json) retrieved the expected section among the first three results for 15 of 15 supported questions. The assistant declined all three unsupported questions. The [agent sample](agent_sample.json) recorded a valid citation for each of ten drafts. These results apply to the recorded examples.

The local evaluation used Ollama. The browser tests use controlled chat responses. The optional Groq integration was not evaluated with a live key.
