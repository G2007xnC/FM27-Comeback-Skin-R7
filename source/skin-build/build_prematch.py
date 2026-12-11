"""Build the R7.3.1 pre-match sidebar hotfix from the published R7.3 files."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from build_r7_1 import rebuild
from build_r7_2 import MATCH_SELECTORS, check_styles, rule
from package_r7_1 import write_package
from pipeline import AA, PLATFORM, STYLE, WORLD, MANIFEST, copy_assets, update_catalog, verify
from unity_bundle import catalog_record, check, sha, unity_hash
from verify_r7_1 import named, nodes


FLOW_CLASSES = ("fmet-match-page-p", "fmet-match-page-n")
LIVE = "fmet-pm-live"
SELECTION = "BindingRoot_FullScreenTeamSelection"
SIDEBAR = "FMETSideBar"
TACTICS = "fmet-prematch-tactics"


def property_value(sheet, key, *values):
    handles = []
    for kind, value in values:
        pool = {2: "floats", 3: "dimensions", 7: "strings"}.get(kind)
        index = sheet[pool].index(value) if pool else value
        handles.append({"m_ValueType": kind, "valueIndex": index})
    return {"m_Id": key, "m_CustomName": "", "m_Line": -1, "m_Values": handles}


def selector(*parts):
    return {"m_Parts": [{"m_Type": kind, "m_Value": name} for kind, name in parts],
            "m_PreviousRelationship": 0}


def append_rule(sheet, chains, props):
    rules = sheet["m_Rules"]
    selectors = []
    for chain in chains:
        for segment in chain[1:]:
            segment["m_PreviousRelationship"] = 2  # descendant
        weight = sum(100 if p["m_Type"] == 6 else 10 for seg in chain for p in seg["m_Parts"])
        selectors.append({"m_Specificity": 1 + weight, "m_Selectors": chain, "ruleIndex": len(rules)})
    rules.append({"m_ComplexSelectors": selectors, "m_Properties": props, "line": -1})


def edit_sheet(items):
    obj = named(items, "AlwaysAppliedStyleSheet")
    sheet = obj.read_typetree()
    check(not rule(sheet, *MATCH_SELECTORS)["m_Properties"], "Unexpected R7.3 match geometry")
    # R7.2 removed this compensation together with a separate in-match HUD override.
    # Restore it on the team-selection root and on the shared tactics root only
    # while the existing club/nation and continue-state guards are both active.
    def dim(value, unit=1):
        return 3, {"unit": unit, "value": value}
    def prop(key, *values):
        return property_value(sheet, key, *values)
    targets = [[selector((6, SELECTION))]]
    targets.extend([selector((3, TACTICS), (3, flag), (3, LIVE))] for flag in FLOW_CLASSES)
    geometry = [
        prop(0x20021, (1, 2)), prop(0x2000C, (2, 0.0)), prop(0x2000F, dim(88, 2)),
        prop(0x20013, dim(-210)), prop(0x20014, dim(12, 2)),
        prop(0x50003, dim(-28.639999389648438), dim(0)),
        prop(0x50002, (7, "left"), (7, "top")),
        prop(0x50001, (2, 1.1363600492477417), (2, 1.1363600492477417)),
    ]
    append_rule(sheet, targets, geometry)
    title = "TitleBarBindingRoot"
    def in_title(flag, child):
        return [selector((6, title), (3, flag), (3, LIVE)), selector((6, child))]
    append_rule(sheet, [in_title(flag, SIDEBAR) for flag in FLOW_CLASSES],
                [prop(0x20009, (1, 6))])
    append_rule(sheet, [in_title(flag, "SecondaryNavigationBar") for flag in FLOW_CLASSES],
                [prop(0x20013, dim(0))])
    return [(obj, sheet)]


def edit_title(items):
    obj = named(items, "OverviewTitleBar")
    title = obj.read_typetree()
    tactics = named(items, "TacticalPlannerRoot")
    donor = tactics.read_typetree()
    tactics_root, = [n for n,d in nodes(donor) if n["m_FullTypeName"] == "SI.Bindable.BindingRoot"
                     and d.get("name") == "root"]
    tactics_root["m_Classes"].append(TACTICS)
    selection = named(items, "FullScreenTeamSelection").read_typetree()
    check(any(d.get("name") == SELECTION and "fmet-match-page" in n["m_Classes"]
              for n, d in nodes(selection)), "Unexpected team selection root")
    check(any(d.get("name") == SIDEBAR for _, d in nodes(named(items, "PrimaryNavigationBar").read_typetree())),
          "Missing sidebar template")
    refs = title["references"]["RefIds"]
    root, = [row for row in refs if row.get("data", {}).get("m_FullTypeName") == "SI.Bindable.BindingRoot"]
    ids = {r["data"]["m_Id"] for r in refs if "m_Id" in r.get("data", {})}
    next_ref = max(r["rid"] for r in refs) + 1
    donor_refs = {r["rid"]: r for r in donor["references"]["RefIds"]}
    copied = []
    for row in donor_refs.values():
        node = row.get("data") or {}
        if node.get("m_FullTypeName") != "SI.Bindable.SIStyleSetter":
            continue
        binding = donor_refs[node["m_SerializedData"]["rid"]]
        data = binding["data"]
        args = bytes(data["BindFunction"]["m_inputs"]["m_variable"]["m_argumentBytes"])
        matches = [flag for flag in (*FLOW_CLASSES, LIVE) if flag.encode() in args]
        if not matches:
            continue
        elem, settings = deepcopy(row), deepcopy(binding)
        asset_id = max(ids) + 1
        check(asset_id < 2**31 and not node["m_Children"], "Unexpected style setter")
        ids.add(asset_id)
        elem["rid"], settings["rid"] = next_ref, next_ref + 1
        elem["data"].update(m_Parent={"rid": root["rid"]}, m_Id=asset_id,
                            m_SerializedData={"rid": settings["rid"]})
        settings["data"]["uxmlAssetId"] = asset_id
        root["data"]["m_Children"].append({"rid": elem["rid"]})
        refs.extend((elem, settings))
        next_ref += 2
        copied.extend(matches)
    check(sorted(copied) == sorted((*FLOW_CLASSES, LIVE)), "Unexpected match state bindings")
    resets = [d for _, d in nodes(title) if d.get("name") in ("FMETPreMatchOff", "FMETPreMatchOffN")]
    check(len(resets) == 2, "Missing match-state reset")
    for data in resets:
        check(data["DataLink"]["m_path"] == "game.IsDuringMatch" and not data["TriggerOnlyOnUpdate"]
              and data["TriggerOnlyOnUpdate_UxmlAttributeFlags"] == 1, "Unexpected match-state reset")
        # Returning to tactics remounts this title. Reset on an actual change of
        # match state, just like the existing date and opponent change triggers.
        data["TriggerOnlyOnUpdate"] = 1
    return [(obj, title), (tactics, donor)]


def build(source, output):
    verify(source, "r7_3")
    output.mkdir(exist_ok=False)
    with TemporaryDirectory(dir=output) as temp:
        skin = Path(temp) / "skin"
        copy_assets(source, skin)
        changes = [rebuild(skin / PLATFORM / name, edit)
                   for name, edit in [(WORLD, edit_title), (STYLE, edit_sheet)]]
        update_catalog(skin, changes)
        catalog = (skin / AA / "catalog.bin").read_bytes()
        check(unity_hash(catalog) == (skin / AA / "catalog.hash").read_bytes(), "Invalid catalog")
        for name in (STYLE, WORLD):
            check(catalog.count(catalog_record(skin / PLATFORM / name)) == 1, "Missing catalog entry")
        check_styles(skin)
        full = {row["path"]: (skin / row["path"]).read_bytes() for row in MANIFEST}
        changed = {row["path"]: full[row["path"]] for row in MANIFEST if sha(full[row["path"]]) != row["r7_3"]}
        expected = [AA / "catalog.bin", AA / "catalog.hash", PLATFORM / WORLD, PLATFORM / STYLE]
        check(set(changed) == {p.as_posix() for p in expected}, "Unexpected changed files")
        for suffix, entries in [("", full), ("-Update-from-R7.3", changed)]:
            write_package(output / ("FM27-Comeback-Skin-27.2.0-R7.3.1" + suffix + ".zip"), entries)
        (output / "SHA256SUMS").write_text(
            "".join(f"{sha(p.read_bytes())}  {p.name}\n" for p in sorted(output.glob("*.zip"))), encoding="utf-8")
        (output / "skin-files.json").write_text(json.dumps({p: sha(b) for p,b in full.items()}, indent=2) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
