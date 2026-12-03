#!/usr/bin/env python3
"""Generate "as built" UML (Mermaid) from C# source. Standard library only.

    python3 uml_csharp.py OUT_DIR ROOT [ROOT ...] [--include-tests]

Each ROOT is scanned for *.csproj; every project becomes a package. Writes to OUT_DIR:
  package-map.mmd          project references (flowchart)
  classes-overview.mmd     every public type, relations only
  classes-<project>.mmd    public members per project
  er.mmd                   entities from the DbContext (if one exists)
  routes.md                ASP.NET minimal-API routes (if any)
  code-index.md            every public type and its file

The parser is regex-based, not Roslyn: good for diagrams, not a compiler. Nullable `?` is dropped in class
diagrams (Mermaid limitation) but kept as a note in the ER diagram.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

MODS = {"public", "private", "protected", "internal", "static", "readonly", "const", "required", "virtual",
        "override", "abstract", "sealed", "async", "new", "partial", "extern", "unsafe", "volatile"}

# ----------------------------------------------------------------------------- lexing

def mask(src: str) -> tuple[str, str]:
    """Return (stripped, masked), both the same length as src.
    stripped: comments blanked. masked: comments and string contents blanked, so braces/parens in text can't confuse scanning."""
    n = len(src)
    stripped, masked = list(src), list(src)

    def blank(arr, a, b):
        for k in range(a, b):
            if arr[k] not in "\r\n":
                arr[k] = " "

    i = 0
    while i < n:
        c, two = src[i], src[i:i + 2]
        if two == "//":
            j = src.find("\n", i)
            j = n if j < 0 else j
            blank(stripped, i, j); blank(masked, i, j); i = j
        elif two == "/*":
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(stripped, i, j); blank(masked, i, j); i = j
        elif c == '"':
            verbatim = src[max(0, i - 2):i].endswith("@") or src[max(0, i - 2):i] in ("$@", "@$")
            j = i + 1
            while j < n:
                if verbatim:
                    if src[j] == '"':
                        if src[j + 1:j + 2] == '"':
                            j += 2
                            continue
                        break
                    j += 1
                else:
                    if src[j] == "\\":
                        j += 2
                        continue
                    if src[j] == '"':
                        break
                    j += 1
            blank(masked, i + 1, j); i = j + 1
        elif c == "'":
            j = i + 1
            while j < n and src[j] != "'":
                j += 2 if src[j] == "\\" else 1
            blank(masked, i + 1, j); i = j + 1
        else:
            i += 1
    return "".join(stripped), "".join(masked)


def match_close(m: str, i: int, open_ch: str, close_ch: str) -> int:
    """Index of the bracket closing the one at m[i]; len(m) if unbalanced."""
    depth = 0
    for k in range(i, len(m)):
        if m[k] == open_ch:
            depth += 1
        elif m[k] == close_ch:
            depth -= 1
            if depth == 0:
                return k
    return len(m)


def split_top(s: str, sep: str = ",") -> list[str]:
    out, depth, cur = [], 0, []
    for ch in s:
        if ch in "<([{":
            depth += 1
        elif ch in ">)]}":
            depth -= 1
        if ch == sep and depth == 0:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur))
    return out


# ----------------------------------------------------------------------------- model

@dataclass
class Member:
    name: str
    kind: str                     # method | prop | field | const | ctor
    type: str = ""
    params: list[tuple[str, str]] = field(default_factory=list)
    mods: set[str] = field(default_factory=set)
    attrs: str = ""
    raw: str = ""
    public: bool = True


@dataclass
class TypeInfo:
    name: str
    kind: str                     # class | record | interface | enum | struct
    project: str
    file: str
    mods: set[str]
    bases: list[str] = field(default_factory=list)
    ctor_params: list[tuple[str, str]] = field(default_factory=list)
    members: list[Member] = field(default_factory=list)
    enum_values: list[str] = field(default_factory=list)
    body_masked: str = ""
    body_raw: str = ""


def parse_params(masked_params: str) -> list[tuple[str, str]]:
    out = []
    for p in split_top(masked_params):
        p = p.strip()
        while p.startswith("["):
            p = p[match_close(p, 0, "[", "]") + 1:].strip()
        depth, cut = 0, len(p)
        for k, ch in enumerate(p):
            depth += ch in "<([" ; depth -= ch in ">)]"
            if ch == "=" and depth == 0:
                cut = k
                break
        p = re.sub(r"^(this|params|ref|out|in)\s+", "", p[:cut].strip())
        m = re.match(r"(.+?)\s+(\w+)$", p, re.S)
        if m:
            out.append((" ".join(m.group(1).split()), m.group(2)))
    return out


