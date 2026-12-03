# Phase checklists

Each phase lists what to produce, how to check it and what to ask at the gate. The artifacts go into the master doc (see the `master-doc` skill) unless stated otherwise.

## Contents
- [Phase 0: Requirements](#phase-0-requirements)
- [Phase 1: Architecture](#phase-1-architecture)
- [Phase 2: Module design](#phase-2-module-design)
- [Phase 3: Test design (red)](#phase-3-test-design-red)
- [Phase 4: Implementation (green, refactor)](#phase-4-implementation-green-refactor)
- [Phase 5: Verify and sync](#phase-5-verify-and-sync)
- [Going back up the cascade](#going-back-up-the-cascade)

## Phase 0: Requirements

Produce:
- One paragraph on the problem and who has it.
- Actors (people and systems).
- Use cases, numbered `UC1..UCn`, each with: actor, trigger, main flow in 3-7 steps, alternative and error flows, and **acceptance criteria** written as checkable statements ("given X, when Y, then Z").
- Non-goals (what this version will not do). These matter as much as the goals.
- Constraints: stack, budget, hosting, legal, deadlines.
- Use-case diagram (`docs/design/use-cases.mmd`).
- Security (see `secure-dev`):
  - **data classification** of everything handled (public, internal, personal, secret);
  - who the likely attackers are;
  - **abuse cases** next to the use cases (`AC1..`: "a user reads another user's order", "an anonymous caller floods signup"), each phrased so it can become a test.

Check: every use case has acceptance criteria someone could turn into a test without asking a question.

Gate questions for the user: are these the right use cases? Is anything in the non-goals that should be a goal, or the other way round? Which use cases are in the first release?

## Phase 1: Architecture

Produce:
- Module list. Each module has **one sentence** of responsibility. If it needs "and", consider splitting it.
- Dependency direction between modules (domain at the centre, I/O at the edges). No cycles.
- Package/component diagram (`docs/design/components.mmd`), and a deployment diagram if anything runs as more than one process.
- A use case to module table: each use case is owned by exactly one module, with its collaborators listed.
- An ADR (`assets/adr.md`) for each decision that has a real alternative: stack, storage, auth, sync or async, build or buy.
- A CI job that runs the tests, `design_gate.py` and `mdoc.py check`, even if it has little to check yet.
- **Trust boundaries** drawn on the component and deployment diagrams, and a **threat model** table (STRIDE per boundary crossing, see `secure-dev/references/threat-model.md`), each threat with a mitigation and the test that will prove it.
- ADRs for authentication, authorization model, secrets storage and transport security.

Check: no cycles in the component diagram; no use case without an owner; every external system is behind a named interface (it will need a fake in phase 3).

Gate questions: is the module split right? Do you agree with each ADR? Is anything missing from the deployment picture?

## Phase 2: Module design

For each module about to be built (not necessarily all of them, but never fewer than the ones the next increment touches), produce a spec from `assets/module-spec.md`:
- **Responsibility**: the sentence from phase 1, plus what the module explicitly does not do.
- **Interface**: public types and operations with inputs, outputs and errors. This is what tests will call.
- **Data**: entities, value objects and storage.
- **Invariants**: rules that must always hold (for example, "an order total is never negative" or "submitting the same request twice has the effect of once").
- **Dependencies**: which modules and external systems, through which interfaces.
- **Security**: for each operation, who may call it on whose data, input validation and limits, what is logged and what never is, the secrets used and where they live, and which threats from the model this module mitigates.
- **Design (UML)**: a class diagram; a sequence diagram per use case the module takes part in; a state diagram for every entity with a lifecycle; an ER diagram if it persists data.
- **Tests**: the list of tests phase 3 will write, derived from the items above (see the `tdd` skill).
- `Status: draft`, which becomes `approved` at the gate and `implemented` after phase 5.

Check: run `design_gate.py`. Each use case from phase 0 appears in at least one sequence diagram. Each state diagram transition has a trigger and, where relevant, a guard.

Gate questions: walk the user through the sequence diagrams of the first use cases. Are the interfaces right? Are the invariants complete?

## Phase 3: Test design (red)

Follow the `tdd` skill. In summary:
- Acceptance tests: one or more per use case, from its acceptance criteria, exercising the path in its sequence diagram.
- Contract tests: per public operation in each module interface, including every declared error.
- State tests: one per state diagram transition, plus one per illegal transition.
- Invariant tests: try to break each invariant.
- Fakes or recorded fixtures for every external interface named in phase 1. Never call the real external service in unit or acceptance tests.
- Abuse tests: one per abuse case and per threat mitigation, plus the checklist categories that apply to the module (`secure-dev/references/checklist.md`): injection, other users' ids, forged identity, oversized input, error leakage.

Check: everything compiles; run the suite; each new test fails, and fails because the behaviour is missing. Show the failing output.

## Phase 4: Implementation (green, refactor)

- Pick one failing test, write the least code that makes it pass, and run the suite.
- Refactor only while all tests are green; run the suite after each refactor.
- If the design turns out to be wrong while coding, stop. Go back to phase 2, change the spec and UML, adjust the tests (phase 3), and then continue. Note the change in the spec's changelog.
- Commit in small steps, with each commit green.

Check: all green; no public type or operation exists that no test needed.

## Phase 5: Verify and sync

- Generate the as-built UML from the code into `docs/uml/` (`uml_csharp.py` for C#; for other languages see the `design-first` skill).
- Run `uml_diff.py docs/design docs/uml`. Anything built but not designed is a design-first violation: either remove it or design it now (phase 2) with a note that it was retro-designed. Anything designed but not built is pending work; list it in the checkpoint.
- Run `design_gate.py --strict` and set each finished module's spec to `Status: implemented`.
- Run the security review loop (`secure-dev`): find, prioritise, fix test-first, verify. Also run the dependency audit and `secret_scan.py --all`.
- Run `mdoc.py build` on the master doc, then `check`.
- Write a checkpoint (`assets/checkpoint.md`): what works, what was tested only against fakes, what never ran for real, open decisions for the user, and next steps in order.

## Going back up the cascade

| Change | Re-enter at | Then |
|---|---|---|
| New or changed use case, new acceptance criterion | 0 | 1 if ownership changes, 2, 3, 4, 5 |
| New module, moved responsibility, new external system | 1 | 2, 3, 4, 5 |
| Changed interface, data or invariant inside a module | 2 | 3, 4, 5 |
| Bug where the design was right | 3 (failing test that reproduces it) | 4, 5 |
| Security finding | 2 if a rule was missing from the spec, otherwise 3 (a test that performs the exploit) | 4, 5 |

Every re-entry gets a dated line in the changelog of the affected spec or the master doc.
