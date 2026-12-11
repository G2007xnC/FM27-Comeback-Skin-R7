"""Build the R7.4 pre-match update from the released R7.3 assets."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build_r7_1 import rebuild
from build_r7_3 import CHANGED
from package_r7_1 import write_package
from pipeline import AA, MANIFEST, PLATFORM, STYLE, WORLD, copy_assets, update_catalog, verify
from pre_match import add_city_keys, edit_world, index_cities, scoped_style
from unity_bundle import catalog_record, check, unity_hash
from verify_r7_1 import named


def edit_style(items, cities):
    asset = named(items, "AlwaysAppliedStyleSheet")
    sheet = asset.read_typetree()
    scoped_style(sheet)
    add_city_keys(sheet, *index_cities(sheet, cities))
    return [(asset, sheet)]


def build(source, output, cities, custom=False):
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and not output.is_relative_to(source), "Choose a new output directory")
    verify(source, "r7_3")
    rows = json.loads(cities.read_text("utf8"))
    with TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work) / "skin"
        copy_assets(source, stage)
        update_catalog(stage, [rebuild(stage / PLATFORM / WORLD, edit_world),
                               rebuild(stage / PLATFORM / STYLE, lambda items: edit_style(items, rows))])
        if not custom:
            verify(stage, "r7_4")
        catalog = (stage / AA / "catalog.bin").read_bytes()
        check(unity_hash(catalog) == (stage / AA / "catalog.hash").read_bytes(), "Invalid catalog")
        for bundle in (stage / PLATFORM).glob("*.bundle"):
            check(catalog.count(catalog_record(bundle)) == 1, "Missing record for " + bundle.name)
        stage.rename(output)


def package(skin, output, patch):
    verify(skin, "r7_4")
    paths = {Path(row["path"]) for row in MANIFEST if not patch or row["r7_4"] != row["r7_3"]}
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
