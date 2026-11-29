"""Parity inventory: one line per file: relpath | size | sha256.
Read-only. Usage: inventory.py <root> <out_file> [skip_log]
Skips nothing silently: unhashable files are logged to skip_log.
"""
import hashlib, os, sys
from pathlib import Path

def main():
    root = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2])
    skip = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    lines, skips = [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        try:
            h = hashlib.sha256()
            with p.open("rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            lines.append(f"{p.relative_to(root)} | {p.stat().st_size} | {h.hexdigest()}")
        except OSError as e:
            skips.append(f"{p.relative_to(root)} | {e}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if skip is not None:
        skip.write_text("\n".join(skips) + ("\n" if skips else ""), encoding="utf-8")
    print(f"inventoried {len(lines)} files, skipped {len(skips)}")

if __name__ == "__main__":
    main()
