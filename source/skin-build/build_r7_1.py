"""Rebuild the complete R7.1 FM27 skin from the published R7 skin."""
import argparse
from pathlib import Path
import tempfile

from verify_r7_1 import COMPACT_LABEL_GUID, MATCH, check_layout, dna_settings, element, named, nodes
from pipeline import PLATFORM, WORLD, copy_assets, update_catalog, verify
from unity_bundle import catalog_record, check, objects, save_object, sha


def edit_player(items):
    player = named(items, "PlayerAttributesLargeBlock")
    tree = player.read_typetree()
    inline = items[tree["inlineSheet"]["m_PathID"]]
    sheet = inline.read_typetree()
    table = element(tree, "templateId", "AttributesTableTemplate")
    divider = element(tree, "name", "layout-divider-solid-vertical-3")
    assert "fmet-p24-attrtable" in divider["m_Classes"] and "fmet-p24-attrtable" not in table["m_Classes"]
    divider["m_Classes"].remove("fmet-p24-attrtable")
    divider["m_Classes"].append("hidden-item")
    table["m_Classes"].append("fmet-p24-attrtable")
    table_rule = table["m_RuleIndex"]
    assert sum(n["m_RuleIndex"] == table_rule for n, _ in nodes(tree)) == 1
    props = sheet["m_Rules"][table_rule]["m_Properties"]
    min_width, = [p for p in props if p["m_Id"] == 0x20019]
    assert sheet["dimensions"][min_width["m_Values"][0]["valueIndex"]] == {"unit": 1, "value": 850.0}
    props.remove(min_width)

    def prop(property_id, value_type, pool, value):
        values = sheet[pool]
        if value not in values:
            values.append(value)
        return {"m_Id": property_id, "m_CustomName": "", "m_Line": -1,
                "m_Values": [{"m_ValueType": value_type, "valueIndex": values.index(value)}]}

    def inline_rule(node, properties):
        assert node["m_RuleIndex"] == -1
        node["m_RuleIndex"] = len(sheet["m_Rules"])
        sheet["m_Rules"].append({"m_ComplexSelectors": [], "m_Properties": properties, "line": -1})

    # Only the DNA branch fills its relative body. SIVisible keeps control of display.
    polygon = element(tree, "name", "FMETP24DnaPolygonView")
    inset = [prop(0x2001E, 7, "strings", "absolute")]
    inset.extend(prop(key, 2, "floats", 0.0) for key in (0x20020, 0x2001F, 0x20008, 0x20011))
    inline_rule(polygon, inset)
    holder = element(tree, "name", "AttributeSpiderChartExpanded")
    holder["m_Classes"].remove("row-direction-normal")
    holder["m_Classes"].extend(["column-direction-normal", "align-items-center"])
    by_id = {r["rid"]: r.get("data", {}) for r in tree["references"]["RefIds"]}
    chart, = [by_id[c["rid"]] for c in holder["m_Children"]
              if by_id[c["rid"]].get("m_TemplateAlias") == "PlayerAttributesSpiderChart"]
    assert chart["m_Classes"] == ["flex-grow-class"]
    chart["m_Classes"] = ["flex-no-grow-class"]
    # The outer two axes share the remaining width with their numeric values.
    # Override only this instance. Per 90 and the standalone chart use their own templates.
    settings = dna_settings(tree, chart, items)
    assert settings["SpiderChartRadiusPercentage"] == 28 and settings["SpiderChartRadiusPercentage_UxmlAttributeFlags"] == 1
    assert not settings["LabelsTemplate_UxmlAttributeFlags"] and not settings["LabelDistanceFromChart_UxmlAttributeFlags"]
    settings["LabelsTemplate"]["m_AssetGUID"] = COMPACT_LABEL_GUID
    settings["LabelsTemplate_UxmlAttributeFlags"] = 1
    settings["SpiderChartRadiusPercentage"] = 20.0
    settings["LabelDistanceFromChart"] = 3.0
    settings["LabelDistanceFromChart_UxmlAttributeFlags"] = 1
    percent = {"unit": 2, "value": 100.0}
    # Give the native chart and its "Scouting required" alternative the same bounds.
    inline_rule(chart, [prop(0x20021, 3, "dimensions", percent),
                        prop(0x20003, 2, "floats", 1.0),
                        prop(0x20016, 3, "dimensions", percent)])
    return [(player, tree), (inline, sheet)]


def edit_match(items):
    obj = named(items, "OverviewPrototype")
    tree = obj.read_typetree()
    wrapper, = [n for n, _ in nodes(tree) if "fmet-match-page" in n["m_Classes"]]
    wrapper["m_Classes"].remove("fmet-match-page")
    return [(obj, tree)]


def rebuild(path, edit):
    before = catalog_record(path)
    bundle, source = objects(path)
    hashes = {pid: sha(obj.get_raw_data()) for pid, obj in source.items()}
    streams = {k: sha(v.bytes) for k, v in bundle.files.items() if not hasattr(v, "objects")}
    changed = {}
    for obj, tree in edit(source):
        save_object(obj, tree)
        changed[obj.path_id] = tree
    path.write_bytes(bundle.save(packer="lz4"))
    result, after = objects(path)
    assert source.keys() == after.keys()
    assert streams == {k: sha(v.bytes) for k, v in result.files.items() if not hasattr(v, "objects")}
    diffs = {pid for pid, obj in after.items() if sha(obj.get_raw_data()) != hashes[pid]}
    assert diffs == changed.keys()
    for pid, tree in changed.items():
        assert after[pid].read_typetree() == tree
    return path.name, before, catalog_record(path)


def build(source, output):
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(source),
          "Choose a new output directory outside the R7 input")
    verify(source, "r7")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "skin"
        copy_assets(source, staged)
        records = []
        for name, edit in ((WORLD, edit_player), (MATCH, edit_match)):
            records.append(rebuild(staged / PLATFORM / name, edit))
        update_catalog(staged, records)
        verify(staged, "r7_1")
        checks = check_layout(staged)
        check(all(checks.values()), f"R7.1 verification failed: {checks}")
        staged.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="R7 directory containing fm_Data")
    parser.add_argument("output", type=Path, help="new directory for the 14 R7.1 files")
    args = parser.parse_args()
    build(args.source, args.output)
    print("Verified all 14 R7.1 resource files.")
