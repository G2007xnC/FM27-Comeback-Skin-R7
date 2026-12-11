"""Offline FM routing and USS cascade check. Does not launch the game."""
from pathlib import Path
from collections import Counter
from itertools import product
from functools import lru_cache
import argparse
import struct
import sys

from pipeline import PLATFORM, WORLD, STYLE
from unity_bundle import objects, check
from verify_r7_1 import GLOBAL, MATCH, named, nodes
from pre_match import arguments

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("skin", type=Path)
parser.add_argument("--settings", type=Path, help="optional game settings_assets_all.bundle")
args = parser.parse_args()
skin = args.skin


def load(file):
    return objects(skin / PLATFORM / file)[1]


def tree(obj, name):
    return named(obj, name).read_typetree()

def index(items):
    cab, = [o for o in items.values() if str(o.peek_name()).endswith(".bundle")]
    out = {}
    for guid, link in cab.read_typetree()["m_Container"]:
        obj = items.get(link["asset"]["m_PathID"])
        if obj and obj.peek_name() != "inlineStyle":
            out[guid] = obj
    return out

world = load(WORLD)
uxml = index(world)
panel_items = load("ui-panelids_assets_all.bundle")
panels = index(panel_items)
nav = load("ui-globalnavigation_assets_all.bundle")
# These layers are created by the game outside the UXML trees.
layer_styles = {
    "MenuBody": frozenset(("#MenuBody", "main-menu-layer-body")),
    "MenuBodyMatch": frozenset(("#MenuBodyMatch", "main-menu-layer-match-body")),
    "ReportBody": frozenset(("#ReportBody", "main-card-report-body")),
    "CardBody": frozenset(("#CardBody", "main-card-report-body")),
    "Menu": frozenset(("#Menu",)),
    "Report": frozenset(("#Report",)),
}
if args.settings:
    settings = tree(objects(args.settings)[1], "PanelLayerSettings")["m_layerSettings"]
    actual = {s["Name"]: frozenset(["#" + s["Name"], *s["Description"]["Styles"]]) for s in settings}
    check(all(actual[k] == v for k, v in layer_styles.items()), "Unexpected game layer styles")

# Follow actual UI entry points. The calendar state and last primary tab
# can be identical even when the active bodies have different headers.
dashboard = tree(panel_items, "DefaultDashboardHeaderSettings")
default = panel_items[dashboard["m_defaultHeaderPanel"]["m_PathID"]].peek_name()
headers = {r["m_openPanel"]["m_PathID"]: panel_items[r["m_headerPanel"]["m_PathID"]].peek_name()
           for r in dashboard["m_panelHeaders"] if not r["m_openPanel"]["m_FileID"]}
modules = load("gamemodules_assets_gameworld.bundle")
selection = tree(load("gamemodules_assets_gameworldmatch.bundle"),
                 "ContinueManagerModule")["m_preMatchTeamSelectionPanel"]["m_AssetGUID"]
daily = tree(modules, "FMETTacticsBookmark")["m_panelIDRef"]["m_AssetGUID"]
actions = {a["m_actionName"]: a for a in tree(modules, "NewsActionList")["m_actionList"]}
check(actions["Show Team Selection"]["m_panel"]["m_AssetGUID"] == selection and
      actions["Show Team Confirmation"]["m_requiredOpenedPanel"]["m_AssetGUID"] == selection and
      actions["Show Tactical Planner Tool"]["m_panel"]["m_AssetGUID"] == daily, "Changed entry points")

def route(guid):
    panel = panels[guid]
    data = panel.read_typetree()["m_panelDescription"]
    check(data["layer"]["Name"] == "MenuBody", "Unexpected layer")
    return uxml[data["uxml"]["m_AssetGUID"]].peek_name(), headers.get(panel.path_id, default)

planner, standard_header = route(daily)
selection_body, selection_header = route(selection)
check((planner, standard_header) == ("TacticalPlannerRoot", "OverviewTitleBar"), "Daily entry")
check((selection_body, selection_header) == ("FullScreenTeamSelection", "TeamSelectionTitleBar"), "Selection entry")

