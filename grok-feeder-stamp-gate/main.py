#!/usr/bin/env python3
import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List

def validate_stamp(manifest: Dict[str, Any]) -> List[str]:
    reasons = []
    if "stamp" in manifest:
        stamp = manifest.get("stamp")
        if not isinstance(stamp, dict):
            reasons.append("stamp must be an object")
            return reasons
        order_ref = stamp.get("order_ref")
        work_type_id = stamp.get("work_type_id")
        prefix = "stamp."
    else:
        order_ref = manifest.get("order_ref")
        work_type_id = manifest.get("work_type_id")
        prefix = ""
    if not isinstance(order_ref, str) or not order_ref or not order_ref.strip():
        reasons.append(prefix + "order_ref missing or empty")
    if not isinstance(work_type_id, str) or not work_type_id or not work_type_id.strip():
        reasons.append(prefix + "work_type_id missing or empty")
    return reasons

def process_manifest(path: Path | str) -> bool:
    p = Path(path)
    print(f"WOULD-INVOKE-THE-DOWNSTREAM-CALL {p.name}")
    return True

def gate_inbox(inbox_dir: Path | str, refused_dir: Path | str, log_path: Path | str, process: Callable | None = None) -> Dict[str, List[str]]:
    inbox_path = Path(inbox_dir)
    refused_path = Path(refused_dir)
    log_file = Path(log_path)
    if process is None:
        process = process_manifest
    accepted = []
    refused_list = []
    refused_path.mkdir(parents=True, exist_ok=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    files = [f for f in inbox_path.iterdir() if f.is_file() and f.suffix.lower() == ".json"]
    files.sort(key=lambda x: x.name)
    for file_path in files:
        try:
            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)
            reasons = validate_stamp(data)
            if reasons:
                target = refused_path / file_path.name
                shutil.move(str(file_path), str(target))
                msg = f"REFUSED {file_path.name}: {'; '.join(reasons)}"
                with open(log_file, "a", encoding="utf-8") as lf:
                    lf.write(msg + "\n")
                print(msg)
                refused_list.append(file_path.name)
            else:
                process(file_path)
                print(f"ACCEPTED {file_path.name}")
                accepted.append(file_path.name)
        except json.JSONDecodeError:
            target = refused_path / file_path.name
            shutil.move(str(file_path), str(target))
            msg = f"REFUSED {file_path.name}: unparseable manifest"
            with open(log_file, "a", encoding="utf-8") as lf:
                lf.write(msg + "\n")
            print(msg)
            refused_list.append(file_path.name)
        except Exception as exc:
            target = refused_path / file_path.name
            shutil.move(str(file_path), str(target))
            msg = f"REFUSED {file_path.name}: {str(exc)}"
            with open(log_file, "a", encoding="utf-8") as lf:
                lf.write(msg + "\n")
            print(msg)
            refused_list.append(file_path.name)
    return {"accepted": accepted, "refused": refused_list}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inbox", type=Path, required=True)
    parser.add_argument("--refused", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True)
    args = parser.parse_args()
    gate_inbox(args.inbox, args.refused, args.log)

if __name__ == "__main__":
    main()
