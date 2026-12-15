# R7.6.1 installer verification

The English installer ZIP contains only `ComebackSkinSetup.exe`, file version `7.6.1.0`, product version `R7.6.1`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `e928e4c1cacf7b1851b2412e95846dc007d6e2050329625996d0fb6ed129eb5e` |
| Released EXE | `c18728123dbc63b6f8446f4a005d29f5da8e419a80bdecb3dee022206e26a6e9` |
| EXE after normalizing compiler timestamp and module identifiers | `f025a5ffcc534080153daa9f8db877c2c294c49be0198dcf6fce3b5e88c5f751` |

The installer contains 28 compressed resources. The [build steps](README.md) check the inputs, resource hashes and reconstruction plans. The [resource reader](../installer/Export-LinkedResources.ps1) checks the released ZIP and embedded resources against [expected.json](expected.json) without running setup.

Use the normalized checksum when comparing a local build. The Windows compiler assigns a new timestamp and module ID on each build. File checks cannot establish in-game rendering or input behaviour.
