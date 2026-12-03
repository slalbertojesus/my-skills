# <Project>

This project follows my **cascade-dev** process (skills: cascade-dev, design-first, tdd, secure-dev, master-doc;
source: github.com/slalbertojesus/my-skills). In short:

- Nothing is implemented before its module spec and UML are approved (`docs/modules/`, `docs/design/`).
- Tests first: every new test is seen failing before code is written. Abuse cases are tests too.
- Secrets are never read, printed, or pasted: `.env`, `secrets/`, key files are off-limits (deny rules + hook).
- One master doc: `docs/MASTER.md`. Do not edit between `BEGIN`/`END` markers; run the build instead.
- Changes enter at the highest phase they touch and cascade down (requirements -> architecture -> design -> tests -> code).

Commands:
- Tests: <fill in, e.g. `dotnet test`>
- Gates: `python3 tools/design_gate.py . --strict` · `python3 tools/secret_scan.py --all` · `python3 tools/mdoc.py check docs/MASTER.md README.md`
- As-built UML: <fill in, e.g. `python3 tools/uml_csharp.py docs/uml .`> then `python3 tools/uml_diff.py docs/design docs/uml --strict`

Current phase: 0 (requirements).
