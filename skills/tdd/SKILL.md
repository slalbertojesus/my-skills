---
name: tdd
description: Test-driven development the way I do it. Tests are derived from the approved design (use cases, interfaces, state and sequence diagrams, abuse cases) and written first. Each test is seen failing for the right reason, then made to pass with the least code, then refactored under green. For code that already exists, an inventory of branches drives one test at a time, with a green suite required after every edit. Use this skill whenever writing or changing production code, fixing a bug, adding a feature, adding tests or coverage to existing or legacy code, or planning tests. Also use it when the user mentions TDD, "test first", "red green refactor", unit tests, acceptance tests, edge cases or coverage. Part of the cascade-dev process.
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
| Abuse cases and threats (from `secure-dev`) | Security tests: injection payloads, another user's ids, forged identity, oversized input, error bodies that must not leak |
| Branch points in a rule (thresholds, tiers, codes, countries) | Boundary tests: just below, at and just above every threshold, one table-driven test per rule |
| External dependency (from the component diagram) | A fake or recorded fixture behind the same interface, plus a separate, opt-in smoke test against the real service |

Name tests after behaviour, not methods: `Checkout_is_rejected_when_cart_is_empty`, not `TestCheckout2`.

## The loop

1. **Red.** Write one test. Run it and **watch it fail**. Read the failure: it must fail because the behaviour is missing (an assertion, or a not-implemented error), not because of a typo, a missing import or broken setup. Show the user the failing output, since it is the evidence the test is real.
2. **Green.** Write the least production code that makes this test pass. Hard-coding is allowed if the next test will force the generalisation. Run the whole suite.
3. **Refactor.** Remove duplication and improve names and structure, with every test green. Run the suite after each step.
4. Commit when green. Pick the next test.

Writing several tests up front as a plan is fine (that is phase 3). Turning them green one at a time is what keeps each step small and each failure meaningful.

## Adding tests to existing code

Sometimes code exists without tests: legacy code, a spike being kept, or code written before this process. In that case, do not write the tests in one batch. Grow them in a controlled loop:

1. **Inventory first.** Read the code and list every behaviour and branch: each `if`/`switch` arm, each threshold, each error, and each input validation. Mark which ones an existing test already covers. A coverage tool helps (`dotnet test --collect:"XPlat Code Coverage"`, `pytest --cov --cov-branch`, `vitest --coverage`), but the list is the deliverable. Show it to the user.
2. **One test at a time.** Pick the next uncovered branch, write one test (or one table-driven case), and run the whole suite.
3. **Require a green exit code before moving on.** After every edit, the suite must exit 0. If it does not, fix that before writing anything else.
4. **A test that passes immediately is fine here, but prove it can fail.** Break the code briefly (flip the condition) and watch the test go red, then restore the code. A test that cannot fail is useless.
5. **Tests that expose a bug.** If a test reveals behaviour that looks wrong, do not adjust the test to match the bug. Record it, ask the user whether the design or the code is right, and then follow the TDD loop to fix it.
6. When the inventory is covered, write the module's spec and UML from what is now proven (a retro-design, phase 2), so that the module joins the normal cascade.

Boundary values deserve their own attention, because most rule bugs live there. For every threshold, test below it, at it and above it, and also test zero, negative, empty, maximum and expired or invalid codes. Use parameterised tests (`[Theory]`/`[InlineData]`, `pytest.mark.parametrize`, `it.each`) so that each case is one line.

## Rules and why they exist

- **No production code without a failing test that needs it.** Otherwise there is code that nothing proves, and the as-built UML grows types the design never had.
- **Never weaken a test to make it pass.** If a test seems wrong, the design is in question: go back to the spec (phase 2), change it with the user, then change the test. Report it.
- **Fakes at module boundaries, not inside them.** Mock only interfaces that the component diagram declares as boundaries (external APIs, clock, storage when appropriate). Mocking internal classes couples tests to implementation and breaks on every refactor.
- **External services are never called in the default test run.** Use fakes or recorded fixtures, and keep live smoke tests separate and opt-in (for example behind an environment variable). Report in checkpoints which behaviour has only been tested against fakes.
- **Bugs start with a reproducing test.** First write the test that fails because of the bug, then fix the bug.
- **Every security rule has a test.** An authorization rule without a test that tries to break it is not a rule. See the `secure-dev` skill for the abuse tests per category.
- **Fast suite.** Unit and contract tests should run in seconds, so that they get run after every change. Slow database tests belong in their own category.

## Test layout

- Keep one test project or folder per module, named after it (`<Module>.Tests`, `tests/<module>/`), so that `design_gate.py --strict` can find it.
- Keep acceptance tests in their own project or folder, organised by use case (`UC3_place_order`).
- Test data builders and fakes live in the test projects, never in production code.

## Language notes

Read `references/stacks.md` for the runner, assertion style, fake and fixture patterns, and the commands for .NET, Python and TypeScript.
