"""Compare compiled R7.3 and R7.5 skins without loading both style trees at once."""
import argparse
import gc
from pathlib import Path

from pipeline import PLATFORM, STYLE, WORLD, verify
from page_layout import MATCH_MENUS, WORLD_MENUS, SELECT, STRING_CLASS, Tree, arguments, encoded
from player_report import REPORT_RULE_COUNT, edit_contract, report_layout
from template_bindings import edit_components, edit_sidebar
from tactics import SHAPE, edit_tactics, tactics_style
from player_chart import dna_style
from per90 import edit_p90, p90_style
from trip_text import trip_layout
from unity_bundle import check, objects, sha
from verify_r7_1 import GLOBAL, MATCH, named, nodes
from page_layout import report_guids, report_objects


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


def check_markers(t, name):
    found = []
    for rid in children(t, t.root):
        if t.data(rid).get("m_FullTypeName") != "SI.Bindable.SIStyleSetter":
            continue
        a = fields(t, rid)
        f = a.get("BindFunction", {})
        if f.get("m_target", {}).get("m_guid") != "d47d9f6bfe419344692270d5af16c5ef":
            continue
        path, yes, no, parent, child = [v for _, v in arguments(f)]
        if a["BindFunction_UxmlAttributeFlags"] and parent == b"\x01" and child == b"\0":
            found.append((path, yes, no))
    for path, yes, no in [("game.IsDuringMatch", "fmet-match-page", ""),
                          ("config.FMETPreMatch", "fmet-match-page-p", ""),
                          ("config.FMETPreMatchN", "fmet-match-page-n", "")]:
        check(found.count(tuple(map(encoded, (path, yes, no)))) == 1, f"Missing {path} binding in {name}")


def check_menus(old, new, names):
    for name in names:
        original = named(old, name).read_typetree()
        tree = Tree(original)
        tree.data(tree.root)["m_Classes"].append("fmet-match-page")
        check(original == named(new, name).read_typetree(), f"Match menu changed: {name}")


def check_world(before, after):
    guids = report_guids(before / PLATFORM)
    seen = set()
    old, new = compare_objects(before, after, MATCH, set(MATCH_MENUS))
    check_menus(old, new, MATCH_MENUS)
    already_live = {"OnThePitchSetPiecesTool", "OnThePitchPenaltiesTool",
                    "OnThePitchOppositionInstructionsTool", "PlayerReport"}
    for bundle, count in ((GLOBAL, 5), (WORLD, 207)):
        refs = report_objects(objects(before / PLATFORM / bundle)[1], guids)
        check(len(refs) == count and not seen.intersection(refs), "Report coverage changed")
        seen.update(refs)
        reports = {o.peek_name() for o in refs.values()}
        if bundle == WORLD:
            required = {SELECT, SHAPE, "PlayerAttributesLargeBlock", "PrimaryNavigationBar", "ClubInfoReportBlock",
                        "TacticalPlannerTeamInstructions", *WORLD_MENUS}
        else:
            reports.add("PastMatchTeamReport")
            required = {"report-player-banner-max"}
        old, new = compare_objects(before, after, bundle, required | (reports - already_live))
        if bundle == WORLD:
            check_menus(old, new, WORLD_MENUS)
            edits = edit_tactics(old) + edit_sidebar(old) + list(edit_components(old))
            edits += edit_p90(old)
        else:
            edits = edit_contract(old)
        for obj, expected in edits:
            check(expected == new[obj.path_id].read_typetree(), "Unexpected change to " + obj.peek_name())
        for name in sorted(reports):
            base = Tree(named(old, name).read_typetree())
            current = Tree(named(new, name).read_typetree())
            check_markers(current, name)
            root = current.data(current.root)
            previous = base.data(base.root)["m_Children"]
            check(root["m_Children"][:len(previous)] == previous, "Reordered report widgets")
            added = len(root["m_Children"]) - len(previous)
            root["m_Children"] = previous
            expected = {"SquadNumbersTool": 3, "PastMatchTeamReport": 4}.get(name, int(name not in already_live))
            check(current.rows[:len(base.rows)] == base.rows and
                  len(current.rows) == len(base.rows) + 2 * added and
                  added == expected, f"Unexpected changes in {name}")
        print(f"Checked {len(reports)} report roots in {bundle}")
    live = report_objects(objects(before / PLATFORM / MATCH)[1], guids)
    check({o.peek_name() for o in live.values()} == {"MatchTacticsRoot"} and
          seen.isdisjoint(live) and seen | live.keys() == guids, "Unclassified report route")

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
    for name in ("OverviewTitleBar", "TeamSelectionTitleBar", "TacticalPlannerRoot", "RevampTacticalPlanner"):
        check(named(old, name).get_raw_data() == named(new, name).get_raw_data(), f"Unexpected override of {name}")
    print("Verified report bindings, native selection and daily tactics")


