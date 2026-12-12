# R7.6 installer verification

The English installer ZIP contains only `ComebackSkinSetup.exe`, file version `7.6.0.2`, product version `R7.6`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `961dc70f21052fb41dd8349945cbbd19d79f994bdda7fe3301143e59528638af` |
| Released EXE | `a81c9446d4bc08ebdfbe75587eaaeaea608098d4a2d9fa90fce8ea1b4c15e686` |
| EXE after normalizing compiler timestamp and module identifiers | `1c9ab5fdab60b0640c5c60013c68c65c17fae6facb6562798ac41c05e9a7904b` |

The installer contains 28 compressed resources. The [build steps](README.md) check the inputs, resource hashes and reconstruction plans. The [resource reader](../installer/Export-LinkedResources.ps1) checks the released ZIP and embedded resources against [expected.json](expected.json) without running setup.

Use the normalized checksum when comparing a local build. The Windows compiler assigns a new timestamp and module ID on each build. File checks cannot establish in-game rendering or input behaviour.
