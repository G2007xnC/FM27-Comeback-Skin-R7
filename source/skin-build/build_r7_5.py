"""Build R7.5 from the released R7.3 assets."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build_r7_1 import rebuild
from build_r7_3 import CHANGED as PREVIOUS_PATHS
from package_r7_1 import write_package
from pipeline import AA, MANIFEST, PLATFORM, STYLE, WORLD, copy_assets, update_catalog, verify
from player_report import edit_contract, report_layout
from player_chart import dna_style
from per90 import edit_p90, p90_style
from trip_text import trip_layout
from pre_match import add_city_keys, index_cities
from page_layout import (MATCH_MENUS, WORLD_MENUS, edit_reports, edit_world,
                       mark_match_menus, report_guids, scoped_style)
from template_bindings import edit_components, edit_sidebar
from tactics import edit_tactics, tactics_style
from unity_bundle import catalog_record, check, unity_hash
from verify_r7_1 import GLOBAL, MATCH, named

CHANGED = PREVIOUS_PATHS | {PLATFORM / GLOBAL, PLATFORM / MATCH}


def edit_style(items, cities):
    asset = named(items, "AlwaysAppliedStyleSheet")
    sheet = asset.read_typetree()
    scoped_style(sheet)
    add_city_keys(sheet, *index_cities(sheet, cities))
    report_layout(sheet, apply=True)
    tactics_style(sheet)
    dna_style(sheet)
    p90_style(sheet)
    trip_layout(sheet, apply=True)
    return [(asset, sheet)]


def build(source, output, cities, custom=False):
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and not output.is_relative_to(source), "Choose a new output directory")
    verify(source, "r7_3")
    rows = json.loads(cities.read_text("utf8"))
    with TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work) / "skin"
        copy_assets(source, stage)
        platform = stage / PLATFORM
        reports = report_guids(platform)
        update_catalog(stage, [
            rebuild(platform / WORLD, lambda items: [
                *edit_world(items), *edit_reports(items, reports, 207),
                *mark_match_menus(items, WORLD_MENUS), *edit_tactics(items),
                *edit_sidebar(items), *edit_components(items), *edit_p90(items)]),
            rebuild(platform / GLOBAL, lambda items: [
                *edit_reports(items, reports, 5, history=True), *edit_contract(items)]),
            rebuild(platform / MATCH, lambda items: mark_match_menus(items, MATCH_MENUS)),
            rebuild(platform / STYLE, lambda items: edit_style(items, rows)),
        ])
        if not custom:
            verify(stage, "r7_5")
        catalog = (stage / AA / "catalog.bin").read_bytes()
        check(unity_hash(catalog) == (stage / AA / "catalog.hash").read_bytes(), "Invalid catalog")
        for bundle in (stage / PLATFORM).glob("*.bundle"):
            check(catalog.count(catalog_record(bundle)) == 1, "Missing record for " + bundle.name)
        stage.rename(output)


def package(skin, output, patch):
    verify(skin, "r7_5")
    paths = {Path(row["path"]) for row in MANIFEST if not patch or row["r7_5"] != row["r7_4"]}
    check((paths == CHANGED) if patch else len(paths) == 14, "Unexpected package contents")
    write_package(output, {p.as_posix(): (skin / p).read_bytes() for p in paths})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    builder = commands.add_parser("build")
    builder.add_argument("source", type=Path)
    builder.add_argument("output", type=Path)
    builder.add_argument("--cities", type=Path, required=True, help="private city_inputs.py output")
    builder.add_argument("--custom", action="store_true", help="allow alternate localization inputs")
    packer = commands.add_parser("package")
    packer.add_argument("source", type=Path)
    packer.add_argument("output", type=Path)
    packer.add_argument("--patch", action="store_true")
    args = parser.parse_args()
    if args.command == "build":
        build(args.source, args.output, args.cities, args.custom)
    else:
        package(args.source, args.output, args.patch)