def has_primary(header):
    return any(e.get("m_TemplateAlias") == "PrimaryNavigationBar" for e, a in nodes(tree(world, header)))

check(has_primary(standard_header) and not has_primary(selection_header), "Sidebar attached to wrong header")

def header_writes(header):
    # Read the original on-bind event payloads, including the values used to clear prior state.
    result = {}
    for e, a in nodes(tree(world, header)):
        if e["m_FullTypeName"] != "SI.Bindable.BindingValueTrigger" or a["TriggerOnlyOnUpdate"]:
            continue
        if not a.get("name", "").startswith("FMETPreMatch"):
            continue
        data = bytes(a["Events"]["m_bytes"])
        check(data[:5] == bytes([1] * 5) and data[9:14] == bytes.fromhex("d90fe15701"), "Unexpected event")
        keys = []
        offset = 14
        for _ in range(2):
            size, = struct.unpack_from("<I", data, offset)
            value = data[offset+4:offset+4+size]
            check(value[:3] == bytes([1, 1, size-3]), "Unexpected binding event")
            keys.append(value[3:].decode())
            offset += size + 4
        result[keys[1]] = keys[0]
    return result

writes = {h: header_writes(h) for h in (standard_header, selection_header)}
check(writes[standard_header] == {"config.FMETPreMatch": "const.false", "config.FMETPreMatchN": "const.false"}
      and writes[selection_header] == {"config.FMETPreMatch": "opponent_team.IsClub",
                                        "config.FMETPreMatchN": "opponent_team.IsNation"}, "Header events")

reports, menus = set(), set()
for job in ("ClubManager", "NationalTeamManager"):
    tabs = tree(nav, job + "GlobalNavigationMap")["m_map"]
    for i, key in [(2, "TacticsSubtabs"), (9, "PreMatchTacticsSubtabs")]:
        check(nav[tabs[i]["PanelSubTabsList"]["m_PathID"]].peek_name() == key, f"{job} tab {i}")
for key in ("TacticsSubtabs", "PreMatchTacticsSubtabs", "ClubSubtabs"):
    t = tree(nav, key)
    refs = {r["rid"]: r.get("data", {}) for r in t["references"]["RefIds"]}
    def walk(tab):
        if "PropertyValue" in tab:
            yield tab
        for child in tab.get("ChildList", []):
            yield from walk(refs[child["rid"]])
    for top in t["m_submenus"]:
        if key == "ClubSubtabs" and top["debug_name"] != "Club Vision":
            continue
        for s in walk(top):
            guid = s["PropertyValue"]["m_panelIDRef"]["m_AssetGUID"]
            if not guid:
                continue
            data = panels[guid].read_typetree()["m_panelDescription"]
            layer = data["layer"]["Name"]
            name = uxml[data["uxml"]["m_AssetGUID"]].peek_name()
            print(key, s["debug_name"], "->", layer, name)
            if key == "ClubSubtabs":
                check(name == "ClubVisionCard" and layer == "ReportBody", "Club vision route changed")
                break
            check(layer in ("ReportBody", "MenuBody"), layer)
            (menus if layer == "MenuBody" else reports).add(name)
check(menus == {"TacticalPlannerRoot", "FullScreenTeamSelection"}, "Unexpected menu roots")
check(reports == {"OnThePitchSetPiecesTool", "OnThePitchPenaltiesTool", "OnThePitchOppositionInstructionsTool",
                  "FeedbackCard", "TeamReportSite", "RecruitmentTeamReportPrioritiesCard", "Data Hub"},
      f"Unexpected report roots: {reports}")

