"""Compare compiled R7.3 and R7.4 skins without loading both style trees at once."""
import argparse
import gc
from pathlib import Path
import struct

from pipeline import PLATFORM, STYLE, WORLD, verify
from pre_match import COMPARE, NAV, PLANNER, SELECT, STRING_CLASS, SWITCH, Tree, arguments, encoded
from unity_bundle import check, objects, sha
from verify_r7_1 import named, nodes


def compare_objects(before, after, bundle, required, optional=()):
    old, new = (objects(p / PLATFORM / bundle)[1] for p in (before, after))
    check(old.keys() == new.keys(), f"Object IDs changed in {bundle}")
    changes = []
    for key, obj in old.items():
        if obj.get_raw_data() != new[key].get_raw_data():
            name = obj.peek_name()
            check(name == new[key].peek_name(), f"Renamed {name}")
            changes.append(name)
    check(len(changes) == len(set(changes)) and required <= set(changes) <= required | set(optional),
          f"Unexpected changes in {bundle}: {changes}")
    return old, new


def children(t, rid):
    ids = [c["rid"] for c in t.data(rid)["m_Children"]]
    check(all(t.data(i)["m_Parent"]["rid"] == rid for i in ids), "Broken parent pointer")
    return ids


def fields(t, rid):
    e = t.data(rid)
    a = t.data(e["m_SerializedData"]["rid"])
    check(a["uxmlAssetId"] == e["m_Id"], "Bad UXML element reference")
    return a


def check_world(before, after):
    old, new = compare_objects(before, after, WORLD, {PLANNER, NAV, SELECT})
    pre = named(old, SELECT).read_typetree()
    context, = [a["ValueProperties"] for _, a in nodes(pre) if a.get("name") == "BindingRoot_" + SELECT]
    check(any(v["m_name"] == "isprematchflow" and v["m_scopeValue"]["m_serializedData"] == "Bool|1|"
              for v in context), "Missing team selection context")
    current = Tree(named(new, SELECT).read_typetree())
    base = Tree(pre)
    if current.rows != base.rows:
        zoom, = [k for k, row in base.by_id.items() if row.get("data", {}).get("name") == "FMETMapZoom"]
        root, = [k for k, row in base.by_id.items()
                 if row.get("data", {}).get("m_SerializedData", {}).get("rid") == zoom]
        centre, = children(base, root)
        parent = root
        for side, path in (("h", "Fixture.Stadium.Name"), ("a", "Fixture.AwayTeam.Stadium.Name")):
            parent, = children(current, parent)
            check(current.data(parent)["m_Classes"] == ["fmet-tf", "r74-venue-" + side]
                  and fields(current, parent)["pickingMode"] == 1, "Unexpected map wrapper")
            binding = fields(current, parent)["BindFunction"]
            check(binding["m_target"]["m_guid"] == STRING_CLASS and
                  [v for _, v in arguments(binding)] == [encoded(path), b"\0", b"\0"], "Bad venue binding")
        check(children(current, parent) == [centre], "Disconnected map")
        current.data(root)["m_Children"] = base.data(root)["m_Children"]
        current.data(centre)["m_Parent"] = base.data(centre)["m_Parent"]
        check(current.rows[:len(base.rows)] == base.rows and len(current.rows) == len(base.rows) + 4,
              "Unexpected changes to team selection")

    def integer(n):
        return struct.pack("<i", n)

    state = encoded("continue.State")
    for name in (NAV, PLANNER):
        base = Tree(named(old, name).read_typetree())
        t = Tree(named(new, name).read_typetree())
        root = children(t, t.root)
        markers = {}
        for rid in root:
            a = fields(t, rid)
            f = a.get("BindFunction", {})
            if f.get("m_target", {}).get("m_guid") == COMPARE:
                path, op, value, style, off, child, parent = [v for _, v in arguments(f)]
                check(a["BindFunction_UxmlAttributeFlags"] and
                      (op, off, child, parent) == (integer(2), encoded(""), b"\x00", b"\x01"),
                      "Invalid style comparison")
                markers[style] = path, value
        expected = {encoded("fmet-pm-live"): (state, integer(4)), encoded("r74-submit"): (state, integer(24))}
        if name == NAV:
            expected[encoded("r74-tactics-tab")] = encoded("gameworldsubtabsandbookmarks.PrimaryTab"), integer(2)
        check(markers == expected, f"Incorrect state guards in {name}")
        original = children(base, base.root)
        if name == PLANNER:
            check("r74-planner" in t.data(t.root)["m_Classes"], "Missing planner scope")
            rid = root[0]
            for value in (4, 24):
                a = fields(t, rid)
                f = a["Binding"]["m_visualFunction"]
                check(a["Binding_UxmlAttributeFlags"] and a["Binding"]["m_kind"] == 2 and
                      not a["AlwaysInstantiate"] and not a["InvertDirectBinding"] and
                      f["m_target"]["m_guid"] == SWITCH and
                      [v for _, v in arguments(f)] == [integer(2), integer(value), state], "Bad switch")
                # BindIntComparisonToSwitch sends false to index 0 and true to index 1.
                rid, selected = children(t, rid)
                scope = fields(t, selected)
                body, = children(t, selected)
                check(scope["ValueVariables_UxmlAttributeFlags"] and scope["ValueVariables"] == context
                      and fields(t, body)["templateId"] == "RevampTacticalPlanner", "Bad selection path")
            check(rid == original[0] and fields(t, rid)["templateId"] == "RevampTacticalPlanner",
                  "Daily tactics must keep the original planner")
            t.data(rid)["m_Parent"] = base.data(rid)["m_Parent"]
            t.data(t.root)["m_Classes"].remove("r74-planner")
            root[0] = rid
        check(root[:len(original)] == original, f"Unexpected child order in {name}")
        t.data(t.root)["m_Children"] = base.data(base.root)["m_Children"]
        check(t.rows[:len(base.rows)] == base.rows, f"Existing nodes changed in {name}")
    print("Verified world objects, state guards, team selection and daily tactics")


