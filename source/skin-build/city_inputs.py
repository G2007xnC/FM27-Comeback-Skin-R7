"""Build private city inputs from FM 27.2.0 data. Requires Python 3.14."""
import argparse
from collections import defaultdict
from compression import zstd
import json
import math
from pathlib import Path
import re
import struct


def tables(source, wanted):
    data = source.read_bytes()
    offsets = [m.start() for m in re.finditer(re.escape(b"\x28\xb5\x2f\xfd"), data)]

    def frame(pos):
        return zstd.ZstdDecompressor().decompress(memoryview(data)[pos:])

    index = frame(offsets[-1])
    names = re.findall(rb"([a-zA-Z0-9_]+)\x04\x00\x00\x00\.dat", index)
    if len(names) != len(offsets) - 1:
        raise ValueError("Unsupported FM database container")
    for raw, offset in zip(names, offsets):
        name = raw.decode("ascii")
        if wanted(name):
            yield name, frame(offset)


def localized_names(table, stadium):
    # A stadium has two strings (including an optional competition name)
    # and three bytes of metadata. A city has one string and two bytes.
    count, = struct.unpack_from("<I", table, 8)
    pos = 12
    for _ in range(count):
        key, = struct.unpack_from("<I", table, pos)
        pos += 4
        labels = []
        for _ in range(2 if stadium else 1):
            length, = struct.unpack_from("<I", table, pos)
            pos += 4
            text = table[pos:pos+length].decode("utf8")
            pos += length
            if text or not stadium:
                labels.append(text)
        pos += 3 if stadium else 2
        forms = table[pos-1]
        for _ in range(forms):
            length, = struct.unpack_from("<I", table, pos)
            pos += 4 + length + 3
        yield key, labels
    if pos != len(table):
        raise ValueError("Unexpected end of localized names")


def build(database, overrides):
    world = dict(tables(database / "client_db.dat", lambda k: k in ("table_2", "table_9", "table_21")))
    stadiums = world["table_21"]
    count, = struct.unpack_from("<I", stadiums, 8)
    if len(stadiums) != 22 + 38 * count:
        raise ValueError("Unexpected stadium row size")
    stadium_city = {}
    for i in range(count):
        start = 13 + i * 38
        city, = struct.unpack_from("<i", stadiums, start + 4)
        index, uid, copy = struct.unpack_from("<iii", stadiums, start + 26)
        if i != index or uid != copy or uid in stadium_city or not 0 <= city < 58477:
            raise ValueError("Invalid stadium record")
        stadium_city[uid] = city
    venues = {city: set() for city in stadium_city.values()}
    print(f"{count} stadium records refer to {len(venues)} distinct cities.")
    names = defaultdict(set)
    languages = defaultdict(set)
    for table_name, data in tables(database / "lang_db.dat", lambda k: k.endswith(("_2", "_21"))):
        language, kind = table_name.rsplit("_", 1)
        languages[kind].add(language)
        stadium = kind == "21"
        seen = set()
        for key, labels in localized_names(data, stadium):
            if key in seen or (stadium and key not in stadium_city):
                raise ValueError("Invalid localized record in " + table_name)
            seen.add(key)
            target = venues[stadium_city[key]] if stadium else names[key]
            target.update(labels)
        if len(seen) != (count if stadium else 58477):
            raise ValueError("Incomplete localized records in " + table_name)
    if len(names) != 58477 or len(languages["2"]) != 25 or languages["21"] != languages["2"]:
        raise ValueError("Expected the 2700 city and stadium databases in 25 languages")
    for source in overrides:
        raw = source.read_bytes()
        text = raw.decode("utf16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
        for key, label in re.findall(r'^\s*"CITY_NAME_CHANGE"\s+(\d+)\s+"([^"\r\n]+)"', text, re.M):
            if int(key) in names:
                names[int(key)].add(label)
        for key, label in re.findall(r'^\s*"STADIUM_NAME_CHANGE"\s+(\d+)\s+"([^"\r\n]+)"', text, re.M):
            if int(key) in stadium_city:
                venues[stadium_city[int(key)]].add(label)
    nations = {}
    table = world["table_9"]
    # Database record trailers contain a consecutive index and two matching UIDs.
    for pos in range(len(table) - 12):
        index, uid, copy = struct.unpack_from("<iii", table, pos)
        if index == len(nations) and 1 < uid == copy and not table[pos+12] and (index or uid == 5):
            nations[index] = uid
            if len(nations) == 251:
                break
    if len(nations) != 251 or nations[139] != 765:
        raise ValueError("Unexpected nation index")
    table = world["table_2"]
    if len(table) != 22 + len(names) * 43:
        raise ValueError("Unexpected city row size")
    unplaced = []
    for index in range(len(names)):
        start = 15 + index * 43
        lat, lon, _, nation = struct.unpack_from("<ffBi", table, start)
        row, uid, copy = struct.unpack_from("<iii", table, start+29)
        if index != row or uid != copy or uid not in names:
            raise ValueError("Unexpected city record")
        if nation not in nations or not (abs(lat) < 86 and abs(lon) <= 180 and (lat or lon)):
            if index in venues:
                unplaced.append(uid)
            continue
        # Coordinates in the skin are half of a 4000% Web Mercator map.
        x = 1000 + lon * 1000 / 180
        y = 1000 - math.asinh(math.tan(math.radians(lat))) * 1000 / math.pi
        # Preserve the literal binding key as well as its trimmed form.
        labels = names[uid] | {v.strip() for v in names[uid] if v.strip()}
        yield uid, nations[nation], x, y, sorted(labels), index in venues, sorted(venues.get(index, ()))
    if unplaced:
        print(f"{len(unplaced)} venue cities without a valid projection (UIDs):", *unplaced)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="folder containing client_db.dat and lang_db.dat")
    parser.add_argument("output", type=Path, help="new private intermediate file")
    parser.add_argument("--names", action="append", type=Path, default=[], help="optional city or stadium LNC")
    args = parser.parse_args()
    records = list(build(args.database, args.names))
    with args.output.open("x", encoding="utf8") as handle:
        json.dump(records, handle, ensure_ascii=False)
    print(f"Read {len(records)} city records with coordinates.")
