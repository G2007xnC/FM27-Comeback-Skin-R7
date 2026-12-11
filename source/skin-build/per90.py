"""Player overview per-90 plot viewport. Does not edit the DNA polygon."""

from copy import deepcopy
from math import ceil

from unity_bundle import check
from verify_r7_1 import named


P90_CLASS = "r75-p90-scroll"
P90_RULE_COUNT = 18


def p90_tree(tree, *, apply=False):
    """Wrap the existing plot and note, INSIDE their original SIVisible."""
    rows = tree["references"]["RefIds"]
    refs = {r["rid"]: r for r in rows}

    def data(rid):
        return refs.get(rid, {}).get("data", {})

    def fields(rid):
        return data(data(rid)["m_SerializedData"]["rid"])

    def element(name):
        found = [i for i in refs if "m_Classes" in data(i) and fields(i).get("name") == name]
        check(len(found) == 1, "Ambiguous " + name)
        return found[0]

    view = element("FMETP24DnaPizzaView")
    inner = [element("FMETPizza"), element("FMETPizzaNote")]
    donor = element("FMETP24ReportScroll")
    check(data(view)["m_FullTypeName"] == "SI.Bindable.SIVisible" and
          data(donor)["m_FullTypeName"] == "SI.UI.SIScrollView" and
          data(donor)["m_RuleIndex"] == -1 and not fields(donor)["bindings"],
          "Unexpected per-90 or scroll template")
    if apply:
        check(data(view)["m_Children"] == [{"rid": i} for i in inner] and
              all(data(i)["m_Parent"] == {"rid": view} for i in inner),
              "Existing per-90 viewport or unexpected content")
        rid = max(refs) + 1
        uid = 750000000 + rid
        check(not any(data(i).get("m_Id") == uid for i in refs), "Duplicate per-90 element ID")
        asset = deepcopy(refs[donor])
        meta = deepcopy(refs[data(donor)["m_SerializedData"]["rid"]])
        asset["rid"], meta["rid"] = rid, rid + 1
        asset["data"].update(m_Id=uid, m_Parent={"rid": view}, m_Children=data(view)["m_Children"],
                             m_Classes=[P90_CLASS], m_SerializedData={"rid": rid + 1})
        meta["data"].update(uxmlAssetId=uid, name="R75P90Viewport", name_UxmlAttributeFlags=1,
                            mode=2, mode_UxmlAttributeFlags=1, pickingMode=0,
                            horizontalScrollerVisibility=0, verticalScrollerVisibility=0,
                            horizontalScrollerVisibility_UxmlAttributeFlags=1,
                            verticalScrollerVisibility_UxmlAttributeFlags=1)
        rows.extend((asset, meta))
        refs.update({rid: asset, rid + 1: meta})
        data(view)["m_Children"] = [{"rid": rid}]
        for i in inner:
            data(i)["m_Parent"] = {"rid": rid}
    rid = element("R75P90Viewport")
    check(data(view)["m_Children"] == [{"rid": rid}] and
          data(rid)["m_Parent"] == {"rid": view} and data(rid)["m_Classes"] == [P90_CLASS] and
          data(rid)["m_Children"] == [{"rid": i} for i in inner] and
          all(data(i)["m_Parent"] == {"rid": rid} for i in inner) and
          fields(rid)["mode"] == 2 and fields(rid)["mode_UxmlAttributeFlags"] == 1 and
          fields(rid)["horizontalScrollerVisibility"] == fields(rid)["verticalScrollerVisibility"] == 0,
          "Broken per-90 viewport")
    return rid


def edit_p90(items):
    obj = named(items, "PlayerAttributesLargeBlock")
    tree = obj.read_typetree()
    p90_tree(tree, apply=True)
    return [(obj, tree)]