def parse_members(stripped: str, masked: str, a: int, b: int, tname: str, is_interface: bool) -> list[Member]:
    members, i, seg, depth = [], a, a, 0
    while i < b:
        ch = masked[i]
        end = None
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                nxt = masked[i + 1:b].lstrip()[:1]
                if nxt not in (";", "="):
                    end = i + 1
        elif ch == ";" and depth == 0:
            end = i + 1
        i += 1
        if end is None:
            continue
        m = parse_segment(stripped[seg:end], masked[seg:end], tname, is_interface)
        if m:
            members.append(m)
        seg = end
    return members


def parse_segment(raw: str, ms: str, tname: str, is_interface: bool) -> Member | None:
    if not ms.strip(" \r\n\t;"):
        return None
    attrs, k = [], 0
    ms_l = ms.lstrip()
    off = len(ms) - len(ms_l)
    while ms_l.startswith("["):
        e = match_close(ms_l, 0, "[", "]")
        attrs.append(raw[off:off + e + 1])
        ms_l = ms_l[e + 1:].lstrip()
        off = len(ms) - len(ms_l)
    # head ends at the first top-level ( => = { ;
    stop, depth = None, 0
    for k, ch in enumerate(ms_l):
        if ch in "<[":
            depth += 1
        elif ch in ">]":
            depth -= 1
        if depth > 0:
            continue
        if ch == "(":
            stop = ("(", k); break
        if ms_l[k:k + 2] == "=>":
            stop = ("=>", k); break
        if ch in "={;":
            stop = (ch, k); break
    if stop is None:
        return None
    head = ms_l[:stop[1]].strip()
    mods = set()
    while True:
        m = re.match(r"(\w+)(\s+|$)", head)
        if not (m and m.group(1) in MODS):
            break
        mods.add(m.group(1))
        head = head[m.end():]
    public = "public" in mods or is_interface
    mm = re.match(r"(.+?)\s+(\w+)$", head, re.S)
    name = (mm.group(2) if mm else head).strip()
    typ = " ".join(mm.group(1).split()) if mm else ""
    if not re.fullmatch(r"\w+", name or ""):
        return None
    base = dict(mods=mods, attrs=" ".join(attrs), raw=raw, public=public)
    if stop[0] == "(":
        close = match_close(ms_l, stop[1], "(", ")")
        params = parse_params(ms_l[stop[1] + 1:close])
        if name == tname and not typ:
            return Member(name, "ctor", "", params, **base)
        return Member(name, "method", typ, params, **base)
    if "const" in mods:
        return Member(name, "const", typ, **base)
    if stop[0] in ("{", "=>"):
        return Member(name, "prop", typ, **base)
    return Member(name, "field", typ, **base)


TYPE_RE = re.compile(
    r"\b(?:public|internal)\s+(?:(?:static|sealed|abstract|partial|readonly|required|file)\s+)*"
    r"(class|record\s+struct|record|interface|enum|struct)\s+(\w+)")


def parse_file(path: Path, project: str, rel: str) -> list[TypeInfo]:
    src = path.read_text(encoding="utf-8-sig")
    stripped, masked = mask(src)
    out, pos = [], 0
    while True:
        m = TYPE_RE.search(masked, pos)
        if not m:
            break
        kind = m.group(1).replace(" struct", "")
        name = m.group(2)
        decl = masked[m.start():m.end()]
        mods = set(re.findall(r"\w+", decl)) & MODS
        i = m.end()
        while masked[i:i + 1].isspace():
            i += 1
        if masked[i:i + 1] == "<":
            i = match_close(masked, i, "<", ">") + 1
            while masked[i:i + 1].isspace():
                i += 1
        ctor_params = []
        if masked[i:i + 1] == "(":
            close = match_close(masked, i, "(", ")")
            ctor_params = parse_params(masked[i + 1:close])
            i = close + 1
        hm = re.compile(r"\s*(?::\s*([^{;]*?))?\s*([{;])").match(masked, i)
        if not hm:
            pos = m.end()
            continue
        bases = []
        if hm.group(1):
            for b in split_top(hm.group(1)):
                bm = re.match(r"\s*([\w.]+)", b)
                if bm and bm.group(1) not in ("int", "byte", "long", "short"):
                    bases.append(bm.group(1).split(".")[-1])
        t = TypeInfo(name, kind, project, rel, mods, bases, ctor_params)
        if hm.group(2) == "{":
            lo = hm.end(2)
            hi = match_close(masked, hm.end(2) - 1, "{", "}")
            t.body_masked, t.body_raw = masked[lo:hi], stripped[lo:hi]
            if kind == "enum":
                t.enum_values = re.findall(r"\b([A-Za-z_]\w*)\s*(?:=[^,]*)?(?:,|$)", t.body_masked.strip())
            else:
                t.members = parse_members(stripped, masked, lo, hi, name, kind == "interface")
            pos = hi + 1
        else:
            pos = hm.end()
        out.append(t)
    return out



