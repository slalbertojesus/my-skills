---
name: master-doc
description: Keep all of a project's documentation in one master Markdown document, with a generated index and generated regions that inline diagrams and tables from files. That covers requirements, architecture, module design, UML, decisions, status and research. Use this skill whenever the user wants to consolidate, organise or index project docs, keep docs in one place, add a table of contents, embed generated diagrams in a README or doc, or check whether docs are stale. Also use it when scattered plan, research or checkpoint files need merging. Part of the cascade-dev process.
---

# One master document

A project has exactly one document a person needs to open: `docs/MASTER.md`. Everything else is either included into it automatically (diagrams, generated tables) or kept as a clearly secondary file that it links (long module specs, archived originals).

Why: scattered docs drift apart, and nobody knows which one is current. A single document with a generated index stays navigable, and generated regions cannot go stale without CI noticing.

## Structure

Start from `../cascade-dev/assets/MASTER.md`. It has one part per cascade phase:
- Part 0: Requirements
- Part 1: Architecture
- Part 2: Module design
- Part 3: Tests
- Part 4: As built
- Part 5: Status
- Appendix: research

Keep that order, so that the document reads top-down like the process. When there is more than one checkpoint, put the latest first in Part 5.

## Generated regions

Text between markers is owned by the tool. Everything else is owned by people. Never hand-edit inside markers, because the next build overwrites it.

```
<!-- BEGIN:INDEX -->
<!-- END:INDEX -->                          table of contents (H2 list + collapsible full index to H4)

<!-- BEGIN:INCLUDE uml/er.mmd -->
<!-- END:INCLUDE -->                        inlines a file relative to the doc (.mmd as a mermaid block, .md raw)

<!-- BEGIN:INCLUDE design/*.mmd -->
<!-- END:INCLUDE -->                        a glob inlines every match, each under its own heading
```

Run `python3 <skill>/scripts/mdoc.py build docs/MASTER.md README.md` after any change to the docs or the diagrams. Run `mdoc.py check` in CI, where it exits 1 if anything is stale. The index anchors follow GitHub's rules, so links work on GitHub.

The README may use the same regions: a short brief of the use cases plus a few key diagrams (the use-case and component diagrams, the main sequence, the ER diagram), with a link to the master doc for the rest.

## Consolidating existing docs

When a project already has scattered docs:
1. Read them all. Decide which is current where they disagree, and say so in the master doc ("where the appendix disagrees with Part 1, Part 1 wins").
2. Put the current plan into the right parts, with research as appendices. Shift heading levels so that each source's H1 becomes a heading under its part, and keep the content verbatim unless it is wrong.
3. Fix cross-references that pointed at the old files.
4. Move the originals to `docs/archive/` with `git mv`, so history is kept. Do not delete them.
5. Add the markers, run `mdoc.py build`, and check the index.

## Writing style for the master doc

- Write in plain sentences and tables, and put the decision before the reasoning.
- Mark estimates and unverified facts (for example `[verify]`), and date everything that can go stale.
- Status sections are honest: they say what was only tested against fakes and what has never run for real.
