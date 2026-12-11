"""Package the verified R7.1 resources for manual installation using Python 3."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]


def package(output):
    manifest = json.loads((ROOT / "manifests/assets.json").read_text("utf-8"))
    entries = {}
    for row in manifest:
        path = row["path"]
        data = (ROOT / "skin" / path).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != row["r7_1_sha256"]:
            raise ValueError(f"R7.1 hash mismatch for {path}")
        entries[path] = data
    if len(entries) != 14:
        raise ValueError("Expected 14 unique R7.1 files")
    if any(not path.startswith("fm_Data/") for path in entries):
        raise ValueError("Unexpected game path")
    write_package(output, entries)


def write_package(output, entries):
    # Keep attribution with the download without copying unrelated files into the game.
    notice = (ROOT / "THIRD_PARTY_NOTICE.md").read_text("utf-8").encode("utf-8")
    license_data = (ROOT / "licenses/Archivo-OFL-1.1.txt").read_bytes()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp) / "package.zip"
        with ZipFile(archive, "w") as z:
            z.comment = notice + b"\n\n" + license_data
            for name, data in sorted(entries.items()):
                # Use fixed metadata and compression settings for reproducible release builds.
                info = ZipInfo(name, (2026, 12, 11, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(archive) as z:
            if z.testzip() or z.namelist() != sorted(entries) or any(z.read(k) != v for k, v in entries.items()):
                raise ValueError("Archive verification failed")
        archive.replace(output)
    print(hashlib.sha256(output.read_bytes()).hexdigest(), output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="destination ZIP")
    package(parser.parse_args().output.resolve())
