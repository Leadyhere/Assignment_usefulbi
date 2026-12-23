# PolicyGuard — Synthetic cloud governance policy

Document ID: governance. Revision: 1. Date: 23 December 2026.
Status: AI-assisted draft for student review; fictional project policy, not actual UsefulBI policy or AWS requirements.

## GOV-01 — Bucket encryption (high)

Every s3_bucket must have encrypted true. Disabled encryption fails. Other types are not applicable. A proposed fix describes enabling encryption in a simulation only.

## GOV-02 — Volume encryption (high)

Every ebs_volume must have encrypted true. Disabled encryption fails. Other types are not applicable. Instance disk encryption is modeled on volume records; null on an instance is expected.

## GOV-03 — Private bucket access (high)

Every s3_bucket must have public_access false. Public access enabled fails. Other types are not applicable. A public website bucket may request a temporary exception under EXC-02; even if granted, the technical check stays FAIL.

## GOV-04 — Approved regions (high)

All types must use ap-south-1 or ap-southeast-1 under this fictional policy. A recognized region outside the allowed list, including us-east-1, fails governance even if valid data. Propose a human-reviewed migration plan or exception; never change a real region.

## GOV-05 — Idle resources (medium)

For ec2_instance and ebs_volume, elapsed calendar days from last_used to snapshot_date must be at most 30. Exactly 30 days passes, 31 or more fails. Buckets are not applicable. Invalid dates are a data quality issue. Recommend an owner review of idle resources; never actually stop or delete a resource.

## GOV-06 — Compliance scoring and simulated results

This is a scoring guideline, not a thirteenth evaluation rule. Each of the 12 version-1 checks returns PASS, FAIL, or NOT_APPLICABLE. Compliance = 100 times passed divided by passed plus failed checks. Exclude not applicable; report N/A with zero applicable checks. Severity helps prioritize and does not weight scores. Exceptions are separate allowances and never convert observed FAIL to PASS. An approved simulated correction may display a separately labelled projected score; original historical observations remain unchanged.
