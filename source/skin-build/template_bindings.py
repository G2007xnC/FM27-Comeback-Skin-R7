"""Resolve legacy UXML identifiers against the templates used by FM 27.2.0."""
from collections import Counter

from unity_bundle import check
from verify_r7_1 import named, nodes


def _references(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "rid":
                yield item
            else:
                yield from _references(item)
    elif isinstance(value, list):
        for item in value:
            yield from _references(item)


def edit_sidebar(items):
    """Keep sidebar bindings independent of the built-in menu instance."""
    obj = named(items, "PrimaryNavigationBar")
    tree = obj.read_typetree()
    rows = tree["references"]["RefIds"]
    by_id = {r["rid"]: r for r in rows}
    instances = {d["name"]: e for e, d in nodes(tree) if e.get("m_TemplateAlias") == "MenuBar"}
    native = instances["MenuBar"]["m_SerializedDataOverride"]
    sidebar = instances["FMETSideBar"]["m_SerializedDataOverride"]
    menu = named(items, "MenuBar").read_typetree()
    targets = {e["m_Id"] for e, _ in nodes(menu)}
    # The old debug tab no longer exists in the game menu. It had three
    # private records for the binding variables, image, and text respectively.
    debug_id = -1094180505
    kept = [o for o in sidebar if o["m_ElementIdsPath"][0] != debug_id]
    deleted = {o["m_SerializedData"]["rid"] for o in sidebar if o["m_ElementIdsPath"][0] == debug_id}
    check(len(native) == len(kept) == 50 and len(sidebar) == 53 and len(deleted) == 3
          and debug_id not in targets, "Unexpected sidebar schema")
    uses = Counter(rid for row in rows for rid in _references(row.get("data")))
    check(all(uses[o["m_SerializedData"]["rid"]] == 1 for o in sidebar), "Shared sidebar metadata")

    # Only the first element of each path changed. Validate the destination
    # against the native template and compare every serialized binding before
    # changing any ID. The top-level switch also stores its ID on the payload.
    mapping = {}
    for current, old in zip(native, kept):
        source, dest = old["m_ElementIdsPath"], current["m_ElementIdsPath"]
        check(dest[0] in targets and source[0] not in targets and source[1:] == dest[1:]
              and mapping.setdefault(source[0], dest[0]) == dest[0], "Unexpected sidebar target")
        a, b = (by_id[o["m_SerializedData"]["rid"]] for o in (current, old))
        check(old["m_ElementId"] == b["data"]["uxmlAssetId"] == source[-1]
              and current["m_ElementId"] == a["data"]["uxmlAssetId"] == dest[-1]
              and a["type"] == b["type"] and a["data"] == dict(b["data"], uxmlAssetId=dest[-1]),
              "Different sidebar binding")
        old["m_ElementIdsPath"] = list(dest)
        old["m_ElementId"] = b["data"]["uxmlAssetId"] = dest[-1]
    check(len(mapping) == len(set(mapping.values())) == 14, "Incomplete sidebar migration")
    sidebar[:] = kept
    rows[:] = [r for r in rows if r["rid"] not in deleted]
    return [(obj, tree)]


def edit_components(items):
    """Keep copied component IDs and text in sync with their serialized data."""
    for name, class_name, count in (("TacticalPlannerTeamInstructions", "fmet-ti-options", 10),
                                    ("ClubInfoReportBlock", "fmet-c24-fact-stars", 2)):
        obj = named(items, name)
        tree = obj.read_typetree()
        rows = {r["rid"]: r for r in tree["references"]["RefIds"]}
        changed = 0
        for parent, data in nodes(tree):
            if class_name not in parent["m_Classes"]:
                continue
            children = [rows[c["rid"]]["data"] for c in parent["m_Children"]
                        if rows[c["rid"]]["type"]["class"] == "UxmlObjectAsset"]
            for child, ref in zip(children, data["m_components"], strict=True):
                entry = rows[ref["rid"]]
                component = entry["data"]
                check(child["m_FullTypeName"].split(".")[-1] == entry["type"]["class"].split("/")[0],
                      "Component type changed")
                if (child["m_ParentId"], component["uxmlAssetId"]) == (parent["m_Id"], child["m_Id"]):
                    continue
                child["m_ParentId"] = parent["m_Id"]
                component["uxmlAssetId"] = child["m_Id"]
                if class_name == "fmet-c24-fact-stars":
                    mapping, = component["Mappings"]
                    path = mapping["to"]["m_path"]
                    check(path in ("Club.TrainingFacilityRating.FacilityStarRange",
                                   "Club.YouthFacilityRating.FacilityStarRange"), "Unknown facility")
                    field, = child["m_Properties"]
                    check(field["name"] == "mappings", "Missing star binding")
                    field["value"] = f"starrating:{path}:starrange"
                changed += 1
        check(changed == count, "Unexpected component count in " + name)
        yield obj, tree
