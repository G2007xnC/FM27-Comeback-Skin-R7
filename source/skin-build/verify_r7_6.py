"""Verify both completed R7.6 archives against the published R7.5 skin."""
import argparse
from pathlib import Path
from zipfile import ZipFile

from build_r7_6 import (BACKDROP, CARD, CLUB, REPORTS, ROW, SELECT, TIP, TRIP, VERSIONS, YEARS,
                        fields, links, refs)
from pipeline import AA, MANIFEST, PLATFORM, STYLE, WORLD, verify
from unity_bundle import catalog_record, check, objects, sha, unity_hash
from verify_r7_1 import GLOBAL, MATCH, named, nodes
from verify_r7_5 import compare_objects


def read(items, name):
    return named(items, name).read_typetree()


def check_graph(tree):
    ref = refs(tree)
    check(len(ref) == sum(bool(r.get("data")) for r in tree["references"]["RefIds"]), "Duplicate rid")
    check(set(links(tree)) == set(ref), "Dangling reference")
    for i, e in ref.items():
        for c in e.get("m_Children", []):
            check(ref[c["rid"]]["m_Parent"]["rid"] == i, "Broken child link")
        rid = e.get("m_SerializedData", {}).get("rid", -1)
        if rid >= 0:
            check(ref[rid]["uxmlAssetId"] == e["m_Id"], "Element metadata mismatch")


def check_styles(source, result):
    key = "AlwaysAppliedStyleSheet"
    old, new = compare_objects(source, result, STYLE, {key})
    sheet = read(new, key)
    rules = sheet["m_Rules"]
    extra = rules[-2:]
    del rules[-2:]
    check(sheet == read(old, key), "Existing styles or map rules changed")
    selection = ("ios-team-selection", "fmet-match-page")
    dismissed = [(0, selection), (1, ("fmet-trip-done",))]
    frame = [(2, ("#Card-frame", "fmet-report-frame"))]
    expected = [
        [(31, [(0, (*selection, BACKDROP))]), (31, dismissed)],
        [(131, [(0, ("fmet-match-page", BACKDROP))] + frame), (141, dismissed + frame)],
    ]
    for i, rule in enumerate(extra):
        for selector, (score, path) in zip(rule["m_ComplexSelectors"], expected[i], strict=True):
            check(selector["ruleIndex"] == len(rules) + i and selector["m_Specificity"] == score,
                  "Rule order or specificity")
            for part, (relation, keys) in zip(selector["m_Selectors"], path, strict=True):
                check(part["m_PreviousRelationship"] == relation and
                      [(p["m_Value"], p["m_Type"]) for p in part["m_Parts"]] ==
                      [(key.lstrip("#"), 6 if key.startswith("#") else 3) for key in keys],
                      "Unexpected selector scope")
        props = {p["m_Id"]: p["m_Values"] for p in rule["m_Properties"]}
        check(set(props) == ({0x70000, 0x10008} if i else {0x70000}), "Unexpected frame properties")
        color, = props[0x70000]
        rgba = sheet["colors"][color["valueIndex"]]
        check(color["m_ValueType"] == 4 and tuple(round(rgba[k] * 255) for k in "rgba") ==
              [(27, 27, 27, 255), (0, 0, 0, 0)][i], "Backdrop alpha or RGB")
        if i:
            check(props[0x10008] == [{"m_ValueType": 1, "valueIndex": 6}], "Active tint")
    print("PASS existing stylesheet preserved,", len(rules), "rules plus scoped background and material reset")


def unmark(tree):
    root, = [e for e, _ in nodes(tree) if e["m_Parent"] == tree["m_VisualTree"]]
    check(root["m_Classes"].pop() == BACKDROP and "fmet-match-page" in root["m_Classes"], "Root marker")


