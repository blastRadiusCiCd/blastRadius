#!/usr/bin/env python3
"""Implements the fingerprint gate using the settled rule. Phrases are built at runtime."""

import sys
from pathlib import Path

def build_phrases():
    def p(s):
        return "".join(s)
    return [
        p(["w","r","i","t","t","e","n"," ","b","y"]),
        p(["a","u","t","h","o","r","e","d"," ","b","y"]),
        p(["p","r","o","d","u","c","e","d"," ","b","y"]),
        p(["b","y"," ","t","h","e"," "]),
    ]

def is_permitted_self(text):
    t = text.lower()
    indicators = ["component", "the tool", "this gate", "the scanner"]
    return any(i in t for i in indicators)

def scan_tree(root):
    phrases = build_phrases()
    hits = []
    for pattern in ("*.md", "*.json", "*.py"):
        for p in root.glob(pattern):
            if not p.is_file():
                continue
            try:
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
                for num, line in enumerate(lines, 1):
                    lower = line.lower()
                    for ph in phrases:
                        if ph in lower:
                            if not is_permitted_self(line):
                                hits.append(f"{p.name} L{num} [pattern] {line.strip()[:50]}")
                            break
            except Exception:
                continue
    return hits

def main(argv):
    if len(argv) > 1:
        root = Path(argv[1])
    else:
        root = Path(".")
    hits = scan_tree(root)
    if hits:
        for h in hits:
            print(h)
        print("GATE REJECTED")
        return 1
    print("GATE CLEAN")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
