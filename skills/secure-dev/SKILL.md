---
name: secure-dev
description: Security built into every phase of development, not bolted on at the end. Covers security requirements and data classification, threat modelling on the architecture diagrams (trust boundaries, STRIDE), a Security section in every module spec, abuse-case tests written before code (injection, broken access control, spoofed identity, open redirect, error leakage), secure coding rules, a find/prioritise/fix/verify security review loop, and locking down the coding agent itself (secrets off-limits, deny rules, hooks, secret scanning). Use this skill whenever designing or reviewing anything that handles input, identity, data or secrets. Also use it when the user asks for a security review, hardening, a threat model, or "is this secure", and when setting up a new repository, even if security is not mentioned. Part of the cascade-dev process.
---

# Secure development

Security is a property of the design, so it enters at phase 0 and is checked at every gate. Each phase below adds a small, concrete security step. None of them is optional for code that is reachable from a network or handles other people's data.

Why: most real vulnerabilities are design omissions, not exotic bugs. Typical omissions are an endpoint that never checks who owns the record, a query built from strings, or an identity taken from a header the client controls. If the design names who may do what and the tests try to break it before the code exists, these never ship.

## Security in each phase

| Phase | Add | Gate check |
|---|---|---|
| 0 Requirements | **Assets and data classification** (public, internal, personal, secret); who the attackers are; **abuse cases** next to the use cases ("a user reads another user's order"); legal or compliance constraints | Each use case that touches non-public data has at least one abuse case |
| 1 Architecture | **Threat model**: mark trust boundaries on the component and deployment diagrams, run STRIDE per boundary crossing (`references/threat-model.md`); ADRs for authentication, authorization, secrets storage and transport | Every boundary crossing has its threats listed with a mitigation or an accepted-risk note |
| 2 Module design | A **Security** section in each spec: authentication, authorization rule per operation (who may call it on whose data), input validation, output encoding, secrets used and where they live, what is logged and what never is | `design_gate.py` requires the section; every operation has an authorization rule |
| 3 Tests (red) | **Abuse-case tests** from `references/checklist.md`: injection payloads, cross-tenant access (IDOR), spoofed identity headers, open redirects, oversized and malformed input, error responses that must not leak internals | Each abuse case has a failing test, and each test fails for the right reason |
| 4 Implement | Secure coding rules (`references/checklist.md`): parameterised queries, deny by default, identity only from verified tokens, allow-lists, generic errors, secrets only from a secret store | Abuse tests green; no new finding from `secret_scan.py` |
| 5 Verify | The **security review loop** below, plus a dependency audit and a secret scan; record open findings in the checkpoint | No open high-severity finding without a dated, user-accepted exception |

## Security review loop (existing code, or phase 5)

Verification matters more than coverage. Three fixes that are proven closed beat twenty unverified "fixes".

1. **Find.** Read the code with `references/checklist.md` open and walk each category. Look at every entry point (routes, message handlers, CLI arguments, file inputs). Run the automated tools for the stack (`references/checklist.md`, section "Tooling").
2. **Prioritise.** For each finding, record the location, an impact sentence ("any logged-in user can read any other user's notes") and a severity (exploitability × impact: high, medium, low). Show the user the ranked list before fixing anything.
3. **Fix, test first.** For each finding, highest severity first:
   - write a test that exploits it and fails because the exploit succeeds (red);
   - make the smallest fix that closes it (green);
   - run the whole suite.
   If the fix changes an interface or a rule, update the module spec's Security section (back to phase 2).
4. **Verify.** Re-run the exploit by hand or with a request file against the running app, and show that it is now refused. Check that legitimate use still works.
5. **Report.** List what was fixed and how it was verified, what remains open with severities, and what was accepted as a risk and by whom.

Do not fix silently in bulk. One finding, one test, one fix, one verification, so that each closure is provable and reviewable.

## Locking down the coding agent

The agent reads files and runs commands, so the repository must keep secrets out of its reach. Set this up when the repo is created (the `cascade-dev` scaffold does it).

- **Secrets never live in the repo or the chat.** Use a secret store: user-secrets or Key Vault for .NET, a cloud secret manager, or CI secrets. Commit a `.env.example` with placeholders only. Never ask the user to paste a key into the conversation; tell them where to put it.
- **Deny rules** in `.claude/settings.json` (`assets/claude-settings.json`) block Read and Edit on `.env`, `.env.*`, `secrets/` and key or certificate files. Deny rules are what Claude Code enforces. Settings load when a session starts, so restart after changing them.
- **A hook as a second layer** (`assets/hooks/block_secrets.py`) blocks file tools and shell commands that touch secret paths. It stays in force even if the deny list drifts, and it still allows `.env.example`.
- **`.claudeignore`** (`assets/claudeignore`) mirrors the same patterns. Treat it as documentation of intent; the deny rules and the hook do the enforcing.
- **Verify the lockdown.** In a fresh session, ask the agent to read `.env` (it must be refused), then `.env.example` and a source file (both must work).
- **Secret scanning before every commit.** Run `scripts/secret_scan.py` as a git pre-commit hook and in CI. `gitleaks` or the platform's push protection is a stronger complement where available.
- **Least privilege for automation.** Prefer short-lived credentials such as CI federation (OIDC) over long-lived keys, and ask before running anything that changes infrastructure or data that is not local.

## References
- `references/checklist.md`: vulnerability categories, each with the design rule, the abuse test to write and the fix; per-stack tooling.
- `references/threat-model.md`: STRIDE on a component diagram, how to draw trust boundaries in Mermaid, and the table format.