def p90_style(sheet, *, apply=True):
    """Keep original plot assets, slice scales and values. Reserve label gutters."""
    rules = sheet["m_Rules"]

    def prop(key, kind, *indices):
        return {"m_Id": key, "m_CustomName": "", "m_Line": -1, "m_Values": [
            {"m_ValueType": kind, "valueIndex": index} for index in indices]}

    def number(key, value):
        return prop(key, 2, sheet["floats"].index(float(value)))

    def unit(key, value=0, kind=1):
        token = {"unit": kind, "value": float(value)}
        if token not in sheet["dimensions"]:
            check(apply, "Missing per-90 style value")
            sheet["dimensions"].append(token)
        return prop(key, 3, sheet["dimensions"].index(token))

    def enum(key, value):
        return prop(key, 7, sheet["strings"].index(value))

    def rule(index, paths, properties):
        selectors = []
        for path in paths:
            parts = [{"m_PreviousRelationship": rel, "m_Parts": [{"m_Type": 3, "m_Value": name}]}
                     for rel, name in path]
            selectors.append({"m_Selectors": parts, "m_Specificity": 1 + 10 * len(parts), "ruleIndex": index})
        return {"m_Properties": properties, "m_ComplexSelectors": selectors, "line": -1}

    viewport = [(0, "fmet-p24b-dna"), (2, P90_CLASS)]
    content = viewport + [(1, "unity-scroll-view__content-and-vertical-scroll-container"),
                          (1, "unity-scroll-view__content-viewport"),
                          (1, "unity-scroll-view__content-container")]
    plot = viewport + [(2, "fmet-pz")]
    label = plot + [(1, "fmet-pz-label")]
    pivot = sheet["dimensions"].index({"unit": 2, "value": -50.0})
    # Gutter widths are offsets outside the original 160px radial canvas.
    # The scroll view and note always use their own natural layout sizes.
    def measure(target, key):
        rule, = [r for r in rules if len(r["m_ComplexSelectors"]) == 1 and
                 [p["m_Value"] for part in r["m_ComplexSelectors"][0]["m_Selectors"]
                  for p in part["m_Parts"]] == target]
        handle, = [p["m_Values"][0] for p in rule["m_Properties"] if p["m_Id"] == key]
        return sheet["dimensions"][handle["valueIndex"]]["value"]

    # Derive the sector centres from the actual artwork and label dimensions.
    # The text can grow independently. Its two lines plus a value measure just
    # over 49 logical units in the largest font setting of the desktop game.
    radius = measure(["fmet-pz", "fmet-pz"], 0x20021) / 2
    column = measure(["fmet-pz-label"], 0x20021) + 2
    row = 2 * ceil((measure(["fmet-pz-name"] * 2, 0x10001) * 2 +
                    measure(["fmet-pz-val"] * 2, 0x10001)) * 1.2 * 1.285 / 2 + 1)
    specs = [
        ([viewport], [unit(0x2000A), number(0x2000C, 1), number(0x2000D, 1), unit(0x20018), unit(0x20019)]),
        ([content], [unit(0x20018, 100, 2), unit(0x20019, 100, 2), number(0x2000D, 0),
                     enum(0x2000B, "column"), enum(0x20001, "center"), enum(0x20010, "center")]),
        ([plot], [enum(0x2001E, "relative"), unit(0x20011), unit(0x20020), number(0x2000D, 0),
                  enum(0x20002, "center"), unit(0x20013, column), unit(0x20014, column),
                  unit(0x20015, row), unit(0x20012, row)]),
        ([viewport + [(2, "fmet-pz-note")]], [enum(0x2001E, "relative"), unit(0x20008),
                                               enum(0x20002, "center"), number(0x2000D, 0)]),
        ([label], [prop(0x2000F, 1, 2), prop(0x50003, 3, pivot, pivot)]),
        ([label + [(1, name)] for name in ("fmet-pz-name", "fmet-pz-val")],
         [number(0x2000D, 0), unit(0x20017, 100, 2)]),
    ]
    # Centre each label on its sector. Keep a gap between adjacent two-line
    # headings plus values at 120% without changing the 12 underlying slices.
    for axis, offsets, pairs in [
        (0x20011, (column / 2, 1.5 * column, radius + column / 2),
         ((0, 5), (1, 4), (2, 3), (6, 11), (7, 10), (8, 9))),
        (0x20020, (-radius - row / 2, -1.5 * row, -row / 2),
         ((0, 11), (1, 10), (2, 9), (5, 6), (4, 7), (3, 8))),
    ]:
        for delta, indexes in zip((*offsets, *(-v for v in offsets)), pairs, strict=True):
            specs.append(([plot + [(1, f"fmet-pz-l{i}")] for i in indexes],
                          [unit(axis, radius + delta)]))
    anchor = rule(0, [viewport], [])["m_ComplexSelectors"][0]["m_Selectors"]
    existing = [i for i, r in enumerate(rules) if len(r["m_ComplexSelectors"]) == 1
                and r["m_ComplexSelectors"][0]["m_Selectors"] == anchor]
    if apply:
        check(not existing, "Duplicate per-90 layout")
        start = len(rules)
        rules.extend(rule(start + j, *spec) for j, spec in enumerate(specs))
    else:
        check(len(existing) == 1, "Expected one per-90 layout")
        start = existing[0]
    check(len(specs) == P90_RULE_COUNT and
          rules[start:start + P90_RULE_COUNT] == [rule(start + j, *spec) for j, spec in enumerate(specs)],
          "Invalid per-90 layout")
    return start