def collect(roots: list[Path], include_tests: bool) -> tuple[list[TypeInfo], dict[str, list[str]], dict[str, str]]:
    """types, project references {project: [referenced projects]}, project -> root name."""
    types, refs, root_of = [], {}, {}
    for root in roots:
        for csproj in sorted(root.rglob("*.csproj")):
            if {"bin", "obj"} & set(csproj.parts):
                continue
            proj, name = csproj.parent, csproj.stem
            if not include_tests and (name.endswith("Tests") or "tests" in csproj.relative_to(root).parts):
                continue
            root_of[name] = root.name
            text = csproj.read_text(encoding="utf-8-sig")
            refs[name] = re.findall(r'ProjectReference\s+Include="[^"]*?([\w.]+)\.csproj"', text)
            for cs in sorted(proj.rglob("*.cs")):
                if {"bin", "obj"} & set(cs.relative_to(proj).parts):
                    continue
                for t in parse_file(cs, name, f"{root.name}/{cs.relative_to(root).as_posix()}"):
                    if t.name != "Program":
                        types.append(t)
    counts: dict[str, int] = {}
    for t in types:
        counts[t.name] = counts.get(t.name, 0) + 1
    for t in types:   # same name in two projects would merge in Mermaid: qualify
        if counts[t.name] > 1:
            t.name = f"{t.project.split('.')[-1]}_{t.name}"
    return types, refs, root_of

# ----------------------------------------------------------------------------- Mermaid helpers

def mtype(t: str) -> str:
    t = re.sub(r"\([^()]*\)", "tuple", t)
    t = t.replace("?", "").replace(" ", "")
    return t.replace("<", "~").replace(">", "~")


def known_in(type_str: str, known: set[str]) -> list[str]:
    return [n for n in re.findall(r"\b[A-Z]\w*", type_str) if n in known]


def member_line(m: Member, static_class: bool) -> str | None:
    if not m.public or m.kind == "ctor":
        return None
    static = "$" if ("static" in m.mods or "const" in m.mods or static_class) else ""
    if m.kind == "method":
        ps = ", ".join(f"{mtype(t)} {n}" for t, n in m.params)
        ret = mtype(m.type) if m.type and m.type not in ("void",) else ""
        return f"+{m.name}({ps}){static} {ret}".rstrip()
    return f"+{mtype(m.type)} {m.name}{static}".replace("+ ", "+")


def uses_type(body: str, name: str) -> bool:
    """True if `name` appears as a type or static target, not as a member called the same (e.g. a property named ApiKey)."""
    for m in re.finditer(rf"(?<![.\w]){name}\b", body):
        prev = re.search(r"(\w[\w<>\[\]?,]*)\s+$", body[max(0, m.start() - 60):m.start()])
        if prev and prev.group(1) not in ("new", "return", "is", "as", "in", "await", "typeof", "throw", "case", "when"):
            continue   # `string ApiKey`: a declaration of a member, not a use of the type
        return True
    return False


