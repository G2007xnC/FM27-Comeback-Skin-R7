"""Rebuild or verify the R7.2 player and match views from the released R7.1 skin."""
import argparse
from pathlib import Path
import tempfile

from build_r7_1 import rebuild
from pipeline import PLATFORM, STYLE, copy_assets, update_catalog, verify
from unity_bundle import check, objects
from verify_r7_1 import named


# The same geometry rule is selected by the static match roots and by
# class setters on pages opened during a match. With no declarations the
# native template and its parent decide the available width.
MATCH_SELECTORS = (
    "fmet-match-page+fmet-match-page+fmet-match-page",
    "fmet-match-page-m+fmet-match-page-m+fmet-match-page-m",
    "fmet-match-page-p+fmet-match-page-p+fmet-pm-live",
    "fmet-match-page-n+fmet-match-page-n+fmet-pm-live",
)


def match_geometry(sheet, *, apply=False):
    geometry = rule(sheet, *MATCH_SELECTORS)
    if apply:
        ids = {p["m_Id"] for p in geometry["m_Properties"]}
        check(ids == {0x20021, 0x2000C, 0x2000F, 0x20013, 0x20014, 0x50003, 0x50002, 0x50001},
              "Unexpected match page geometry")
        geometry["m_Properties"] = []
    else:
        check(not geometry["m_Properties"], "Match page overrides the native bounds")


def rule(sheet, *selectors):
    """Match the complete selector group, retaining compound and descendant boundaries."""
    def selector_key(selector):
        return "/".join("+".join(p["m_Value"] for p in s["m_Parts"])
                        for s in selector["m_Selectors"])
    matches = [r for r in sheet["m_Rules"] if
               tuple(map(selector_key, r["m_ComplexSelectors"])) == selectors]
    check(len(matches) == 1, f"Expected one rule for {selectors}")
    return matches[0]


def player_header(sheet, *, apply=False):
    # Only the expanded player banner gets intrinsic height. The two compact
    # variants have their own, more specific selectors.
    outer = rule(sheet, "report-player-full-header-max+report-player-full-header-max-type-player")
    inner = rule(sheet, "report-player-banner-max")
    stars = rule(sheet, "fmet-p24-ability/CurrentAbility/TemplateContainer",
                 "fmet-p24-ability/PotentialAbility/TemplateContainer")
    bio = rule(sheet, "fmet-p24-bio/fmet-p24-bline+fmet-p24-bline")
    def keyword(index):
        return {"m_ValueType": 1, "valueIndex": index}
    def number(value):
        return {"m_ValueType": 2, "valueIndex": sheet["floats"].index(value)}
    def px(value):
        return {"m_ValueType": 3, "valueIndex": sheet["dimensions"].index({"unit": 1, "value": value})}
    def resolved(handles):
        pools = {2: "floats", 3: "dimensions"}
        return [(h["m_ValueType"], sheet[pools[h["m_ValueType"]]][h["valueIndex"]]
                 if h["m_ValueType"] in pools else h["valueIndex"]) for h in handles]
    def field(target, key, old, new):
        p, = (p for p in target["m_Properties"] if p["m_Id"] == key)
        check(resolved(p["m_Values"]) == resolved(old if apply else new), f"Unexpected header style {key:#x}")
        if apply and old != new:
            p["m_Values"] = new
    for header in (outer, inner):
        field(header, 0x2000F, [px(272)], [keyword(2)])    # height: auto
        field(header, 0x20016, [px(272)], [keyword(6)])    # max-height: none
        field(header, 0x20018, [px(272)], [px(272)])      # keep the usual minimum
    # A post-layout transform enlarged the paint bounds without reserving space.
    field(stars, 0x50001, [number(1.2999999523162842)] * 2, [number(1.0)] * 2)
    # Measure each bio line before distributing spare space; a two-line contract
    # or a translated role must be allowed to keep its intrinsic height.
    field(bio, 0x2000A, [px(0)], [keyword(2)])            # flex-basis: auto
    field(bio, 0x2000D, [number(1)], [number(0)])        # flex-shrink: 0


def edit(items, header_only=False):
    obj = named(items, "AlwaysAppliedStyleSheet")
    sheet = obj.read_typetree()
    player_header(sheet, apply=True)
    if not header_only:
        match_geometry(sheet, apply=True)
    return [(obj, sheet)]


def check_styles(directory, header_only=False):
    _, items = objects(directory / PLATFORM / STYLE)
    sheet = named(items, "AlwaysAppliedStyleSheet").read_typetree()
    player_header(sheet)
    if not header_only:
        match_geometry(sheet)


def build(source, output, header_only=False):
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(source),
          "Choose a new output directory outside the R7.1 input")
    verify(source, "r7_1")
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        staged = Path(work) / "skin"
        copy_assets(source, staged)
        update_catalog(staged, [rebuild(staged / PLATFORM / STYLE, lambda items: edit(items, header_only))])
        check_styles(staged, header_only)
        verify(staged, "r7_1_header" if header_only else "r7_2")
        staged.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, nargs="?", help="new directory for the rebuilt skin")
    parser.add_argument("--header-only", action="store_true", help="only apply the player header fix to R7.1")
    args = parser.parse_args()
    if args.output:
        build(args.source, args.output, args.header_only)
    else:
        check_styles(args.source, args.header_only)
        verify(args.source, "r7_1_header" if args.header_only else "r7_2")
