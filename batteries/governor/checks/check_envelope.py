import os, subprocess, sys

def _find_validator():
    env = os.environ.get("VALIDATOR_PATH")
    if env and os.path.isfile(env):
        return env
    here = os.path.dirname(os.path.abspath(__file__))
    for rel in ("../../validator/validate_package.py",
                "../../../validator/validate_package.py",
                "../validator/validate_package.py"):
        p = os.path.normpath(os.path.join(here, rel))
        if os.path.isfile(p):
            return p
    return None

def check(pkg):
    """Envelope verdict - delegated to the one authoritative
    source (the validator) by reference. This check no longer
    reimplements the rules. If the validator cannot be
    located, the check FAILS LOUD: a missing verdict source
    is a hold, never a quiet second opinion."""
    v = _find_validator()
    if v is None:
        return False, "envelope verdict source (validator) unreachable - hold"
    r = subprocess.run([sys.executable, v, "package", pkg],
                       capture_output=True, text=True)
    if r.returncode == 0:
        return True, "envelope valid (validator)"
    fails = [ln[5:] for ln in r.stdout.splitlines()
             if ln.startswith("FAIL ")]
    return False, "envelope invalid (validator): " + "; ".join(fails[:3])
