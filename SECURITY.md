# PolicyGuard security policy

PolicyGuard 1.0.0 is a local educational application using fictional inventory and simulated decisions. The controls below describe the implementation; they do not constitute certification under any law, regulation, or security standard.

## Security layers

| Layer | Enforced controls | Implementation |
|---|---|---|
| Local deployment | Docker ports bound to loopback; database credentials supplied privately | docker-compose.yml |
| Browser delivery | Production CSP restricts scripts and connections to the same origin; framing and object embeds blocked; MIME sniffing disabled; camera, microphone and geolocation disabled | frontend/nginx.conf |
| API boundary | 32 KiB request-body limit, including streamed bodies; 15-second total body-read timeout; no-store responses and security headers; validated request schemas | backend/security.py, backend/schemas.py |
| Authentication | Argon2 password hashes; HS256 through PyJWT; required issuer, audience, subject, issued-at and expiry; one-hour lifetime; active account looked up on each request | backend/auth.py |
| Login abuse protection | At most 20 attempts per observed peer per minute; bounded peer map with expiry; Retry-After on rejection; credential length limits before database lookup and hashing | backend/auth.py |
| Authorization | Protected routes require authentication; approval/rejection requires approver role; requester cannot decide their own proposal; roles are read from the database | backend/api.py, backend/auth.py, backend/services.py |
| Data and workflow | Parameterized values in SQL; unique constraints; transaction and row lock for decisions; recorded actor, timestamp and reason; preserved historical results | backend/services.py, infra/schema.sql |
| AI | Local Ollama URL allowlist; bounded agent execution and concurrency; scoped tools; cited policy evidence; no approval tool or cloud-write integration | backend/rag.py, backend/agent.py |

## Account and operating rules

- Generate configuration with `python -m infra.setup_local`. Keep `.env`, tokens, keys and database passwords out of Git, screenshots and reports.
- Use distinct random credentials. Seeded passwords require at least 12 characters by default; JWT_SECRET requires at least 32 characters. The existing `ALLOW_INSECURE_DEMO_PASSWORDS=1` exception permits role-name passwords only for an explicitly chosen isolated demo. It is unsuitable for shared or publicly exposed systems.
- Configuration changes do not reset already seeded passwords. Never publish a working local password in the README.
- Use separate engineer and approver identities. Approval requires independent review and a nonblank decision reason. Exception proposals require an owner, compensating controls, rationale and a duration of at most 30 days.
- Treat user prompts and model output as untrusted. Proposal fields cannot override server-owned requester or decision fields; unexpected draft, decision and chat fields are rejected.
- Use synthetic data only. The confidential assignment pack remains excluded from Git. Report evidence without secrets or personal data.
- After upgrading token validation, sign in again: older tokens without the new audience and issued-at claims are intentionally rejected.

## Browser and network boundaries

Bearer tokens are held in memory, not cookies or localStorage. Refresh/sign-out clears the browser session. CORS allows configured frontend origins; it does not replace authentication. The production CSP permits the existing Google Fonts stylesheet/font domains and inline styles used by React. Arbitrary external scripts, objects and framing are blocked. Vite development responses do not receive the production Nginx CSP.

HTTP is used on loopback for the supported local deployment. There is no claim of HTTPS/HSTS deployment. Public hosting would require TLS, reviewed proxy configuration, strong credentials and additional operational controls. A custom external VITE_API_BASE_URL also requires an explicit production CSP connect-src change; the default same-origin /api proxy works without one.

## Remaining limits

- Rate limiting and agent concurrency are process-local. Behind Nginx, login limits are shared by clients seen as the same proxy peer. Forwarded headers are not accepted as a bypass; distributed deployments need a trusted-proxy and shared-limit design.
- Browser sign-out does not revoke a copied JWT on the server. It expires after one hour; deactivating a user invalidates that user's subsequent authenticated requests. MFA, account recovery and per-token revocation are not implemented.
- The application uses a single configured database role. Audit records are ordinary transactional data, not an independently protected append-only log.
- No legal/regulatory compliance, penetration-test certification, AWS/IAM validation or live Groq validation is claimed.
- Tests provide bounded evidence and do not establish that the application is free of vulnerabilities.

## Verification and reporting

`tests/test_security.py` checks authentication boundaries, role enforcement, token claims, inactive users, login limits, body-size enforcement, strict input validation and response headers without persistent database writes. Existing workflow tests cover independent and concurrent decisions. `infra/smoke_stack.py` checks the deployed Nginx/API controls in disposable CI containers.

Run the Python suite with the pinned dependencies; use an isolated initialized database for RUN_DB_TESTS=1. GitHub Actions runs lint, tests, browser integration, image builds and the full Compose smoke check on pushes and pull requests.

For a suspected vulnerability, contact the repository owner or assigned reviewer privately with affected version, reproduction steps and sanitized evidence. Do not publish passwords, tokens, confidential assignment material or sensitive exploit details in a public issue.
