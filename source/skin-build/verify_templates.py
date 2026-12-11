"""Compare compiled UI template links with the installed game's reference graph."""
import argparse
from collections import Counter
from pathlib import Path

from pipeline import PLATFORM, verify
from unity_bundle import objects, check


def inspect(files):
    templates, controls, paths = {}, {}, []
    issues = Counter()
    components = 0
    for bundle in files:
        _, items = objects(bundle)
        archive, = [o for o in items.values() if o.type.name == "AssetBundle"]
        by_id = {entry["asset"]["m_PathID"]: key
                 for key, entry in archive.read_typetree()["m_Container"]}
        for oid, obj in items.items():
            if obj.type.name != "MonoBehaviour":
                continue
            tree = obj.read_typetree()
            if "m_VisualTree" not in tree:
                continue
            guid = by_id[oid]
            name = tree["m_Name"]
            check(guid not in templates, f"Duplicate template key {guid} ({name})")
            templates[guid] = (bundle.name, oid, name)
            uses = {u["alias"]: u["path"] for u in tree["m_Usings"]}
            refs = {r["rid"]: r.get("data") or {} for r in tree["references"]["RefIds"]}
            for node in refs.values():
                if "m_Classes" not in node:
                    continue
                uid = node["m_Id"]
                alias = node.get("m_TemplateAlias")
                target = uses.get(alias)
                key = guid, uid
                if uid and key in controls:
                    issues[name, uid, "duplicate control"] += 1
                controls[key] = target
                data = refs.get(node.get("m_SerializedData", {}).get("rid"), {})
                if data.get("uxmlAssetId", uid) != uid:
                    issues[name, uid, "serialized ID"] += 1
                if "m_components" in data:
                    children = [refs[c["rid"]] for c in node["m_Children"]
                                if "m_ParentId" in refs[c["rid"]]]
                    for child, link in zip(children, data["m_components"], strict=True):
                        components += 1
                        if (child["m_ParentId"] != uid or
                                refs[link["rid"]]["uxmlAssetId"] != child["m_Id"]):
                            issues[name, uid, "component", child["m_Id"]] += 1
                if alias:
                    paths.append((name, uid, target, ()))
                for entry in node.get("m_SerializedDataOverride", []):
                    ids = tuple(entry["m_ElementIdsPath"])
                    values = refs[entry["m_SerializedData"]["rid"]]
                    if not ids or not (ids[-1] == entry["m_ElementId"] == values["uxmlAssetId"]):
                        issues[name, uid, "override ID", ids] += 1
                    paths.append((name, uid, target, ids))

    # Resolve each segment against its own child template, never a global ID.
    for name, uid, target, ids in paths:
        if target not in templates:
            issues[name, uid, "template", target, ids] += 1
            continue
        for child in ids:
            if (target, child) not in controls:
                issues[name, uid, "nested control", target, ids] += 1
                break
            target = controls[target, child]
    print(f"{len(templates)} templates, {components} components, "
          f"{sum(bool(p[3]) for p in paths)} overrides, {issues.total()} unresolved")
    return templates, issues


def compare(stock, skin):
    verify(stock, "stock")
    source = sorted((stock / PLATFORM).glob("ui-visualtreeassets*.bundle"))
    original, known = inspect(source)
    overlay = skin / PLATFORM
    current, found = inspect([overlay / p.name if (overlay / p.name).is_file() else p for p in source])
    missing = [v for k, v in original.items() if current.get(k) != v]
    check(not missing, f"Lost or reassigned stock templates: {missing[:5]}")
    added = found - known
    check(not added, f"New unresolved UI references: {added.most_common(5)}")
    print("All stock template identities retained. No additional unresolved UI references.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stock", type=Path, help="stock 27.2.0 folder containing fm_Data")
    cli.add_argument("skin", type=Path, help="skin folder containing fm_Data")
    args = cli.parse_args()
    compare(args.stock, args.skin)
