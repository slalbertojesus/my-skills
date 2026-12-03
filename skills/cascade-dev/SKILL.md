---
name: cascade-dev
description: My software development process. It is design-first and test-first, with UML at every stage, and runs as a cascade of gated phases. Requirements come first, then architecture, then a module design with UML, then tests that fail, then the implementation, then a check that the code still matches the design. Use this skill whenever starting a new project, service, module or feature, and whenever planning how to build something. Also use it when the user says "my process", "cascade", "design first", "UML first", "TDD" or "test first", or asks to implement something that has no design yet. Use it before writing implementation code for anything new, even when the user only says "build X" or "add Y".
---

# Cascade development: design first, test first, UML throughout

This is how I build software. Work moves down a cascade of phases. Each phase produces written artifacts, and a gate decides whether the next phase may start. The UML written during design is the contract. The tests are derived from that contract before any implementation exists. Code is written only to make those tests pass. At the end, UML generated from the code is compared with the designed UML.

Why: design mistakes are cheapest on paper, and a test written before the code proves the code does what the design says rather than what it happens to do. Comparing the as-built UML with the design catches the quiet drift that usually makes docs useless.

This skill is the orchestrator. It leans on three companion skills (load them when their phase starts):
- `design-first`: module specs, the UML set, and the scripts that check them (phases 1, 2 and 5)
- `tdd`: writing failing tests from the design, then red, green, refactor (phases 3 and 4)
- `master-doc`: the single master document with a generated index, where every artifact lives

## The cascade

| # | Phase | Produces | Gate (all must hold to move on) |
|---|---|---|---|
| 0 | Requirements | Problem, actors, use cases, non-goals, constraints, acceptance criteria per use case; use-case diagram | The user confirms the use cases and non-goals |
| 1 | Architecture | Module list with one responsibility each, dependency direction, package/component diagram, deployment diagram, ADRs for each real decision | No cycles; every use case is owned by some module; the user approves |
| 2 | Module design | One spec per module (`docs/modules/<Module>.md`): interface, data, errors, invariants; class diagram; a sequence diagram per use case; a state diagram for each entity with a lifecycle; an ER diagram if anything is stored | `design_gate.py` passes for the modules about to be built; every use case has a sequence; the user approves the specs |
| 3 | Test design (red) | Acceptance tests per use case, contract tests per module interface, one test per state transition and per error; fakes for every external boundary | Tests compile and fail for the expected reason (missing behaviour, not a typo) |
| 4 | Implementation (green, refactor) | The smallest code that turns each failing test green, one test at a time, then refactoring under green | All tests green; no production code without a test that needed it |
| 5 | Verify and sync | As-built UML generated from code, `uml_diff.py` design vs built, master doc rebuilt, status checkpoint | Nothing built that was not designed; any drift either fixed in code or accepted in the design with a dated note; the user sees the checkpoint |

The gates exist to stop work from silently skipping a phase. Treat them as real stops. At the end of phases 0, 1 and 2, show the user what was produced and ask for approval before continuing. Approval of one phase does not carry over to the next.

## Rules that hold across phases

- **Nothing is implemented without a design.** If asked to write code for a module that has no approved spec, write or update the spec and its UML first, get approval, and then go on. If the user explicitly says to skip design for a throwaway spike, say that the result is a spike, keep it out of the main code, and design it properly before it is kept.
- **Tests come before code, always.** Run each new test and see it fail before writing the code that passes it. Show the failing output. A test that has never failed has not proven anything.
- **UML is the shared language.** Use Mermaid (it renders on GitHub and diffs cleanly as text). Designed diagrams are written by hand under `docs/design/`. As-built diagrams are generated under `docs/uml/` and never edited by hand.
- **Changes cascade down, never sideways.** A change enters at the highest phase it touches and flows down from there. A new requirement goes back to phase 0. A new module goes back to phase 1. A changed interface goes back to phase 2, then its tests are updated (phase 3), and only then the code. Never change code first and patch the design afterwards.
- **One master document.** Requirements, architecture, specs, diagrams, decisions and status all live in one Markdown master doc with a generated index (see `master-doc`). Module specs may be separate files when they are long, but the master doc includes or links them.
- **Honest status.** Every checkpoint says what works, what was only tested against fakes, what has never run for real, and what is still open, with dates.

## Starting work: decide the entry point

1. Look for an existing master doc, `docs/design/` and `docs/modules/`. If they exist, find the highest phase the request touches and start there.
2. If nothing exists, start at phase 0, even for a small project. The phases scale down: for a small tool, phase 0 can be five lines and one diagram. What matters is the order, not the length.
3. Tell the user which phase you are entering and why, in one line.

## Small changes

For a bug fix or a change entirely inside one existing, designed module, the cascade collapses but keeps its order:
1. Check that the design already covers the intended behaviour. If not, update the spec or diagram first (a small phase 2).
2. Write a failing test that reproduces the bug or the new behaviour (phase 3).
3. Fix it with the smallest change, then refactor (phase 4).
4. Regenerate the as-built UML and run the checks (phase 5).

## Phase details

Read `references/phases.md` for each phase's checklist, the artifacts it produces and the questions to ask the user at its gate. Templates live in `assets/`. Copy them into the project instead of writing these files from scratch:
- `assets/MASTER.md`: the master document skeleton, with phases as parts
- `assets/module-spec.md`: the per-module spec, with the sections `design_gate.py` checks
- `assets/adr.md`: one architecture decision record
- `assets/checkpoint.md`: the phase 5 status report

## Tooling summary

| Script | Skill | When to run it |
|---|---|---|
| `design_gate.py` | design-first | End of phase 2, and in CI: code without an approved spec fails |
| `uml_csharp.py` (or the language's equivalent) | design-first | Phase 5: generate the as-built UML |
| `uml_diff.py` | design-first | Phase 5: compare designed and as-built UML |
| `mdoc.py` | master-doc | After any doc change: refresh the index and the included diagrams; `check` in CI |

Set these up as a CI job early (phase 1), so that the gates are enforced by the build and not only by memory.