def relations(types: list[TypeInfo]) -> list[tuple[str, str, str, str]]:
    """(from, to, arrow, label). One edge per pair, strongest relation wins."""
    by = {t.name: t for t in types}
    known = set(by)
    edges: dict[tuple[str, str], tuple[str, str, str, str]] = {}

    def put(a, b, arrow, label, rank):
        key = tuple(sorted((a, b))) if rank == 0 else (a, b)
        cur = edges.get(key)
        if cur is None or rank < RANK[cur[2]]:
            edges[key] = (a, b, arrow, label)

    RANK = {"<|--": 0, "<|..": 0, "..>": 1, "-->": 2, "..> uses": 3}
    for t in types:
        for b in t.bases:
            is_if = (b in by and by[b].kind == "interface") or (b not in by and re.match(r"I[A-Z]", b))
            put(b, t.name, "<|.." if is_if else "<|--", "", 0)
        deps = list(t.ctor_params) if t.kind != "record" else []
        for m in t.members:
            if m.kind == "ctor":
                deps += m.params
        for ty, nm in deps:
            for k in known_in(ty, known):
                if k != t.name:
                    put(t.name, k, "..>", "injects", 1)
        props = [(m.type, m.name) for m in t.members if m.kind in ("prop", "field") and m.public]
        if t.kind == "record":
            props += t.ctor_params
        for ty, nm in props:
            for k in known_in(ty, known):
                if k != t.name:
                    put(t.name, k, "-->", nm, 2)
        if t.kind in ("class", "struct"):
            body = t.body_masked
            for k in known:
                if k != t.name and by[k].kind != "enum" and uses_type(body, k):
                    put(t.name, k, "..> uses", "uses", 3)
    out = []
    for (a, b, arrow, label) in edges.values():
        out.append((a, b, "..>" if arrow == "..> uses" else arrow, label))
    return sorted(out)


def class_diagram(types: list[TypeInfo], only: str | None, with_members: bool = True) -> str:
    own = [t for t in types if only is None or t.project == only]
    own_names = {t.name for t in own}
    edges = [e for e in relations(types) if e[0] in own_names or e[1] in own_names]
    if only is not None:
        edges = [e for e in edges if e[0] in own_names and e[1] in own_names or
                 (e[0] in own_names) != (e[1] in own_names)]
    lines = ["classDiagram", "  direction LR"]
    external = {n for e in edges for n in e[:2]} - {t.name for t in types}
    for t in own:
        ann = {"interface": "<<interface>>", "enum": "<<enumeration>>", "record": "<<record>>"}.get(t.kind)
        if "static" in t.mods and t.kind == "class":
            ann = "<<static>>"
        body = [f"    {ann}"] if ann else []
        if with_members:
            if t.kind == "enum":
                body += [f"    {v}" for v in t.enum_values]
            else:
                if t.kind == "record":
                    body += [f"    +{mtype(ty)} {nm}" for ty, nm in t.ctor_params]
                for m in t.members:
                    ln = member_line(m, "static" in t.mods)
                    if ln:
                        body.append(f"    {ln}")
        lines.append(f"  class {t.name} {{" if body else f"  class {t.name}")
        if body:
            lines += body + ["  }"]
    for n in sorted(external):
        lines.append(f"  class {n} {{\n    <<external>>\n  }}" if n not in {t.name for t in types} else f"  class {n}")
    for a, b, arrow, label in edges:
        lines.append(f"  {a} {arrow} {b}" + (f" : {label}" if label else ""))
    return "\n".join(lines)



def package_map(refs: dict[str, list[str]], root_of: dict[str, str]) -> str:
    node = lambda p: re.sub(r"\W", "_", p)
    L = ["flowchart LR"]
    for root in dict.fromkeys(root_of.values()):
        L.append(f'  subgraph {node(root)}["{root}"]')
        L += [f'    {node(p)}["{p}"]' for p, r in root_of.items() if r == root]
        L.append("  end")
    for p, rs in refs.items():
        L += [f"  {node(p)} --> {node(r)}" for r in rs]
    return "\n".join(L)