def digest(value):
    return sha(repr(value).encode("utf8"))


def check_styles(before, after):
    name = "AlwaysAppliedStyleSheet"
    old, new = compare_objects(before, after, STYLE, {name})
    sheet = named(old, name).read_typetree()
    rules = sheet.pop("m_Rules")
    sizes = [len(r["m_ComplexSelectors"]) for r in rules]
    hashes = [digest(r) for r in rules]
    dimensions = len(sheet["dimensions"])
    pools = digest(sheet)
    del rules, sheet, old
    gc.collect()
    sheet = named(new, name).read_typetree()
    rules = sheet.pop("m_Rules")
    del sheet["dimensions"][dimensions:]
    check(digest(sheet) == pools, "Existing style values changed")
    start = len(sizes)
    for i, r in enumerate(rules):
        selectors = r["m_ComplexSelectors"]
        if start <= i < start + 3:
            continue
        count = sizes[i] if i < start else 0
        for selector in selectors[count:]:
            target = selector["m_Selectors"][-1]["m_Parts"][-1]
            check(target["m_Type"] == 3 and target["m_Value"] in
                  ("fmet-cp", "fmet-hcp", "fmet-acp", "fmet-nh") and selector["ruleIndex"] == i,
                  f"Unexpected city selector at rule {i}")
        if i < start:
            del selectors[count:]
            check(digest(r) == hashes[i], f"Changed existing style rule {i}")
        else:
            check(selectors and {p["m_Id"] for p in r["m_Properties"]} == {0x50003, 0x20009},
                  f"Unexpected new map rule {i}")
    menu = "main-menu-layer-body"
    states = ("fmet-pm-live", "r74-submit")
    geometry = {(menu, "ios-team-selection+fmet-match-page")}
    geometry.update((menu, "r74-planner+" + s) for s in states)
    geometry.update((p, "fmet-match-page-" + side + "+fmet-pm-live")
                    for p in (menu, "#ReportBody+main-card-report-body") for side in ("p", "n"))
    nav = ["main-navigation-overview-container+r74-tactics-tab+" + s for s in states]
    targets = [geometry, {(n, "#FMETSideBar") for n in nav}, {(n, "#SecondaryNavigationBar") for n in nav}]
    declarations = [
        {0x20021: [(1, 2)], 0x2000C: [(2, 0)], 0x2000F: [(3, (2, 88))],
         0x20013: [(3, (1, -210))], 0x20014: [(3, (2, 12))],
         0x50003: [(3, (1, -28.64)), (3, (1, 0))], 0x50002: [(7, "left"), (7, "top")],
         0x50001: [(2, 1.13636)] * 2},
        {0x20009: [(1, 6)]}, {0x20013: [(3, (1, 0))]}]

    def resolve(handle):
        kind, index = handle["m_ValueType"], handle["valueIndex"]
        if kind == 3:
            dim = sheet["dimensions"][index]
            return kind, (dim["unit"], round(dim["value"], 5))
        if kind == 2:
            return kind, round(sheet["floats"][index], 5)
        return kind, sheet["strings"][index] if kind == 7 else index

    for i, paths in enumerate(targets, start):
        props = rules[i]["m_Properties"]
        values = {p["m_Id"]: list(map(resolve, p["m_Values"])) for p in props}
        check(len(props) == len(values) and values == declarations[i - start], f"Bad declarations at {i}")
        actual = set()
        for s in rules[i]["m_ComplexSelectors"]:
            chain = s["m_Selectors"]
            check([v["m_PreviousRelationship"] for v in chain] == [0, 2] and s["ruleIndex"] == i,
                  "Bad selector scope")
            score = 1 + sum(100 if p["m_Type"] == 6 else 10 for v in chain for p in v["m_Parts"])
            check(score == s["m_Specificity"], "Bad selector specificity")
            actual.add(tuple("+".join({6: "#", 3: ""}[p["m_Type"]] + p["m_Value"]
                                      for p in v["m_Parts"]) for v in chain))
        check(actual == paths, f"Incorrect pre-match selectors at {i}")
    print(f"Preserved all {start} original style rules and verified pre-match scopes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    verify(args.before, "r7_3")
    for bundle in (args.before / PLATFORM).glob("*.bundle"):
        if bundle.name not in (STYLE, WORLD):
            check(bundle.read_bytes() == (args.after / PLATFORM / bundle.name).read_bytes(),
                  f"Unrelated bundle changed: {bundle.name}")
    check_world(args.before, args.after)
    gc.collect()
    check_styles(args.before, args.after)
