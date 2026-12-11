"""Restore the player overview report's vertical flow without changing shared tiles."""

from unity_bundle import check
from verify_r7_1 import named, nodes


REPORT_RULE_COUNT = 4


def edit_contract(items):
    """The contract now shares a smaller bio column with the other player details."""
    obj = named(items, "report-player-banner-max")
    tree = obj.read_typetree()
    sheet = items[tree["inlineSheet"]["m_PathID"]].read_typetree()
    parts = nodes(tree)
    parent, = [e for e, _ in parts if "fmet-p24-b-contract" in e["m_Classes"]]
    child, = parent["m_Children"]
    frame = next(row["data"] for row in tree["references"]["RefIds"] if row["rid"] == child["rid"])
    index = frame["m_RuleIndex"]
    check(index >= 0 and sum(e["m_RuleIndex"] == index for e, _ in parts) == 1, "Shared contract style")
    width, = sheet["m_Rules"][index]["m_Properties"]
    value, = width["m_Values"]
    check(width["m_Id"] == 0x20019 and value["m_ValueType"] == 3 and
          sheet["dimensions"][value["valueIndex"]] == {"unit": 1, "value": 220},
          "Unexpected contract width")
    frame["m_RuleIndex"] = -1
    frame["m_Classes"].append("align-self-stretch-class")
    return [(obj, tree)]


def report_layout(sheet, *, apply=False):
    """Append scoped rules once, or check their exact serialized definitions."""
    rules = sheet["m_Rules"]
    card = "fmet-p24b-rep"
    body = "fmet-p24b-body"
    scroll = "fmet-p24-repscroll"
    column = "player-attributes-info-column"
    traits = "#PlayerTraitsFrameList"

    def field(key, kind, index):
        return {"m_Id": key, "m_CustomName": "", "m_Line": -1,
                "m_Values": [{"m_ValueType": kind, "valueIndex": index}]}

    def number(key, value):
        return field(key, 2, sheet["floats"].index(float(value)))

    def dimension(key, value, unit=1):
        return field(key, 3, sheet["dimensions"].index({"unit": unit, "value": float(value)}))

    def expected(index, paths, fields):
        selectors = []
        for path in paths:
            parts, score = [], 1
            for relation, name in [(0, card), *path]:
                by_id = name.startswith("#")
                score += 100 if by_id else 10
                parts.append({"m_PreviousRelationship": relation, "m_Parts": [
                    {"m_Type": 6 if by_id else 3, "m_Value": name.lstrip("#")}]})
            selectors.append({"m_Selectors": parts, "m_Specificity": score, "ruleIndex": index})
        return {"m_Properties": fields, "m_ComplexSelectors": selectors, "line": -1}

    # A basis of zero is appropriate for the available viewport, but not its
    # children. Only the outer scroll view should depend on the panel height.
    viewport = [(1, body), (1, scroll)]
    sizes = [dimension(0x2000A, 0), number(0x2000C, 1), number(0x2000D, 1),
             dimension(0x20018, 0), dimension(0x20019, 0)]
    # Match only this scroll view's content, not the nested traits list or bans
    # table. A minimum leaves long content free to exceed the visible viewport.
    content = viewport + [(1, "unity-scroll-view__content-and-vertical-scroll-container"),
                          (1, "unity-scroll-view__content-viewport"),
                          (1, "unity-scroll-view__content-container")]
    # The stock information column was horizontal. Its 312px width basis acts
    # as a height inside the skin's vertical report scroll. Give the column and
    # the variable traits section their intrinsic bases and any available space.
    info = [(2, scroll), (2, column)]
    chain = info + [(1, traits)]
    flexible = [info, chain, chain + [(1, "flex-basis-0")]]
    flexible.extend(chain + [(2, "#" + name)] for name in
                    ("PlayerTraitsFrame", "PlayerTraitsVisibleSwitch", "PlayerTraitsSwitch", "PlayerTraitsList"))
    natural = [field(0x2000A, 1, 2), number(0x2000D, 0), dimension(0x20019, 0)]
    specs = [
        ([viewport[:1], viewport], sizes),
        ([content], [dimension(0x20018, 100, 2), number(0x2000D, 0)]),
        (flexible, natural + [number(0x2000C, 1)]),
        ([info + [(1, "#PlayerReportBansBlock")]], natural + [number(0x2000C, 0)]),
    ]
    candidates = []
    for i, rule in enumerate(rules):
        if len(rule["m_ComplexSelectors"]) != 2:
            continue
        first = rule["m_ComplexSelectors"][0]["m_Selectors"]
        if len(first) != 2:
            continue
        if [p["m_Value"] for part in first for p in part["m_Parts"]] == [card, body]:
            candidates.append(i)
    if apply:
        check(not candidates, "Report layout is already present")
        start = len(rules)
        rules.extend(expected(start + j, *spec) for j, spec in enumerate(specs))
    else:
        check(len(candidates) == 1, "Expected one player report layout")
        start = candidates[0]
    check(len(specs) == REPORT_RULE_COUNT and
          rules[start:start + REPORT_RULE_COUNT] == [expected(start + j, *spec) for j, spec in enumerate(specs)],
          "Invalid report layout, selector boundaries or style values")
    return start
