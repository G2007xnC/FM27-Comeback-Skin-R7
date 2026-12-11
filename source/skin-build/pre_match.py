"""Keep the native pre-match context separate from a regular tactics visit."""
from collections import defaultdict
from copy import deepcopy
import struct

from build_r7_2 import MATCH_SELECTORS, player_header, rule
from unity_bundle import check
from verify_r7_1 import named, nodes

# ContinueFlowState and the Tactics tab shared by club and national managers.
TACTICS, SUBMIT_TEAM, TACTICS_TAB = 4, 24, 2
COMPARE = "140747f179a528b4b9e2447e9eb7122f"
SWITCH = "f6f314e9db56227459137669d87c44e9"
STRING_CLASS = "1792556781553ce478950663c8245325"
PLANNER = "TacticalPlannerRoot"
NAV = "OverviewTitleBar"
SELECT = "FullScreenTeamSelection"
STATE = "continue.State"
TAB = "gameworldsubtabsandbookmarks.PrimaryTab"


def arguments(function):
    raw = bytes(function["m_inputs"]["m_variable"]["m_argumentBytes"])
    pos, args = 1, []
    for _ in range(raw[0]):
        size, = struct.unpack_from("<I", raw, pos)
        arg = raw[pos+4:pos+4+size]
        check(len(arg) == size, "Truncated visual argument")
        args.append((arg[:1+arg[0]], arg[1+arg[0]:]))
        pos += size + 4
    check(pos == len(raw), "Unexpected visual argument data")
    return args


def encoded(text):
    data = text.encode("ascii")
    check(len(data) < 128, "Expected a short identifier")
    return bytes([1, len(data)]) + data


def configure(function, guid, values):
    check(function["m_target"]["m_guid"] == guid, "Unexpected binding function")
    args = arguments(function)
    check(len(args) == len(values), "Unexpected argument count")
    raw = bytearray([len(args)])
    for (kind, _), value in zip(args, values):
        if isinstance(value, str):
            check(kind.endswith((b"BindingPath]", b"StringVisualArg")), "Unexpected class or path")
            data = encoded(value)
        elif isinstance(value, bool):
            check(kind.endswith(b"BooleanVisualArg"), "Unexpected flag")
            data = bytes([value])
        else:
            check(kind.endswith((b"Int32VisualArg", b"ComparisonOperator]")), "Expected integer")
            data = struct.pack("<i", value)
        raw += struct.pack("<I", len(kind) + len(data)) + kind + data
    function["m_inputs"]["m_variable"]["m_argumentBytes"] = list(raw)


class Tree:
    def __init__(self, tree):
        self.rows = tree["references"]["RefIds"]
        self.by_id = {r["rid"]: r for r in self.rows}
        self.ids = {r.get("data", {}).get("m_Id") for r in self.rows}
        self.root, = [r["rid"] for r in self.rows if r.get("data", {}).get("m_FullTypeName")
                      == "SI.Bindable.BindingRoot"]

    def data(self, rid):
        return self.by_id[rid]["data"]

    def pair(self, source, node, parent):
        # Only copy the element and its own serialized fields, never donor children.
        rows = source["references"]["RefIds"]
        original, = [r for r in rows if r.get("data") is node]
        meta, = [r for r in rows if r["rid"] == node["m_SerializedData"]["rid"]]
        check(node["m_RuleIndex"] == -1, "Donor depends on a foreign inline stylesheet")
        block, fields = deepcopy(original), deepcopy(meta)
        rid = max(self.by_id) + 1
        asset_id = 740000000 + rid
        check(asset_id not in self.ids, "Element ID collision")
        self.ids.add(asset_id)
        block["rid"], fields["rid"] = rid, rid+1
        block["data"].update(m_Id=asset_id, m_Parent={"rid": parent}, m_Children=[],
                             m_SerializedData={"rid": rid+1})
        fields["data"]["uxmlAssetId"] = asset_id
        self.rows.extend([block, fields])
        self.by_id.update({rid: block, rid+1: fields})
        self.data(parent)["m_Children"].append({"rid": rid})
        return rid, fields["data"]