def er_diagram(types: list[TypeInfo]) -> str:
    ctx = next((t for t in types if t.name.endswith("DbContext")), None)
    if ctx is None:
        return "erDiagram"
    names = re.findall(r"DbSet<(\w+)>", ctx.body_masked)
    by = {t.name: t for t in types}
    ents = [by[n] for n in names if n in by]
    ent_names = {e.name for e in ents}
    cfg = ctx.body_raw
    L = ["erDiagram"]
    rels = []
    for e in ents:
        # slice of OnModelCreating for this entity
        m = re.search(rf"Entity<{e.name}>\(", cfg)
        seg = ""
        if m:
            nxt = re.search(r"Entity<\w+>\(", cfg[m.end():])
            seg = cfg[m.start(): m.end() + nxt.start()] if nxt else cfg[m.start():]
        unique_single = set(re.findall(r"HasIndex\(\w+\s*=>\s*\w+\.(\w+)\)\.IsUnique\(\)", seg))
        composite = re.findall(r"HasIndex\(\w+\s*=>\s*new\s*\{([^}]*)\}\)\.IsUnique\(\)", seg)
        concurrency = set(re.findall(r"Property\(\w+\s*=>\s*\w+\.(\w+)\)\.IsConcurrencyToken\(\)", seg))
        as_string = set(re.findall(r"Property\(\w+\s*=>\s*\w+\.(\w+)\)\.HasConversion<string>\(\)", seg))
        L.append(f"  {e.name} {{")
        for m_ in e.members:
            if m_.kind != "prop" or not m_.public:
                continue
            keys, notes = [], []
            nullable = m_.type.endswith("?")
            ty = re.sub(r"[^\w]", "", m_.type.replace("?", "")) or "unknown"
            if m_.name == "Id":
                keys.append("PK")
            fk = m_.name[:-2] if m_.name.endswith("Id") and m_.name != "Id" else None
            if fk in ent_names:
                keys.append("FK")
                rels.append((fk, e.name, nullable, m_.name))
            if m_.name in unique_single:
                keys.append("UK")
            if nullable:
                notes.append("nullable")
            if m_.name in concurrency:
                notes.append("concurrency token")
            if m_.name in as_string:
                notes.append("stored as string")
            for c in composite:
                cols = [x.strip().split(".")[-1] for x in c.split(",")]
                if m_.name in cols:
                    notes.append("unique with " + "+".join(x for x in cols if x != m_.name))
            L.append(f"    {ty} {m_.name}" + (f" {','.join(keys)}" if keys else "") +
                     (f' "{"; ".join(notes)}"' if notes else ""))
        L.append("  }")
    for parent, child, nullable, col in rels:
        L.append(f"  {parent} {'|o' if nullable else '||'}--o{{ {child} : \"{col}\"")
    return "\n".join(L)




def routes(types: list[TypeInfo]) -> list[tuple[str, str, str]]:
    """(verb, path, auth) for ASP.NET minimal-API Map* calls, resolving MapGroup prefixes per method."""
    out = []
    for t in types:
        for m in t.members:
            if m.kind != "method" or ".Map" not in m.raw:
                continue
            groups = {v: (p, bool(a)) for v, p, a in
                      re.findall(r'(\w+)\s*=\s*\w+\.MapGroup\("([^"]+)"\)(\.RequireAuthorization\(\))?', m.raw)}
            for var, verb, path in re.findall(r'\b(\w+)\.Map(Get|Post|Put|Delete|Patch)\(\s*"([^"]+)"', m.raw):
                prefix, auth = groups.get(var, ("", False))
                out.append((verb.upper(), prefix + path, "required" if auth else "-"))
    return out


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) < 2:
        sys.exit(__doc__)
    out, roots = Path(args[0]), [Path(a).resolve() for a in args[1:]]
    types, refs, root_of = collect(roots, "--include-tests" in argv)
    if not types:
        sys.exit("no C# types found under " + ", ".join(map(str, roots)))
    files = {"package-map.mmd": package_map(refs, root_of),
             "classes-overview.mmd": class_diagram(types, None, with_members=False)}
    for proj in root_of:
        if any(t.project == proj for t in types):
            files[f"classes-{proj.lower().replace('.', '-')}.mmd"] = class_diagram(types, proj)
    if any(t.name.endswith("DbContext") for t in types):
        files["er.mmd"] = er_diagram(types)
    rs = routes(types)
    if rs:
        files["routes.md"] = "| Method | Route | Auth |\n|---|---|---|\n" + "\n".join(
            f"| {v} | `{p}` | {a} |" for v, p, a in rs)
    files["code-index.md"] = "| Type | Kind | Project | File |\n|---|---|---|---|\n" + "\n".join(
        f"| `{t.name}` | {t.kind} | {t.project} | `{t.file}` |" for t in sorted(types, key=lambda t: (t.project, t.name)))
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*"):
        if old.suffix in (".mmd", ".md") and old.is_file():
            old.unlink()
    for name, body in files.items():
        (out / name).write_text(body + "\n", encoding="utf-8")
    print(f"{len(types)} types in {len(root_of)} projects -> {len(files)} files in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
