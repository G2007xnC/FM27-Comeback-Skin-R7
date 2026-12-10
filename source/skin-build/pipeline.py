"""Build R5 or R7 from a locally supplied, hash-verified R4/R5 compiled asset tree."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile

from unity_bundle import catalog_record, check, objects, save_object, sha, unity_hash

AA = Path("fm_Data/StreamingAssets/aa")
PLATFORM = AA / "StandaloneWindows64"
MANIFEST = json.loads((Path(__file__).parent / "assets.json").read_text("utf-8"))
STYLE = "ui-styles_assets_default.bundle"
WORLD = "ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle"


def verify(directory, version):
    for row in MANIFEST:
        file = directory / row["path"]
        check(sha(file.read_bytes()) == row[version], f"{version} mismatch: {row['path']}")


def copy_assets(source, target):
    for row in MANIFEST:
        dest = target / row["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / row["path"], dest)


def update_catalog(root, changes):
    catalog = root / AA / "catalog.bin"
    hash_file = root / AA / "catalog.hash"
    blob = catalog.read_bytes()
    check(unity_hash(blob) == hash_file.read_bytes(), "Catalog hash mismatch")
    edits = []
    for name, old, new in changes:
        check(blob.count(old) == 1, "Ambiguous bundle record for " + name)
        edits.append((blob.index(old), new))
    check(len(set(i for i, _ in edits)) == len(edits), "Overlapping catalog records")
    data = bytearray(blob)
    for i, value in edits:
        data[i:i+8] = value
    catalog.write_bytes(data)
    hash_file.write_bytes(unity_hash(data))


def edit_r5(tree):
    rules, colors = tree["m_Rules"], tree["colors"]
    def color(value):
        for i, item in enumerate(colors):
            if all(abs(item[k] - value[k]) < 1e-5 for k in "rgba"):
                return i
        colors.append(value)
        return len(colors) - 1
    dark = color({k: (1.0 if k == "a" else 24/255) for k in "rgba"})
    clear = color(dict.fromkeys("rgba", 0.0))
    panel = {"m_ComplexSelectors": [{"m_Specificity": 102, "m_Selectors": [
        {"m_Parts": [{"m_Value": "ReportBody", "m_Type": 6}], "m_PreviousRelationship": 0},
        {"m_Parts": [{"m_Value": "Panel", "m_Type": 2}], "m_PreviousRelationship": 1}],
        "ruleIndex": len(rules)}], "m_Properties": [{"m_Id": 458752, "m_CustomName": "", "m_Line": 0,
        "m_Values": [{"m_ValueType": 4, "valueIndex": dark}]}], "line": 0}
    frame = deepcopy(panel)
    sel = frame["m_ComplexSelectors"][0]
    sel["ruleIndex"] += 1
    sel["m_Specificity"] = 110
    sel["m_Selectors"][1] = {"m_Parts": [{"m_Value":"fmet-report-frame","m_Type":3}],"m_PreviousRelationship":2}
    frame["m_Properties"][0]["m_Values"][0]["valueIndex"] = clear
    rules.extend((panel, frame))


def edit_r7(tree):
    refs = {r["rid"]: r["data"] for r in tree["references"]["RefIds"] if "data" in r}
    tile, = [r for r in refs.values() if "fmet-c24-stadium" in r.get("m_Classes", [])]
    check(tile["m_Classes"] == ["width-50-percent", "fmet-c24-stadium"], "Unexpected R5 stadium classes")
    check(refs[tile["m_Parent"]["rid"]]["m_Classes"] == ["fmet-c24-right"], "Unexpected parent")
    kids = [refs[c["rid"]] for c in tile["m_Children"]]
    check(len(kids) == 2 and any("fmet-stadium-section" in c["m_Classes"] for c in kids), "Unexpected tile")
    tile["m_Classes"].remove("width-50-percent")


def step(root, v):
    name, target, edit = ((STYLE, "AlwaysAppliedStyleSheet", edit_r5) if v == "r5"
                          else (WORLD, "ClubInfoReportBlock", edit_r7))
    p = root / PLATFORM / name; before = catalog_record(p)
    bundle, original = objects(p)
    obj, = [o for o in original.values() if o.peek_name() == target]
    before_hash = {pid: sha(o.get_raw_data()) for pid,o in original.items()}
    tree = obj.read_typetree(); edit(tree); save_object(obj, tree)
    p.write_bytes(bundle.save(packer="lz4"))
    _, after = objects(p)
    check(set(after) == set(before_hash), "Object inventory changed")
    check([pid for pid,o in after.items() if sha(o.get_raw_data()) != before_hash[pid]] == [obj.path_id],
          "More than the target changed")
    update_catalog(root, [(name, before, catalog_record(p))])
    verify(root, v)


def build(source, version, target, output):
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and output.parent.is_dir(), "Supply a new output path")
    check((version, target) in {("r4","r5"),("r4","r7"),("r5","r7")}, "Unsupported version pair")
    verify(source, version)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "assets"
        copy_assets(source, staged)
        if version == "r4":
            step(staged, "r5")
        if target == "r7":
            step(staged, "r7")
        staged.rename(output)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--from",dest="version",choices=("r4","r5"),required=True)
    ap.add_argument("--to",dest="target",choices=("r5","r7"),default="r7")
    args = ap.parse_args()
    build(args.source, args.version, args.target, args.output)
