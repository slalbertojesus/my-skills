#!/usr/bin/env python3
"""Scan files for committed secrets. Standard library only.

    python3 secret_scan.py              scan files staged for commit (pre-commit hook)
    python3 secret_scan.py --all        scan every tracked file (CI)
    python3 secret_scan.py PATH ...     scan these files

Exit 1 if anything is found. Values are masked in the output. A line containing `secret-scan: allow`
is skipped (use sparingly, for test fixtures with fake values). Complements gitleaks / push protection;
it does not replace them.
"""
import re
import subprocess
import sys
from pathlib import Path

RULES = [
    ("private key", re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY")),
    ("AWS access key", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b")),
    ("Anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI-style key", re.compile(r"\bsk-(proj-)?[A-Za-z0-9]{32,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Stripe live key", re.compile(r"\b[rs]k_live_[A-Za-z0-9]{20,}")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("connection string password", re.compile(r"(?i)(password|pwd)\s*=\s*(?!CHANGE_ME|\{|\$|<)[^;'\"\s]{4,}")),
    ("URL with password", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:(?!CHANGE_ME)[^@\s/]{4,}@")),
    ("assigned secret", re.compile(
        r"(?i)\b(api[_-]?key|secret|token|passwd|password|client[_-]?secret)\b[\"']?\s*[:=]\s*[\"']"
        r"(?!CHANGE_ME|changeme|xxx|<|\$\{|\{\{)[A-Za-z0-9_\-+/=.]{12,}[\"']")),
]
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz", ".dll", ".exe", ".woff", ".woff2", ".lock"}
SECRET_FILES = re.compile(r"(^|/)(\.env(\.(?!example$|sample$|template$)[\w.-]+)?|[\w.-]+\.(pem|key|pfx|p12|tfstate|tfvars))$")


def git_files(args: list[str]) -> list[str]:
    out = subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f]


def mask(s: str) -> str:
    return s[:4] + "…" + f"({len(s)} chars)"


def scan(paths: list[str]) -> int:
    findings = 0
    for p in paths:
        path = Path(p)
        if SECRET_FILES.search(p.replace("\\", "/")):
            print(f"{p}: secret file is tracked or staged (should be ignored)")
            findings += 1
            continue
        if path.suffix.lower() in SKIP_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if "secret-scan: allow" in line:
                continue
            for name, rx in RULES:
                m = rx.search(line)
                if m:
                    print(f"{p}:{n}: {name}: {mask(m.group(0))}")
                    findings += 1
                    break
    return findings


def main(argv: list[str]) -> int:
    if "--all" in argv:
        files = git_files(["ls-files"])
    elif argv:
        files = argv
    else:
        files = git_files(["diff", "--cached", "--name-only", "--diff-filter=ACM"])
    found = scan(files)
    if found:
        print(f"\n{found} possible secret(s). Remove them, rotate any real one, or mark a fake fixture with `secret-scan: allow`.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
