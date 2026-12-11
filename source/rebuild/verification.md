# R7.4 installer verification

The release ZIP contains one entry, `ComebackSkinSetup.exe`. Its file version is `7.4.0.0`, and its product version is `R7.4`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `8f7f7b2677dd051989655339643566862d5d868c714558e23e9c38a6c1d7a7fd` |
| Released EXE | `968b0f9e4cfd4a0c4ded213caca68ea8bd85afb8b466c41a97d4db889add3e2a` |
| EXE with compiler timestamp and module identifier fields normalized | `2dd5ec17006cd24c1ad9d909e495ee6c0c2501b38bd41e89e1d6831372f09ff2` |

An independent build regenerated all 24 embedded resources and compiled the same source. The normalized bytes of the two 34,152,960-byte executables matched. All 24 streams extracted from the released ZIP matched the expected sizes and hashes.

The installer routines from the EXE extracted from the ZIP were exercised in a disposable game directory. Stock 27.2.0, R4, R7, R7.1, R7.2, R7.3 and R7.4 all produced the same 14 R7.4 file hashes. Restoration returned all 14 stock hashes. Repeating installation or restoration wrote zero files. The installer refused to overwrite an unrecognized file. A trophy fixture exercised picture setup and restoration of all three mapping sets.

The separate [picture mapping test](Test-Pictures.ps1) passed 70 assertions. It covers overlapping ID values, team priority, stadium-only city packs, missing IDs, repeat setup and preservation of the source pack on restore. These are offline checks. They do not establish in-game rendering or behavior on every system.
