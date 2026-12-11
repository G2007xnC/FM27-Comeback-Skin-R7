# R7.5 installer verification

The release ZIP contains one entry, `ComebackSkinSetup.exe`. Its file version is `7.5.0.0`, and its product version is `R7.5`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `42029123175e07d474078970b4eeb11058a1a2b46c906fd8508903ad6b575016` |
| Released EXE | `e0d444b484022fa14d987453bd666eb10c5bda610571dc5e6694555af8a0b4e5` |
| EXE with compiler timestamp and module identifier fields normalized | `b813def4a69c8a5b50f66182f5098d14025788ef77363cdf44572dbbf12e5dae` |

An independent build regenerated all 25 embedded resources and compiled the same source. The normalized bytes of the two 35,965,952-byte executables matched. All 25 streams extracted from the released ZIP matched the expected sizes and hashes.

The installer routines from the EXE extracted from the ZIP were exercised in a disposable game directory. Stock 27.2.0, R4, R7, R7.1, R7.2, R7.3, R7.4 and the three local R7.4 test builds all produced the same 14 R7.5 file hashes. Restoration returned all 14 stock hashes. Repeating installation or restoration wrote zero files. The installer refused to overwrite an unrecognized file. A trophy fixture exercised picture setup and restoration of all three mapping sets.

The separate [picture mapping test](Test-Pictures.ps1) passed 78 assertions. It covers overlapping ID values, team priority, stadium-only city packs, explicit city records in non-English folders, missing IDs, repeat setup and preservation of the source pack on restore. These are offline checks. They do not establish in-game rendering or behavior on every system.
