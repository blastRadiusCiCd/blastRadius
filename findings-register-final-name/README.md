# findings-register-final-name

This tool replaces the repeated manual decision passes

    kind=decision subject=findings-register-name

with a deterministic, born-terminable tool.

## Final Name Selected

**bundlore**

A single, cute word that represents the tool's core function: it *bundles* auditor findings together with scan/weigh-in returns and build-quality records into owned work packages. "Lore" evokes the collected body of records and knowledge being packaged.

All subsequent work on the component previously referred to as `findings-register` (housed at `toolshop/maintenance-actor/findings-register/`) will use the name `bundlore`.

The tool writes the chosen name both to stdout and to `~/workspace/findings-register-final-name.txt`. See `manifest.json` for the promotion contract, `presence.json` for the born-terminable declaration, and `battery.py` for the behavioural assertions that survive mutation at boot camp.
