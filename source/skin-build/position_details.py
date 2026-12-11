"""Open the player's native position and role selector from its overview card."""
from copy import deepcopy

from build_r7_2 import rule
from unity_bundle import check
from verify_r7_1 import named, nodes


FRAME = "fmet-position-details-popup"
WIDGET = "SI.Bindable.SIFloatingPopupWidget"


def edit_header(items):
    player = named(items, "PlayerAttributesLargeBlock")
    tree = player.read_typetree()
    refs = tree["references"]["RefIds"]
    by_id = {row["rid"]: row for row in refs}
    panel, = (r for r in refs if "fmet-p24b-pos" in r.get("data", {}).get("m_Classes", []))
    children = panel["data"]["m_Children"]
    title, arrow, body = [by_id[c["rid"]] for c in children]
    label = by_id[title["data"]["m_SerializedData"]["rid"]]["data"]
    check(label["text"] == "POSITIONAL ABILITIES" and label["pickingMode"] == 1,
          "Unexpected positional header")
    template, = [by_id[c["rid"]]["data"] for c in body["data"]["m_Children"]]
    alias = template["m_TemplateAlias"]
    check(alias == "role_selector-large", "Unexpected role selector")
    using, = (u for u in tree["m_Usings"] if u["alias"] == alias)

    # Reuse the game's floating-widget implementation. The label and chevron stay
    # together inside the trigger, sharing the same player context as the embedded selector.
    donor = named(items, "TacticalPlannerHeader").read_typetree()
    base, = (n for n, d in nodes(donor) if n["m_FullTypeName"] == WIDGET and d["name"] == "tweaks-button")
    data_row, = (r for r in donor["references"]["RefIds"] if r["rid"] == base["m_SerializedData"]["rid"])
    node_row = deepcopy(title)
    data_row = deepcopy(data_row)
    node_row["rid"] = max(by_id) + 1
    data_row["rid"] = node_row["rid"] + 1
    asset_id = max(r.get("data", {}).get("m_Id", 0) for r in refs) + 1
    check(asset_id < 2**31, "Element ID overflow")
    button = node_row["data"]
    button.update(m_FullTypeName=WIDGET, m_Id=asset_id, m_Children=children[:2],
                  m_Classes=["fmet-p24-headbtn", "sitext-hover-cursor"],
                  m_SerializedData={"rid": data_row["rid"]})
    data = data_row["data"]
    data.update(uxmlAssetId=asset_id, name="PositionDetailsButton", name_UxmlAttributeFlags=1,
                focusable=1, focusable_UxmlAttributeFlags=1, FloatingElementStyle=FRAME)
    data["ContentTemplate"]["m_AssetGUID"] = using["path"]
    check(data["ContentTemplate_UxmlAttributeFlags"] == data["FloatingElementStyle_UxmlAttributeFlags"] == 1,
          "Missing popup binding")
    children[:] = [{"rid": node_row["rid"]}, {"rid": body["rid"]}]
    for child in (title, arrow):
        child["data"]["m_Parent"] = {"rid": node_row["rid"]}
    arrow_data = by_id[arrow["data"]["m_SerializedData"]["rid"]]["data"]
    arrow_data.update(pickingMode=1, pickingMode_UxmlAttributeFlags=1)
    refs.extend([node_row, data_row])
    return [(player, tree)]


def popup_style(sheet):
    # Give the native floating layer its regular frame and a measured viewport.
    # Its own positioning, dismiss handling and list selection remain active.
    frame = rule(sheet, "floating-element")
    selector = deepcopy(frame["m_ComplexSelectors"][0])
    selector["m_Selectors"][0]["m_Parts"][0]["m_Value"] = FRAME
    frame["m_ComplexSelectors"].append(selector)
    sized = deepcopy(selector)
    sized["ruleIndex"] = len(sheet["m_Rules"])
    properties = []
    for key, unit, value in [(0x20021, 1, 410), (0x2000F, 1, 520),
                             (0x20017, 2, 95), (0x20016, 2, 95)]:
        dimension = {"unit": unit, "value": float(value)}
        if dimension not in sheet["dimensions"]:
            sheet["dimensions"].append(dimension)
        properties.append({"m_Id": key, "m_CustomName": "", "m_Line": -1, "m_Values": [
            {"m_ValueType": 3, "valueIndex": sheet["dimensions"].index(dimension)}]})
    sheet["m_Rules"].append({"m_ComplexSelectors": [sized], "m_Properties": properties, "line": -1})
