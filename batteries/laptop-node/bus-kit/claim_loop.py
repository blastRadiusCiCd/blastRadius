"""Bus claim loop: claim first inbox file by rename (rename is the lock),
write ack, run handler by target, dead-letter on nonzero exit. No retry.
Usage: claim_loop.py <bus_root> [--once]
Package format (JSON): {"id": "...", "to": "code|echo", "body": "..."}
"""
import json, subprocess, sys, time
from pathlib import Path

def claim_next(bus: Path):
    inbox = sorted((bus / "inbox").glob("*.json"))
    if not inbox:
        return None
    src = inbox[0]
    dst = bus / "doing" / src.name
    src.rename(dst)  # atomic claim
    return dst

def handle(bus: Path, pkg_path: Path) -> int:
    try:
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        (bus / "dead" / pkg_path.name).write_text("", encoding="utf-8")
        pkg_path.rename(bus / "dead" / pkg_path.name)
        (bus / "outbox" / (pkg_path.stem + ".ack")).write_text(
            json.dumps({"id": pkg_path.stem, "status": "dead", "reason": f"malformed: {e}"}), encoding="utf-8")
        return 1
    pid, target = str(pkg.get("id", pkg_path.stem)), str(pkg.get("to", "echo"))
    (bus / "outbox" / (pid + ".ack")).write_text(
        json.dumps({"id": pid, "status": "claimed"}), encoding="utf-8")
    handler = bus.parent / "handlers" / f"{target}.py"
    if target == "echo" or not handler.exists():
        rc = 0
        result = {"id": pid, "status": "done", "echo": pkg.get("body", "")}
    else:
        r = subprocess.run([sys.executable, str(handler), str(pkg_path)],
                           capture_output=True, text=True)
        rc = r.returncode
        result = {"id": pid, "status": "done" if rc == 0 else "dead",
                  "stdout": r.stdout[-2000:], "stderr": r.stderr[-2000:]}
    if rc == 0:
        pkg_path.rename(bus / "outbox" / pkg_path.name)
    else:
        pkg_path.rename(bus / "dead" / pkg_path.name)
    (bus / "outbox" / (pid + ".ack")).write_text(json.dumps(result), encoding="utf-8")
    return rc

def main():
    bus = Path(sys.argv[1]).resolve()
    for d in ("inbox", "doing", "outbox", "dead"):
        (bus / d).mkdir(parents=True, exist_ok=True)
    once = "--once" in sys.argv
    while True:
        pkg = claim_next(bus)
        if pkg is not None:
            handle(bus, pkg)
        elif once:
            return
        else:
            time.sleep(2)

if __name__ == "__main__":
    main()
