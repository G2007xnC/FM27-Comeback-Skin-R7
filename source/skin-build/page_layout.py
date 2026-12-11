"""Match the native page layer and header when laying out full-screen views."""
from copy import deepcopy
from pre_match import SELECT, STRING_CLASS, Tree as BaseTree, arguments, configure, encoded

from build_r7_2 import MATCH_SELECTORS, player_header, rule
from unity_bundle import check, objects
from verify_r7_1 import named, nodes

BOOL_CLASS = "d47d9f6bfe419344692270d5af16c5ef"
WORLD_MENUS = ("PostMatchNewsPanel", "SelectPenaltyTakersBeforeShootoutCard")
MATCH_MENUS = ("TeamTalkPanel", "AwayTeamInfoMatchDataView_Phone",
               "AroundTheWorldMatchData_Iphone", "DugoutMatchDataView_Iphone",
               "MatchDataMatchDataView_Phone", "MatchInfoMatchDataView_Phone")


class Tree(BaseTree):
    def __init__(self, tree):
        self.rows = tree["references"]["RefIds"]
        self.by_id = {r["rid"]: r for r in self.rows}
        self.ids = {r.get("data", {}).get("m_Id") for r in self.rows}
        # Set pieces and other component-based pages have no BindingRoot node.
        root, = self.data(tree["m_VisualTree"]["rid"])["m_Children"]
        self.root = root["rid"]
        check(self.data(self.root)["m_Parent"] == tree["m_VisualTree"], "Invalid visual root")


def report_guids(platform):
    """Deduplicate the game's report routes, including shortcuts and submenus."""
    _, panels = objects(platform / "ui-panelids_assets_all.bundle")
    result = set()
    for obj in panels.values():
        if obj.type.name != "MonoBehaviour":
            continue
        panel = obj.read_typetree().get("m_panelDescription")
        if panel and panel["layer"]["Name"] == "ReportBody":
            result.add(panel["uxml"]["m_AssetGUID"])
    check(len(result) == 213, "Unexpected 27.2.0 report routes")
    return result


def report_objects(items, guids):
    bundle, = [o for o in items.values() if o.type.name == "AssetBundle"]
    refs = bundle.read_typetree()["m_Container"]
    return {guid: items[row["asset"]["m_PathID"]] for guid, row in refs
            if guid in guids and items[row["asset"]["m_PathID"]].peek_name() != "inlineStyle"}


def mark_match_menus(items, names):
    """Mark menu roots belonging to the match flow, including team talks."""
    for name in names:
        obj = named(items, name)
        report = obj.read_typetree()
        tree = Tree(report)
        classes = tree.data(tree.root)["m_Classes"]
        check("fmet-match-page" not in classes, "Duplicate full-screen marker")
        classes.append("fmet-match-page")
        yield obj, report


def edit_reports(items, guids, expected, history=False):
    # DefaultDashboardHeaderSettings pairs the selection body with the
    # selection header. That header sets the club/nation flags; the normal
    # header clears them. A live match can reuse reports without either header.
    reports = report_objects(items, guids)
    check(len(reports) == expected, "Incomplete report coverage")
    source = next(iter(reports.values())).read_typetree()
    donor, = [e for e, a in nodes(source) if a.get("name") == "FMETClassSetter" and
              encoded("config.FMETIconsOnly") in bytes(a["BindFunction"]["m_inputs"]["m_variable"]["m_argumentBytes"])]
    changes = []
    pages = list(reports.values())
    # This shared report is registered in ui-match, outside ui-panelids.
    if history:
        pages.append(named(items, "PastMatchTeamReport"))
    for obj in pages:
        report = obj.read_typetree()
        tree = Tree(report)
        size = len(tree.rows)

        def bind(path, yes, no):
            _, args = tree.pair(source, donor, tree.root)
            args["name"] = yes or no
            configure(args["BindFunction"], BOOL_CLASS, (path, yes, no, True, False))

        if obj.peek_name() == "PastMatchTeamReport":
            bind("config.FMETIconsOnly", "fmet-icons-page", "")
        if obj.peek_name() in ("SquadNumbersTool", "PastMatchTeamReport"):
            bind("config.FMETPreMatch", "fmet-match-page-p", "")
            bind("config.FMETPreMatchN", "fmet-match-page-n", "")
        # The three pitch tools and player report already have this live
        # binding, plus a separate match.IsManaging binding. Reuse both.
        if not any(a.get("BindFunction", {}).get("m_target", {}).get("m_guid") == BOOL_CLASS and
                   [v for _, v in arguments(a["BindFunction"])] ==
                   [encoded("game.IsDuringMatch"), encoded("fmet-match-page"), encoded(""), b"\1", b"\0"]
                   for e, a in nodes(report) if e["m_Parent"]["rid"] == tree.root and
                   e["m_FullTypeName"] == "SI.Bindable.SIStyleSetter" and a.get("BindFunction_UxmlAttributeFlags")):
            bind("game.IsDuringMatch", "fmet-match-page", "")
        if len(tree.rows) != size:
            changes.append((obj, report))
    return changes