global_items = load(GLOBAL)
global_uxml = index(global_items)
match_items = load(MATCH)
match_uxml = index(match_items)
global_reports, match_reports = set(), set()
all_reports, all_menus = set(), set()
other_hosts = set()
for obj in panels.values():
    data = obj.read_typetree().get("m_panelDescription")
    if data and data["layer"]["Name"] in ("CardBody", "Menu", "Report"):
        guid = data["uxml"]["m_AssetGUID"]
        page = uxml.get(guid) or global_uxml.get(guid) or match_uxml.get(guid)
        if page and b"fmet-icons-page" in page.get_raw_data():
            other_hosts.add((data["layer"]["Name"], page.peek_name()))
    if not data or data["layer"]["Name"] not in ("ReportBody", "MenuBody"):
        continue
    ref = data["uxml"]["m_AssetGUID"]
    if ref in uxml:
        (all_reports if data["layer"]["Name"] == "ReportBody" else all_menus).add(uxml[ref].peek_name())
    elif ref in global_uxml and data["layer"]["Name"] == "ReportBody":
        global_reports.add(global_uxml[ref].peek_name())
    elif ref in match_uxml and data["layer"]["Name"] == "ReportBody":
        match_reports.add(match_uxml[ref].peek_name())
    else:
        raise ValueError("Unresolved " + obj.peek_name())
check(len(all_reports) == 207 and reports <= all_reports and "ClubVisionCard" in all_reports, "Report coverage")
check(len(all_menus) == 13 and menus <= all_menus, "Menu coverage")
print(f"{len(all_reports)} ReportBody and {len(all_menus)} MenuBody templates from GUIDs")
check(len(global_reports) == 5 and match_reports == {"MatchTacticsRoot"}, "Unexpected external routes")
print("Global report roots:", sorted(global_reports))
global_reports.add("PastMatchTeamReport")
reports = all_reports | global_reports | match_reports
# Match playback also registers panels outside ui-panelids. Check both the
# full-screen and unscaled hosts of reused assets, including phone routes.
match_menus = {"HalfFullTimeMatchInfo", "HalfFullTimeTeamInfo", "HalfTimeTeamReport",
               "FullTimeTeamReport", "TeamTalkPanel", "MatchDataMatchDataView_Phone",
               "MatchInfoMatchDataView_Phone", "DugoutMatchDataView_Iphone",
               "AwayTeamInfoMatchDataView_Phone", "AroundTheWorldMatchData_Iphone"}
all_menus |= match_menus | {"PostMatchNewsPanel"}
full_menus = match_menus | {selection_body, "PostMatchNewsPanel", "SelectPenaltyTakersBeforeShootoutCard"}
native = {"OverviewPrototype", "OverviewPrototype_Phone", "PenaltyShootoutPanel"}
other_hosts.update(("MenuBodyMatch", name) for name in native)
other_hosts.update(("Menu", name) for name in ("HalfTimeTeamReport", "FullTimeTeamReport"))
match_pages = match_reports | match_menus | native
check(other_hosts == {("CardBody", "PlayerStatsCard"), ("Menu", "TouchStore"),
                      ("Report", "PreferencesFMMenuCard"), ("Menu", "HalfTimeTeamReport"),
                      ("Menu", "FullTimeTeamReport")} | {("MenuBodyMatch", name) for name in native},
      "Review compact-mode panel hosts")

def tokens(e, a):
    return frozenset([*e["m_Classes"], "#" + a.get("name", "")])

def attrs(name, test):
    node, = [tokens(e, a) for e, a in nodes(tree(world, name)) if test(e, a)]
    return node

secondary = attrs("OverviewTitleBar", lambda e, a: a.get("name") == "SecondaryNavigationBar")
title = attrs("SecondaryNavigationBar", lambda e, a: {"main-nav-secondary-bar",
             "tile-mockups-navigation-secondary-entity-default"} <= set(e["m_Classes"]))
sidebar = attrs("PrimaryNavigationBar", lambda e, a: a.get("name") == "FMETSideBar")
roots = {}
inline_height = set()
extra_planners = []
def decode(b):
    check(b[:2] == bytes([1, len(b) - 2]), "Bad binding string")
    return b[2:].decode()

