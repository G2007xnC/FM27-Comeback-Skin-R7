"""Size the shared desktop tactics planner without changing its views or controls."""
import struct

from page_layout import BOOL_CLASS
from pre_match import arguments, configure, encoded
from unity_bundle import check
from verify_r7_1 import named, nodes

SHAPE = "TacticalPlannerTeamShape"
PITCH = "PitchesWidthStyleSetter"
TABLE = "TacticalPlannerTeamShapeTableTemplate"
COMPARE = "140747f179a528b4b9e2447e9eb7122f"


def edit_tactics(items):
    """Return one WORLD edit. Keep the two table instances and persistence keys intact."""
    obj = named(items, SHAPE)
    tree = obj.read_typetree()
    parts = nodes(tree)
    p, width = next((e, a) for e, a in parts if a.get("name") == PITCH)
    check([a.get("name") for e, a in parts if e.get("m_TemplateAlias") == TABLE] ==
          ["OutsideMatchExpanded", "InMatchExpanded"], "Unexpected daily/in-match planners")
    # The original setter adds fmc-left-content in mode 3 (two pitches).
    # Only give a name to the previously empty single-pitch branch.
    mode = width["BindFunction"]
    check([v for _, v in arguments(mode)] == [encoded("mode"), struct.pack("<i", 2),
          struct.pack("<i", 3), encoded("fmc-left-content"), encoded(""), b"\0", b"\0"],
          "Unexpected tactics pitch mode")
    configure(mode, COMPARE, ("mode", 2, 3, "fmc-left-content", "r75-single", False, False))
    states = {}
    for e, a in parts:
        if a.get("name") == "FMETClassSetter" and e["m_Parent"] == p["m_Parent"]:
            f = a["BindFunction"]
            states[arguments(f)[0][1]] = f
    collapse = states[encoded("collapsed")]
    large = states[encoded("app.GridBreakpointIsLarge")]
    for f, token in [(collapse, "fmet-tp-collapsed"), (large, "fmet-bp-large")]:
        check([v for _, v in arguments(f)][1:] == [encoded(token), encoded(""), b"\1", b"\0"],
              "Unexpected tactics layout setter")
    configure(collapse, BOOL_CLASS, ("collapsed", "fmet-tp-collapsed", "r75-open", True, False))
    # Let the sibling of the pitch share the row without taking its intrinsic
    # minimum width from a wide saved view. The table retains horizontal scrolling.
    host, = [e for e, _ in parts if e["m_Parent"] == p["m_Parent"] and
             e["m_FullTypeName"] == "SI.Bindable.BindingSetter"]
    host["m_Classes"].append("r75-roster-host")
    return [(obj, tree)]


def tactics_style(sheet):
    """Append scoped rules. Reuse the existing style pools and selector grammar."""
    rules = sheet["m_Rules"]

    def prop(key, kind, index):
        return {"m_Id": key, "m_CustomName": "", "m_Line": -1,
                "m_Values": [{"m_ValueType": kind, "valueIndex": index}]}

    def px0(key):
        return prop(key, 3, sheet["dimensions"].index({"unit": 1, "value": 0.0}))

    def percent(key, n):
        return prop(key, 3, sheet["dimensions"].index({"unit": 2, "value": float(n)}))

    def stretch(key):
        return prop(key, 7, sheet["strings"].index("stretch"))

    def add(paths, *declarations):
        cs = []
        for path in paths:
            chain = []
            score = 1
            for group in path.split():
                parts = []
                for name in group.split("+"):
                    is_id = name.startswith("#")
                    score += 100 if is_id else 10
                    parts.append({"m_Type": 6 if is_id else 3, "m_Value": name.lstrip("#")})
                chain.append({"m_PreviousRelationship": 2 if chain else 0, "m_Parts": parts})
            cs.append({"m_Selectors": chain, "m_Specificity": score, "ruleIndex": len(rules)})
        rules.append({"m_Properties": list(declarations), "m_ComplexSelectors": cs, "line": -1})

    # Keep compact and double pitches, small breakpoints, awards and Best XI
    # screens on their native geometry. At large breakpoints the original 452 x
    # 660 pitch occupied less than half of the available height on a 16:10 screen.
    pitch = "fmet-bp-large+r75-open #PitchesWidthStyleSetter+r75-single"
    # Use the height available to pitch + controls + bench. Width percentages
    # alone make short, ultrawide boards wider than they are tall. Keep the
    # game's single-pitch bench as the intrinsic width on short screens.
    bench, = [r for r in rules if len(r["m_ComplexSelectors"]) == 1 and
              [p["m_Value"] for step in r["m_ComplexSelectors"][0]["m_Selectors"]
               for p in step["m_Parts"]] == ["tactics-subs-block-single-pitch"]]
    native_width, = [p["m_Values"][0] for p in bench["m_Properties"] if p["m_Id"] == 0x20021]
    # A portrait window must still have room for the player list beside it.
    add([pitch], percent(0x20018, 100), percent(0x20016, 100), percent(0x20017, 50),
        prop(0x20003, 2, sheet["floats"].index(struct.unpack("<f", struct.pack("<f", 0.54))[0])),
        prop(0x20019, native_width["m_ValueType"], native_width["valueIndex"]),
        prop(0x2000D, 2, sheet["floats"].index(1.0)))
    add([pitch + " tactics-subs-block-single-pitch"], prop(0x20021, 1, 2), stretch(0x20002))
    add([pitch + " tactics-collapsable-pitch-container",
         pitch + " tactics-collapsable-pitch-container-with-darker-header"], stretch(0x20002))
    add([pitch + " #collapse-switch base-template-grow+align-items-center+justify-content-center"],
        stretch(0x20001))
    add([pitch + " tactics-collapsable-pitch-expanded"],
        prop(0x20021, 1, 2), prop(0x20017, 1, 6), prop(0x20016, 1, 6), stretch(0x20002))

    # The table's top toolbar and bottom rules already fill their parent.
    # Stretch just the streamed viewport and header, keeping the existing
    # right margin, column widths, native resize-to-fit and both scroll axes.
    host = "r75-roster-host"
    table = host + " #MatchStateTables #Table+tactics-visualiser-table"
    # Give the list the remaining width, including in a double-pitch view.
    add([host], px0(0x2000A), px0(0x20019))
    add([table], stretch(0x20001), stretch(0x20002))
    add([table + " streamed-table__header-scrollView"], stretch(0x20002))
    add([table + " virtualised-list__view"], stretch(0x20001), percent(0x20019, 100))
