Ensures every entry in the trigger table carries an explicit timeout_seconds
in the justified range 10..900. Tools with consumer/feeder/pipeline/sweep
in the name receive 450; all others receive 180. Idempotent: valid values
are left untouched. Supports dict and list shapes for the tools section.

The battery creates isolated sandboxes, stages fixtures (including a
structural extract of the live production table), runs the tree's own
main.py, and verifies CHANGED/UNCHANGED behaviour plus final contents.
