"""Publish the donor row and inline style in the bundle manifest and catalog."""
from copy import copy, deepcopy
import struct

from unity_bundle import check, objects, save_object

ROW_KEY = b"0c7134a220019b8439760747b8100fe9"
STOCK_ROW_KEY = b"c125fc9b2b62087439ba229af2f7daec"
PRELOAD = b"GameWorldVisualTreeAssetPreload"
ROW_ID, STYLE_ID = -4606240472811661981, -3827574134334253725
STOCK_ROW_ID, STOCK_STYLE_ID = 4798457593473370161, -4558617172974270415


def append_catalog(data):
    """Clone the stock row's two typed locations and append both to its preload label."""
    data = bytearray(data)

    def uint(offset):
        return struct.unpack_from("<I", data, offset)[0]

    def pack(*ints):
        return struct.pack("<" + "I" * len(ints), *ints)

    def append(block):
        offset = len(data)
        data.extend(block)
        return offset

    def key_string(key):
        address = uint(uint(key + 4))
        if 4 <= address <= len(data) - 32 and uint(address - 4) == 32:
            return bytes(data[address:address+32])

    keys = uint(8)
    size = uint(keys - 4)
    old_table = data[keys:keys+size]
    pairs = list(struct.iter_unpack("<II", old_table))
    (old_key, locations), = [(k, v) for k, v in pairs if key_string(k) == STOCK_ROW_KEY]
    check(ROW_KEY not in data and uint(locations-4) == 8, "Unexpected input row entries")
    new_name = append(pack(len(ROW_KEY)) + ROW_KEY) + 4
    old_locations = struct.unpack_from("<2I", data, locations)
    new_locations = []
    for location in old_locations:
        record = list(struct.unpack_from("<7I", data, location))
        check(record[0] == record[1] and data[record[0]:record[0]+32] == STOCK_ROW_KEY,
              "Unexpected reference row location")
        record[:2] = [new_name, new_name]
        new_locations.append(append(pack(*record)))
    wrapper = append(pack(new_name, 0))
    new_key = append(pack(uint(old_key), wrapper))
    by_name = append(pack(8, *new_locations)) + 4
    updated = bytearray(old_table)
    labels = []
    for index, (key, pointer) in enumerate(pairs):
        if key == old_key:
            continue
        length = uint(pointer-4)
        refs = data[pointer:pointer+length]
        items = {n for (n,) in struct.iter_unpack("<I", refs)}
        extra = [new for old, new in zip(old_locations, new_locations) if old in items]
        if not extra:
            continue
        address = uint(uint(key+4))
        label = bytes(data[address:address+uint(address-4)])
        check(label == PRELOAD and len(extra) == 2, "Unexpected row preload group")
        labels.append(label)
        location = append(pack(length + 4*len(extra)) + refs + pack(*extra)) + 4
        struct.pack_into("<I", updated, index*8 + 4, location)
    check(labels == [PRELOAD], "Could not uniquely identify the preload group")
    new_table = append(pack(size+8) + updated + pack(new_key, by_name)) + 4
    struct.pack_into("<I", data, 8, new_table)
    return bytes(data)


def remove_catalog(data):
    """Undo the append-only registrations in a hash-verified R4 catalog."""
    start = data.index(ROW_KEY) - 4
    check(data[start:start+4] == struct.pack("<I", 32), "Unexpected R4 name entry")
    prefix = bytearray(data[:start])
    # The original 27.2.0 catalog keeps its key table immediately after the header.
    struct.pack_into("<I", prefix, 8, 36)
    return bytes(prefix)


def bundle_bytes(source, donor=None):
    bundle, objs = objects(source)
    (manifest,) = [o for o in objs.values() if o.type.name == "AssetBundle"]
    table = manifest.read_typetree()
    key = ROW_KEY.decode("ascii")
    if donor is None:
        registered = [v for k, v in table["m_Container"] if k == key]
        (start,) = {v["preloadIndex"] for v in registered}
        check({v["asset"]["m_PathID"] for v in registered} == {ROW_ID, STYLE_ID} and
              start + 4 == len(table["m_PreloadTable"]), "Unexpected R4 preload table")
        table["m_Container"] = [(k, v) for k, v in table["m_Container"] if k != key]
        del table["m_PreloadTable"][start:]
        for i in (ROW_ID, STYLE_ID):
            del objs[i]
    else:
        _, donor_objs = objects(donor)
        (upstream,) = [o for o in donor_objs.values() if o.type.name == "AssetBundle"]
        check([e.path for e in manifest.assets_file.externals] == [e.path for e in upstream.assets_file.externals],
              "Donor external references do not match")
        original = upstream.read_typetree()
        entries = [(k, deepcopy(v)) for k, v in original["m_Container"] if k == key]
        check({v["asset"]["m_PathID"] for _, v in entries} == {ROW_ID, STYLE_ID} and
              all(k != key for k, _ in table["m_Container"]), "Unexpected donor or target registration")
        (start,) = {v["preloadIndex"] for _, v in entries}
        check(all(v["preloadSize"] == 4 for _, v in entries), "Unexpected donor preload length")
        for _, record in entries:
            record["preloadIndex"] = len(table["m_PreloadTable"])
        table["m_Container"].extend(entries)
        table["m_Container"].sort(key=lambda row: row[0])
        table["m_PreloadTable"].extend(original["m_PreloadTable"][start:start+4])
        for target, template in ((ROW_ID, STOCK_ROW_ID), (STYLE_ID, STOCK_STYLE_ID)):
            check(target not in objs and donor_objs[target].type_id == objs[template].type_id,
                  "Unexpected donor object type")
            obj = copy(objs[template])
            obj.path_id = target
            obj.set_raw_data(donor_objs[target].get_raw_data())
            objs[target] = obj
    save_object(manifest, table)
    return bundle.save(packer="lz4hc" if donor else "lz4")