for name in all_menus | reports | {"OverviewTitleBar"} | {name for _, name in other_hosts}:
    items = match_items if name in match_pages else global_items if name in global_reports else world
    t = tree(items, name)
    rows = {r["rid"]: r.get("data", {}) for r in t["references"]["RefIds"]}
    root, = [e for e in rows.values() if e.get("m_Parent") == t["m_VisualTree"] and "m_Classes" in e]
    static = tokens(root, rows[root["m_SerializedData"]["rid"]])
    if root["m_RuleIndex"] >= 0 and name not in native:
        inline = items[t["inlineSheet"]["m_PathID"]].read_typetree()
        declarations = inline["m_Rules"][root["m_RuleIndex"]]["m_Properties"]
        ids = {p["m_Id"] for p in declarations}
        check(not ids & {0x20021, 0x20013, 0x20014, 0x20016, 0x50001, 0x50002, 0x50003, 0x70000},
              f"Inline geometry or color requires review: {name}")
        if name in reports | full_menus and ids & {0x2000C, 0x2000F}:
            inline_height.add(name)
    setters = []
    if name in menus:
        if sum(e.get("m_TemplateAlias") == "RevampTacticalPlanner" for e, a in nodes(t)) != 1:
            extra_planners.append(name)
        context = rows[root["m_SerializedData"]["rid"]]["ValueProperties"]
        is_selection = any(v["m_name"] == "isprematchflow" and v["m_scopeValue"]["m_serializedData"] == "Bool|1|"
                           for v in context)
        check(is_selection == (name == selection_body), "Incorrect planner mode")
    for child in root["m_Children"]:
        e = rows[child["rid"]]
        a = rows.get(e.get("m_SerializedData", {}).get("rid"), {})
        if e.get("m_SkipClone") or not a.get("BindFunction_UxmlAttributeFlags") or not e["m_FullTypeName"].endswith("SIStyleSetter"):
            continue
        f = a["BindFunction"]
        guid = f["m_target"]["m_guid"]
        if guid == "140747f179a528b4b9e2447e9eb7122f":
            path, op, value, yes, no, c, p = [v for _, v in arguments(f)]
            check(op == struct.pack("<i", 2), "Not equality")
            value, = struct.unpack("<i", value)
        elif guid == "d47d9f6bfe419344692270d5af16c5ef":
            path, yes, no, p, c = [v for _, v in arguments(f)]
            value = True
        else:
            continue
        if p == b"\1" and c == b"\0":
            setters.append((decode(path), value, decode(yes), decode(no)))
    roots[name] = static, setters
print(f"Checking {len(inline_height)} roots with inline size overrides")

sheet = tree(load(STYLE), "AlwaysAppliedStyleSheet")
all_tokens = set().union(secondary, title, sidebar, *layer_styles.values(), *[v[0] for v in roots.values()])
all_tokens.update(s for _, setters in roots.values() for _, _, yes, no in setters for s in (yes, no))
def read(h):
    k, i = h["m_ValueType"], h["valueIndex"]
    if k == 3:
        d = sheet["dimensions"][i]
        return round(d["value"], 4), d["unit"]
    if k == 4:
        return ("alpha", sheet["colors"][i]["a"])
    if k == 2:
        return round(sheet["floats"][i], 5)
    if k == 7:
        return sheet["strings"][i]
    return "keyword", i

rules = []
for i, rule in enumerate(sheet["m_Rules"]):
    for sel in rule["m_ComplexSelectors"]:
        chain = sel["m_Selectors"]
        if not chain or chain[-1]["m_Parts"][-1]["m_Value"] in ("fmet-cp", "fmet-hcp", "fmet-acp", "fmet-nh"):
            continue
        parts = []
        for group in chain:
            keys = frozenset(("#" if p["m_Type"] == 6 else "") + p["m_Value"] for p in group["m_Parts"])
            if not keys <= all_tokens:
                break
            parts.append((group["m_PreviousRelationship"], keys))
        else:
            props = {p["m_Id"]: tuple(map(read, p["m_Values"])) for p in rule["m_Properties"]}
            rules.append((sel["m_Specificity"], i, parts, props))
rules.sort(key=lambda row: row[:2])

@lru_cache(None)
def cascade(*path):
    out = {}
    for _, _, parts, props in rules:
        idx = len(path) - 1
        direct = True
        for relation, keys in reversed(parts):
            if not direct:
                while idx >= 0 and not keys <= path[idx]:
                    idx -= 1
            if idx < 0 or not keys <= path[idx]:
                break
            idx -= 1
            direct = relation == 1
        else:
            out.update(props)
    return out

