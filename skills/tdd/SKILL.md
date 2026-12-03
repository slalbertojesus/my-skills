---
name: tdd
description: Test-driven development the way I do it. Tests are derived from the approved design (use cases, module interfaces, state and sequence diagrams) and written first. Each test is seen failing for the right reason, then made to pass with the least code, then refactored under green. Use this skill whenever writing or changing production code, fixing a bug, adding a feature, or planning tests. Also use it when the user mentions TDD, "test first", "red green refactor", unit tests, acceptance tests or test coverage. Part of the cascade-dev process.
---

# TDD: test first, from the design

The tests are where the design becomes executable. They are written after the design is approved (see `design-first`) and before any production code. Their job is to prove that the code does what the design says, so they are derived from the design, not from the code.

## Deriving tests from the design

Every design artifact maps to tests. Use this table to build the test list in each module spec's **Tests** section before writing any test:

| Design artifact | Tests it produces |
|---|---|
| Use case acceptance criteria (given/when/then) | Acceptance tests, one per criterion, run through the public entry point (an API, the CLI, or the module facade) |
| Sequence diagram | The acceptance test follows its main path; each `alt`/`else` branch gets its own test |
| Module interface (operations and errors) | Contract tests: valid input to expected output, plus one test per declared error |
| State diagram | One test per transition (trigger moves From to To), plus tests that illegal transitions are rejected |
| Invariants | Tests that try to break each one (concurrency, idempotency, bounds) |
| ER constraints (unique, foreign key) | Persistence tests against a real database engine where the behaviour depends on it |
| External dependency (from the component diagram) | A fake or recorded fixture behind the same interface, plus a separate, opt-in smoke test against the real service |

Name tests after behaviour, not methods: `Reserve_fails_with_402_when_balance_is_short`, not `TestReserve2`.

## The loop

1. **Red.** Write one test. Run it and **watch it fail**. Read the failure: it must fail because the behaviour is missing (an assertion, or a not-implemented error), not because of a typo, a missing import or broken setup. Show the user the failing output, since it is the evidence the test is real.
2. **Green.** Write the least production code that makes this test pass. Hard-coding is allowed if the next test will force the generalisation. Run the whole suite.
3. **Refactor.** Remove duplication and improve names and structure, with every test green. Run the suite after each step.
4. Commit when green. Pick the next test.

Writing several tests up front as a plan is fine (that is phase 3). Turning them green one at a time is what keeps each step small and each failure meaningful.

## Rules and why they exist

- **No production code without a failing test that needs it.** Otherwise there is code that nothing proves, and the as-built UML grows types the design never had.
- **Never weaken a test to make it pass.** If a test seems wrong, the design is in question: go back to the spec (phase 2), change it with the user, then change the test. Report it.
- **Fakes at module boundaries, not inside them.** Mock only interfaces that the component diagram declares as boundaries (external APIs, clock, storage when appropriate). Mocking internal classes couples tests to implementation and breaks on every refactor.
- **External services are never called in the default test run.** Use fakes or recorded fixtures, and keep live smoke tests separate and opt-in (for example behind an environment variable). Report in checkpoints which behaviour has only been tested against fakes.
- **Bugs start with a reproducing test.** First write the test that fails because of the bug, then fix the bug.
- **Fast suite.** Unit and contract tests should run in seconds, so that they get run after every change. Slow database tests belong in their own category.

## Test layout

- Keep one test project or folder per module, named after it (`<Module>.Tests`, `tests/<module>/`), so that `design_gate.py --strict` can find it.
- Keep acceptance tests in their own project or folder, organised by use case (`UC3_create_profile`).
- Test data builders and fakes live in the test projects, never in production code.

## Language notes

Read `references/stacks.md` for the runner, assertion style, fake and fixture patterns, and the commands for .NET, Python and TypeScript.
