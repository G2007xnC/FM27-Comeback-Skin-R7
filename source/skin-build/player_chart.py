"""Flow player overview card titles and the DNA mode selector independently."""

from unity_bundle import check


DNA_RULE_COUNT = 6


def dna_style(sheet, *, apply=True):
    """Append or verify overview-only rules. No UXML/event edits."""
    rules = sheet["m_Rules"]

    def prop(key, kind, *indices):
        return {"m_Id": key, "m_CustomName": "", "m_Line": -1, "m_Values": [
            {"m_ValueType": kind, "valueIndex": index} for index in indices]}

    def number(key, *values):
        return prop(key, 2, *(sheet["floats"].index(float(v)) for v in values))

    def unit(key, value=0, kind=1):
        return prop(key, 3, sheet["dimensions"].index({"unit": kind, "value": float(value)}))

    def enum(key, value):
        return prop(key, 7, sheet["strings"].index(value))

    def rule(index, path, properties):
        selectors, specificity = [], 1
        for relation, name in path:
            parts = [{"m_Type": 3, "m_Value": cls} for cls in name.split(".")]
            selectors.append({"m_PreviousRelationship": relation, "m_Parts": parts})
            specificity += 10 * len(parts)
        return {"m_Properties": properties, "m_ComplexSelectors": [
            {"m_Selectors": selectors, "m_Specificity": specificity, "ruleIndex": index}], "line": -1}

    # Keep the title minimum and 26px chevron area plus a 4px text gap.
    # The old exact height and the parent button's nowrap clipped long titles.
    title = [(0, "fmet-p24b-panel"), (2, "fmet-p24-headbtn"), (2, "fmet-p24-head.fmet-p24-head")]
    dna = [(0, "fmet-p24b-dna"), (1, "fmet-p24-dnavars")]
    modes = dna + [(1, "fmet-p24-dnaswitch")]
    choice = modes + [(1, "row-direction-normal")]
    auto_height = prop(0x2000F, 1, 2)
    full_width_limit = unit(0x20017, 100, 2)
    text = [enum(0x10010, "normal"), unit(0x20019), full_width_limit]
    specs = [
        (title, [auto_height, *text, unit(0x2001B, 8), unit(0x2001C, 30)]),
        ([(0, "fmet-p24-personal"), *title[1:]], [auto_height, *text]),
        # Only the chart body fills the space left by the two flow rows.
        (dna + [(1, "fmet-p24b-body")],
         [unit(0x2000A), number(0x2000C, 1), number(0x2000D, 1), unit(0x20018), unit(0x20019)]),
        # The mode buttons already follow the body in the source tree. Undo
        # the absolute positioning and transform which covered the title.
        (modes, [enum(0x2001E, "relative"), unit(0x20020), unit(0x2001F),
                 number(0x50001, 1, 1), enum(0x20002, "center"), full_width_limit,
                 enum(0x2000E, "wrap"), enum(0x20010, "center"),
                 number(0x2000C, 0), number(0x2000D, 0)]),
        (choice, [auto_height, full_width_limit, number(0x2000D, 1)]),
        (choice + [(1, "sitext-hover-cursor")], [*text, number(0x2000D, 1)]),
    ]
    anchor = rule(0, title, [])["m_ComplexSelectors"][0]["m_Selectors"]
    existing = [i for i, r in enumerate(rules) if len(r["m_ComplexSelectors"]) == 1
                and r["m_ComplexSelectors"][0]["m_Selectors"] == anchor]
    if apply:
        check(not existing, "Duplicate player overview title layout")
        start = len(rules)
        rules.extend(rule(start + j, *spec) for j, spec in enumerate(specs))
    else:
        check(len(existing) == 1, "Expected exactly one player overview title layout")
        start = existing[0]
    check(len(specs) == DNA_RULE_COUNT and
          rules[start:start + DNA_RULE_COUNT] == [rule(start + j, *spec) for j, spec in enumerate(specs)],
          "Invalid player overview title or DNA layout")
    return start
