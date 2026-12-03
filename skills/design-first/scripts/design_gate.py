#!/usr/bin/env python3
"""Design gate: no module gets code before it has an approved spec, and no module ships without tests.

    python3 design_gate.py [REPO_ROOT] [--specs docs/modules] [--strict]

Modules are discovered as folders holding a project file (*.csproj, pyproject.toml, package.json, go.mod,
Cargo.toml, pom.xml, build.gradle*). Test projects (name ending in Tests/.Tests/-tests/_test, or under a
tests/ folder) are treated as the tests of the module whose name they contain.

For every module with source code, checks:
  1. a spec exists: <specs>/<ModuleName>.md (case-insensitive)
  2. the spec says `Status: approved` (or `Status: implemented`)
  3. the spec has the sections: Responsibility, Interface, Dependencies, Security, Design (UML), Tests
  4. the spec contains at least one ```mermaid diagram or links a .mmd file
  5. a test project or test folder for the module exists

Specs with no code yet are listed as "designed, not built", which is fine: design comes first.
Exit 1 if any check fails (checks 1-4 always; 5 only with --strict). Standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

PROJECT_FILES = ("*.csproj", "pyproject.toml", "package.json", "go.mod", "Cargo.toml", "pom.xml", "build.gradle*")
SKIP = {"node_modules", "bin", "obj", ".git", ".venv", "venv", "dist", "build", "target", "docs"}
SECTIONS = ("responsibility", "interface", "dependencies", "security", "design", "tests")


def is_test(name: str, path: Path) -> bool:
    return bool(re.search(r"(\.|-|_)?tests?$", name, re.I)) or "tests" in [p.lower() for p in path.parts]


def discover(root: Path) -> tuple[dict[str, Path], list[tuple[str, Path]]]:
    modules, tests = {}, []
    for pattern in PROJECT_FILES:
        for f in root.rglob(pattern):
            rel = f.relative_to(root)
            if SKIP & set(rel.parts[:-1]) or f.parent == root and pattern != "*.csproj":
                continue
            name = f.stem if f.suffix == ".csproj" else f.parent.name
            (tests.append((name, f.parent)) if is_test(name, rel) else modules.setdefault(name, f.parent))
    return modules, tests


def has_code(folder: Path) -> bool:
    exts = {".cs", ".py", ".ts", ".tsx", ".js", ".go", ".rs", ".java", ".kt"}
    return any(p.suffix in exts and not (SKIP & set(p.relative_to(folder).parts)) for p in folder.rglob("*"))


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="design gate")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--specs", default="docs/modules")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    specs_dir, strict = root / a.specs, a.strict
    specs = {p.stem.lower(): p for p in specs_dir.glob("*.md")} if specs_dir.is_dir() else {}
    modules, tests = discover(root)
    fails, warns = [], []
    for name, folder in sorted(modules.items()):
        if not has_code(folder):
            continue
        spec = specs.get(name.lower())
        where = folder.relative_to(root)
        if spec is None:
            fails.append(f"{name} ({where}): code exists but no spec at {specs_dir.relative_to(root)}/{name}.md")
            continue
        text = spec.read_text(encoding="utf-8")
        status = re.search(r"^\**Status\**:\**\s*(\w+)", text, re.M | re.I)
        if not status or status.group(1).lower() not in ("approved", "implemented"):
            fails.append(f"{name}: spec status is '{status.group(1) if status else 'missing'}', needs approved")
        heads = " ".join(h.lower() for h in re.findall(r"^#{2,4}\s+(.*)", text, re.M))
        missing = [s for s in SECTIONS if s not in heads]
        if missing:
            fails.append(f"{name}: spec lacks sections: {', '.join(missing)}")
        if "```mermaid" not in text and ".mmd" not in text:
            fails.append(f"{name}: spec has no UML (mermaid block or .mmd link)")
        if not any(name.lower() in t.lower() for t, _ in tests):
            (fails if strict else warns).append(f"{name}: no test project or folder found")
    built = {n.lower() for n, f in modules.items() if has_code(f)}
    pending = sorted(p.stem for k, p in specs.items() if k not in built and k != "readme")
    for p in pending:
        print(f"designed, not built: {p}")
    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    if not fails:
        print(f"design gate passed: {len(built)} module(s) with code, all designed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