def check_tips(original, current, shared):
    text, _ = fields(read(shared, TIP), "description")
    native = fields(read(original, CARD), "WinnerYears")[1]["TextBinding"]
    check(text["m_Id"] == 77313018 and native["m_direct"]["Path"]["m_path"] == YEARS, "Year data")
    page = read(current, CLUB)
    _, listing = fields(page, "FMETHonours")
    for name in ("pickingMode", "SetIgnorePickingMode"):
        check(listing[name] == 0 and listing[name + "_UxmlAttributeFlags"] == 1, "Picking disabled")
        listing[name] = 1
    check(page == read(original, CLUB), "Club list or scrolling changed")
    shelves = fields(read(current, "ClubHistoryHonoursBlock"), "FMETCabShelves")[1]
    check(shelves["ItemParamName"] == "row" and shelves["ItemTemplate"]["m_AssetGUID"] ==
          "31ffa54435a873f41ac1574b92fc89a8" and not shelves["pickingMode"], "Cabinet row scope")
    for name, box in [(ROW, "FMETTrophy"), (CARD, "FMETCabTrophyBox")]:
        tree = read(current, name)
        check_graph(tree)
        ref = refs(tree)
        host, data = fields(tree, box)
        check(data["pickingMode"] == 0 and data["pickingMode_UxmlAttributeFlags"] == 1, box)
        data["pickingMode_UxmlAttributeFlags"] = 0
        tip = ref[host["m_Children"].pop(0)["rid"]]
        slot, logo = [ref[r["rid"]] for r in host["m_Children"]]
        image = ref[slot["m_Children"][0]["rid"]]
        for e in [slot, image, logo]:
            attrs = ref[e["m_SerializedData"]["rid"]]
            check(attrs["pickingMode"] == attrs["pickingMode_UxmlAttributeFlags"] == 1, "Obscured tooltip")
        check(tree["m_Usings"].pop()["alias"] == tip["m_TemplateAlias"] == TIP, "Tooltip alias")
        check(tip["m_Classes"] == ["absolute-position-fill-container"], "Tooltip area")
        override, = tip["m_SerializedDataOverride"]
        desc = ref[override["m_SerializedData"]["rid"]]
        check(override["m_ElementIdsPath"] == [text["m_Id"]] and desc["TextBinding"] == native
              and desc["TextBinding_UxmlAttributeFlags"] == 1 and desc["text"] == desc["DebugDisplay"] == "",
              "Tooltip binding or placeholder")
        del tree["references"]["RefIds"][-3:]
        check(tree == read(original, name), "Unexpected trophy row change")


def check_release(source, release):
    verify(source, "r7_5")
    common = objects(source / PLATFORM / GLOBAL)[1]
    for name in ("FigmaBaseToolTemplate", "FigmaBaseToolMultiGridTemplate"):
        frame, data = fields(read(common, name), "Card-frame")
        check("fmet-report-frame" in frame["m_Classes"] and not data["Binding"]["m_kind"], name)
    check_styles(source, release / "r7_6")
    for version, archive in VERSIONS.items():
        root = release / version
        verify(root, version)
        with ZipFile(release / archive) as z:
            check(z.namelist() == sorted(r["path"] for r in MANIFEST) and z.testzip() is None
                  and all(z.read(k) == (root / k).read_bytes() for k in z.namelist()), "Archive contents")
        expected = (source / AA / "catalog.bin").read_bytes()
        for bundle in [WORLD, STYLE, MATCH]:
            old = catalog_record(source / PLATFORM / bundle)
            new = catalog_record(root / PLATFORM / bundle)
            check(expected.count(old) == 1, "Catalog source")
            expected = expected.replace(old, new)
        check((root / AA / "catalog.bin").read_bytes() == expected and
              (root / AA / "catalog.hash").read_bytes() == unity_hash(expected), "Catalog updates")
        changed = {Path(r["path"]) for r in MANIFEST if r["r7_5"] != r[version]}
        check(changed == {AA / "catalog.bin", AA / "catalog.hash", PLATFORM / WORLD, PLATFORM / STYLE,
                          PLATFORM / MATCH}, "Changed files")
        old, new = compare_objects(source, root, MATCH, set(REPORTS))
        for name in REPORTS:
            tree = read(new, name)
            unmark(tree)
            check(tree == read(old, name), "Unexpected match change " + name)
        skip = version == "r7_6_no_map"
        old, new = compare_objects(source, root, WORLD, {CLUB, ROW, CARD} | (set(TRIP) if skip else set()))
        check_tips(old, new, common)
        for name in TRIP:
            before, after = read(old, name), read(new, name)
            check_graph(after)
            if skip and name == SELECT:
                unmark(after)
            if skip:
                raw = named(new, name).get_raw_data()
                check(not any(tag in raw for tag in (b"FMETTrip", b"FMETMap", b"fmet-trip", b"R74Venue")), name)
                parent, first, _, last, _, _ = TRIP[name]
                del refs(before)[parent]["m_Children"][-2:]
                rows = before["references"]["RefIds"]
                rows[:] = [r for r in rows if not first <= r["rid"] <= last]
                if name == SELECT:
                    before["m_Usings"] = [u for u in before["m_Usings"] if u["alias"] == "RevampTacticalPlanner"]
            check(after == before, "Unexpected change to selection or navigation " + name)
        print("PASS", version, "14 files, catalog, report backgrounds, both trophy tooltips, map state",
              sha((release / archive).read_bytes()))
    check({Path(r["path"]) for r in MANIFEST if r["r7_6"] != r["r7_6_no_map"]} ==
          {PLATFORM / WORLD, AA / "catalog.bin", AA / "catalog.hash"}, "Variant mismatch")
    compare_objects(release / "r7_6", release / "r7_6_no_map", WORLD, set(TRIP))
    print("PASS variants differ only in three trip templates and their catalogs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    check_release(args.source, args.release)
