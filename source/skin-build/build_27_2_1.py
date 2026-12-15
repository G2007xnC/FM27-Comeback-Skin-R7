"""Port the two 27.2.0 R7.6 variants to Steam 27314995."""
import argparse
from pathlib import Path

from package_r7_1 import write_package
from pipeline import AA, MANIFEST, PLATFORM, WORLD, copy_assets, verify
from unity_bundle import catalog_record, check, objects, unity_hash
from verify_r7_5 import compare_objects
from build_r7_6 import TRIP

DIALOG = "LoadPreviousSavesNoticeDialog"
PREFIX = "FM27-Comeback-Skin-27.2.1-R7.6.1"
EDITIONS = {"r7_6": ".zip", "r7_6_no_map": "-No-PreMatch-Map.zip"}


def catalog(root):
    data = (root / AA / "catalog.bin").read_bytes()
    check(unity_hash(data) == (root / AA / "catalog.hash").read_bytes(), "Invalid catalog hash")
    for row in MANIFEST:
        path = root / row["path"]
        if path.suffix == ".bundle":
            check(data.count(catalog_record(path)) == 1, f"Invalid record for {path.name}")
    return data


def merge_catalog(old, stock, source, target):
    # Keep the R7 row registrations and extra locations. Bring forward every
    # official catalog change, including the external globalobjects bundle.
    base, patch = catalog(old), catalog(stock)
    result = bytearray(catalog(source))
    check(len(base) == len(patch) < len(result), "Unexpected catalog layout")
    offset = base.index(catalog_record(old / PLATFORM / WORLD))
    check(patch.index(catalog_record(stock / PLATFORM / WORLD)) == offset and
          result.index(catalog_record(source / PLATFORM / WORLD)) == offset, "World record moved")
    for i, (a, b) in enumerate(zip(base, patch, strict=True)):
        if a != b and not offset <= i < offset + 8:
            check(result[i] == a, f"Skin/catalog conflict at {i}")
            result[i] = b
    result[offset:offset+8] = catalog_record(target / PLATFORM / WORLD)
    (target / AA / "catalog.bin").write_bytes(result)
    (target / AA / "catalog.hash").write_bytes(unity_hash(result))
    check(catalog(target) == result, "Output catalog mismatch")


def build(old, stock, standard, no_map, output):
    verify(old, "stock")
    verify(stock, "stock_2721")
    original, updated = compare_objects(old, stock, WORLD, {DIALOG})
    pid, = [p for p in updated if updated[p].get_raw_data() != original[p].get_raw_data()]
    output.mkdir(exist_ok=False)
    for version, suffix in EDITIONS.items():
        source = standard if version == "r7_6" else no_map
        verify(source, version)
        target = output / version
        copy_assets(source, target)
        path = target / PLATFORM / WORLD
        bundle, items = objects(path)
        check(items[pid].get_raw_data() == original[pid].get_raw_data(), "Skin changed the dialog")
        items[pid].set_raw_data(updated[pid].get_raw_data())
        path.write_bytes(bundle.save(packer="lz4"))
        _, after = compare_objects(source, target, WORLD, {DIALOG})
        check(after[pid].get_raw_data() == updated[pid].get_raw_data() and
              after[pid].read_typetree() == updated[pid].read_typetree(), "Dialog mismatch")
        merge_catalog(old, stock, source, target)
        verify(target, version + "_2721")
        write_package(output / (PREFIX + suffix),
                      {r["path"]: (target / r["path"]).read_bytes() for r in MANIFEST})
    compare_objects(output / "r7_6", output / "r7_6_no_map", WORLD, set(TRIP))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("stock_2720", "stock_2721", "map_2720", "no_map_2720", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.stock_2720, args.stock_2721, args.map_2720, args.no_map_2720, args.output)
