"""Check the R7.1 player and match views in compiled FM assets. Run with the R7 UnityPy dependencies."""
from pathlib import Path
import sys

from pipeline import PLATFORM, WORLD
from unity_bundle import objects

MATCH = "ui-visualtreeassets_assets_matchvisualtreeassetpreload.bundle"
GLOBAL = "ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle"
COMPACT_LABEL_GUID = "a5645e1771c2b1549b0dfcd072c95560"


def named(items, name):
    obj, = (obj for obj in items.values() if obj.peek_name() == name)
    return obj


def nodes(tree):
    refs = {row["rid"]: row["data"] for row in tree["references"]["RefIds"] if row.get("data")}
    return [(element, refs.get(element.get("m_SerializedData", {}).get("rid"), {}))
            for element in refs.values() if "m_Classes" in element]


def element(tree, key, value):
    node, = (node for node, data in nodes(tree) if data.get(key) == value)
    return node


def properties(node, sheet):
    if node["m_RuleIndex"] == -1:
        return {}
    return {p["m_Id"]: p["m_Values"] for p in sheet["m_Rules"][node["m_RuleIndex"]]["m_Properties"]}


def dna_settings(player, chart, world):
    template = named(world, "PlayerAttributesSpiderChart").read_typetree()
    native, = [n for n, _ in nodes(template) if "fmspiderchartlarge" in n["m_Classes"]]
    override, = [o for o in chart["m_SerializedDataOverride"]
                 if o["m_ElementIdsPath"] == [native["m_Id"]] and o["m_ElementId"] == native["m_Id"]]
    ref, = [r for r in player["references"]["RefIds"] if r["rid"] == override["m_SerializedData"]["rid"]]
    assert ref["type"]["class"] == "FMSpiderChart/UxmlSerializedData"
    return ref["data"]


def check_layout(root):
    _, world = objects(root / PLATFORM / WORLD)
    player = named(world, "PlayerAttributesLargeBlock").read_typetree()
    sheet = world[player["inlineSheet"]["m_PathID"]].read_typetree()
    table = element(player, "templateId", "AttributesTableTemplate")
    divider = element(player, "name", "layout-divider-solid-vertical-3")
    holder = element(player, "name", "AttributeSpiderChartExpanded")
    polygon = element(player, "name", "FMETP24DnaPolygonView")
    children = {child["rid"] for child in holder["m_Children"]}
    by_id = {r["rid"]: r.get("data", {}) for r in player["references"]["RefIds"]}
    chart, = (by_id[rid] for rid in children if by_id[rid].get("m_TemplateAlias") == "PlayerAttributesSpiderChart")
    settings = dna_settings(player, chart, world)
    compact = named(world, "SpiderChartColourGradedLabel_10px").read_typetree()
    checks = {
        "table uses the skin's shrinkable three-column layout":
            "fmet-p24-attrtable" in table["m_Classes"] and 0x20019 not in properties(table, sheet),
        "DNA frame has no layout-consuming divider":
            "hidden-item" in divider["m_Classes"] and "fmet-p24-attrtable" not in divider["m_Classes"],
        "DNA view fills the card's content area":
            {0x2001E, 0x20008, 0x20011, 0x2001F, 0x20020} <= properties(polygon, sheet).keys(),
        "native DNA template has a centered, bounded chart surface":
            {"column-direction-normal", "justify-content-center", "align-items-center"} <= set(holder["m_Classes"])
            and {0x20021, 0x20003, 0x20016} <= properties(chart, sheet).keys(),
        "DNA uses compact axis names and values with room beside the polygon":
            settings["LabelsTemplate"]["m_AssetGUID"] == COMPACT_LABEL_GUID
            and settings["SpiderChartRadiusPercentage"] == 20 and settings["LabelDistanceFromChart"] == 3
            and all(settings[k + "_UxmlAttributeFlags"] == 1 for k in
                    ("LabelsTemplate", "SpiderChartRadiusPercentage", "LabelDistanceFromChart"))
            and all("body-xs-strong" in element(compact, "name", k)["m_Classes"] for k in ("Label", "Value")),
    }
    _, match = objects(root / PLATFORM / MATCH)
    overview = named(match, "OverviewPrototype").read_typetree()
    wrapper, = [node for node, _ in nodes(overview)
                if {"width-100-percent", "base-template-grow"} <= set(node["m_Classes"])]
    footer = named(match, "MatchCommentary").read_typetree()
    checks["match tiles and squad strip use the native full-width root"] = (
        wrapper["m_Classes"] == ["base-template-grow", "width-100-percent"]
        and bool(element(overview, "templateId", "MatchCommentary"))
        and bool(element(footer, "templateId", "SquadOverview"))
    )
    _, common = objects(root / PLATFORM / GLOBAL)
    setting = b"display_non_player_attributes_as_numbers"
    checks["stock staff-number switch and its preferences checkbox are available"] = (
        setting in named(common, "AttributeBadgeNonPlayer").get_raw_data()
        and setting in named(common, "AudioVisualPreferencesBlock").get_raw_data()
        and b"Use numbers to display non-player attributes" in named(common, "AudioVisualPreferencesBlock").get_raw_data()
        and b"AttributeBadgeNonPlayer" in named(world, "NonPlayerAttributeCell").get_raw_data()
    )
    return checks


if __name__ == "__main__":
    result = check_layout(Path(sys.argv[1]))
    for label, passed in result.items():
        print(("PASS" if passed else "FAIL"), label)
    sys.exit(not all(result.values()))
