# PolicyGuard - Synthetic tagging standard

Document ID: tagging. Revision: 1. Date: 23 December 2026.
Status: AI-assisted draft for student review; fictional project policy, not actual UsefulBI policy or AWS requirements.

## TAG-01 - Resource owner (high)

All resources need a nonblank owner tag identifying the responsible fictional owner. Missing or blank fails. Confirm a named owner before an exception request; an agent must not invent an owner.

## TAG-02 - Team (medium)

All resources need a nonblank team tag identifying the responsible fictional team. Missing or blank fails.

## TAG-03 - Environment (medium)

All resources need a nonblank environment tag. Missing or blank fails.

## TAG-04 - Approved environment (medium)

An environment tag, when present, must be production, staging or development. Trim whitespace and compare lowercase. Sandbox or another value fails. Missing environment makes this value check not applicable because TAG-03 already fails.

## TAG-05 - Cost centre (medium)

All resources need a nonblank cost_center tag identifying a fictional cost centre. Missing or blank fails. The tag does not establish actual spending.

## TAG-06 - Project (low)

All resources need a nonblank project tag identifying a fictional project. Missing or blank fails.

## TAG-07 - Production data classification (high)

When normalized environment is production, data_classification must be public, internal or restricted. Trim and compare lowercase. Missing, blank or invalid classification fails. The rule is not applicable when environment is not established as production; TAG-03/04 govern missing or invalid environments. No protected personal attributes or real identities are used.

## TAG-08 - Production mandatory tags summary

For a production resource, owner, team, environment, cost_center, project and data_classification are mandatory tags. Environment must be production; data_classification must be public, internal or restricted. This summary combines TAG-01, TAG-02, TAG-03/04, TAG-05, TAG-06 and TAG-07; it is not a thirteenth policy check.
