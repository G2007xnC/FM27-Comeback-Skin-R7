#!/usr/bin/env python3
"""Statically check R7.6.1's complete PE after neutralizing only its timestamp and compiler-generated module ID."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import uuid

HERE = Path(__file__).resolve().parent



def fail(message):
    raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_pe(path, expected_size):
    if path.stat().st_size != expected_size:
        fail("Unexpected R7.6.1 executable size.")
    return path.read_bytes()


def normalized(data):
    u16 = lambda p: struct.unpack_from("<H", data, p)[0]
    u32 = lambda p: struct.unpack_from("<I", data, p)[0]
    u64 = lambda p: struct.unpack_from("<Q", data, p)[0]
    pe = u32(60)
    if data[:2] != b"MZ" or data[pe:pe+4] != b"PE\0\0":
        fail("Missing PE header.")
    coff = pe + 4
    optional = coff + 20
    sections = optional + u16(coff + 16)
    magic = u16(optional)
    if magic not in (0x10B, 0x20B):
        fail("Unexpected PE optional header.")
    directories = optional + (96 if magic == 0x10B else 112)

    def rva_to_file(addr):
        for i in range(u16(coff + 2)):
            off = sections + i * 40
            start, size, pos = struct.unpack_from("<III", data, off + 12)
            if start <= addr < start + size:
                return pos + addr - start
        fail("Bad PE RVA.")

    cli = rva_to_file(u32(directories + 14 * 8))
    metadata = rva_to_file(u32(cli + 8))
    if data[metadata:metadata+4] != b"BSJB":
        fail("Missing CLR metadata.")
    stream_header = (metadata + 16 + u32(metadata + 12) + 3) & ~3
    pos = stream_header + 4
    streams = {}
    for _ in range(u16(stream_header + 2)):
        off, size = struct.unpack_from("<II", data, pos)
        name_pos = pos + 8; stop = data.index(0, name_pos, name_pos + 32)
        name = data[name_pos:stop].decode("ascii"); pos = (stop + 4) & ~3
        if name in streams or metadata+off+size > len(data):
            fail("Invalid CLR stream bounds.")
        streams[name] = metadata + off, size
    tables = streams["#~"][0]
    mask = u64(tables + 8)
    if not mask & 1:
        fail("No module table.")
    heaps = data[tables + 6]
    module = tables + 24 + 4 * mask.bit_count()
    string_width = 4 if heaps & 1 else 2
    guid_width = 4 if heaps & 2 else 2
    index_pos = module + 2 + string_width
    guid_index = int.from_bytes(data[index_pos:index_pos+guid_width], "little")
    guids, guid_size = streams["#GUID"]
    guid_off = guids + 16 * (guid_index - 1)
    if guid_index < 1 or guid_off + 16 > guids + guid_size:
        fail("MVID is outside #GUID.")
    mvid = uuid.UUID(bytes_le=data[guid_off:guid_off+16])
    prefix = b"<PrivateImplementationDetails>{"
    marker = prefix + str(mvid).upper().encode("ascii") + b"}\0"
    strings, size = streams["#Strings"]
    found = data.find(marker, strings, strings + size)
    if found < 0 or data.count(marker) != 1:
        fail("The compiler's unique MVID type name was not found.")
    fields = ((coff + 4, 4), (guid_off, 16), (found + len(prefix), 36))
    result = bytearray(data)
    for pos, width in fields:
        result[pos:pos+width] = bytes(width)
    return result, fields


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rebuilt", required=True, type=Path, help="installer compiled in original ordinal resource order")
    ap.add_argument("--released", type=Path, help="optional released R7.6.1 installer EXE for a direct byte comparison")
    args = ap.parse_args()
    values = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    try:
        rebuilt = read_pe(args.rebuilt, values["installer_bytes"])
        b, fields = normalized(rebuilt)
        if sha(b) != values["normalized_sha256"]:
            fail("Remaining bytes differ from R7.6.1. Check compiler, sources, payloads, and resource order.")
        if args.released:
            released = read_pe(args.released, values["installer_bytes"])
            if sha(released) != values["installer_sha256"]:
                fail("The comparison EXE does not match the published R7.6.1 release SHA-256.")
            a, other_fields = normalized(released)
            if a != b or fields != other_fields:
                fail("Direct normalized byte comparison failed.")
            count = sum(x != y for pos, width in fields for x, y in zip(rebuilt[pos:pos+width], released[pos:pos+width]))
            print(f"PASS: direct comparison of all {len(rebuilt):,} bytes; {count} differing bytes across the three identified fields.")
        print(f"PASS: normalized SHA-256 {sha(b)}. Raw rebuilt SHA-256 {sha(rebuilt)}.")
    except (OSError, ValueError, IndexError, KeyError, struct.error) as e:
        ap.exit(1, f"ERROR: {e}\n")


if __name__ == "__main__":
    main()
