# PolicyGuard feature guide

Follow the [setup instructions](../README.md#7-run-locally) before starting. Use the credentials generated for this installation. The examples below use fictional inventory and simulated decisions.

## Investigate a failed check

1. Sign in as **engineer**. Open **Overview**, clear the filters and select **30 November 2026**. The dashboard shows 78.86% compliance. Compare results by account, team or rule.
2. Open **Violations** and select **Bucket encryption** under **Rules**. Search for `demo-s3_bucket-00001` and choose **Review**. The bucket has encryption disabled.
3. In **Policy chat**, select the governance document and ask *Why must an S3 bucket be encrypted?* The supporting section is GOV-01. A question about vacation leave falls outside the policy documents.
4. Return to the bucket finding. Select **Simulated fix** and enter a reason. Choose **Submit for human review** to draft it manually or **Investigate with local agent** to review the agent's tool trace and pending proposal.

## Review the proposal

1. Sign out and sign in as **approver**. Open **Approval queue** and select the proposal.
2. Check the evidence, enter a reason and approve or reject the request. The API prevents the creator from deciding their own proposal.
3. Open **Remediations** to inspect the decision, user and timestamp. For this bucket, correcting encryption alone would raise its score from 70% to 80%. The original resource and dashboard scores stay unchanged.

## Other workflows

| Screen | Action | Expected behaviour |
|---|---|---|
| Violations | Filter by `OWNER_REQUIRED` and open a finding. | A supported name pattern can suggest an owner. Conflicting history prevents a suggestion. Verify the owner before submitting a correction. |
| Violations | Choose **Temporary exception**. | Enter the owner, compensating controls, reason and duration of up to 30 days. A separate approver must grant it. |
| Exceptions | Select a state and a 3, 7, 14 or 30-day window. | Opening or refreshing the page recalculates expiry. The page does not send alerts. |
| Data quality | Find a file date in the results and inspect its checks. | Nine checks assess each daily input. A valid file may still contain noncompliant resources. |
| Policy chat | Restrict a question to one document. | Supported answers include the document, section and revision. The assistant declines questions with insufficient evidence. |

## How the results are produced

- **Bronze** stores dated JSON files and checksums. **Silver** links validated observations to stable resource IDs. **Gold** stores the rule results and daily summaries.
- The [12 YAML rules](../pipelines/rules.yaml) determine which checks pass, fail or do not apply. Each failed check appears in **Violations**. The compliance denominator includes only passed and failed checks.
- The pipeline skips identical files on repeat runs. Test changed rules in a fresh database to preserve the original results.

See the [architecture](../architecture.md), [verification summary](verification.md) and [screenshots](../README.md#11-screenshots).
