"""Create either the full R7.2 overlay or the player header patch for R7.1."""
import argparse
import hashlib
import json
from pathlib import Path

from package_r7_1 import ROOT, write_package


def package(root, output, header_only):
    rows = json.loads((ROOT / "manifests/assets.json").read_text("utf-8"))
    entries = {}
    key = "r7_1_header_sha256" if header_only else "r7_2_sha256"
    for row in rows:
        name = row["path"]
        data = (root / name).read_bytes()
        if not name.startswith("fm_Data/") or hashlib.sha256(data).hexdigest() != row[key]:
            raise ValueError(f"Unexpected input for {name}")
        if not header_only or row[key] != row["r7_1_sha256"]:
            entries[name] = data
    if len(rows) != 14 or len(entries) != (3 if header_only else 14):
        raise ValueError("Unexpected file count")
    write_package(output, entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--header-only", action="store_true")
    args = parser.parse_args()
    package(args.skin, args.output, args.header_only)
