"""Check historical release hashes with private, local, read-only inputs."""
import argparse
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

from history import check, transform, style, sha
from pipeline import AA, PLATFORM, MANIFEST, STYLE, WORLD
from footer import append_rules, R2_STYLE, R3_STYLE
from career_row import ROW_ID, STYLE_ID, ROW_KEY, STOCK_ROW_KEY, PRELOAD, append_catalog, remove_catalog
from unity_bundle import objects, unity_hash


class FooterScope(unittest.TestCase):
    def test_only_five_scoped_rules(self):
        baseline = {"untouched": True}
        tree = {"m_Rules": [baseline], "dimensions": [], "floats": [], "strings": []}
        append_rules(tree)
        self.assertIs(tree["m_Rules"][0], baseline)
        self.assertEqual(len(tree["m_Rules"]), 6)
        for i, rule in enumerate(tree["m_Rules"][1:], 1):
            selector, = rule["m_ComplexSelectors"]
            self.assertEqual(selector["ruleIndex"], i)
            self.assertEqual(selector["m_Selectors"][0]["m_Parts"], [{"m_Type": 6, "m_Value": "intro-panel"}])
            self.assertTrue(all(s["m_PreviousRelationship"] == 2 for s in selector["m_Selectors"][1:]))


    def test_synthetic_catalog_registers_both_typed_locations(self):
        # A tiny catalog invented for this test. All integers and records are generated here.
        original = bytearray(52)
        struct.pack_into("<I", original, 8, 36)
        struct.pack_into("<I", original, 32, 16)

        def ints(*values):
            return struct.pack("<" + "I"*len(values), *values)

        def add(data):
            i = len(original)
            original.extend(data)
            return i

        def key(text):
            text_address = add(ints(len(text)) + text) + 4
            wrapper = add(ints(text_address, 0))
            return text_address, add(ints(123, wrapper))

        source_name, source_key = key(STOCK_ROW_KEY)
        _, group_key = key(PRELOAD)
        existing = [add(ints(source_name, source_name, kind, 17, 18, 19, 20)) for kind in (7, 9)]
        by_name = add(ints(8, *existing)) + 4
        unrelated = 6789
        by_label = add(ints(12, unrelated, *existing)) + 4
        struct.pack_into("<4I", original, 36, source_key, by_name, group_key, by_label)
        result = append_catalog(original)
        table, = struct.unpack_from("<I", result, 8)
        size, old_key, old_locs, group, new_group, new_key, new_locs = struct.unpack_from("<7I", result, table-4)
        self.assertEqual((size, old_key, old_locs, group), (24, source_key, by_name, group_key))
        length, first, second = struct.unpack_from("<3I", result, new_locs-4)
        self.assertEqual(length, 8)
        self.assertEqual(struct.unpack_from("<6I", result, new_group-4), (20, unrelated, *existing, first, second))
        wrapper, = struct.unpack_from("<I", result, new_key+4)
        address, = struct.unpack_from("<I", result, wrapper)
        self.assertEqual(result[address:address+32], ROW_KEY)
        for i, kind in ((first, 7), (second, 9)):
            self.assertEqual(struct.unpack_from("<7I", result, i), (address, address, kind, 17, 18, 19, 20))
        self.assertEqual(remove_catalog(result), original)


def integration(r4, original):
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        r3, rebuilt = tmp / "r3", tmp / "r4"
        transform(r4, r3)
        transform(r3, rebuilt, original)
        for row in MANIFEST:
            key = row["path"]
            check((r4/key).read_bytes() == (rebuilt/key).read_bytes(), f"R4 byte mismatch for {key}")
        print("PASS 14 R3 release hashes, 14 R4 release hashes, 14 direct R4 byte comparisons")
        r2_style, r3_style = tmp/"r2-style.bundle", tmp/"r3-style.bundle"
        style(r3 / PLATFORM / STYLE, r2_style, True)
        style(r2_style, r3_style, False)
        check(sha(r2_style.read_bytes()) == R2_STYLE and sha(r3_style.read_bytes()) == R3_STYLE and
              r3_style.read_bytes() == (r3/PLATFORM/STYLE).read_bytes(), "Stylesheet round trip mismatch")
        print("PASS R2 stylesheet release hash and R3 stylesheet identical after applying five rules")
        _, before = objects(r3 / PLATFORM / WORLD)
        _, after = objects(rebuilt / PLATFORM / WORLD)
        _, donor = objects(original / WORLD)
        extra = {ROW_ID, STYLE_ID}
        check(set(after) - set(before) == extra and not set(before)-set(after), "Object inventory changed")
        check(all(after[i].get_raw_data() == donor[i].get_raw_data() for i in extra), "Donor parity failed")
        (manifest,) = [i for i in before if before[i].type.name == "AssetBundle"]
        check(all(before[i].get_raw_data() == after[i].get_raw_data() for i in before if i != manifest),
              "Another existing object changed")
        print("PASS both new objects match the supplied donor and all pre-existing non-manifest objects match R3")
        data = (rebuilt/AA/"catalog.bin").read_bytes()
        check(ROW_KEY in data and PRELOAD in data and unity_hash(data) == (rebuilt/AA/"catalog.hash").read_bytes(),
              "Catalog checks failed")
        print("PASS catalog names and digest")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--r4", type=Path)
    ap.add_argument("--original-skin", type=Path)
    args = ap.parse_args()
    if bool(args.r4) != bool(args.original_skin):
        ap.error("Supply both input directories or neither")
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(FooterScope))
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.r4:
        integration(args.r4, args.original_skin)
