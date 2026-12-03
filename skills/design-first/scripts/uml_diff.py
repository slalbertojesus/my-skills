#!/usr/bin/env python3
"""Compare the designed UML with the as-built UML (both Mermaid). Standard library only.

    python3 uml_diff.py DESIGN_DIR BUILT_DIR [--strict]

Reads every *.mmd in each folder and compares:
  - class and interface names in classDiagram blocks
  - entity names in erDiagram blocks
  - states in stateDiagram blocks, compared with enum values found in the built class diagrams

Reports:
  built but not designed   code nobody designed: a design-first violation (fails with --strict)
  designed but not built   pending work, or a design that was dropped (informational)

Exit codes: 0 clean, 1 violations with --strict, 2 bad usage.
Names are compared without namespace; `<<external>>` stubs are ignored.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def blocks(folder: Path) -> list[str]:
    return [p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.mmd"))]


def kind(text: str) -> str:
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("%%"):
            return s.split()[0]
    return ""


def classes(texts: list[str]) -> set[str]:
    names, external = set(), set()
    for t in texts:
        if kind(t) != "classDiagram":
            continue
        for m in re.finditer(r"^\s*class\s+(\w+)\s*(\{([^}]*)\})?", t, re.M):
            names.add(m.group(1))
            if m.group(3) and "<<external>>" in m.group(3):
                external.add(m.group(1))
        for m in re.finditer(r"^\s*(\w+)\s+[<|*o.]*[-.]{2}[|>*o]*\s+(\w+)", t, re.M):
            names.update(m.groups())
    return names - external


def entities(texts: list[str]) -> set[str]:
    out = set()
    for t in texts:
        if kind(t) == "erDiagram":
            out.update(re.findall(r"^\s*(\w+)\s*\{", t, re.M))
    return out


def states(texts: list[str]) -> set[str]:
    out = set()
    for t in texts:
        if kind(t).startswith("stateDiagram"):
            for a, b in re.findall(r"^\s*(\[\*\]|\w+)\s*-->\s*(\[\*\]|\w+)", t, re.M):
                out.update(x for x in (a, b) if x != "[*]")
    return out


def enum_values(texts: list[str]) -> set[str]:
    out = set()
    for t in texts:
        for body in re.findall(r"class\s+\w+\s*\{\s*<<enumeration>>([^}]*)\}", t):
            out.update(v.strip() for v in body.split() if v.strip())
    return out


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__)
        return 2
    design, built = blocks(Path(args[0])), blocks(Path(args[1]))
    problems = 0
    for label, d, b in (("classes", classes(design), classes(built)), ("entities", entities(design), entities(built))):
        extra, pending = sorted(b - d), sorted(d - b)
        if extra:
            problems += len(extra)
            print(f"{label} built but not designed: {', '.join(extra)}")
        if pending:
            print(f"{label} designed but not built: {', '.join(pending)}")
    missing_states = sorted(states(design) - enum_values(built)) if states(design) else []
    if missing_states:
        print(f"states designed but not found as enum values: {', '.join(missing_states)}")
    if not problems:
        print("as-built matches the design (nothing undesigned)")
    return 1 if problems and "--strict" in argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
