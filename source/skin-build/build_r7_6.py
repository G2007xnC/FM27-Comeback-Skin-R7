"""Build both complete R7.6 skins from a verified R7.5 tree."""
import argparse
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from build_r7_1 import rebuild
from package_r7_1 import write_package
from pipeline import AA, MANIFEST, PLATFORM, STYLE, WORLD, copy_assets, update_catalog, verify
from unity_bundle import catalog_record, check, unity_hash
from verify_r7_1 import MATCH, named, nodes

SELECT = "FullScreenTeamSelection"
REPORTS = ("HalfTimeTeamReport", "FullTimeTeamReport", "HalfFullTimeTeamInfo", "HalfFullTimeMatchInfo")
BACKDROP = "r76-match-backdrop"
TRIP = {
    SELECT: (1002, 1039, 4337, 4342, "FMETTrip", "FMETClassSetter"),
    "TeamSelectionTitleBar": (1001, 1117, 1133, 1134, "FMETTripCover", "FMETClassSetter"),
    "OverviewTitleBar": (1001, 1039, 1041, 1042, "FMETTripOffDay", "FMETTripOffOpponent"),
}
CLUB, ROW, CARD = "ClubInfoReportBlock", "ClubHistoryHonours_4x4_Row", "ClubHistoryHonourCardRow"
TIP = "StandardTextTooltip"
YEARS = "row.Winners.Years"
VERSIONS = {"r7_6": "FM27-Comeback-Skin-27.2.0-R7.6.zip",
            "r7_6_no_map": "FM27-Comeback-Skin-27.2.0-R7.6-No-PreMatch-Map.zip"}


def refs(tree):
    return {r["rid"]: r["data"] for r in tree["references"]["RefIds"] if r.get("data")}


def fields(tree, name):
    pair, = [(e, a) for e, a in nodes(tree) if a.get("name") == name]
    return pair


def mark(tree):
    root, = [e for e, _ in nodes(tree) if e["m_Parent"] == tree["m_VisualTree"]]
    check("fmet-match-page" in root["m_Classes"] and BACKDROP not in root["m_Classes"], "Match root")
    root["m_Classes"].append(BACKDROP)


def surfaces(items):
    obj = named(items, "AlwaysAppliedStyleSheet")
    sheet = obj.read_typetree()
    rules = sheet["m_Rules"]

    def properties(index, expected):
        rule = rules[index]
        selector, = rule["m_ComplexSelectors"]
        parts = [p["m_Value"] for s in selector["m_Selectors"] for p in s["m_Parts"]]
        check(parts == expected, "Unexpected style donor")
        return deepcopy(rule["m_Properties"])

    material, = properties(565, ["Card-frame"])
    handle, = material["m_Values"]
    check(handle["m_ValueType"] == 6 and
          sheet["assets"][handle["valueIndex"]]["m_PathID"] == named(items, "LinearTint").path_id,
          "Different frame material")
    reset, = properties(3027, ["material-reset"])
    solid, = properties(6289, ["fmet-background"])
    clear, = properties(26659, ["ReportBody", "fmet-report-frame"])
    check(reset["m_Id"] == material["m_Id"] == 0x10008 and
          reset["m_Values"] == [{"m_ValueType": 1, "valueIndex": 6}], "Material reset changed")
    for prop, alpha in [(solid, 1), (clear, 0)]:
        value, = prop["m_Values"]
        check(prop["m_Id"] == 0x70000 and value["m_ValueType"] == 4 and
              sheet["colors"][value["valueIndex"]]["a"] == alpha, "Backdrop color changed")

    def selector(groups):
        chain = []
        score = 1
        for relation, group in groups:
            parts = []
            for key in group:
                is_id = key.startswith("#")
                score += 100 if is_id else 10
                parts.append({"m_Value": key.lstrip("#"), "m_Type": 6 if is_id else 3})
            chain.append({"m_PreviousRelationship": relation, "m_Parts": parts})
        return {"m_Selectors": chain, "m_Specificity": score, "ruleIndex": len(rules)}

    # Only team selection receives a solid fill. In the map edition the
    # existing direct child carries fmet-trip-done once the map closes.
    page = "fmet-match-page"
    skip = [(0, ("ios-team-selection", page, BACKDROP))]
    dismissed = [(0, ("ios-team-selection", page)), (1, ("fmet-trip-done",))]
    rules.append({"m_ComplexSelectors": [selector(skip), selector(dismissed)],
                  "m_Properties": [solid], "line": -1})
    # Keep the stadium visible through report gaps and clear legacy frame tint.
    marked = [(0, (page, BACKDROP))]
    frame = [(2, ("#Card-frame", "fmet-report-frame"))]
    rules.append({"m_ComplexSelectors": [selector(marked + frame), selector(dismissed + frame)],
                  "m_Properties": [reset, clear], "line": -1})
    return [(obj, sheet)]


def links(item):
    if isinstance(item, dict):
        if set(item) == {"rid"}:
            if item["rid"] >= 0:
                yield item["rid"]
        else:
            for value in item.values():
                yield from links(value)
    elif isinstance(item, list):
        for value in item:
            yield from links(value)


