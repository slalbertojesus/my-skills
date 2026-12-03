#!/usr/bin/env python3
"""Claude Code PreToolUse hook: refuse tool calls that touch secret files.

Second layer behind permissions.deny: it also covers Grep/Glob paths and shell commands
(cat .env, cp secrets/..., etc.). Exit code 2 blocks the call and shows the reason to the agent.
.env.example and other *.example / *.sample / *.template files stay allowed.
"""
import json
import re
import sys

SECRET = re.compile(
    r"(^|[\s/\\'\"=:(])("
    r"(secrets?|\.ssh|\.aws)/"                                         # secret folders: anything inside
    r"|(\.env(\.(?!example\b|sample\b|template\b)[\w.-]+)?"            # .env, .env.local, not .env.example
    r"|[\w.-]+\.(pem|key|pfx|p12|tfstate|tfvars)"
    r"|id_rsa[\w.]*|id_ed25519[\w.]*)(?=$|[\s'\";|&)<>/])"
    r")",
    re.IGNORECASE,
)


def candidates(tool_input: dict) -> list[str]:
    keys = ("file_path", "path", "notebook_path", "pattern", "glob", "command")
    return [str(tool_input[k]) for k in keys if k in tool_input and tool_input[k]]


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    for text in candidates(event.get("tool_input") or {}):
        m = SECRET.search(text)
        if m:
            print(f"Blocked by block_secrets hook: '{m.group(2)}' is a secret path. "
                  "Secrets are off-limits to the agent; ask the user to handle them, or use the .example file.",
                  file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
