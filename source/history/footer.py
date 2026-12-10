"""Rebuild the R3 main-menu stylesheet from the exact R2 stylesheet."""
from io import BytesIO
import re
import struct
import lz4.block

from unity_bundle import check, objects, save_object, sha

STYLE_ID = -1868520061851585845
R2_STYLE = "e74bfc4348f33853f7fe554f6e1f0c44e4590e45e6f5b983bbb4addf36304e4b"
R3_STYLE = "eeaa5608eac2a014c11c55c12aa6aea283a0fa0838fee193d6a033556728c88c"


def append_rules(tree):
    """Append the five published rules. Dimensions in this repair use pixels."""
    def value(x):
        if x in ("auto", "none"):
            return dict(m_ValueType=1, valueIndex={"auto": 2, "none": 6}[x])
        if isinstance(x, tuple):
            name, code, item = "dimensions", 3, dict(value=float(x[0]), unit=1)
        elif isinstance(x, int):
            name, code, item = "floats", 2, float(x)
        else:
            name, code, item = "strings", 7, x
        if item not in tree[name]:
            tree[name].append(item)
        return dict(m_ValueType=code, valueIndex=tree[name].index(item))

    def rule(selector, props):
        chain = []
        specificity = 1
        for token in ("#intro-panel " + selector).split():
            parts = []
            for prefix, name in re.findall(r"([.#])([\w-]+)", token):
                parts.append(dict(m_Value=name, m_Type=6 if prefix == "#" else 3))
                specificity += 100 if prefix == "#" else 10
            chain.append(dict(m_Parts=parts, m_PreviousRelationship=2 if chain else 0))
        idx = len(tree["m_Rules"])
        tree["m_Rules"].append(dict(
            m_ComplexSelectors=[dict(m_Specificity=specificity, m_Selectors=chain, ruleIndex=idx)],
            m_Properties=[dict(m_Id=k, m_CustomName="", m_Line=0, m_Values=[value(v)]) for k, v in props],
            line=0))

    for selector in (".shuffle-draft-player-tile-background .tile-title-frame",
                     "#tile-wide-4x2-wc-start .tile-title-frame"):
        rule(selector, [(131087, "auto"), (131096, (27,)), (131094, "none"),
                        (131085, 0), (131101, (1,)), (131098, (0,))])
    rule(".startScreenTile .row-direction-normal.align-items-center.align-self-start",
         [(131096, (23,)), (131087, "auto"), (131085, 0), (131093, (0,)), (131090, (0,))])
    button = ".startScreenTile .buttons-button-tertiary-default"
    rule(button, [(131094, "none"), (131096, (22,)), (131087, "auto"), (131101, (0,)),
                  (131098, (0,)), (131076, (0,)), (131085, 0)])
    rule(button + " .body-md-strong",
         [(131096, (22,)), (131094, "none"), (131087, "auto"), (131085, 0), (65546, "middle-left")])


def repack_128k(blob):
    """Preserve UnityFS metadata and compress its content in historical 128 KiB blocks."""
    f = BytesIO(blob)

    def cstring():
        start = f.tell()
        end = blob.index(b"\0", start)
        f.seek(end + 1)
        return blob[start:end]

    def decode(size, flags, raw_size):
        method = flags & 63
        check(method in (0, 2, 3), "Unexpected UnityFS compression")
        data = f.read(size)
        data = lz4.block.decompress(data, uncompressed_size=raw_size) if method else data
        check(len(data) == raw_size, "Truncated UnityFS block")
        return data

    def compress(data):
        return lz4.block.compress(data, mode="high_compression", compression=9, store_size=False)

    check(cstring() == b"UnityFS", "Expected a UnityFS bundle")
    f.read(4)
    cstring()
    cstring()
    prefix = blob[:f.tell()]
    size, packed, raw, flags = struct.unpack(">QIII", f.read(20))
    check(size == len(blob), "Invalid UnityFS size")
    start = (f.tell() + 15) & ~15
    f.seek(size - packed if flags & 128 else start)
    info = decode(packed, flags, raw)
    if flags & 128:
        f.seek(start)
    if flags & 512:
        f.seek((-f.tell()) % 16, 1)
    count, = struct.unpack_from(">I", info, 16)
    entries = info[20:20 + count * 10]
    data = b"".join(decode(c, code, u) for u, c, code in struct.iter_unpack(">IIH", entries))
    packed_blocks, table = [], bytearray()
    for i in range(0, len(data), 131072):
        block = data[i:i+131072]
        encoded = compress(block)
        code = 3
        if len(encoded) >= len(block):
            encoded, code = block, 0
        table.extend(struct.pack(">IIH", len(block), len(encoded), code))
        packed_blocks.append(encoded)
    new_info = info[:16] + struct.pack(">I", len(packed_blocks)) + table + info[20+count*10:]
    encoded_info = compress(new_info)
    offset = (start + len(encoded_info) + 15) & ~15
    header = prefix + struct.pack(">QIII", offset + sum(map(len, packed_blocks)),
                                  len(encoded_info), len(new_info), 0x243)
    return (header.ljust(start, b"\0") + encoded_info).ljust(offset, b"\0") + b"".join(packed_blocks)


def style_bytes(source, reverse=False):
    check(sha(source.read_bytes()) == (R3_STYLE if reverse else R2_STYLE), "Unexpected input stylesheet")
    bundle, objs = objects(source)
    obj = objs[STYLE_ID]
    tree = obj.read_typetree()
    if reverse:
        check(tree["dimensions"][-1] == dict(value=27.0, unit=1), "Unexpected R3 dimension")
        del tree["m_Rules"][-5:]
        tree["dimensions"].pop()
    else:
        append_rules(tree)
    save_object(obj, tree)
    data = repack_128k(bundle.save(packer="lz4"))
    check(sha(data) == (R2_STYLE if reverse else R3_STYLE), "Historical stylesheet mismatch")
    return data
