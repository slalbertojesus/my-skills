# Security checklist: rule, abuse test, fix

Each category below has three parts: the design rule (phase 2), the abuse test to write first (phase 3) and the fix (phase 4). It is based on the OWASP Top 10 and the OWASP API Security Top 10. Where a check depends on the stack, .NET, Python and TypeScript are named.

## Contents
1. Injection (SQL, command, template, path)
2. Broken access control (IDOR, missing authorization, privilege escalation)
3. Broken authentication and spoofed identity
4. Excessive data exposure and mass assignment
5. Open redirect and SSRF
6. Error handling and information leakage
7. Input limits and resource exhaustion
8. Secrets and configuration
9. Cryptography and transport
10. Logging and monitoring
11. Dependencies and supply chain
12. Tooling per stack

---

## 1. Injection
**Rule:** Data never becomes code. Every query, command, path or template that includes input uses parameters or an API that separates code from data.
**Abuse tests:**
- Send `' OR '1'='1`, `%' --`, `'; DROP TABLE x; --` to each search, filter and insert field. The test asserts that the result is the same as for a harmless string (no extra rows, no error 500).
- Send `../../etc/passwd` to each file parameter. Send `; ls` and `$(id)` to anything that reaches a shell.
- Any endpoint that accepts a raw `where`, `sort` or `filter` expression is a finding in itself: replace it with an allow-list of fields and operators.
**Fix:**
- Use parameterised queries: `cmd.Parameters.AddWithValue("$q", ...)`; EF/LINQ; SQLAlchemy bound parameters.
- Never use string interpolation into SQL, `FromSqlRaw` with interpolated input, or `shell=True`.
- Resolve paths and then check that they stay under the allowed root.

## 2. Broken access control
**Rule:** Deny by default. Each operation's spec says who may call it, *on whose data*. Object-level checks happen on the server for every request, never in the UI alone.
**Abuse tests:**
- User A requests user B's resource by id (`GET /orders/{idOfB}`). Expect 404, or 403 only if existence may be revealed.
- Enumerate sequential ids.
- Call admin operations as a normal user.
- Change the owner id in a request body.
**Fix:**
- Filter by owner in the query (`WHERE id = @id AND owner_id = @caller`).
- Use authorization policies or handlers.
- Use non-guessable ids as defence in depth only, never as the control.

## 3. Broken authentication and spoofed identity
**Rule:** Identity comes only from a verified credential: a signed token whose issuer, audience and expiry are checked, or a hashed API key. Never trust client-controlled headers (`X-User-Id`, `X-Forwarded-User`) unless a trusted proxy sets them and strips the incoming ones.
**Abuse tests:**
- Call with no credential, an expired one, a wrong-audience one, a tampered signature, and a forged identity header. Each must be rejected.
- Brute-force login. It must be rate-limited or locked out.
**Fix:**
- Use the framework's authentication middleware.
- Hash API keys (SHA-256 of a random key) and compare in constant time.
- Hash passwords with Argon2 or bcrypt, or don't store them: use an IdP.
- Use short-lived tokens with rotation.

## 4. Excessive data exposure and mass assignment
**Rule:** Responses use explicit DTOs listing only the fields the caller may see. Requests bind to explicit input DTOs, never to entities.
**Abuse tests:**
- Assert that response JSON does not contain sensitive fields (`password`, `secret`, `note`, internal ids, other users' emails).
- POST extra fields (`"role": "admin"`, `"balance": 1e9`) and assert they are ignored.
**Fix:**
- Map to response DTOs. Never return entities or `SELECT *` straight to the client.
- Bind input to its own DTO.

## 5. Open redirect and SSRF
**Rule:**
- Redirect targets come from an allow-list or are relative paths on our own host.
- Server-side fetches of user-supplied URLs go only to allow-listed hosts, and never to private or link-local addresses.
**Abuse tests:**
- `?returnUrl=https://evil.example` and `//evil.example` must not redirect off-site.
- `http://169.254.169.254/`, `http://localhost:…` and `file://` must be refused by any URL fetcher.
**Fix:**
- Use `Url.IsLocalUrl` (ASP.NET) or parse the URL and compare the host with the allow-list.
- Resolve the DNS name and check the IP address before connecting.

## 6. Error handling and information leakage
**Rule:**
- Clients get a generic error with a correlation id. Details go to logs only.
- No stack traces, SQL, file paths or versions in responses.
**Abuse tests:**
- Force errors with malformed input and a broken dependency. Assert that the response body has no exception text, stack trace or SQL.
**Fix:**
- Use ProblemDetails with the developer exception page only in Development.
- Use global exception handlers.
- Remove server or version headers.

## 7. Input limits and resource exhaustion
**Rule:**
- Every input has a maximum size, a type and a range.
- Lists are paginated with a maximum page size.
- Expensive operations are rate-limited per caller and capped per job (time, money, tokens).
**Abuse tests:**
- Send a 10 MB body, `pageSize=1000000`, deeply nested JSON, and a burst of 100 requests. Each must be rejected or limited, never processed in full.
**Fix:**
- Set request size limits and validate input (FluentValidation, pydantic, zod).
- Add rate-limiting middleware.
- Set timeouts on all outbound calls.

## 8. Secrets and configuration
**Rule:** No secret is in the code, the repo, logs, error messages, or the agent's context. Secrets come from a secret store at runtime, and each environment has its own.
**Tests:**
- `secret_scan.py` runs in CI.
- A startup test fails fast when a required secret is missing, without printing its value.
**Fix:**
- Use user-secrets or environment variables locally and a vault in the cloud.
- Rotate any secret that was ever committed. Deleting it from history is not enough.

## 9. Cryptography and transport
**Rule:**
- Use TLS everywhere, with HSTS on web apps.
- Use only the platform's vetted crypto. Never write your own.
- Generate random values for security purposes with a CSPRNG.
- Set cookies to `Secure`, `HttpOnly` and `SameSite`.
**Tests:**
- HTTP redirects to HTTPS, or is refused.
- Cookie flags are set.
- Tokens are not predictable: they come from `RandomNumberGenerator` or `secrets`, never `Random`.

## 10. Logging and monitoring
**Rule:**
- Log security events: authentication failures, access denials, rate-limit hits and admin actions, with who, what and when.
- Never log secrets, tokens, passwords or full personal data.
**Tests:**
- An access denial produces a log entry.
- A log scrubbing test asserts that a token in the request does not appear in the logs.

## 11. Dependencies and supply chain
**Rule:**
- Pin versions and commit lock files.
- Audit dependencies in CI.
- Do not add packages without a reason recorded in an ADR or the PR description.
- Use only official images and actions, pinned by version or hash.
**Tooling:**
- `dotnet list package --vulnerable --include-transitive`, `pip-audit`, `npm audit --omit=dev`.
- Dependabot or Renovate.

## 12. Tooling per stack
| Stack | Static analysis | Dependencies | Secrets |
|---|---|---|---|
| .NET | Roslyn analyzers, `<AnalysisMode>All</AnalysisMode>`, SecurityCodeScan | `dotnet list package --vulnerable` | `secret_scan.py`, gitleaks |
| Python | `bandit -r src` | `pip-audit` | same |
| TypeScript | `eslint-plugin-security` | `npm audit` | same |
| Any | Semgrep (`semgrep --config auto`), CodeQL in CI | Dependabot | GitHub push protection |
