# R7.4 installer verification

The release ZIP contains one entry, `ComebackSkinSetup.exe`. Its file version is `7.4.0.0`, and its product version is `R7.4`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `5760c5016368a0028be894e3be647baa1c428cc946b8125de0570bff0c56f62c` |
| Released EXE | `83a15f0749e5a296b8f47b14b9f0d55b1284640e55b862b6ed15b398b87961b0` |
| EXE with compiler timestamp and module identifier fields normalized | `0372b1b1e129044266e43805357440f726ac279a817f7f6fd012a6d9147375c9` |

An independent build regenerated all 24 embedded resources and compiled the same source. The normalized bytes of the two 34,152,960-byte executables matched. All 24 streams extracted from the released ZIP matched the expected sizes and hashes.

The installer routines from the EXE extracted from the ZIP were exercised in a disposable game directory. Stock 27.2.0, R4, R7, R7.1, R7.2, R7.3 and R7.4 all produced the same 14 R7.4 file hashes. Restoration returned all 14 stock hashes. Repeating installation or restoration wrote zero files. The installer refused to overwrite an unrecognized file. A trophy fixture exercised picture setup and restoration of all three mapping sets.

The separate [picture mapping test](Test-Pictures.ps1) passed 78 assertions. It covers overlapping ID values, team priority, stadium-only city packs, explicit city records in non-English folders, missing IDs, repeat setup and preservation of the source pack on restore. These are offline checks. They do not establish in-game rendering or behavior on every system.
