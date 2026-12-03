# Threat model on the architecture diagram

Do this in phase 1, on the component and deployment diagrams. Repeat it when a boundary, data store or external system is added.

## 1. Draw trust boundaries

A trust boundary is anywhere data crosses between parties that trust each other differently. Examples:
- internet → API
- API → database
- service → third-party API
- user upload → parser
- agent or LLM output → tool execution

Draw each one as a Mermaid subgraph, and label the edges that cross it:

```mermaid
flowchart LR
  subgraph Internet["Untrusted: internet"]
    U(["Client"])
  end
  subgraph App["Trusted: our services"]
    API["API"] --> W["Worker"]
  end
  subgraph Data["Restricted: data"]
    DB[("Database")]
  end
  subgraph Third["Semi-trusted: third parties"]
    X(["External API"])
  end
  U -->|"B1: HTTPS + token"| API
  API -->|"B2: SQL, least-privilege user"| DB
  W -->|"B3: outbound HTTPS, fetched content is data"| X
```

## 2. STRIDE per boundary crossing

For each crossing, ask the six questions. Record only the threats that apply.

| Letter | Threat | Question | Typical mitigation |
|---|---|---|---|
| S | Spoofing | Can someone pretend to be a legitimate caller or service? | Verified tokens, mutual TLS, managed identities |
| T | Tampering | Can data be changed in transit or at rest? | TLS, signatures, parameterised queries, integrity checks |
| R | Repudiation | Can someone deny doing something? | Audit log with the caller's identity, append-only records |
| I | Information disclosure | Can data leak to someone who should not see it? | Object-level authorization, DTOs, encryption, generic errors |
| D | Denial of service | Can someone exhaust resources or cost? | Rate limits, size limits, timeouts, per-job caps, budgets |
| E | Elevation of privilege | Can someone gain rights they should not have? | Deny by default, role checks on the server, least-privilege service accounts |

## 3. Record it in the master doc (Part 1)

| Id | Boundary | STRIDE | Threat | Mitigation | Test | Status |
|---|---|---|---|---|---|---|
| T1 | B1 | S | Forged identity header accepted | Identity only from a validated token | `Rejects_forged_user_header` | mitigated |
| T2 | B3 | T/E | Fetched content contains instructions that steer an LLM | Treat content as data, no tools in that call, output schema check | `Ignores_instructions_in_source` | open |

Every mitigation names the test that proves it (phase 3). An accepted risk needs a sentence of justification, a date and the user's approval.

## Systems that call an LLM

Treat every LLM input that comes from outside (web pages, documents, user text) as untrusted:
- Separate instructions from data.
- Give the model no tools in calls that process untrusted content.
- Validate the output against a schema.
- Cap tokens and cost per request.
- Never let model output become a query, a command, or a URL fetched without an allow-list.
