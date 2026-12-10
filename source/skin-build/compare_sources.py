"""Classify serialized R7 object bytes against two locally supplied source trees."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

import UnityPy


def collect(path):
    env = UnityPy.load(path.read_bytes())
    groups = [v for v in env.file.files.values() if hasattr(v, "objects")]
    if len(groups) != 1:
        raise ValueError("Expected one serialized file in " + path.name)
    return {int(k): (v.type.name, hashlib.sha256(v.get_raw_data()).digest())
            for k, v in groups[0].objects.items()}


def compare(stock, legacy, release):
    files = json.loads((Path(__file__).parent / "assets.json").read_text("utf-8"))
    report = {}
    for row in files:
        rel = row["path"]
        if not rel.endswith(".bundle"):
            continue
        name = Path(rel).name
        for f, expected in [(stock / rel, row["stock"]), (legacy / name, row["legacy"]), (release / rel, row["r7"])]:
            if hashlib.sha256(f.read_bytes()).hexdigest() != expected:
                raise ValueError("Unexpected source bytes: " + f.name)
        s, l, r = collect(stock / rel), collect(legacy / name), collect(release / rel)
        counts = collections.Counter(); unmatched = []
        for path_id, signature in r.items():
            stock_match, legacy_match = signature == s.get(path_id), signature == l.get(path_id)
            group = ("both" if stock_match and legacy_match else "stock" if stock_match else
                     "legacy" if legacy_match else "neither")
            counts[group] += 1
            if group == "neither":
                unmatched.append([str(path_id), signature[0], signature[1].hex()])
        report[name] = {"counts": dict(counts), "r7_objects": len(r), "stock_objects": len(s),
                        "legacy_objects": len(l), "objects_matching_neither": sorted(unmatched)}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path, help="clean 27.2.0 root containing fm_Data")
    parser.add_argument("legacy", type=Path, help="original 1.9.6 directory containing the twelve flat bundles")
    parser.add_argument("r7", type=Path, help="accepted R7 root containing fm_Data")
    parser.add_argument("output", type=Path, help="new JSON file")
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(compare(args.stock, args.legacy, args.r7), file, indent=2)
        file.write("\n")