def edit_world(items):
    planner, nav = (named(items, n) for n in (PLANNER, NAV))
    daily, title = (x.read_typetree() for x in (planner, nav))
    source = deepcopy(daily)
    donor = named(items, "InternationalSquadRegistrationTile_4x2").read_typetree()
    compare, = [e for e, a in nodes(source) if a.get("name") == "FMETCompareSetter"]
    switch, = [e for e, a in nodes(donor) if
               a.get("Binding", {}).get("m_visualFunction", {}).get("m_target", {}).get("m_guid") == SWITCH]
    variables, = [e for e, a in nodes(title) if e["m_FullTypeName"] == "SI.Bindable.BindingVariables"
                  and any(v["m_name"] == "isclub" for v in a["ValueVariables"])]
    body, = [e for e, a in nodes(source) if e.get("m_TemplateAlias") == "RevampTacticalPlanner"]
    pre = named(items, SELECT).read_typetree()
    context, = [a["ValueProperties"] for _, a in nodes(pre) if a.get("name") == "BindingRoot_" + SELECT]
    check(any(v["m_name"] == "isprematchflow" and v["m_scopeValue"]["m_serializedData"] == "Bool|1|"
              for v in context), "Missing pre-match context")
    t, h = Tree(daily), Tree(title)
    check("main-navigation-overview-container" in h.data(h.root)["m_Classes"], "Unexpected navigation")
    t.data(t.root)["m_Classes"].append("r74-planner")

    def marker(tree, path, value, style):
        _, args = tree.pair(source, compare, tree.root)
        args["name"] = style
        configure(args["BindFunction"], COMPARE, (path, 2, value, style, "", False, True))

    # The original planner already has the state-4 marker. Restrict the navigation
    # change to tab 2. Other pages can be visited while selection is pending.
    marker(t, STATE, SUBMIT_TEAM, "r74-submit")
    marker(h, STATE, TACTICS, "fmet-pm-live")
    marker(h, STATE, SUBMIT_TEAM, "r74-submit")
    marker(h, TAB, TACTICS_TAB, "r74-tactics-tab")

    # Both FM panels share RevampTacticalPlanner. When FM reopens the tactics
    # route during selection, supply its missing selection scope. Do not fire a
    # navigation event, submit the team, or instantiate two visible planners.
    def branch(parent, value):
        rid, a = t.pair(donor, switch, parent)
        t.data(rid)["m_Classes"] = ["flex-grow-class"]
        a["Preview"]["Mask"] = 1
        check(not a["AlwaysInstantiate"] and not a["InvertDirectBinding"], "Expected lazy switch")
        configure(a["Binding"]["m_visualFunction"], SWITCH, (2, value, STATE))
        return rid

    def selection(parent):
        rid, a = t.pair(title, variables, parent)
        a["ValueVariables"] = deepcopy(context)
        a["ReferenceVariables"] = []
        t.data(rid)["m_Classes"] = ["flex-grow-class"]
        t.pair(source, body, rid)

    children = t.data(t.root)["m_Children"]
    original = children.pop(0)
    check(t.data(original["rid"])["m_TemplateAlias"] == "RevampTacticalPlanner", "Unexpected planner")
    first = branch(t.root, TACTICS)
    children.insert(0, children.pop())
    second = branch(first, SUBMIT_TEAM)
    t.data(second)["m_Children"].append(original)
    t.data(original["rid"])["m_Parent"] = {"rid": second}
    selection(second)
    selection(first)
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
    return [(planner, daily), (nav, title), (named(items, SELECT), pre)]


