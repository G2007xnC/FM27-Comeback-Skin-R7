"""Reproduce the R3 main-menu stylesheet and the R4 career-row repair."""
import argparse
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skin-build"))
from pipeline import AA, PLATFORM, MANIFEST, WORLD, copy_assets
from unity_bundle import catalog_record, check, sha, unity_hash
from career_row import append_catalog, bundle_bytes, remove_catalog
from footer import style_bytes

# These R3 SHA-256 values come from the R4 installer's upgrade table.
# Its other eleven R3 hashes match R4.
R3_CHANGED = {
    "catalog.bin": "775d1ca9d474f1b1ab25d6cea5c551cc19906697d6c362f5f4bf574dc9a3f5fd",
    "catalog.hash": "4b5d744b34a24eff0795ee3586839f9f8357454aaa19ee6044cc9c1745dabb52",
    WORLD: "17418afe3c072c82f5bf957af879938dc839ee6b2e504e879fcfcaedd95e7920",
}


def verify_tree(root, r3):
    for row in MANIFEST:
        p = root / row["path"]
        expected = R3_CHANGED.get(p.name, row["r4"]) if r3 else row["r4"]
        check(sha(p.read_bytes()) == expected, f"Unexpected SHA-256 for {p.name}")


def transform(source, output, donor=None):
    """Always verify all fourteen files before and after the operation."""
    source, output = source.resolve(strict=True), output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(source),
          "Choose an unused output path outside the source tree")
    if donor is not None:
        donor = donor.resolve(strict=True) / WORLD
        expected, = [r["legacy"] for r in MANIFEST if Path(r["path"]).name == WORLD]
        check(sha(donor.read_bytes()) == expected, "Expected the original Windows v1.9.6 gameworld bundle")
        check(not output.is_relative_to(donor.parent), "Choose an output outside the donor directory")
    verify_tree(source, r3=donor is not None)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)/"tree"
        copy_assets(source, work)
        p = work / PLATFORM / WORLD
        old_record = catalog_record(p)
        p.write_bytes(bundle_bytes(p, donor))
        new_record = catalog_record(p)
        catalog = work / AA / "catalog.bin"
        digest = work / AA / "catalog.hash"
        data = catalog.read_bytes()
        check(unity_hash(data) == digest.read_bytes(), "Catalog hash mismatch")
        if donor is None:
            data = remove_catalog(data)
        check(data.count(old_record) == 1, "Ambiguous bundle CRC/size entry")
        data = data.replace(old_record, new_record)
        if donor is not None:
            data = append_catalog(data)
        catalog.write_bytes(data)
        digest.write_bytes(unity_hash(data))
        verify_tree(work, r3=donor is None)
        work.rename(output)


def style(source, output, reverse):
    check(output.parent.is_dir() and not output.exists(), "Use a new stylesheet output file")
    data = style_bytes(source, reverse)
    with output.open("xb") as f:
        f.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for name in ("recover-r2-style", "r3-footer", "recover-r3", "r4"):
        sub = subs.add_parser(name)
        sub.add_argument("source", type=Path)
        if name == "r4":
            sub.add_argument("original_skin", type=Path, help="Original v1.9.6 Windows skin/ directory")
        sub.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action in ("recover-r2-style", "r3-footer"):
        style(args.source, args.output, args.action == "recover-r2-style")
        print("Verified output stylesheet SHA-256", sha(args.output.read_bytes()))
    else:
        transform(args.source, args.output, getattr(args, "original_skin", None))
        print("Verified SHA-256 for all 14 output files")


if __name__ == "__main__":
    main()
