"""Read, serialize and recatalog the UnityFS bundles used by this skin."""
import hashlib
import io
import struct
import zlib
import UnityPy
import lz4.block
from UnityPy.helpers import TypeTreeHelper

def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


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


