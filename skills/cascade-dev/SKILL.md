---
name: cascade-dev
description: My software development process. It is design-first, test-first and secure by default, with UML at every stage, and runs as a cascade of gated phases. Requirements come first, then architecture with a threat model, then module design with UML, then failing tests (including abuse cases), then the implementation, then a check that the code still matches the design. Use this skill whenever starting a new project, repository, service, module or feature, and whenever planning how to build something. Also use it when the user says "my process", "cascade", "design first", "UML first", "TDD" or "test first", or asks to implement something that has no design yet. Use it before writing implementation code for anything new, even when the user only says "build X" or "add Y".
---

# Cascade development: design first, test first, secure, UML throughout

This is how I build software. Work moves down a cascade of phases. Each phase produces written artifacts, and a gate decides whether the next phase may start. The UML written during design is the contract. Tests, including abuse cases, are derived from it before any implementation exists. Code is written only to make those tests pass. At the end, UML generated from the code is compared with the designed UML.

Why: design mistakes and security holes are cheapest to fix on paper. A test written before the code proves that the code does what the design says rather than what it happens to do. Comparing the as-built UML with the design catches the quiet drift that usually makes docs useless.

This skill is the orchestrator. Four companion skills do the detailed work; load each one when its phase starts:
- `design-first`: module specs, the UML set, and the scripts that check them (phases 1, 2 and 5)
- `tdd`: tests from the design, red, green, refactor, and adding tests to existing code (phases 3 and 4)
- `secure-dev`: security requirements, threat model, abuse tests, the review loop, and agent lockdown (every phase)
- `master-doc`: the single master document with a generated index, where every artifact lives

## The cascade

| # | Phase | Produces | Gate (all must hold to move on) |
|---|---|---|---|
| 0 | Requirements | Problem, actors, use cases with acceptance criteria, **abuse cases**, data classification, non-goals, constraints; use-case diagram | The user confirms the use cases, abuse cases and non-goals |
| 1 | Architecture | Modules (one responsibility each), dependency direction, component and deployment diagrams with **trust boundaries**, **threat model** (STRIDE), ADRs, and a CI job with the gates | No cycles; every use case has an owner; every boundary threat has a mitigation or an accepted risk; the user approves |
| 2 | Module design | A spec per module (`docs/modules/<Module>.md`): interface, data, invariants, a **Security** section (who may call each operation on whose data), and UML (class diagram, a sequence per use case, state diagrams, ER) | `design_gate.py` passes; every use case has a sequence; every operation has an authorization rule; the user approves |
| 3 | Test design (red) | Acceptance, contract, state, invariant and **abuse** tests; fakes for every external boundary | Tests compile and fail for the expected reason |
| 4 | Implementation (green, refactor) | The smallest code that turns each failing test green, one at a time, then refactoring under green | All green; `secret_scan.py` clean; no production code without a test that needed it |
| 5 | Verify and sync | As-built UML, `uml_diff.py`, security review loop, dependency audit, master doc rebuilt, checkpoint | Nothing built that was not designed; no open high-severity finding without a user-accepted exception; the user sees the checkpoint |

Treat the gates as real stops. At the end of phases 0, 1 and 2, show the user what was produced and ask for approval before continuing. Approval of one phase does not carry over to the next.

## Rules that hold across phases

- **Nothing is implemented without a design.** If asked to write code for a module with no approved spec, write or update the spec and its UML first, get approval, and then go on. If the user explicitly asks for a throwaway spike, label it as a spike, keep it out of the main code, and design it before it is kept.
- **Tests come before code, always.** Watch each new test fail before writing the code that passes it, and show the failing output.
- **Secure by default.** Deny by default, identity only from verified credentials, parameterised everything, generic errors, and secrets only in a secret store. Never paste secrets into the chat; never read secret files. See `secure-dev`.
- **UML is the shared language.** Use Mermaid. Designed diagrams are hand-written in `docs/design/`. As-built diagrams are generated into `docs/uml/` and never hand-edited.
- **Changes cascade down, never sideways.** A change enters at the highest phase it touches and flows down from there. Never change code first and patch the design afterwards.
- **One master document**, with a generated index (see `master-doc`).
- **Honest status.** Every checkpoint says what works, what was only tested against fakes, what has never run for real, and which security findings are open, with dates.

## Starting a new repository

Run the scaffold once to lay down the structure, templates, agent lockdown and CI:

```
python3 <this skill>/scripts/scaffold.py <project-root> --name "<Project>" [--stack dotnet|python|node]
```

It never overwrites existing files. It creates the following:
- `docs/MASTER.md`, `docs/design/`, `docs/modules/` and `docs/uml/`;
- `.claude/settings.json` with deny rules and the secret-blocking hook;
- `.claudeignore`, `.env.example` and `.gitignore` entries for secrets;
- a `CLAUDE.md` that points future sessions at this process;
- a git pre-commit secret scan;
- a CI workflow that runs the tests and every gate;
- copies of the gate scripts in `tools/`, so the repository does not depend on where the skills are installed.

Then start phase 0. Remind the user to restart the Claude session so the deny rules load, and verify the lockdown as `secure-dev` describes.

## Starting work in an existing repository

1. Look for a master doc, `docs/design/` and `docs/modules/`. If they exist, find the highest phase the request touches and start there.
2. If there is code but no design, do not keep building on it blindly. Offer to retro-design it: inventory and characterise it with tests (`tdd`, "Adding tests to existing code"), run a security review (`secure-dev`), write specs and UML from what is proven, and then continue normally.
3. Tell the user which phase you are entering and why, in one line.

## Small changes

For a bug fix or a change inside one designed module, the cascade collapses but keeps its order:
1. Check that the design covers the behaviour, and update the spec first if it does not.
2. Write a failing test that reproduces the bug. For a security bug, write a test that performs the exploit.
3. Make the smallest fix, then refactor.
4. Regenerate the as-built UML and run the gates.

## Phase details and templates

Read `references/phases.md` for each phase's checklist and the questions to ask at its gate. The templates in `assets/` are:
- `MASTER.md`
- `module-spec.md`
- `adr.md`
- `checkpoint.md`
- `CLAUDE.md` (the project pointer)
- `ci/github-actions.yml`

## Tooling summary

| Script | Skill | When |
|---|---|---|
| `scaffold.py` | cascade-dev | Once, when the repository is created |
| `design_gate.py` | design-first | End of phase 2, and in CI |
| `uml_csharp.py` (or the language's equivalent) | design-first | Phase 5: generate the as-built UML |
| `uml_diff.py` | design-first | Phase 5: designed vs as-built |
| `secret_scan.py` | secure-dev | Pre-commit hook and CI |
| `block_secrets.py` | secure-dev | Claude Code hook; runs on every agent tool call |
| `mdoc.py` | master-doc | After any doc change; `check` in CI |