def resolve(name, env):
    fixed, setters = roots[name]
    return fixed | frozenset((yes if env.get(path, False) == value else no)
                             for path, value, yes, no in setters) - {""}

full = {0x20013: ((-210, 1),), 0x20014: ((12, 2),), 0x2000F: ((88, 2),), 0x2000C: (0,),
        0x50003: ((-28.64, 1), (0, 1)), 0x50001: (1.13636, 1.13636),
        0x50002: ("left", "top"), 0x20021: (("keyword", 2),)}
fails = Counter()
tests = 0
def expect(ok, label):
    global tests
    tests += 1
    if not ok:
        fails[label] += 1
        if fails[label] == 1 and len(fails) <= 8:
            print("FAIL", label, "state/tab/icons/cache", state, tab, icons, cache)

ordered_pages = sorted(all_menus | reports)
# First open daily tactics with submission pending. Then enter pre-match
# and return, without changing the date, primary tab or submission state.
# Check the live match even if both pre-match flags were left set.
for state, tab, icons, cache in product((4, 24, 0, 10), (None, -1, *range(10)), (False, True), range(4)):
    env = {"continue.State": state, "gameworldsubtabsandbookmarks.PrimaryTab": tab,
           "config.FMETPreMatch": bool(cache & 1), "config.FMETPreMatchN": bool(cache & 2),
           "config.FMETIconsOnly": icons, "const.false": False}
    for mode in ("daily", "club", "return", "nation", "live", "return"):
        pre = mode in ("club", "nation")
        playing = mode == "live"
        env.update({"opponent_team.IsClub": mode == "club", "opponent_team.IsNation": mode == "nation",
                    "game.IsDuringMatch": playing, "match.IsManaging": playing})
        if playing:
            env["config.FMETPreMatch"] = env["config.FMETPreMatchN"] = True
        else:
            for dest, key in writes[selection_header if pre else standard_header].items():
                env[dest] = env[key]
        for name in ordered_pages:
            root = resolve(name, env)
            layer = "MenuBody" if name in all_menus else "ReportBody"
            props = cascade(layer_styles[layer], frozenset(), root)
            if name in full_menus or name in match_reports or ((pre or playing) and name in reports):
                expect(all(props.get(k) == v for k, v in full.items()), name + " full width")
                if name in inline_height:
                    expect(props.get(0x20016) == ((88, 2),), name + " scaled height")
                if name in reports:
                    expect(props.get(0x70000) == (("alpha", 1),), name + " opaque")
            else:
                expect(props.get(0x20013, ((0, 1),)) == (((-175 if icons else 0), 1),)
                       and props.get(0x50001) != full[0x50001], name + " " + mode + " width")
            card = cascade(layer_styles["CardBody"], frozenset(), root)
            expect(card.get(0x20013, ((0, 1),)) == ((0, 1),) and card.get(0x50001) != full[0x50001],
                   name + " CardBody bounds")
        for layer, name in other_hosts:
            props = cascade(layer_styles[layer], frozenset(), resolve(name, env))
            expect(props.get(0x20013, ((0, 1),)) == ((0, 1),) and props.get(0x50001) != full[0x50001],
                   layer + " " + name + " outside the sidebar")
        # No global value may hide navigation, inject selection mode or change the title of a daily visit.
        navroot = resolve(standard_header, env)
        shift = cascade(navroot, secondary).get(0x20013)
        left = cascade(navroot, secondary, title).get(0x20011)
        expect(shift == (((56 if icons else 210), 1),), "secondary margin")
        expect(left == (((200 if icons else 46), 1),), "title offset")
        expect(cascade(navroot, sidebar).get(0x20009) != (("keyword", 6),), "daily sidebar")

for name in extra_planners:
    fails[name + " extra planner branches"] += 1
for label in ("daily sidebar", selection_body + " full width", planner + " daily width"):
    print("FAIL" if fails[label] else "PASS", label)
print(f"{tests} checks, {sum(fails.values())} failed. Static simulation only.")
if fails:
    print(fails.most_common(12))
    sys.exit(1)
