"""Build the R7 asset snapshot in a new directory from the matching R5 assets."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import tempfile
import zlib

import lz4.block
import UnityPy
from UnityPy.helpers import TypeTreeHelper


AA = Path("fm_Data/StreamingAssets/aa")
BUNDLE = AA / "StandaloneWindows64/ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle"
TARGET = 756759369436687353
INBOX = "11dfe5d331b10d4aafbec7571141ba3b547bcce3f4d0433c9a8aa666cafa798b"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def edit(tree):
    """Edit only the R5 stadium tile inside the supplied ClubInfoReportBlock."""
    refs = {r["rid"]: r["data"] for r in tree["references"]["RefIds"] if "data" in r}
    targets = [r for r in refs.values() if "fmet-c24-stadium" in r.get("m_Classes", [])]
    check(len(targets) == 1, "Expected one club stadium tile")
    tile = targets[0]
    check(tile["m_Classes"] == ["width-50-percent", "fmet-c24-stadium"], "Unexpected R5 classes")
    check(refs[tile["m_Parent"]["rid"]]["m_Classes"] == ["fmet-c24-right"], "Unexpected parent")
    children = [refs[c["rid"]] for c in tile["m_Children"]]
    check(len(children) == 2 and any("fmet-stadium-section" in c["m_Classes"] for c in children),
          "Unexpected stadium contents")
    tile["m_Classes"].remove("width-50-percent")


def objects(path):
    bundle = UnityPy.load(path.read_bytes()).file
    (serialized,) = [f for f in bundle.files.values() if hasattr(f, "objects")]
    return bundle, serialized.objects


def save_object(obj, tree):
    # The R5 type tree includes empty managed references with no data payload.
    original = TypeTreeHelper.write_value

    def writer(value, node, stream, config):
        if node.m_Type == "ReferencedObject" and not value["type"]["class"]:
            for child in node.m_Children:
                if child.m_Type != "ReferencedObjectData":
                    original(value[child.m_Name], child, stream, config)
            if TypeTreeHelper.metaflag_is_aligned(node.m_MetaFlag):
                stream.align_stream()
            return
        return original(value, node, stream, config)

    TypeTreeHelper.write_value = writer
    try:
        obj.save_typetree(tree)
    finally:
        TypeTreeHelper.write_value = original


def catalog_record(path):
    f = io.BytesIO(path.read_bytes())

    def cstr():
        out = bytearray()
        while True:
            c = f.read(1)
            check(bool(c), "Truncated bundle header")
            if c == b"\0":
                return bytes(out)
            out.extend(c)

    def decode(data, flags, size):
        method = flags & 63
        check(method in (0, 2, 3), "Unexpected UnityFS compression")
        data = lz4.block.decompress(data, uncompressed_size=size) if method else data
        check(len(data) == size, "Invalid block length")
        return data

    check(cstr() == b"UnityFS", "Expected a UnityFS bundle")
    f.read(4)
    cstr()
    cstr()
    size, packed, raw, flags = struct.unpack(">QIII", f.read(20))
    check(size == path.stat().st_size, "Invalid bundle size")
    f.seek(-f.tell() % 16, 1)
    start = f.tell()
    if flags & 128:
        f.seek(size - packed)
    blocks = decode(f.read(packed), flags, raw)
    if flags & 128:
        f.seek(start)
    if flags & 512:
        f.seek(-f.tell() % 16, 1)
    count, = struct.unpack_from(">I", blocks, 16)
    crc = 0
    for i in range(count):
        u, c, flag = struct.unpack_from(">IIH", blocks, 20 + i * 10)
        crc = zlib.crc32(decode(f.read(c), flag, u), crc)
    return struct.pack("<II", crc & 0xffffffff, size)


def unity_hash(data):
    # SpookyHash V2, long input, unseeded, little-endian as stored in catalog.hash.
    check(len(data) >= 192, "Expected a full 27.2.0 catalog")
    mask = 2**64 - 1
    state = [0, 0, 0xdeadbeefdeadbeef] * 4

    def rot(x, n):
        return ((x << n) | (x >> (64 - n))) & mask

    end = len(data) // 96 * 96
    for words in struct.iter_unpack("<12Q", data[:end]):
        for i, r in enumerate((11, 32, 43, 31, 17, 28, 39, 57, 55, 54, 22, 46)):
            j = (i + 11) % 12
            state[i] = (state[i] + words[i]) & mask
            state[(i + 2) % 12] ^= state[(i + 10) % 12]
            state[j] ^= state[i]
            state[i] = rot(state[i], r)
            state[j] = (state[j] + state[(i + 1) % 12]) & mask
    n = len(data) - end
    tail = data[end:] + bytes(95 - n) + bytes([n])
    state = [(x + y) & mask for x, y in zip(state, struct.unpack("<12Q", tail))]
    for _ in range(3):
        for i, r in enumerate((44, 15, 34, 21, 38, 33, 10, 13, 38, 53, 42, 54)):
            j, k = (i + 11) % 12, (i + 1) % 12
            state[j] = (state[j] + state[k]) & mask
            state[(i + 2) % 12] ^= state[j]
            state[k] = rot(state[k], r)
    return struct.pack("<QQ", *state[:2]).hex().encode("ascii")


def rebuild(r5, output):
    manifest = Path(__file__).resolve().parents[2] / "manifests/assets.json"
    rows = json.loads(manifest.read_text("utf-8"))
    check(len(rows) == 14, "Expected 14 assets")
    r5, output = r5.resolve(strict=True), output.resolve()
    check(not output.exists() and output.parent.is_dir(), "Choose a new directory in an existing parent")
    for row in rows:
        rel = Path(row["path"])
        check(not rel.is_absolute() and ".." not in rel.parts and rel.is_relative_to(AA),
              "Unsafe manifest path")
        check(sha((r5 / rel).read_bytes()) == row["r5_sha256"], "R5 input mismatch: " + str(rel))
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        target = Path(temp) / "assets"
        for row in rows:
            rel = row["path"]
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(r5 / rel, target / rel)
        bundle, original = objects(r5 / BUNDLE)
        check(len(original) == 10290 and original[TARGET].peek_name() == "ClubInfoReportBlock",
              "Unexpected gameworld bundle")
        inbox, = [o for o in original.values() if o.peek_name() == "PortalMessagesTabContent"]
        check(sha(inbox.get_raw_data()) == INBOX, "Unexpected R5 inbox")
        tree = original[TARGET].read_typetree()
        edit(tree)
        save_object(original[TARGET], tree)
        (target / BUNDLE).write_bytes(bundle.save(packer="lz4"))
        old = (r5 / AA / "catalog.bin").read_bytes()
        check(unity_hash(old) == (r5 / AA / "catalog.hash").read_bytes(), "Unexpected starting catalog hash")
        src, dst = catalog_record(r5 / BUNDLE), catalog_record(target / BUNDLE)
        check(old.count(src) == 1, "Could not identify a unique bundle record")
        new = old.replace(src, dst)
        (target / AA / "catalog.bin").write_bytes(new)
        (target / AA / "catalog.hash").write_bytes(unity_hash(new))
        for row in rows:
            check(sha((target / row["path"]).read_bytes()) == row["r7_sha256"],
                  "Output differs from released R7: " + row["path"])
        target.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("r5_assets", type=Path, help="R5 directory containing fm_Data")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    rebuild(args.r5_assets, args.output)
