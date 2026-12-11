"""Update the repository's manual skin and indexes from the verified R7.3.1 ZIP."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, text):
    path.write_bytes(text.encode("utf-8"))


def update(root, output):
    version = "R7.3.1"
    name = "FM27-Comeback-Skin-27.2.0-" + version
    files = json.loads((output / "skin-files.json").read_text())
    manifest = root / "source/skin-build/assets.json"
    public = root / "manifests/assets.json"
    build_rows = json.loads(manifest.read_text())
    public_rows = json.loads(public.read_text())
    assert {r["path"] for r in build_rows} == set(files) == {r["path"] for r in public_rows}
    with ZipFile(output / (name + ".zip")) as archive:
        assert len(archive.namelist()) == 14 and set(archive.namelist()) == set(files)
        for row in build_rows:
            p = row["path"]
            target = root / "skin" / p
            data = archive.read(p)
            assert digest(target.read_bytes()) == row["r7_3"] and digest(data) == files[p]
            target.write_bytes(data)
            row["r7_3_1"] = files[p]
    for row in public_rows:
        row["r7_3_1_sha256"] = files[row["path"]]
    for path, rows in [(manifest, build_rows), (public, public_rows)]:
        write(path, json.dumps(rows, indent=2) + "\n")
    editor = root / "source/skin-build/skin_editor.py"
    code = editor.read_text(encoding="utf-8")
    versions = '"r7_1_header", "r7_2", "r7_3")'
    assert code.count(versions) == 1
    write(editor, code.replace(versions, '"r7_1_header", "r7_2", "r7_3", "r7_3_1")'))
    base = "https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7.3.1/"
    notes = ("The matchday introduction and team selection use the full page width. "
             "Opening tactics during pre-match preparation hides the sidebar until normal navigation resumes.\n\n"
             "Close FM and extract one ZIP into the folder containing `fm.exe`. "
             "Keep the original game-file backup for restoration.\n\n"
             f"- [Update from R7.3]({base}{name}-Update-from-R7.3.zip) for an existing complete R7.3 installation.\n"
             f"- [Full manual install]({base}{name}.zip) for a fresh installation.\n\n"
             "The Windows setup program in the R7.3 release installs R7.3. "
             "Apply the update after using that installer. To use its Restore Original function after the hotfix, "
             "first restore the four matching R7.3 files from the R7.3 manual ZIP.\n")
    write(output / "release-notes.md", notes)
    rel = root / "release/README.md"
    write(rel, "# R7.3.1 pre-match sidebar hotfix\n\n" + notes + "\n## Download checksums\n\n```text\n" +
          (output / "SHA256SUMS").read_text() + "```\n")
    readme = root / "README.md"
    old = readme.read_text(encoding="utf-8")
    write(readme, "# FM27 Comeback Skin R7.3.1\n\nFor Football Manager 27.2.0 on Windows Steam.\n\n" +
          notes + "\n## Previous R7.3 installer and documentation\n\n" + old.split("\n", 1)[1].lstrip())
    manual = root / "MANUAL-INSTALL.md"
    write(manual, "# Install R7.3.1\n\n" + notes + "\n" + manual.read_text(encoding="utf-8"))
    listing = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    write(root / "SHA256SUMS", "".join(f"{digest((root / p).read_bytes())}  {p}\n"
                                       for p in sorted(listing) if p and p != "SHA256SUMS"))


if __name__ == "__main__":
    update(Path.cwd(), Path(sys.argv[1]))