def scoped_style(sheet):
    player_header(sheet)
    check(not rule(sheet, *MATCH_SELECTORS)["m_Properties"], "Unexpected universal match layout")
    rules = sheet["m_Rules"]

    def add(paths, fields):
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
            selectors.append({"m_Selectors": parts, "m_Specificity": score, "ruleIndex": len(rules)})
        rules.append({"m_Properties": fields, "m_ComplexSelectors": selectors, "line": -1})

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

    # Only the scaled game-world layer reserves a 210px gutter. The match
    # renderer, half/full-time views, shootouts and unscaled CardBody do not.
    menu = "main-menu-layer-body"
    report = "#ReportBody+main-card-report-body"
    states = ("fmet-pm-live", "r74-submit")
    paths = [(menu, "ios-team-selection+fmet-match-page")]
    paths += [(menu, "r74-planner+" + state) for state in states]
    paths += [(parent, "fmet-match-page-" + side + "+fmet-pm-live")
              for parent in (menu, report) for side in ("p", "n")]
    scale = 1.1363600492477417
    add(paths, [prop(0x20021, 1, 2), prop(0x2000C, 2, 0.0), prop(0x2000F, 3, percent(88)),
                prop(0x20013, 3, px(-210)), prop(0x20014, 3, percent(12)),
                prop(0x50003, 3, px(-28.639999389648438), px(0)),
                prop(0x50002, 7, "left", "top"), prop(0x50001, 2, scale, scale)])
    guards = ["main-navigation-overview-container+r74-tactics-tab+" + state for state in states]
    add([(g, "#FMETSideBar") for g in guards], [prop(0x20009, 1, 6)])
    add([(g, "#SecondaryNavigationBar") for g in guards], [prop(0x20013, 3, px(0))])


def index_cities(sheet, cities):
    """Return additive selector keys. Match each UID's projection to a skin rule."""
    buckets, points = defaultdict(list), {}
    original, names = defaultdict(set), defaultdict(set)
    rules = sheet["m_Rules"]
    for i, r in enumerate(rules):
        first = r["m_ComplexSelectors"][0]["m_Selectors"][-1]["m_Parts"]
        if first[-1]["m_Value"] not in ("fmet-cp", "fmet-hcp", "fmet-acp"):
            continue
        move, = [p for p in r["m_Properties"] if p["m_Id"] == 0x50003]
        x, y = (sheet["dimensions"][h["valueIndex"]]["value"] for h in move["m_Values"])
        points[i] = x, y
        buckets[int(x*100), int(y*100)].append(i)
        for selector in r["m_ComplexSelectors"]:
            chain = selector["m_Selectors"]
            country = int(chain[0]["m_Parts"][0]["m_Value"].split("-")[-1]) if len(chain) > 1 else 0
            original[country, chain[-1]["m_Parts"][0]["m_Value"]].add(i)
    check(len(points) == 16009, "Unexpected map index")
    hits, venues, new, cities_at = set(), set(), {}, {}
    for uid, nation, x, y, labels, venue, stadiums in cities:
        k, l = int(x*100), int(y*100)
        possible = {i for u in range(k-1, k+2) for v in range(l-1, l+2) for i in buckets[u, v]
                    if abs(x-points[i][0]) < .0007 and abs(y-points[i][1]) < .0007}
        if len(possible) > 1:
            by_label = {i for label in labels for c in (nation, 0)
                        for i in original.get((c, label), ()) if i in possible}
            if len(by_label) == 1:
                possible = by_label
        if not possible and not venue:
            continue
        if possible:
            # Coincident points differ by at most the projection rounding.
            i = min(possible, key=lambda k: ((points[k][0]-x)**2 + (points[k][1]-y)**2, k))
            hits.add(i)
        else:
            point = (round(x, 3), round(y, 3))
            i = new.setdefault(point, len(new) + len(rules))
        if venue:
            venues.add(uid)
            cities_at[uid] = i
        for text in labels:
            if text.strip() and not text.strip().startswith(("fmet-", "r74-")):
                names[nation, text].add(i)
    # A localized label shared by multiple countries must not override
    # an existing, working selector in another country.
    by_label = defaultdict(set)
    for (_, label), matches in names.items():
        by_label[label].update(matches)
    additions, ambiguous, covered = set(), set(), set()
    for (nation, label), matches in names.items():
        current = original.get((nation, label), original.get((0, label), set()))
        covered.update(matches & current)
        # Several existing declarations may use the same selector. Only one
        # wins at runtime even when the set already contains every candidate.
        if len(matches) > 1 or len(current) > 1:
            ambiguous.add((nation, label))
        if matches <= current:
            continue
        if len(matches) != 1 or (nation, label) in original:
            ambiguous.add((nation, label))
            continue
        i, = matches
        key = 0 if len(by_label[label]) == 1 and not current else nation
        additions.add((i, key, label))
        covered.add(i)
    # Resolve homonyms with the stadium only when the pair identifies one
    # projected point. A club can play abroad, so check the pair worldwide.
    # Keep both the city and the stadium on the same side of the fixture.
    candidates, pairs, photos = set(), defaultdict(set), set()
    for uid, nation, _, _, labels, venue, stadiums in cities:
        if not venue:
            continue
        i = cities_at[uid]
        for label in labels:
            if i not in names.get((nation, label), ()):
                continue
            photos.add(label)
            if (nation, label) in ambiguous:
                candidates.add((i, label))
    needed = {label for _, label in candidates}
    for uid, _, _, _, labels, venue, stadiums in cities:
        if venue:
            for label in needed.intersection(labels):
                for stadium in stadiums:
                    if stadium.strip() and not stadium.strip().startswith(("r74-", "fmet-")):
                        pairs[label, stadium].add(cities_at[uid])
    qualified = set()
    for (label, stadium), matches in pairs.items():
        if len(matches) == 1:
            i, = matches
            if (i, label) in candidates:
                qualified.add((i, label, stadium))
                covered.add(i)
    # Only create rules with usable selectors, using the same projection and
    # declarations as the native skin. Do not add separate UI nodes per city.
    source = rules[min(points)]
    remap = {}
    for point, old in new.items():
        if old not in covered:
            continue
        remap[old] = len(rules)
        fields = deepcopy(source["m_Properties"])
        move, = [p for p in fields if p["m_Id"] == 0x50003]
        for handle, value in zip(move["m_Values"], point):
            handle["valueIndex"] = len(sheet["dimensions"])
            sheet["dimensions"].append({"unit": 2, "value": struct.unpack("<f", struct.pack("<f", value))[0]})
        rules.append({"m_Properties": fields, "m_ComplexSelectors": [], "line": -1})
    found = sum(i in covered for i in cities_at.values())
    print(f"{len(points)} existing points, {len(hits)} verified by projection, "
          f"{len(remap)} additional points, {found}/{len(venues)} venue cities with a usable key, "
          f"{len(additions)} new keys, {len(ambiguous)} conflicting name groups")
    print(f"{len(qualified)} unique city and stadium combinations")
    return (sorted((remap.get(i, i), nation, label) for i, nation, label in additions),
            sorted((remap.get(i, i), label, stadium) for i, label, stadium in qualified),
            sorted(photos | {label for _, _, label in additions}))


