# Module: <Name>

Status: draft  <!-- draft -> approved (gate of phase 2) -> implemented (phase 5) -->
Owner use cases: UC?

## Responsibility
One sentence. Then what this module explicitly does not do.

## Interface
| Operation / type | Input | Output | Errors |
|---|---|---|---|

## Data
Entities, value objects, storage.

## Invariants
- Rules that must always hold.

## Dependencies
| Depends on | Through interface | Faked in tests by |
|---|---|---|

## Security
| Operation | Who may call it | On whose data | Input validation | Notes |
|---|---|---|---|---|

- Authentication: how the caller is identified (never from client-controlled headers).
- Secrets used and where they live (secret store, never the repo).
- Logged: security events. Never logged: secrets, tokens, full personal data.
- Threats from the model that this module mitigates: T?

## Design (UML)

```mermaid
classDiagram
  class Example
```

Sequence per owned use case, state diagram per entity with a lifecycle, ER if it persists data
(inline here, or link files in docs/design/*.mmd).

## Tests
- [ ] Acceptance: UC? ... (from acceptance criteria)
- [ ] Contract: <operation> returns ... / raises ...
- [ ] State: <From> -> <To> on <trigger>; illegal: <From> -> <X> rejected
- [ ] Invariant: ...
- [ ] Abuse: (injection, other user's data, spoofed identity, oversized input, error leakage ...)

## Changelog
- YYYY-MM-DD: created (phase 2)