def remove_trip(tree, name):
    # Drop only the trip overlay, header cover and their private setters.
    parent, first, second, last, main, other = TRIP[name]
    ref = refs(tree)
    children = ref[parent]["m_Children"]
    check(children[-2:] == [{"rid": first}, {"rid": second}], name + " roots")
    for rid, want in [(first, main), (second, other)]:
        node = ref[rid]
        check(node["m_Parent"]["rid"] == parent and
              ref[node["m_SerializedData"]["rid"]]["name"] == want, name + " branch")
    del children[-2:]
    keep = set()
    todo = list(links({k: v for k, v in tree.items() if k != "references"}))
    while todo:
        rid = todo.pop()
        if rid not in keep:
            keep.add(rid)
            todo.extend(links(ref[rid]))
    removed = set(ref) - keep
    check(removed == set(range(first, last + 1)), name + " unexpected references")
    tree["references"]["RefIds"] = [r for r in tree["references"]["RefIds"] if r["rid"] not in removed]
    if name == SELECT:
        aliases = {e.get("m_TemplateAlias") for e, _ in nodes(tree)}
        check(aliases - {None} == {"RevampTacticalPlanner"}, "Missing planner")
        tree["m_Usings"] = [u for u in tree["m_Usings"] if u["alias"] in aliases]


def trophies(items):
    club = named(items, CLUB)
    page = club.read_typetree()
    _, listing = fields(page, "FMETHonours")
    check(listing["RowTemplate"]["m_AssetGUID"] == "b9a4503ca8b908444bcf342a3ad4af44"
          and listing["RowParamName"] == "row", "Unexpected honours list")
    for key in ("pickingMode", "SetIgnorePickingMode"):
        check(listing[key] == listing[key + "_UxmlAttributeFlags"] == 1, "List hit testing")
        listing[key] = 0
    yield club, page

    row, card = named(items, ROW), named(items, CARD)
    compact, cabinet = row.read_typetree(), card.read_typetree()
    # Use the same localized string as the original FM honours history row.
    binding = fields(cabinet, "WinnerYears")[1]["TextBinding"]
    check(binding["m_kind"] == 1 and binding["m_direct"]["Path"]["m_path"] == YEARS, "Year binding")
    example = named(items, "PlayerSharpnessCell").read_typetree()
    use, = example["m_Usings"]
    check(use["alias"] == TIP and use["path"] == "c21ee7f2de573ca439f6d96122eb4ef5", "Tooltip alias")
    old = {r["rid"]: r for r in example["references"]["RefIds"]}
    # Both image and competition logo ignore picking. Anchor to their shared box.
    for obj, tree, name, uid in [(row, compact, "FMETTrophy", 750310407),
                                (card, cabinet, "FMETCabTrophyBox", 760310408)]:
        params, = [a["Parameters"] for e, a in nodes(tree) if e["m_FullTypeName"] == "SI.Bindable.BindingExpect"]
        check([(p["name"], p["type"]["id"]) for p in params] == [("row", 1850369140)], "Wrong scope")
        host, data = fields(tree, name)
        ref = refs(tree)
        parent, = [i for i, e in ref.items() if e is host]
        check(all(uid != e.get("m_Id") for e in ref.values()) and
              all(u["alias"] != TIP for u in tree["m_Usings"]), "Duplicate tooltip")
        tip, container, text = (deepcopy(old[i]) for i in (1006, 1009, 1010))
        node = tip["data"]
        override, = node["m_SerializedDataOverride"]
        check(node["m_TemplateAlias"] == TIP and node["m_Classes"] == ["absolute-position-fill-container"]
              and node["m_RuleIndex"] == -1 and not node["m_Children"]
              and node["m_SerializedData"]["rid"] == 1009 and override["m_SerializedData"]["rid"] == 1010
              and override["m_ElementIdsPath"] == [77313018] and text["data"]["TextBinding_UxmlAttributeFlags"],
              "Unexpected tooltip template")
        rid = max(ref) + 1
        tip["rid"], container["rid"], text["rid"] = rid, rid + 1, rid + 2
        node["m_Id"] = container["data"]["uxmlAssetId"] = uid
        node["m_Parent"] = {"rid": parent}
        node["m_SerializedData"] = {"rid": rid + 1}
        override["m_SerializedData"] = {"rid": rid + 2}
        text["data"]["TextBinding"] = deepcopy(binding)
        data.update(pickingMode=0, pickingMode_UxmlAttributeFlags=1)
        host["m_Children"].insert(0, {"rid": rid})
        tree["m_Usings"].append(deepcopy(use))
        tree["references"]["RefIds"].extend([tip, container, text])
        yield obj, tree


def edit_world(items, no_map):
    yield from trophies(items)
    if not no_map:
        return
    for name in TRIP:
        obj = named(items, name)
        tree = obj.read_typetree()
        remove_trip(tree, name)
        if name == SELECT:
            mark(tree)
        yield obj, tree


def edit_match(items):
    for name in REPORTS:
        obj = named(items, name)
        tree = obj.read_typetree()
        mark(tree)
        yield obj, tree


def build(source, output):
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and not output.is_relative_to(source), "Choose a new output directory")
    verify(source, "r7_5")
    with TemporaryDirectory(dir=output.parent) as tmp:
        staging = Path(tmp) / "release"
        shared = Path(tmp) / "common"
        copy_assets(source, shared)
        common = [rebuild(shared / PLATFORM / MATCH, edit_match), rebuild(shared / PLATFORM / STYLE, surfaces)]
        for version, filename in VERSIONS.items():
            root = staging / version
            copy_assets(shared, root)
            world = rebuild(root / PLATFORM / WORLD, lambda items: edit_world(items, version == "r7_6_no_map"))
            update_catalog(root, [*common, world])
            verify(root, version)
            catalog = (root / AA / "catalog.bin").read_bytes()
            check(unity_hash(catalog) == (root / AA / "catalog.hash").read_bytes(), "Catalog hash")
            for path in (root / PLATFORM).glob("*.bundle"):
                check(catalog.count(catalog_record(path)) == 1, "Catalog entry for " + path.name)
            write_package(staging / filename, {r["path"]: (root / r["path"]).read_bytes() for r in MANIFEST})
        staging.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