def add_city_keys(sheet, additions, qualified, photos):
    rules = sheet["m_Rules"]
    same = next(r for r in rules if r["m_ComplexSelectors"] and
                r["m_ComplexSelectors"][0]["m_Selectors"][0]["m_Parts"][-1]["m_Value"] == "fmet-nv")
    photo = same["m_ComplexSelectors"]
    existing = {s["m_Selectors"][0]["m_Parts"][0]["m_Value"] for s in photo}

    def append(selectors, index, keys):
        chain = [{"m_PreviousRelationship": 2 if pos else 0,
                  "m_Parts": [{"m_Value": key, "m_Type": 3} for key in group]}
                 for pos, group in enumerate(keys)]
        score = 1 + sum(len(group)*10 for group in keys)
        selectors.append({"m_Selectors": chain, "m_Specificity": score, "ruleIndex": index})

    for index, nation, label in additions:
        selectors = rules[index]["m_ComplexSelectors"]
        if nation:
            for side in ("h", "a"):
                append(selectors, index, [(f"fmet-{side}n-{nation}",), (label, f"fmet-{side}cp")])
        else:
            append(selectors, index, [(label, "fmet-cp")])
    for index, label, stadium in qualified:
        for side in ("h", "a"):
            append(rules[index]["m_ComplexSelectors"], index,
                   [(stadium, "r74-venue-" + side), (label, "fmet-" + side + "cp")])
    for label in photos:
        if label not in existing:
            append(photo, photo[0]["ruleIndex"], [(label, "fmet-nv"), (label, "fmet-nh")])
            existing.add(label)
