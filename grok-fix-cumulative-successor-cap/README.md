# grok-fix-cumulative-successor-cap

Enforces a cumulative cap of 3 attempts per rework family by grouping job records under a normalized root. Distinct successor job_ids (via r-suffix generations or short -<digits> disambiguators) count toward the same family total.

It replaces per-job successor caps without family-level cumulative counting.

The entry script (main.py) locates the production backlog via path ascent when no argument is given, normalizes roots according to the exact single-strip rules, groups families, writes cap-report.json (with attempts/capped/allowed/excess fields) and prints CAPPED lines for families at or above the cap. It is stdlib-only. `battery.py` exercises the real behaviour.
