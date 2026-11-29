#!/usr/bin/env python3
"""Battery for check_inventory: fixture packages carrying
rule inventories of every class."""
import importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "check_inventory", os.path.join(HERE, "checks", "check_inventory.py"))
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

GOOD = {"coverage": {"documents_found": ["Policy A", "Policy B"],
                     "documents_absent": []},
        "rules": [
            {"id": "R-001", "source": "Policy A s.2", "obligation": "Do X",
             "checkable": True, "check": "check_x"},
            {"id": "R-002", "source": "Policy B s.1", "obligation": "Do Y",
             "checkable": False}]}

def mkpkg(root, name, inv):
    d = os.path.join(root, name); os.makedirs(d)
    if inv is not None:
        with open(os.path.join(d, "rule-inventory.json"), "w", newline="\n") as f:
            json.dump(inv, f)
    return d

def main():
    root = tempfile.mkdtemp(prefix="inventory-battery-")
    import copy
    cases = []
    cases.append(("good inventory passes", mkpkg(root, "G", GOOD), True))
    cases.append(("no inventory = not applicable", mkpkg(root, "N", None), True))
    bad = copy.deepcopy(GOOD); bad.pop("coverage")
    cases.append(("missing coverage fails", mkpkg(root, "C", bad), False))
    bad = copy.deepcopy(GOOD); bad["rules"][0].pop("source")
    cases.append(("rule missing source fails", mkpkg(root, "S", bad), False))
    bad = copy.deepcopy(GOOD); bad["rules"].append(dict(bad["rules"][0]))
    cases.append(("duplicate rule id fails", mkpkg(root, "D", bad), False))
    bad = copy.deepcopy(GOOD); bad["rules"][0].pop("check")
    cases.append(("checkable without a check fails", mkpkg(root, "K", bad), False))
    bad = copy.deepcopy(GOOD); bad["rules"] = []
    cases.append(("empty rules fails", mkpkg(root, "E", bad), False))
    fails = []
    for label, pkg, want in cases:
        ok, _ev = mod.check(pkg)
        print(("PASS " if ok == want else "FAIL ") + label)
        if ok != want: fails.append(label)
    print(f"BATTERY: {len(cases) - len(fails)}/{len(cases)}")
    shutil.rmtree(root, ignore_errors=True)
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
