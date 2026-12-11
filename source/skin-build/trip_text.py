"""Let matchday text fit its own containers without moving the map anchors."""
from unity_bundle import check


TRIP_RULE_COUNT = 5


def trip_layout(sheet, *, apply=False):
    """Append or verify a contiguous set of scoped matchday text rules."""
    rules = sheet["m_Rules"]

    def field(key, kind, value):
        index = value if kind == 1 else sheet[{2: "floats", 3: "dimensions", 7: "strings"}[kind]].index(value)
        return {"m_Id": key, "m_CustomName": "", "m_Line": -1,
                "m_Values": [{"m_ValueType": kind, "valueIndex": index}]}

    def selector(path, index):
        chain = []
        score = 1
        for name in path:
            is_id = name.startswith("#")
            score += 100 if is_id else 10
            chain.append({"m_PreviousRelationship": 2 if chain else 0,
                          "m_Parts": [{"m_Type": 6 if is_id else 3, "m_Value": name.lstrip("#")}]})
        return {"m_Selectors": chain, "m_Specificity": score, "ruleIndex": index}

    # The two captions are in flow. Their photos are absolute. Allocate the
    # measured height of each caption before sharing the remaining height.
    trip, cover, photos = "fmet-trip", "fmet-trip-cover", "fmet-trip-col"
    narrow = field(0x20019, 3, {"unit": 1, "value": 0})
    shrink = field(0x2000D, 2, 1.0)
    full = field(0x20017, 3, {"unit": 2, "value": 100})
    changes = [
        ([(photos, "fmet-trip-top"), (photos, "fmet-trip-bottom")],
         [field(0x2000A, 1, 2)]),
        ([(photos, "fmet-trip-capname")],
         [field(0x10010, 7, "normal"), narrow, full]),
        # The tags stay above or below a pin. Only the box inside a tag
        # needs a width limit. Enlarging the tag moves its centre.
        ([(trip, "fmet-trip-pinbox")], [full]),
        ([(trip, "#FMETTripTitleCity"), (trip, "fmet-trip-team"),
          (trip, "fmet-trip-pintext"), (cover, "fmet-trip-comp"), (cover, "#FMETTripDate")],
         [narrow, shrink, field(0x70010, 7, "hidden"), field(0x30001, 7, "ellipsis"),
          field(0x10010, 7, "nowrap")]),
        ([(trip, "#FMETTripTitle"), (trip, "fmet-trip-crestwrap"), (trip, "fmet-trip-vs"),
          (cover, "fmet-trip-crumb"), (cover, "#FMETTripKickoff")],
         [field(0x2000D, 2, 0.0)]),
    ]
    check(len(changes) == TRIP_RULE_COUNT, "Unexpected matchday rule count")
    anchor = selector(changes[0][0][0], 0)["m_Selectors"]
    found = [i for i, r in enumerate(rules) if r["m_ComplexSelectors"] and
             r["m_ComplexSelectors"][0]["m_Selectors"] == anchor]
    check(len(found) == (0 if apply else 1), "Unexpected matchday layout marker")
    start = len(rules) if apply else found[0]
    for i, (paths, props) in enumerate(changes, start):
        rule = {"m_ComplexSelectors": [selector(path, i) for path in paths],
                "m_Properties": props, "line": -1}
        if apply:
            rules.append(rule)
        else:
            check(rules[i] == rule, f"Unexpected matchday style {i}")
    return start
