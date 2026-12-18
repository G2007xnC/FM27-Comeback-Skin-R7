#!/usr/bin/env python3
"""Rebuild and hash-check R7.6.2's resource streams from user-supplied files. No installer is read or run."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected, label):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"{label} does not match R7.6.2's recorded SHA-256.")
    return data


def gzip_r7(data):
    # Original gzip settings: levels 9, mtime 0, OS byte 10 (NTFS). Fix wrapper bytes across platforms.
    compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
    body = compressor.compress(data) + compressor.flush()
    return bytes.fromhex("1f8b080000000000020a") + body + struct.pack("<II", zlib.crc32(data), len(data) & 0xFFFFFFFF)


def git_records(source, target, scratch):
    proc = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-c", "diff.external=", "diff", "--no-index",
         "--no-ext-diff", "--no-textconv", "--binary", "--", str(source), str(target)],
        cwd=scratch, capture_output=True, check=False,
    )
    if proc.returncode != 1:
        raise ValueError(f"Git did not produce the expected difference for {source.name} (code {proc.returncode}).")
    out = []
    for kind, size, lines in re.findall(rb"(delta|literal) (\d+)\r?\n((?:[^\r\n]+\r?\n)+)", proc.stdout):
        compressed = bytearray()
        for line in lines.splitlines():
            lead = line[0]
            if 65 <= lead <= 90:
                n = lead - 64
            elif 97 <= lead <= 122:
                n = lead - 70
            else:
                raise ValueError("Invalid Git binary patch record.")
            compressed.extend(base64.b85decode(line[1:])[:n])
        content = zlib.decompress(compressed)
        if len(content) != int(size):
            raise ValueError("Git binary patch length mismatch.")
        out.append((int(kind == b"delta"), content))
    if out and len(out) != 2:
        raise ValueError("Expected forward and reverse Git binary records.")
    return out


def encoded(kind, blob):
    return gzip_r7(bytes([kind]) + blob)


def plan(file0, file1, stock, skin, hashes, scratch):
    records = git_records(file0, file1, scratch) or [(0, skin), (0, stock)]
    fwd, rev = [encoded(*r) for r in records]
    raw0, raw1 = encoded(0, stock), encoded(0, skin)
    choices = [(1, [raw0, fwd]), (2, [raw1, rev]), (3, [raw0, raw1])]
    if not (set(hashes[2:]) - {"", *hashes[:2]}):
        xor = (int.from_bytes(stock, "little") ^ int.from_bytes(skin, "little")).to_bytes(max(len(stock), len(skin)), "little")
        choices.extend([(4, [fwd, rev]), (5, [encoded(2, xor)])])
    return min(choices, key=lambda x: sum(map(len, x[1])))


def reconstruct(args):
    expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    src = args.installer_source.resolve(strict=True)
    # Git can normalize line endings on checkout.
    canonical = {}
    for name, checksum in expected["lf_source_sha256"].items():
        data = (src / name).read_bytes().replace(b"\r\n", b"\n")
        if digest(data) != checksum:
            raise ValueError(f"Unexpected installer source: {name}")
        canonical[name] = data
    cat = canonical["Files.cs"].decode("ascii")
    ref_plans = canonical["Plans.cs"].decode("ascii")
    rows = re.findall(r'new Entry\(@"([^"]+)", ((?:"[0-9a-f]{64}", ){2,}"[0-9a-f]{64}")\)', cat)
    if len(rows) != 14 or len({row[0] for row in rows}) != 14:
        raise ValueError("Expected 14 entries in the R7.6.2 catalog.")
    aux = expected["aux_inputs"]
    mapping = checked(args.club_data / "team_map.txt", aux["team_map.txt"], "Team mapping")
    blank = checked(args.club_data / "fmet_city_none.png", aux["fmet_city_none.png"], "City placeholder")
    stadium = checked(args.club_data / "fmet_std_none.png", aux["fmet_std_none.png"], "Stadium placeholder")
    if blank != stadium:
        raise ValueError("Original placeholders must match for this R7 payload.")
    license_data = checked(args.font_license, aux["font-license"], "Original font license bytes")
    if args.output and args.output.exists():
        raise ValueError("Choose a new private output directory; nothing was overwritten.")
    with tempfile.TemporaryDirectory(prefix="fm27-r7-records-") as workdir:
        scratch = Path(workdir)
        records = scratch / "payload"; records.mkdir()
        plans = []
        for i, (rel, catalog_hashes) in enumerate(rows):
            if not rel.startswith("fm_Data/") or ".." in Path(rel).parts or "\\" in rel:
                raise ValueError("Unexpected catalog path.")
            hashes = re.findall(r'"([0-9a-f]*)"', catalog_hashes)
            p0 = (args.stock / rel).resolve(strict=True)
            p1 = (args.skin / rel).resolve(strict=True)
            p2 = (args.no_map / rel).resolve(strict=True)
            stock = checked(p0, hashes[2], f"Stock {rel}")
            skin = checked(p1, hashes[0], f"Standard {rel}")
            no_map = checked(p2, hashes[1], f"No map {rel}")
            mode, blobs = plan(p0, p1, stock, skin, [hashes[0], hashes[2], hashes[1], *hashes[3:]], scratch)
            plans.append([mode, len(stock), len(skin), 0 if skin == no_map else len(no_map)])
            if skin != no_map:
                choices = [encoded(0, no_map)]
                delta = git_records(p1, p2, scratch)
                if delta:
                    choices.append(encoded(*delta[0]))
                (records / f"g{i}_nomap").write_bytes(min(choices, key=len))
            for j, blob in enumerate(blobs):
                (records / f"g{i}_{j}").write_bytes(blob)
        for name, data in [("team", mapping), ("blank", blank), ("license", license_data)]:
            (records / name).write_bytes(gzip_r7(data))
        rows_csharp = "".join("    new int[]{" + ",".join(map(str, row)) + "},\n" for row in plans)
        generated = "internal static class Plans { internal static readonly int[][] Rows = {\n" + rows_csharp + "};}\n"
        if generated != ref_plans:
            raise ValueError(f"Plans.cs mismatch with zlib {zlib.ZLIB_RUNTIME_VERSION}. Use the Python, zlib and Git versions recorded in expected.json.")
        # The optional add-ons have independent inputs. Copy only the nine verified streams.
        for key in ("fullWidth", "scoreText", "boardFiles",
                    *(f"s{i}board_{edition}" for i in (0, 1, 13) for edition in ("map", "no_map"))):
            blob = checked(args.patches / key, expected["payload"][key]["sha256"], key)
            (records / key).write_bytes(blob)
        result = {p.name: {"bytes": p.stat().st_size, "sha256": digest(p.read_bytes())} for p in records.iterdir()}
        if result != expected["payload"]:
            bad = sorted(k for k in set(result) | set(expected["payload"]) if result.get(k) != expected["payload"].get(k))
            raise ValueError("Payload SHA-256 verification failed for " + ", ".join(bad) + ". Check Git/zlib versions.")
        if args.output:
            shutil.copytree(records, args.output)
    return len(result)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--patches", required=True, type=Path, help="verified optional streams from the patch build or exported installer")
    ap.add_argument("--stock", required=True, type=Path, help="directory containing the stock 27.2.1 fm_Data tree")
    ap.add_argument("--skin", required=True, type=Path, help="directory containing the published R7.6.2 fm_Data tree")
    ap.add_argument("--no-map", required=True, type=Path, help="directory containing the R7.6.2 no-map fm_Data tree")
    ap.add_argument("--club-data", required=True, type=Path, help="original clubpics directory")
    ap.add_argument("--font-license", required=True, type=Path, help="original Archivo font license file")
    ap.add_argument("--installer-source", type=Path, default=HERE.parent / "installer", help="published installer C# directory")
    ap.add_argument("--output", type=Path, help="optional new directory to retain the verified streams")
    args = ap.parse_args()
    try:
        n = reconstruct(args)
    except (OSError, ValueError, zlib.error, subprocess.SubprocessError) as e:
        ap.exit(1, f"ERROR: {e}\n")
    print(f"PASS: 14 stock and 28 skin inputs verified. Reconstructed {n} matching streams and the published Plans.cs.")


if __name__ == "__main__":
    main()
