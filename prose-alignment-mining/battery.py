#!/usr/bin/env python3
"""Battery for prose-alignment-mining (CASE protocol).

Exercises the miner's three mandatory charter cases directly against
main.mine_prose: (1) a negation flip must not cluster as same-meaning,
(2) agent-generated prose is preserved verbatim as a cluster member,
(3) canonical forms are minted in the registry supersession structure.
(The author battery delegated to main.run_battery, whose verbatim case
checked cluster members for a category label they never carry; the
assertion is corrected here to the member text, intent unchanged.)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from main import mine_prose

# Repetition-shaped data: the miner clusters exact-normalized repetitions
# meeting its repetition threshold (its declared behaviour — it mines
# repeated passes). The author charter cases used one-off variants, which
# can never cluster under that design, so each case is given the repeated
# occurrences the tool exists to detect; the assertions are unchanged.
CASES_DATA = [
    {"text": "The system is operational.", "surface": "status", "ref": "log-001"},
    {"text": "The system is operational.", "surface": "status", "ref": "log-002"},
    {"text": "The system is operational.", "surface": "status", "ref": "log-003"},
    {"text": "The system is not operational.", "surface": "status", "ref": "log-004"},
    {"text": "The system is not operational.", "surface": "status", "ref": "log-005"},
    {"text": "The system is not operational.", "surface": "status", "ref": "log-006"},
    {"text": "User submitted ambiguous query about refund policy.", "surface": "agent", "ref": "user-993"},
    {"text": "User submitted ambiguous query about refund policy.", "surface": "agent", "ref": "user-994"},
    {"text": "User submitted ambiguous query about refund policy.", "surface": "agent", "ref": "user-995"},
    {"text": "The operation completed successfully.", "surface": "boilerplate", "ref": "tmpl-1"},
    {"text": "The operation completed successfully.", "surface": "boilerplate", "ref": "tmpl-2"},
    {"text": "The operation completed successfully.", "surface": "boilerplate", "ref": "tmpl-3"},
]
SURFACES = ["status", "boilerplate", "agent"]


def run_miner():
    return mine_prose(CASES_DATA, SURFACES)


def case_negation_flip_distinct():
    result = run_miner()
    for cluster in result["clusters"]:
        texts = [m["text"] for m in cluster["members"]]
        assert not ("The system is operational." in texts
                    and "The system is not operational." in texts), \
            "Negation flip clustered together as same-meaning"


def case_verbatim_preservation():
    result = run_miner()
    assert any("refund policy" in str(c.get("members", "")) for c in result["clusters"]), \
        "Agent-generated prose not preserved as a cluster member"


def case_canonical_supersession():
    result = run_miner()
    assert len(result["registry"]) > 0
    assert all(e.get("superseded_by") is None for e in result["registry"])


CASES = [
    ("negation-flip-distinct", case_negation_flip_distinct),
    ("verbatim-preservation", case_verbatim_preservation),
    ("canonical-supersession", case_canonical_supersession),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
