#!/usr/bin/env python3
"""Keep a master Markdown document's generated regions current. Standard library only.

    python3 mdoc.py build FILE.md [FILE.md ...]   rewrite generated regions in place
    python3 mdoc.py check FILE.md [FILE.md ...]   exit 1 if any generated region is stale (use in CI)

Regions (everything between the markers is replaced; text outside is never touched):

    <!-- BEGIN:INDEX -->  <!-- END:INDEX -->
        Table of contents from the document's headings: H2 list, plus a collapsible full index (H2-H4).

    <!-- BEGIN:INCLUDE docs/uml/er.mmd -->  <!-- END:INCLUDE -->
        Inlines a file, path relative to the Markdown file. .mmd -> ```mermaid block, .md -> raw text,
        anything else -> plain code block. A glob (docs/uml/classes-*.mmd) inlines every match, each
        under a "#### <file stem>" heading.

Includes are expanded before the index is built, so headings inside included files appear in the index.
Anchors follow GitHub's rules, including -1, -2 suffixes for repeated headings.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

INCLUDE_RE = re.compile(r"(<!-- BEGIN:INCLUDE (\S+) -->)(.*?)(<!-- END:INCLUDE -->)", re.S)
INDEX_RE = re.compile(r"(<!-- BEGIN:INDEX -->)(.*?)(<!-- END:INDEX -->)", re.S)


def fenced(path: Path) -> str:
    text = path.read_text(encoding="utf-8").strip("\n")
    if path.suffix == ".mmd":
        return f"```mermaid\n{text}\n```"
    if path.suffix == ".md":
        return text
    return f"```{path.suffix.lstrip('.')}\n{text}\n```"


def expand_includes(md: str, base: Path) -> str:
    def repl(m: re.Match) -> str:
        spec = m.group(2)
        matches = sorted(base.glob(spec)) if any(c in spec for c in "*?[") else [base / spec]
        is_glob = any(c in spec for c in "*?[")
        if is_glob and not matches:
            return f"{m.group(1)}\n_No files match `{spec}` yet._\n{m.group(4)}"
        missing = [p for p in matches if not p.is_file()]
        if not matches or missing:
            sys.exit(f"INCLUDE {spec}: no such file (relative to {base})")
        if len(matches) == 1 and not any(c in spec for c in "*?["):
            body = fenced(matches[0])
        else:
            body = "\n\n".join(f"#### {p.stem}\n\n{fenced(p)}" for p in matches)
        return f"{m.group(1)}\n{body}\n{m.group(4)}"
    return INCLUDE_RE.sub(repl, md)


def github_slug(text: str) -> str:
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    t = re.sub(r"[`*~]", "", t)
    return re.sub(r"[^\w\- ]", "", t.lower(), flags=re.UNICODE).replace(" ", "-")


def headings(md: str) -> list[tuple[int, str, str]]:
    md = INDEX_RE.sub("", md)
    out, seen, fence = [], {}, False
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        m = None if fence else re.match(r"(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            slug = github_slug(m.group(2))
            n = seen.get(slug, 0)
            seen[slug] = n + 1
            out.append((len(m.group(1)), m.group(2), slug if n == 0 else f"{slug}-{n}"))
    return out


def build_index(md: str) -> str:
    hs = [h for h in headings(md) if 2 <= h[0] <= 4 and h[1].lower() not in ("contents", "index")]
    quick = "\n".join(f"- [{t}](#{s})" for lvl, t, s in hs if lvl == 2)
    full = "\n".join(f"{'  ' * (lvl - 2)}- [{t}](#{s})" for lvl, t, s in hs)
    return f"{quick}\n\n<details>\n<summary>Full index</summary>\n\n{full}\n\n</details>"


def render(path: Path) -> str:
    md = expand_includes(path.read_text(encoding="utf-8"), path.parent)
    return INDEX_RE.sub(lambda m: f"{m.group(1)}\n{build_index(md)}\n{m.group(3)}", md)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("build", "check"):
        sys.exit(__doc__)
    stale = []
    for f in map(Path, argv[1:]):
        new = render(f)
        if new != f.read_text(encoding="utf-8"):
            if argv[0] == "build":
                f.write_text(new, encoding="utf-8")
                print(f"updated {f}")
            else:
                stale.append(f)
    for f in stale:
        print(f"stale: {f} (run: mdoc.py build {f})")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
