---
name: design-first
description: Define every module and its UML before any implementation exists, then check that the code still matches the design. Covers module specs, the UML set (use case, component, class, sequence, state, ER, deployment) in Mermaid, generating as-built UML from source code, and gates that fail when code exists without an approved design. Use this skill whenever designing a module, service or feature, drawing or updating UML or architecture diagrams, writing a module spec, or checking whether the code still matches its design. Also use it when the user asks for "the UML" or "diagrams of the current code". Part of the cascade-dev process.
---

# Design first, with UML

A module may have code only after it has an approved spec with UML. The design is a contract: tests are derived from it (see `tdd`), and the code is later checked against it. Keep two sets of diagrams and never mix them:

| Set | Folder | Written by | Purpose |
|---|---|---|---|
| **Designed** | `docs/design/*.mmd` and inside `docs/modules/*.md` | hand, before code | the intent, approved by the user |
| **As built** | `docs/uml/*.mmd` | generated from code | a snapshot of what really exists, never hand-edited |

Why both: diagrams drawn from the code alone only describe what happened, and diagrams drawn by hand alone go stale. Comparing them shows both undesigned code and unbuilt design.

## The UML set and what each diagram answers

Use Mermaid for all of them, because it renders on GitHub, lives in plain text and diffs well.

| Diagram | Mermaid | Answers | Required when |
|---|---|---|---|
| Use case | `flowchart` with actors and `(["use case"])` nodes | Who does what with the system | always (phase 0) |
| Component / package | `flowchart` with subgraphs per deployable | Which modules exist and which way they depend | always (phase 1) |
| Deployment | `flowchart` | What runs where, which processes and stores | more than one process or any hosting |
| Class | `classDiagram` | A module's public types and relations | every module |
| Sequence | `sequenceDiagram` | How modules collaborate for one use case, including errors (`alt`) | one per use case |
| State | `stateDiagram-v2` | Lifecycle of an entity: states, triggers, guards | any entity with a status field |
| ER | `erDiagram` | What is stored, keys and relations | anything persisted |

Conventions:
- First line of each `.mmd` file: `%% title: <Title>`. File names are lowercase and hyphenated.
- In class diagrams, show public members only. Mark interfaces `<<interface>>`, enums `<<enumeration>>`, and third-party types `<<external>>`.
- In sequence diagrams, name participants after the module or class that will exist, and show error flows with `alt`/`else`. Each use case's acceptance criteria should be visible as paths.
- State names must match the code's enum values exactly, because `uml_diff.py` compares them.
- Every transition in a state diagram has a trigger label. These become tests.

## Writing a module spec

Copy `../cascade-dev/assets/module-spec.md` to `docs/modules/<ModuleName>.md`. The file name must equal the project or package name, because the gate matches them. Fill in the following:
- Responsibility.
- Interface, with errors.
- Data.
- Invariants.
- Dependencies, each with the interface it goes through and its test fake.
- Design (UML).
- Tests.

Leave `Status: draft` until the user approves the spec, then set it to `approved`. Only then may phase 3 begin for that module.

A good spec can be turned into tests by someone who has not seen the conversation. If you have to ask a question to write a test, the spec is not done.

## Scripts

All scripts use the Python 3 standard library only. Run them from the project root and pass paths to this skill's `scripts/` folder.

**`design_gate.py [ROOT] [--specs docs/modules] [--strict]`**: for every module that has code, checks the following:
- a spec exists;
- the spec has `Status: approved` or `implemented`;
- it contains the required sections;
- it contains UML;
- with `--strict`, the module also has tests.

It also lists specs that have no code yet. Run it at the phase 2 gate and in CI.

**`uml_csharp.py OUT_DIR ROOT [ROOT ...] [--include-tests]`**: generates the as-built UML from C#:
- the package map, from the `.csproj` references;
- a class overview, plus one class diagram per project;
- an ER diagram, from the `DbContext` and its `OnModelCreating`;
- the minimal-API routes;
- a code index.

It is regex-based, not a compiler, which is accurate enough for diagrams. Usage: `python3 uml_csharp.py docs/uml ../my-api ../my-other-repo`.

**`uml_diff.py DESIGN_DIR BUILT_DIR [--strict]`**: compares the designed and the as-built diagrams. It checks classes, entities, and state names against enum values. It reports *built but not designed* (a violation; fails with `--strict`) and *designed but not built* (pending work).

## Other languages

`uml_csharp.py` is the reference implementation. For another language, generate the same files with the same names (`package-map.mmd`, `classes-*.mmd`, `er.mmd`, `code-index.md`), so that `uml_diff.py` and the master doc work unchanged. Options, in order of preference:
1. Port the script. The structure carries over: find the type declarations, their public members, the base types, the constructor-injected dependencies and the uses of other known types. For Python, the standard library `ast` module makes this simpler and exact.
2. Use an existing exporter (for example `pyreverse` for Python or `tsuml2` for TypeScript) and convert its output to Mermaid.
3. As a last resort, write the as-built diagrams by hand from reading the code, and say clearly in the master doc that they are hand-derived.

## When the code and the design disagree

Do not quietly fix whichever side is easier. Decide which one is wrong:
- **The code is wrong**: write a failing test that captures the design, then fix the code.
- **The design is wrong**: go back to phase 2. Update the spec and diagram, add a dated changelog entry, get the user's approval, and update the tests before the code.

Report the decision either way.
