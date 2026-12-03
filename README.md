# my-skills

My development process, packaged as [Claude Code](https://claude.com/claude-code) skills. It is not tied to any one project: it is written so that I can reference it from any new repository.

The core is a **cascade** of gated phases:
- Each module and its UML are defined and approved before any implementation.
- Security is designed in, from abuse cases and a threat model onwards.
- Tests are written first, from the design.
- At the end, UML generated from the code is checked against the designed UML.

```mermaid
flowchart TD
  P0["0 Requirements<br/>use cases, abuse cases, data classification"] -->|user approves| P1["1 Architecture<br/>modules, trust boundaries, threat model, ADRs"]
  P1 -->|user approves| P2["2 Module design<br/>spec + security rules + class, sequence, state, ER"]
  P2 -->|design gate + user approves| P3["3 Tests first (red)<br/>from the design, incl. abuse tests"]
  P3 -->|tests fail for the right reason| P4["4 Implement (green, refactor)"]
  P4 -->|all green| P5["5 Verify and sync<br/>as-built UML vs design, checkpoint"]
  P5 -. "change? re-enter at the highest phase it touches" .-> P0
  P5 -.-> P1
  P5 -.-> P2
```

## Skills

| Skill | What it does |
|---|---|
| [`cascade-dev`](skills/cascade-dev/SKILL.md) | The process: phases, gates, rules, how changes cascade down. Start here. |
| [`design-first`](skills/design-first/SKILL.md) | Module specs and the UML set (Mermaid); scripts that enforce "no code without an approved design" and compare designed vs as-built UML |
| [`tdd`](skills/tdd/SKILL.md) | Test-first: deriving tests from use cases, interfaces, state diagrams and abuse cases; red, green, refactor; growing tests on existing code one branch at a time |
| [`secure-dev`](skills/secure-dev/SKILL.md) | Security in every phase: threat model (STRIDE on trust boundaries), a security section per module, abuse tests, a find, prioritise, fix, verify review loop, and locking secrets away from the coding agent |
| [`master-doc`](skills/master-doc/SKILL.md) | One master document per project with a generated index and auto-included diagrams |

Scripts (Python 3, standard library only):

| Script | Purpose |
|---|---|
| `cascade-dev/scripts/scaffold.py` | Sets up a repo once: master doc, design folders, `CLAUDE.md`, agent lockdown, gate scripts in `tools/`, CI workflow, pre-commit secret scan. Never overwrites files |
| `design-first/scripts/design_gate.py` | Fails if a module has code but no approved spec with UML (and, with `--strict`, no tests) |
| `design-first/scripts/uml_csharp.py` | Generates as-built UML from C#: package map, class diagrams, ER from the DbContext, routes, code index |
| `design-first/scripts/uml_diff.py` | Compares designed and as-built UML: reports undesigned code and unbuilt design |
| `master-doc/scripts/mdoc.py` | Builds and checks the index and `INCLUDE` regions of Markdown docs |
| `secure-dev/scripts/secret_scan.py` | Finds committed secrets (keys, tokens, passwords in connection strings); pre-commit and CI |
| `secure-dev/assets/hooks/block_secrets.py` | Claude Code `PreToolUse` hook: blocks agent access to `.env`, `secrets/`, key files, and still allows `.env.example` |

Templates: `cascade-dev/assets/` (master doc, module spec with a security section, ADR, checkpoint, project `CLAUDE.md`, CI workflow) and `secure-dev/assets/` (Claude settings with deny rules and the hook, `.claudeignore`, `.env.example`).

## Use it in a new project

```
python3 ~/.claude/skills/cascade-dev/scripts/scaffold.py . --name "My Project" --stack dotnet
```

Then restart Claude Code, so the deny rules load, and say "start phase 0". The generated `CLAUDE.md` points every later session at the process.

## Install

As a Claude Code plugin (not yet tested):

```
/plugin marketplace add slalbertojesus/my-skills
/plugin install my-skills@my-skills
```

Or copy (symlink) the skills into your personal skills folder:

```
git clone https://github.com/slalbertojesus/my-skills.git
cd my-skills && ./install.sh          # links skills/* into ~/.claude/skills/
```

Then ask for it by name ("use my cascade-dev process"), or just start a new feature; the descriptions make Claude pick it up.

## Gates in CI

The scaffold writes `.github/workflows/gates.yml`, which runs the tests and dependency audit, then these checks:

```
python3 tools/secret_scan.py --all
python3 tools/design_gate.py . --strict
python3 tools/uml_diff.py docs/design docs/uml --strict
python3 tools/mdoc.py check docs/MASTER.md
```

## Credits

The security review loop (find, prioritise, fix, verify, where verification matters more than coverage), the agent secret lockdown (deny rules, `.claudeignore`, hooks), and the one-branch-at-a-time, always-green test loop are inspired by Nick Chapsas's workshop exercises in [Elfocrash/vibi4](https://github.com/Elfocrash/vibi4). The text and code here are my own.

## License

MIT
