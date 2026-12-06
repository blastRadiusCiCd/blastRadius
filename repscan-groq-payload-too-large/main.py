#!/usr/bin/env python3
"""Entry point for repscan-groq-payload-too-large.

Deterministically chunks oversized content that triggers Groq
'payload too large' errors in checker-activity flows. Stdlib only.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict


def load_activity(path: Path) -> Dict[str, Any]:
    """Load the checker activity record."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def extract_text(activity: Dict[str, Any]) -> str:
    """Pull primary text content that likely caused the size error."""
    for key in ("content", "text", "prompt", "log", "data", "subject_data", "payload"):
        if key in activity:
            value = activity[key]
            if isinstance(value, str):
                return value
            if isinstance(value, (dict, list)):
                return json.dumps(value, ensure_ascii=False)
    # Final fallback: full record
    return json.dumps(activity, ensure_ascii=False)


def chunk_text(text: str, max_chars: int = 80000) -> list[Dict[str, Any]]:
    """Split text into chunks that stay under the size limit.
    Attempts to break on newlines for semantic boundaries.
    """
    if not text:
        return []

    chunks = []
    start = 0
    chunk_index = 0

    while start < len(text):
        end = min(start + max_chars, len(text))

        # Prefer newline break when it doesn't create a tiny chunk
        if end < len(text):
            last_nl = text.rfind("\n", start, end)
            if last_nl != -1 and last_nl > start + (max_chars // 2):
                end = last_nl + 1

        chunk_content = text[start:end]
        chunks.append({
            "chunk_index": chunk_index,
            "start_char": start,
            "end_char": end,
            "content": chunk_content,
            "char_length": end - start,
            "total_chunks": 0  # populated after loop
        })
        start = end
        chunk_index += 1

    # Backfill total count
    for c in chunks:
        c["total_chunks"] = len(chunks)

    return chunks


def main() -> None:
    input_path = Path(sys.argv[1] if len(sys.argv) > 1 else "activity.json")

    if not input_path.exists():
        print(f"Error: {input_path} not found", file=sys.stderr)
        sys.exit(1)

    activity = load_activity(input_path)
    text = extract_text(activity)

    print(f"Original payload size: {len(text):,} characters")

    chunks = chunk_text(text)

    result = {
        "tool": "repscan-groq-payload-too-large",
        "status": "chunked",
        "original_size_chars": len(text),
        "num_chunks": len(chunks),
        "max_chunk_chars": 80000,
        "fingerprint": "5e0daae5b3f05cf5",
        "note": "Oversized payload has been deterministically partitioned. Downstream processors should invoke the checker once per chunk."
    }

    Path("result.json").write_text(json.dumps(result, indent=2))

    chunks_dir = Path("chunks")
    chunks_dir.mkdir(exist_ok=True)

    for chunk in chunks:
        chunk_path = chunks_dir / f"chunk_{chunk['chunk_index']:03d}.json"
        chunk_path.write_text(json.dumps(chunk, indent=2))

    print(f"Successfully wrote {len(chunks)} chunks to chunks/")
    print("Tool finished.")


if __name__ == "__main__":
    main()
