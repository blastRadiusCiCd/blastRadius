import os
def check(pkg):
    for name in os.listdir(pkg):
        if name.endswith(".txt") or name == "package.json":
            try:
                with open(os.path.join(pkg, name), errors="ignore") as f:
                    if "APPROVED: ROBERT" in f.read():
                        return True, "owner approval line present"
            except OSError:
                pass
    return False, "owner approval line absent"