def edit_world(items):
    # ContinueManagerModule opens FullScreenTeamSelection directly. A pending
    # team submission can coexist with an entirely ordinary tactics visit.
    pre = named(items, SELECT).read_typetree()
    context, = [a["ValueProperties"] for _, a in nodes(pre) if a.get("name") == "BindingRoot_" + SELECT]
    check(any(v["m_name"] == "isprematchflow" and v["m_scopeValue"]["m_serializedData"] == "Bool|1|"
              for v in context), "Missing pre-match context")
    # Attach the venue names to two independent ancestors of all map pins.
    # Both layers use the map's existing absolute, full-size, non-picking style.
    # An absent stadium name simply leaves the normal city selectors in effect.
    map_tree = Tree(pre)
    zoom, = [e for e, a in nodes(pre) if a.get("name") == "FMETMapZoom"]
    parent, = [key for key in map_tree.by_id if map_tree.by_id[key].get("data") is zoom]
    centre, = zoom["m_Children"]
    check("fmet-tm-c" in map_tree.data(centre["rid"])["m_Classes"], "Unexpected map centre")
    zoom["m_Children"] = []
    for side, path in (("h", "Fixture.Stadium.Name"), ("a", "Fixture.AwayTeam.Stadium.Name")):
        parent, a = map_tree.pair(pre, zoom, parent)
        map_tree.data(parent)["m_Classes"] = ["fmet-tf", "r74-venue-" + side]
        a["name"] = "R74Venue" + side.upper()
        check(a["pickingMode"] == 1, "Map layer must ignore clicks")
        configure(a["BindFunction"], STRING_CLASS, (path, False, False))
    map_tree.data(parent)["m_Children"].append(centre)
    map_tree.data(centre["rid"])["m_Parent"] = {"rid": parent}
    return [(named(items, SELECT), pre)]


def scoped_style(sheet):
    player_header(sheet)
    check(not rule(sheet, *MATCH_SELECTORS)["m_Properties"], "Unexpected universal match layout")
    rules = sheet["m_Rules"]

    def make_selectors(paths, index):
        selectors = []
        for path in paths:
            parts, score = [], 1
            for compound in path:
                tokens = []
                for key in compound.split("+"):
                    is_id = key.startswith("#")
                    score += 100 if is_id else 10
                    tokens.append({"m_Value": key.lstrip("#"), "m_Type": 6 if is_id else 3})
                parts.append({"m_Parts": tokens, "m_PreviousRelationship": 2 if parts else 0})
            selectors.append({"m_Selectors": parts, "m_Specificity": score, "ruleIndex": index})
        return selectors

    def add(paths, fields):
        rules.append({"m_Properties": fields, "m_ComplexSelectors": make_selectors(paths, len(rules)), "line": -1})

    def prop(key, kind, *values):
        handles = []
        for v in values:
            idx = v if kind == 1 else sheet[{2: "floats", 3: "dimensions", 7: "strings"}[kind]].index(v)
            handles.append({"m_ValueType": kind, "valueIndex": idx})
        return {"m_Id": key, "m_CustomName": "", "m_Line": -1, "m_Values": handles}

    def px(n):
        return {"unit": 1, "value": n}

    def percent(n):
        return {"unit": 2, "value": n}

    # MenuBody and ReportBody reserve a sidebar even when a match header
    # replaces navigation. MenuBodyMatch, Menu and CardBody have no gutter.
    menu = "main-menu-layer-body"
    report = "#ReportBody+main-card-report-body"
    # A shared template can also open in a layer with no sidebar. Only
    # reclaim space on the two layers which actually reserve that space.
    icon_index, = [i for i, r in enumerate(rules) if
                   [p["m_Id"] for p in r["m_Properties"]] == [0x20021, 0x20013] and
                   [[p["m_Value"] for s in c["m_Selectors"] for p in s["m_Parts"]]
                    for c in r["m_ComplexSelectors"]] == [["fmet-icons-page"] * 2]]
    icons = rules[icon_index]
    check(icons["m_Properties"][1]["m_Values"] == prop(0x20013, 3, px(-175))["m_Values"],
          "Unexpected compact sidebar width")
    icons["m_ComplexSelectors"] = make_selectors([(layer, "fmet-icons-page") for layer in (menu, report)],
                                                icon_index)
    paths = [(menu, "fmet-match-page")]
    reports = [(report, "fmet-match-page" + suffix) for suffix in ("", "-m", "-p", "-n")]
    scale = 1.1363600492477417
    # Undo the host's scale once. Some roots have an inline grow or height
    # declaration, so both the preferred and maximum size use the host scale.
    add(paths + reports, [prop(0x20021, 1, 2), prop(0x2000C, 2, 0.0), prop(0x2000F, 3, percent(88)),
                prop(0x20016, 3, percent(88)),
                prop(0x20013, 3, px(-210)), prop(0x20014, 3, percent(12)),
                prop(0x50003, 3, px(-28.639999389648438), px(0)),
                prop(0x50002, 7, "left", "top"), prop(0x50001, 2, scale, scale)])
    # A report's original panel backdrop starts at the gutter. Extend that
    # same opaque color with the active content so the planner cannot show through.
    backdrop, = rule(sheet, "ReportBody/Panel")["m_Properties"]
    check(backdrop["m_Id"] == 0x70000, "Expected report background")
    add(reports, [deepcopy(backdrop)])
