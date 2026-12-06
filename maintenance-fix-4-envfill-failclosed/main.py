#!/usr/bin/env python3
"""Fail-closed launch environment prefix applicator.

Detects shell control operators and refuses compound commands so they
route to the evaluator. Simple commands receive the environment prefix
spliced directly into the command text (no shlex split/re-quote).

This is the deterministic implementation of maintenance diagnosis fix 4.
"""
import argparse
import re
import sys


def contains_shell_operators(command: str) -> bool:
    """Return True if the command contains any shell control operator
    that would be corrupted by naive shlex.split + re-quote."""
    pattern = r'&&|\|\||[;>|`<]|\$\(|\$\{'
    return bool(re.search(pattern, command))


def apply_env_prefix(command: str, env_prefix: str = "") -> str:
    """Return either a refusal indicator or the correctly prefixed command."""
    if contains_shell_operators(command):
        return "REFUSE: contains shell operators - route to evaluator"
    if env_prefix.strip():
        return f"{env_prefix.strip()} {command}"
    return command


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Apply launch environment prefix fail-closed")
    parser.add_argument("command", help="command string to prefix")
    parser.add_argument("--env", default="",
                        help="environment prefix (e.g. 'VAR1=val1 VAR2=val2')")
    args = parser.parse_args()

    result = apply_env_prefix(args.command, args.env)
    print(result)

    if result.startswith("REFUSE"):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
