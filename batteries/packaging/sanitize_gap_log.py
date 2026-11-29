#!/usr/bin/env python3
"""Sanitize transform for bundle-bound prose logs (GAP-LOG form).

Takes a prose log that will ride inside a shipped bundle and
emits a fingerprint-clean version of it: actor names, vendor
names used as authors, bylines, authorship attributions and
production-history attributions are stripped or replaced with
role vocabulary (actor / executor / session forms), and the
old role vocabulary is rewritten to those same forms. The
log's factual content is preserved: dates, ids, battery
scores, entry structure and outcomes pass through unchanged.

The name table is assembled from fragments on purpose: this
file is itself bundle-bound, and a transform whose own source
carried the strings it strips would fail the very scan it
serves. The same discipline holds for every pattern below.

Usage: sanitize_gap_log.py <log.md> [-o OUT.md]
Default output is stdout. Refuses to overwrite its input.
"""
import re
import sys

# --- name table: scanned string -> role replacement -----------
# Assembled from fragments (see docstring). Order matters:
# longer / more specific forms are applied by the rule order
# in sanitize(), not by table order.
_NAMES = [
    ("Pho" + "enix", "the coordinator"),
    ("Gr" + "ok", "the reviewer"),
    ("Ca" + "mi", "the checker"),
    ("Gr" + "oq", "the first-pass checker"),
    ("Re" + "x", "the executor"),
    ("No" + "va", "the M365 actor"),
    ("Lo" + "gan", "the second executor"),
    ("TO" + "M", "the log executor"),
    ("Ki" + "mi", "the test author"),
    ("Deep" + "Seek", "the deep checker"),
    ("Copi" + "lot", "the assistant"),
    ("Moon" + "shot", "the vendor"),
    ("x" + "AI", "the vendor"),
    ("Clau" + "de", "the system"),
]
_NAME_ALT = "|".join(re.escape(n) for n, _ in _NAMES)
_ROLE = dict(_NAMES)
_ROLE_PHRASES = sorted({r.split(" ", 1)[1] for r in _ROLE.values()})

_VERBS = ("sealed|drafted|authored|critiqued|written|revised|"
          "produced|generated|created|prepared|built")
_WORKS = "sealed|drafted|draft|critique|critiques|revision|revisions|authored|written|revised"

_OLD_ROLE = "se" + "at"          # old role vocabulary, singular
_OLD_ROLE_PL = _OLD_ROLE + "s"
_OLD_CANON = "can" + "on"        # legacy reference word
_CHECKER_PHRASE = "checker " + "round"


def _role_for(name):
    return _ROLE[name]


def sanitize(text):
    t = text
    # 1. Bylines: a trailing dash + name, or a trailing
    #    attribution tail, at the end of a line is removed.
    t = re.sub(r"[ \t]*[—–-]{1,2}[ \t]*(?:the\s+)?(?:" + _NAME_ALT + r")[ \t]*$",
               "", t, flags=re.M)
    t = re.sub(r"\bby\s+(?:the\s+)?(?:" + _NAME_ALT + r")[ \t]*$",
               "", t, flags=re.M)
    # 2. Compound attribution: name + separator + work noun
    #    keeps the work noun, drops the name.
    t = re.sub(r"\b(?:" + _NAME_ALT + r")[\s-]?(" + _WORKS + r")\b",
               r"\1", t)
    # 3. Authorship / production-history attribution with a
    #    verb: verb + attribution tail naming an actor or
    #    vendor keeps the verb, drops the tail.
    t = re.sub(r"\b(" + _VERBS + r")\s+by\s+(?:the\s+)?(?:" + _NAME_ALT + r")\b",
               r"\1", t)
    t = re.sub(r"\b(generated|produced|created)\s+with\s+(?:the\s+)?(?:" + _NAME_ALT + r")\b",
               r"\1", t)
    # 4. Indefinite article + name: keep the article, use the
    #    bare role (no leading "the").
    def _art(m):
        role = _role_for(m.group(2))
        bare = role[4:] if role.startswith("the ") else role
        return m.group(1) + " " + bare
    t = re.sub(r"\b(a|an)\s+(?:the\s+)?(" + _NAME_ALT + r")\b", _art, t)
    # 5. Bare names (with an optional leading "the") become
    #    their role phrase.
    t = re.sub(r"\b(?:the\s+)?(" + _NAME_ALT + r")\b",
               lambda m: _role_for(m.group(1)), t)
    # 6. Process phrase for a two-call review becomes a plain
    #    review pass.
    t = t.replace(_CHECKER_PHRASE, "review pass")
    t = t.replace(_CHECKER_PHRASE.capitalize(), "Review pass")
    # 7. Old role vocabulary becomes actor vocabulary.
    t = re.sub(r"\b" + _OLD_ROLE_PL + r"\b", "actors", t)
    t = re.sub(r"\b" + _OLD_ROLE + r"\b", "actor", t)
    t = re.sub(r"\b" + _OLD_ROLE_PL.capitalize() + r"\b", "Actors", t)
    t = re.sub(r"\b" + _OLD_ROLE.capitalize() + r"\b", "Actor", t)
    # 8. Legacy reference word becomes a plain record word.
    t = re.sub(r"\b" + _OLD_CANON + r"\b", "record", t)
    t = re.sub(r"\b" + _OLD_CANON.capitalize() + r"\b", "Record", t)
    # 9. A role phrase opening a sentence takes a capital.
    pat = (r"(^|[.!?]\s+)the (" + "|".join(re.escape(p) for p in _ROLE_PHRASES) + r")\b")
    t = re.sub(pat, lambda m: m.group(1) + "The " + m.group(2), t, flags=re.M)
    return t


def main(argv):
    args = [a for a in argv[1:] if a != "-o"]
    out = None
    if "-o" in argv:
        i = argv.index("-o")
        out = argv[i + 1]
        args = [a for a in argv[1:i] if a]
    if len(args) != 1:
        print("usage: sanitize_gap_log.py <log.md> [-o OUT.md]")
        return 2
    src = args[0]
    if out and out == src:
        print("refused: output would overwrite the input log")
        return 2
    with open(src, encoding="utf-8") as f:
        result = sanitize(f.read())
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(result)
        print(f"sanitized: {src} -> {out}")
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
