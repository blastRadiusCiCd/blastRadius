# journalist-views-work-index-fix

Implements the observability view fix (Robb order 2026-12-05 item 2).

This generation 5 (gen5 rework of gen4 tsb-manual-20261207023352, lineage tsb-manual-20261206234941) makes the ONE CHANGE required: views-py in presence.json now uses rebuild.method=recreate instead of payload. This resolves the exact class b "rebuild presence missing" failure diagnosed in the packet root cause (payload branch is a no-op for paths outside the candidate tool tree; recreate branch does mkdir+touch so owned_present() passes after teardown). All other behavior, battery (8 must cases exercising real fix.py + shipped views.py), BAR-RE-SUB-ESCAPE compliance, and files are byte-identical to the GEN4 exemplar. Matches the exact treatment that allowed sibling job 34943 gen3 to promote.

Packet self-test results:
- views-py rebuild.method == "recreate" (and no other presence.json artifact changed): PASS
- aql-params-json absent from presence.json (BAR-PRESENCE-SHIPPED): PASS
- Every re.sub in fix.py uses lambda replacement (BAR-RE-SUB-ESCAPE): PASS
- battery.py, views.py, bt.py, teardown.py, rebuild.py, fix.py byte-identical to exemplar: PASS
- No banned patterns: PASS
- manifest.json present with all required fields, author_seat="grok", destinations=["phone"]: PASS
- BAR-REBUILD-PRESENCE: PASS (recreate branch creates file at rebuild; owned_present succeeds)
