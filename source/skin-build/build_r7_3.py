"""Build the Positional Abilities patch from a complete, verified R7.2 skin."""
import argparse
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from package_r7_1 import write_package

from build_r7_1 import rebuild
from position_details import edit_header, popup_style, FRAME
from build_r7_2 import check_styles, rule
from pipeline import AA, MANIFEST, PLATFORM, STYLE, WORLD, copy_assets, update_catalog, verify
from unity_bundle import catalog_record, check, unity_hash
from verify_r7_1 import named


CARD = (3, "fmet-p24b-pos")
BODY = (3, "fmet-p24b-body")
MAIN = (6, "main-frame")
PITCH = "data_display-positions-suitability-default-type-thematic-orientation-landscape-200px_container"
CHANGED = {PLATFORM / STYLE, PLATFORM / WORLD, AA / "catalog.bin", AA / "catalog.hash"}


def edit(items):
    asset = named(items, "AlwaysAppliedStyleSheet")
    sheet = asset.read_typetree()
    rules = sheet["m_Rules"]
    zero = sheet["dimensions"].index({"unit": 1, "value": 0.0})
    one = sheet["floats"].index(1.0)

    # Keep the pitch at its usual height until the table needs space.
    pitch = rule(sheet, "fmet-p24b-pos/" + PITCH)
    minimum, = (p for p in pitch["m_Properties"] if p["m_Id"] == 0x20018)
    handle, = minimum["m_Values"]
    check(handle["m_ValueType"] == 3 and
          sheet["dimensions"][handle["valueIndex"]] == {"unit": 1, "value": 180.0},
          "Unexpected positional pitch minimum")
    handle["valueIndex"] = zero
    pitch["m_Properties"].append({"m_Id": 0x2000D, "m_CustomName": "", "m_Line": -1,
                                  "m_Values": [{"m_ValueType": 2, "valueIndex": one}]})

    # At each flexible level the available height, rather than the full row count,
    # must determine the size passed to the table's own VirtualisedList/SIScrollView.
    paths = [
        [(1, BODY)],
        [(1, BODY), (1, (2, "TemplateContainer"))],
        [(1, BODY), (1, (2, "TemplateContainer")), (1, (2, "ComponentElement"))],
        [(2, MAIN), (1, (3, "width-100-percent"))],
    ]
    for name in ("roles-and-players-list-tables-frame",
                 "select-pos-text-roles-players-lists-switch-element",
                 "roles-list-comparison-players-list-switch-element",
                 "role-list-no-roles-text-switch-element", "role-list-table-frame", "RoleTable"):
        paths.append([(2, (6, name))])
    selectors = []
    for path in paths:
        chain = [(0, CARD), *path]
        selectors.append({
            "m_Specificity": 1 + sum({2: 1, 3: 10, 6: 100}[kind] for _, (kind, _) in chain),
            "m_Selectors": [{"m_Parts": [{"m_Value": name, "m_Type": kind}],
                             "m_PreviousRelationship": relation} for relation, (kind, name) in chain],
            "ruleIndex": len(rules),
        })
    rules.append({
        "m_ComplexSelectors": selectors, "line": -1,
        "m_Properties": [
            {"m_Id": key, "m_CustomName": "", "m_Line": -1,
             "m_Values": [{"m_ValueType": kind, "valueIndex": index}]}
            for key, kind, index in [(0x2000A, 3, zero), (0x2000C, 2, one),
                                     (0x2000D, 2, one), (0x20018, 3, zero)]
        ],
    })
    # Reserve space for the two tabs, table header and at least one full role.
    # The native pitch gives up height only when both its usual height and this
    # reservation cannot fit. The table keeps its original scrollbar and bindings.
    visibility = next(s for s in selectors if s["m_Selectors"][-1]["m_Parts"][0]["m_Value"] == "width-100-percent")
    reserve = {"unit": 1, "value": 120.0}
    if reserve not in sheet["dimensions"]:
        sheet["dimensions"].append(reserve)
    rules.append({"m_ComplexSelectors": [dict(visibility, ruleIndex=len(rules))], "line": -1,
                  "m_Properties": [{"m_Id": 0x20018, "m_CustomName": "", "m_Line": -1,
                                    "m_Values": [{"m_ValueType": 3, "valueIndex": sheet["dimensions"].index(reserve)}]}]})
    # The separate details window uses the same native role-table viewport.
    for added in rules[-2:]:
        for selector in list(added["m_ComplexSelectors"]):
            chain = selector["m_Selectors"]
            if chain[1]["m_Parts"][0]["m_Type"] == 6:
                clone = deepcopy(selector)
                clone["m_Selectors"][0]["m_Parts"][0]["m_Value"] = FRAME
                added["m_ComplexSelectors"].append(clone)
    popup_style(sheet)
    return [(asset, sheet)]


def build(source, output):
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and not output.is_relative_to(source), "Choose a new output directory")
    verify(source, "r7_2")
    with TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work) / "skin"
        copy_assets(source, stage)
        update_catalog(stage, [rebuild(stage / PLATFORM / STYLE, edit),
                               rebuild(stage / PLATFORM / WORLD, edit_header)])
        verify(stage, "r7_3")
        check_styles(stage)
        catalog = (stage / AA / "catalog.bin").read_bytes()
        check(catalog.count(catalog_record(stage / PLATFORM / STYLE)) == 1 and
              unity_hash(catalog) == (stage / AA / "catalog.hash").read_bytes(), "Invalid catalog")
        check(catalog.count(catalog_record(stage / PLATFORM / WORLD)) == 1, "Missing player bundle record")
        stage.rename(output)


def package(skin, output, patch):
    verify(skin, "r7_3")
    paths = {Path(row["path"]) for row in MANIFEST if not patch or row["r7_3"] != row["r7_2"]}
    check((paths == CHANGED) if patch else len(paths) == 14, "Unexpected package contents")
    write_package(output, {p.as_posix(): (skin / p).read_bytes() for p in paths})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    builder = commands.add_parser("build")
    builder.add_argument("source", type=Path)
    builder.add_argument("output", type=Path)
    packer = commands.add_parser("package")
    packer.add_argument("source", type=Path)
    packer.add_argument("output", type=Path)
    packer.add_argument("--patch", action="store_true")
    args = parser.parse_args()
    if args.command == "build":
        build(args.source, args.output)
    else:
        package(args.source, args.output, args.patch)
