#!/usr/bin/env python3
"""Lay down the cascade-dev structure in a project. Never overwrites an existing file.

    python3 scaffold.py PROJECT_ROOT [--name "Project"] [--stack dotnet|python|node] [--dry-run]

Creates (only what is missing):
  docs/MASTER.md, docs/design/use-cases.mmd, docs/design/components.mmd, docs/modules/README.md, docs/uml/
  CLAUDE.md                          points every future session at the process
  .claude/settings.json              deny rules for secret files + PreToolUse hook
  .claude/hooks/block_secrets.py     the hook
  .claudeignore, .env.example, .gitignore (secret entries appended if missing)
  tools/*.py                         gate scripts, copied so the repo does not depend on the skills' location
  .github/workflows/gates.yml        CI: tests + secret scan + design gate + UML diff + master doc check
  .git/hooks/pre-commit              secret scan on staged files (only if .git exists)
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import shutil
import stat
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]          # .../skills
CASCADE = SKILLS / "cascade-dev" / "assets"
SECURE = SKILLS / "secure-dev"

STACK_STEPS = {
    "dotnet": """      - uses: actions/setup-dotnet@v4
        with:
          global-json-file: global.json
      - name: Tests
        run: dotnet test
      - name: Vulnerable packages
        run: dotnet list package --vulnerable --include-transitive""",
    "python": """      - name: Tests
        run: pip install -e .[test] && pytest -q
      - name: Dependency audit
        run: pip install pip-audit && pip-audit""",
    "node": """      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: npm ci
      - name: Tests
        run: npm test
      - name: Dependency audit
        run: npm audit --omit=dev""",
}

GITIGNORE_SECRETS = [".env", ".env.*", "!.env.example", "secrets/", "*.pem", "*.key", "*.pfx", "*.p12",
                     "*.tfstate", "*.tfstate.*", "*.tfvars"]

PRE_COMMIT = """#!/bin/sh
# cascade-dev: block commits that contain secrets.
exec python3 tools/secret_scan.py
"""


class Writer:
    def __init__(self, root: Path, dry: bool):
        self.root, self.dry, self.created, self.kept = root, dry, [], []

    def file(self, rel: str, content: str | None = None, src: Path | None = None, executable: bool = False):
        dest = self.root / rel
        if dest.exists():
            self.kept.append(rel)
            return
        self.created.append(rel)
        if self.dry:
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src is not None:
            shutil.copyfile(src, dest)
        else:
            dest.write_text(content or "", encoding="utf-8")
        if executable:
            dest.chmod(dest.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    def dir(self, rel: str):
        d = self.root / rel
        if not d.exists():
            self.created.append(rel + "/")
            if not self.dry:
                d.mkdir(parents=True, exist_ok=True)
                (d / ".gitkeep").touch()


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root")
    ap.add_argument("--name", default=None)
    ap.add_argument("--stack", choices=sorted(STACK_STEPS), default=None)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if not root.is_dir():
        sys.exit(f"{root} is not a directory")
    name = a.name or root.name
    w = Writer(root, a.dry_run)

    # docs
    w.file("docs/MASTER.md", (CASCADE / "MASTER.md").read_text(encoding="utf-8").replace("<Project>", name))
    w.file("docs/design/use-cases.mmd", "%% title: Use cases\nflowchart LR\n  User([\"User\"]) --> UC1([\"UC1: <first use case>\"])\n")
    w.file("docs/design/components.mmd",
           "%% title: Components and trust boundaries\nflowchart LR\n"
           "  subgraph Internet[\"Untrusted: internet\"]\n    C([\"Client\"])\n  end\n"
           "  subgraph App[\"Trusted: our services\"]\n    API[\"<module>\"]\n  end\n"
           "  C -->|\"B1: HTTPS + token\"| API\n")
    w.file("docs/modules/README.md",
           "# Module specs\n\nOne file per module, named exactly like the project/package: copy the module-spec template "
           "from the cascade-dev skill. Status: draft -> approved -> implemented.\n")
    w.dir("docs/uml")
    w.file("CLAUDE.md", (CASCADE / "CLAUDE.md").read_text(encoding="utf-8").replace("<Project>", name))

    # agent lockdown
    w.file(".claude/settings.json", src=SECURE / "assets" / "claude-settings.json")
    w.file(".claude/hooks/block_secrets.py", src=SECURE / "assets" / "hooks" / "block_secrets.py", executable=True)
    w.file(".claudeignore", src=SECURE / "assets" / "claudeignore")
    w.file(".env.example", src=SECURE / "assets" / "env.example")
    gi = root / ".gitignore"
    existing = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    missing = [p for p in GITIGNORE_SECRETS if p not in existing]
    if missing:
        w.created.append(".gitignore (+%d secret patterns)" % len(missing))
        if not a.dry_run:
            with gi.open("a", encoding="utf-8") as f:
                f.write(("\n" if existing and existing[-1] else "") + "# secrets (cascade-dev)\n" + "\n".join(missing) + "\n")

    # gate scripts, vendored
    for src in [SKILLS / "design-first/scripts/design_gate.py", SKILLS / "design-first/scripts/uml_diff.py",
                SKILLS / "design-first/scripts/uml_csharp.py", SKILLS / "master-doc/scripts/mdoc.py",
                SECURE / "scripts/secret_scan.py"]:
        w.file(f"tools/{src.name}", src=src, executable=True)

    # CI
    ci = (CASCADE / "ci" / "github-actions.yml").read_text(encoding="utf-8")
    ci = ci.replace("      # STACK_STEPS", STACK_STEPS.get(a.stack, "      # add your stack's setup, tests and dependency audit here"))
    w.file(".github/workflows/gates.yml", ci)

    # pre-commit
    if (root / ".git").is_dir():
        w.file(".git/hooks/pre-commit", PRE_COMMIT, executable=True)

    if not a.dry_run and "docs/MASTER.md" in w.created:   # fill the index and includes once
        sys.path.insert(0, str(SKILLS / "master-doc" / "scripts"))
        import mdoc
        master = root / "docs" / "MASTER.md"
        master.write_text(mdoc.render(master), encoding="utf-8")

    verb = "would create" if a.dry_run else "created"
    for c in w.created:
        print(f"{verb}: {c}")
    for k in w.kept:
        print(f"kept (exists): {k}")
    print("\nNext: restart the Claude session (deny rules load at start), verify the lockdown, then begin phase 0.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
