# Rebuild and verify the R7 English installer

These tools reconstruct all 23 embedded payloads using your own inputs, compile the seven published C# files, and compare the resulting EXE with the R7 release. They do not execute either installer. No original game assets, image packs, installers or compressed payloads are included in this directory.

The matching public R7 source revision is `de4ae7b38a5832ff9385d3424932ffa491d7dbca`. The identifiers for the released archive, executable, individual streams and normalized executable are in [expected.json](expected.json). [The checks performed](verification.md) include a complete fresh build and a direct comparison with the released EXE.

## Required inputs

| Input | What to provide |
|---|---|
| Stock FM27 Windows Steam 27.2.0 files | A private copy containing the 14 original paths named in `source/installer/Files.cs`, starting at `fm_Data/`. Unrecognized hashes are rejected. No save or game executable is needed. |
| R7 skin files | The public R7 `skin/` directory, also starting at `fm_Data/`. |
| Original picture mapping data | The original 1.9.6 `clubpics/` directory containing `team_map.txt`, `fmet_city_none.png` and `fmet_std_none.png`. Both placeholders must match. External photo collections are unnecessary. |
| Archivo font notice | The unmodified original license bytes. The R7 repository's `licenses/Archivo-OFL-1.1.txt` matches the required bytes. |
| Installer source | `source/installer/` from R7, including the seven C# files and `Setup.manifest`. |
| Tools | Python 3.10+ and Git on PATH for the cross-platform payload builder and Python verifier. Building the Windows EXE requires Windows, PowerShell and the 64-bit .NET Framework 4.x C# compiler with the WPF reference assemblies. |

The file formats are portable. Byte-identical compression also depends on Git and zlib behavior. The validation run used 64-bit Windows, CPython 3.12.14, classic zlib 1.3.2 and Git 2.55.0.windows.5. A second check with CPython 3.14.3 and zlib-ng 1.3.1 produced different compression plans and was correctly rejected. Check your runtime with `python -c "import zlib; print(zlib.ZLIB_RUNTIME_VERSION)"`. For an exact rebuild use the tested classic zlib environment. The compiler reported file version 14.8.10001.0. A mismatch does not establish that either file is malicious.

## 1. Reconstruct the payloads

Run the following from the repository root. Replace the example input directories with your own copies. Choose a new private output directory. Omit `--output` to verify without retaining the generated streams.

```powershell
python source/rebuild/rebuild_payloads.py --stock ../private-inputs/stock --skin ./skin --club-data ../private-inputs/clubpics --font-license ./licenses/Archivo-OFL-1.1.txt --output ../private-build/payload
```

The builder checks the input files, derives reversible Git binary deltas, considers the original raw and XOR encodings where supported, and chooses the smallest compatible plan. It reconstructs the compressed picture and license streams from their supplied bytes. It compares all 23 stream hashes and sizes and compares the generated reconstruction plans with the published `Plans.cs`. The installed game, original ZIP and release EXE are not read by this step unless a game directory was explicitly supplied as the read-only stock input.

## 2. Compile the seven sources on Windows

```powershell
./source/rebuild/Build-Installer.ps1 -PayloadDirectory ../private-build/payload -OutputDirectory ../private-build/compiled
```

The script requires a new output directory. It verifies all 23 streams a second time and links them under their original names using ordinal sorting. The legacy compiler is sensitive to link order. Keeping the original filename `ComebackSkinSetup.exe` also preserves the assembly name. The script leaves the generated EXE unexecuted.

## 3. Compare without running an installer

```powershell
python source/rebuild/compare_executables.py --rebuilt ../private-build/compiled/ComebackSkinSetup.exe
```

For a direct byte comparison, also pass `--released` with a copy of the extracted public R7 EXE. The verifier first checks its published raw SHA-256. It statically locates the COFF timestamp, module version identifier (MVID), and the same identifier written in a compiler-generated type name. It zeroes only those three fields in memory, compares the normalized digest, and, when both inputs are supplied, compares every remaining byte directly. It does not modify the compared files. An ordinary SHA-256 of a new build is expected to differ.

This demonstrates correspondence with the specified source and input data. It cannot certify that the source is harmless or identify why an antivirus engine reported a detection.
