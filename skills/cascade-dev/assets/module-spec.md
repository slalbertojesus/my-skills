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

## Changelog
- YYYY-MM-DD: created (phase 2)