def digest(value):
    return sha(repr(value).encode("utf8"))


def check_styles(before, after):
    name = "AlwaysAppliedStyleSheet"
    old, new = compare_objects(before, after, STYLE, {name})
    sheet = named(old, name).read_typetree()
    rules = sheet.pop("m_Rules")
    sizes = [len(r["m_ComplexSelectors"]) for r in rules]
    hashes = [digest(r) for r in rules]
    icons, = [i for i, r in enumerate(rules) if
              [p["m_Id"] for p in r["m_Properties"]] == [0x20021, 0x20013] and
              [p["m_Value"] for c in r["m_ComplexSelectors"] for s in c["m_Selectors"]
               for p in s["m_Parts"]] == ["fmet-icons-page", "fmet-icons-page"]]
    compact = rules[icons]
    dimensions = len(sheet["dimensions"])
    pools = digest(sheet)
    del rules, sheet, old
    gc.collect()
    sheet = named(new, name).read_typetree()
    start_extra = report_layout(sheet)
    prefix = start_extra + REPORT_RULE_COUNT
    expected = dict(sheet, m_Rules=sheet["m_Rules"][:prefix])
    tactics_style(expected)
    check(dna_style(sheet, apply=False) == dna_style(expected), "Player card style boundary")
    check(p90_style(sheet, apply=False) == p90_style(expected), "Per-90 style boundary")
    check(trip_layout(sheet) == trip_layout(expected, apply=True), "Matchday style boundary")
    check(sheet["m_Rules"][prefix:] == expected["m_Rules"][prefix:], "Unexpected adaptive styles")
    del expected
    del sheet["m_Rules"][start_extra:]
    rules = sheet.pop("m_Rules")
    del sheet["dimensions"][dimensions:]
    check(digest(sheet) == pools, "Existing style values changed")
    start = len(sizes)
    for i, r in enumerate(rules):
        selectors = r["m_ComplexSelectors"]
        if i == icons:
            expected = [
                {"m_Specificity": 21, "m_Selectors": [
                    {"m_Parts": [{"m_Value": "main-menu-layer-body", "m_Type": 3}], "m_PreviousRelationship": 0},
                    {"m_Parts": [{"m_Value": "fmet-icons-page", "m_Type": 3}], "m_PreviousRelationship": 2}
                ], "ruleIndex": i},
                {"m_Specificity": 121, "m_Selectors": [
                    {"m_Parts": [{"m_Value": "ReportBody", "m_Type": 6},
                                 {"m_Value": "main-card-report-body", "m_Type": 3}], "m_PreviousRelationship": 0},
                    {"m_Parts": [{"m_Value": "fmet-icons-page", "m_Type": 3}], "m_PreviousRelationship": 2}
                ], "ruleIndex": i},
            ]
            check(selectors == expected and dict(r, m_ComplexSelectors=compact["m_ComplexSelectors"]) == compact,
                  "Incorrect compact mode geometry or hosts")
            continue
        if start <= i < start + 2:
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
    reports = {("#ReportBody+main-card-report-body", "fmet-match-page" + suffix)
               for suffix in ("", "-m", "-p", "-n")}
    targets = [reports | {(menu, "fmet-match-page")}, reports]
    declarations = [
        {0x20021: [(1, 2)], 0x2000C: [(2, 0)], 0x2000F: [(3, (2, 88))],
         0x20013: [(3, (1, -210))], 0x20014: [(3, (2, 12))],
         0x50003: [(3, (1, -28.64)), (3, (1, 0))], 0x50002: [(7, "left"), (7, "top")],
         0x50001: [(2, 1.13636)] * 2, 0x20016: [(3, (2, 88))]},
        {0x70000: [(4, 3497)]}]
    check(sheet["colors"][3497]["a"] == 1, "Report background must be opaque")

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
            check([v["m_PreviousRelationship"] for v in chain] == [0] + [2] * (len(chain)-1)
                  and s["ruleIndex"] == i,
                  "Bad selector scope")
            score = 1 + sum(100 if p["m_Type"] == 6 else 10 for v in chain for p in v["m_Parts"])
            check(score == s["m_Specificity"], "Bad selector specificity")
            actual.add(tuple("+".join({6: "#", 3: ""}[p["m_Type"]] + p["m_Value"]
                                      for p in v["m_Parts"]) for v in chain))
        check(actual == paths, f"Incorrect pre-match selectors at {i}")
    print(f"Checked {start} original rules, compact mode and pre-match scopes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    verify(args.before, "r7_3")
    for bundle in (args.before / PLATFORM).glob("*.bundle"):
        if bundle.name not in (STYLE, WORLD, GLOBAL, MATCH):
            check(bundle.read_bytes() == (args.after / PLATFORM / bundle.name).read_bytes(),
                  f"Unrelated bundle changed: {bundle.name}")
    check_world(args.before, args.after)
    gc.collect()
    check_styles(args.before, args.after)
