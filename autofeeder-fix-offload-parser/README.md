# autofeeder-fix-offload-parser

This tool deterministically replaces the repeated manual paid-executor passes of kind=`ladder-ratification-2026-11-29` with subject=`autofeeder-fix-offload-parser`.

**Purpose**  
Harden the offload markdown parser so that every input yields zero unparsed items. Any residual segments are emitted as judgment artifacts carrying the complete tier trail (Record S12).

**Interface**  
- Reads a GROK FEEDER CONTEXT PACKET from stdin.  
- Writes `structured.json` (fully parsed header, mandatory context, task directive, subject files).  
- Writes `judgments.md` when any unparsed material remains.  
- Uses only Python standard library.

**Born-terminable**  
Implements the standard thin-wrapper presence.json/teardown.py/rebuild.py surface over `toolshop/born-terminable/bt.py`.
