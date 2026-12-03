# my-skills

My personal [Claude](https://claude.com/claude-code) skills: the way I build software, written down so Claude follows it on every project.

The core is a **cascade** of gated phases. Each module and its UML are defined and approved before any implementation, tests are written first from that design, and at the end the UML generated from the code is checked against the designed UML.

```mermaid
flowchart TD
  P0["0 Requirements<br/>use cases, acceptance criteria"] -->|user approves| P1["1 Architecture<br/>modules, components, ADRs"]
  P1 -->|user approves| P2["2 Module design<br/>spec + class, sequence, state, ER"]
  P2 -->|design gate + user approves| P3["3 Tests first (red)<br/>derived from the design"]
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
| [`tdd`](skills/tdd/SKILL.md) | Test-first: deriving tests from use cases, interfaces and state diagrams; red, green, refactor |
| [`master-doc`](skills/master-doc/SKILL.md) | One master document per project with a generated index and auto-included diagrams |

Scripts (Python 3, standard library only):

| Script | Purpose |
|---|---|
| `design-first/scripts/design_gate.py` | Fails if a module has code but no approved spec with UML (and, with `--strict`, no tests) |
| `design-first/scripts/uml_csharp.py` | Generates as-built UML from C#: package map, class diagrams, ER from the DbContext, routes, code index |
| `design-first/scripts/uml_diff.py` | Compares designed and as-built UML: reports undesigned code and unbuilt design |
| `master-doc/scripts/mdoc.py` | Builds and checks the index and `INCLUDE` regions of Markdown docs |

Templates: `cascade-dev/assets/` (master doc, module spec, ADR, checkpoint).

## Install

As a Claude Code plugin:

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

## Using the gates in CI

```
python3 skills/design-first/scripts/design_gate.py . --strict
python3 skills/design-first/scripts/uml_csharp.py docs/uml .      # or your language's generator
python3 skills/design-first/scripts/uml_diff.py docs/design docs/uml --strict
python3 skills/master-doc/scripts/mdoc.py check docs/MASTER.md README.md
```

## License

MIT
