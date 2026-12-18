"""Offline release checks for both previously repaired pages and the packaged files."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from build_27_2_1 import DIALOG, EDITIONS, compare_objects, verify
PREFIX = "FM27-Comeback-Skin-27.2.1-R7.6.2"
from build_r7_6 import TRIP
from build_r7_2 import match_geometry, player_header, rule
from build_r7_3 import FRAME, PITCH
from pipeline import AA, MANIFEST, PLATFORM, STYLE, WORLD
from unity_bundle import catalog_record, check, objects, sha, unity_hash
from verify_r7_1 import check_layout, named, nodes

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "history"))
import career_row
import footer


def game_files(root):
    catalog = (root / AA / "catalog.bin").read_bytes()
    check(unity_hash(catalog) == (root / AA / "catalog.hash").read_bytes(), "Catalog hash")
    for row in MANIFEST:
        path = root / row["path"]
        if path.suffix == ".bundle":
            check(catalog.count(catalog_record(path)) == 1, "Catalog record for " + path.name)
    check(career_row.append_catalog(career_row.remove_catalog(catalog)) == catalog, "Career row preload")
    world = objects(root / PLATFORM / WORLD)[1]
    bundle, = [o.read_typetree() for o in world.values() if o.type.name == "AssetBundle"]
    ids = {v["asset"]["m_PathID"] for k, v in bundle["m_Container"] if k == career_row.ROW_KEY.decode()}
    check(ids == {career_row.ROW_ID, career_row.STYLE_ID} and
          world[career_row.ROW_ID].read_typetree()["inlineSheet"]["m_PathID"] == career_row.STYLE_ID,
          "Missing career row or stylesheet")
    stadium = named(world, "ClubInfoReportBlock").read_typetree()
    box, = [e for e, a in nodes(stadium) if "fmet-c24-stadium" in e["m_Classes"]]
    check("width-50-percent" not in box["m_Classes"] and len(box["m_Children"]) == 2, "Stadium width")
    player = named(world, "PlayerAttributesLargeBlock").read_typetree()
    target, = [u["path"] for u in player["m_Usings"] if u["alias"] == "role_selector-large"]
    buttons = [a for e, a in nodes(player) if a.get("name") == "PositionDetailsButton"]
    check(len(buttons) == 1 and buttons[0]["ContentTemplate"]["m_AssetGUID"] == target
          and buttons[0]["FloatingElementStyle"] == FRAME and buttons[0]["focusable"], "Position details")
    for label, ok in check_layout(root).items():
        check(ok, label)


def styles(root):
    sheet = named(objects(root / PLATFORM / STYLE)[1], "AlwaysAppliedStyleSheet").read_typetree()
    rules = sheet["m_Rules"]
    expected = {key: list(sheet[key]) for key in ("floats", "strings", "dimensions")}
    expected["m_Rules"] = []
    footer.append_rules(expected)
    for entry in expected["m_Rules"]:
        selector, = entry["m_ComplexSelectors"]
        index, = [i for i, r in enumerate(rules)
                  if r["m_ComplexSelectors"] == [dict(selector, ruleIndex=i)]]
        check(rules[index]["m_Properties"] == entry["m_Properties"], "Main menu footer")
    for key, alpha in (("ReportBody/Panel", 1), ("ReportBody/fmet-report-frame", 0)):
        field, = rule(sheet, key)["m_Properties"]
        handle, = field["m_Values"]
        check(field["m_Id"] == 0x70000 and handle["m_ValueType"] == 4 and
              sheet["colors"][handle["valueIndex"]]["a"] == alpha, "Report background")
    player_header(sheet)
    match_geometry(sheet)

    def geometry(r):
        result = {}
        for prop in r["m_Properties"]:
            if prop["m_Id"] not in (0x2000D, 0x2000F, 0x20016, 0x20017, 0x20018, 0x20021):
                continue
            h, = prop["m_Values"]
            result[prop["m_Id"]] = sheet[{2: "floats", 3: "dimensions"}[h["m_ValueType"]]][h["valueIndex"]]
        return result

    pitch = geometry(rule(sheet, "fmet-p24b-pos/" + PITCH))
    check(pitch[0x20018] == {"unit": 1, "value": 0} and pitch[0x2000D] == 1, "Role list clipping")
    area = "main-frame/width-100-percent"
    roles = geometry(rule(sheet, "fmet-p24b-pos/" + area, FRAME + "/" + area))
    check(roles[0x20018] == {"unit": 1, "value": 120}, "Role list reserved height")
    popup = geometry(rule(sheet, FRAME))
    for prop, unit, value in [(0x20021, 1, 410), (0x2000F, 1, 520), (0x20017, 2, 95), (0x20016, 2, 95)]:
        check(popup[prop] == {"unit": unit, "value": value}, "Role details viewport")


def packages(folder):
    expected = json.loads((HERE.parent / "rebuild/expected.json").read_bytes())
    setup = folder / (PREFIX + "-Setup-EN.zip")
    check(sha(setup.read_bytes()) == expected["release_zip_sha256"], "Installer ZIP")
    with ZipFile(setup) as archive:
        check(archive.namelist() == ["ComebackSkinSetup.exe"] and
              sha(archive.read("ComebackSkinSetup.exe")) == expected["installer_sha256"], "Installer")
    for key, suffix in EDITIONS.items():
        verify(folder / key, "r7_6_2" if key == "r7_6" else "r7_6_2_no_map")
        with ZipFile(folder / (PREFIX + suffix)) as archive:
            check(archive.namelist() == sorted(r["path"] for r in MANIFEST) and
                  all(archive.read(name) == (folder / key / name).read_bytes()
                      for name in archive.namelist()), "Manual ZIP")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="published R7.6 skin")
    parser.add_argument("release", type=Path, help="R7.6.2 build output including the published installer ZIP")
    args = parser.parse_args()
    packages(args.release)
    verify(args.baseline, "r7_6")
    compare_objects(args.baseline, args.release / "r7_6", WORLD, {DIALOG})
    compare_objects(args.release / "r7_6", args.release / "r7_6_no_map", WORLD, set(TRIP))
    for key in EDITIONS:
        root = args.release / key
        game_files(root)
        styles(root)
        subprocess.run([sys.executable, HERE / "verify_navigation.py", root], check=True)
    print("Release files and offline checks passed. In-game verification is separate.")
