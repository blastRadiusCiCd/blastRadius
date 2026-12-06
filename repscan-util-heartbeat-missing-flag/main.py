#!/usr/bin/env python3
"""
Deterministic fixer for util-heartbeat-missing-flag.

Adds the missing `flag=True` argument to any `heartbeat(...)` or
`util.heartbeat(...)` call that does not already specify a flag.
"""

import sys
import re


def fix_missing_heartbeat_flag(content: str) -> str:
    """Add flag=True to heartbeat calls missing it."""
    def replace_call(match: re.Match[str]) -> str:
        prefix = match.group(1)
        args = match.group(2)
        closing = match.group(3)

        if "flag" in args.lower():
            return match.group(0)

        if args.strip():
            new_args = f"{args}, flag=True"
        else:
            new_args = "flag=True"

        return f"{prefix}{new_args}{closing}"

    # Matches heartbeat( or util.heartbeat(
    pattern = r"((?:\butil\.)?\bheartbeat\s*\()([^)]*)(\))"
    fixed = re.sub(pattern, replace_call, content)
    return fixed


if __name__ == "__main__":
    input_content = sys.stdin.read()
    output_content = fix_missing_heartbeat_flag(input_content)
    print(output_content, end="")
