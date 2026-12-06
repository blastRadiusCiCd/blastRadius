# repscan-rex-return-file

This tool replaces the repeated manual pattern:

`kind=rex-activity subject=rex-return-file fingerprint=4e3e3702b07d8798`

Observed in 13 occurrences (pen-output:ARCH-000085-RETURN.txt and similar files).

**Purpose**  
Provides deterministic, production-grade intake processing for files returned by Rex activities. It validates the input artifact, extracts metadata, and emits a standardized structured record suitable for promotion to the phone.

**Usage**
```sh
python3 entry.py ./pen-output/ARCH-000085-RETURN.txt
```

The tool is born-terminable compliant and uses only Python standard library.
