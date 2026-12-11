# R7.2 installer verification

The release ZIP contains one entry, `ComebackSkinSetup.exe`. Its file version is `7.2.0.0`, and its product version is `R7.2`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `320634b55a19c19dae6b01a951ea7db730e69ea8e84cce97af787a97328780ee` |
| Released EXE | `d111398624041d946fec4052b661094a4d4c6faeccd883416a4db5c1ff6037cd` |
| EXE with compiler timestamp and module identifier fields normalized | `d2438068af0a62cc8b2b6ee184ae8f3fdf20c8a2f97bb61a211aeb067c4936c9` |

An independent build regenerated all 24 embedded resources and compiled the same source. The normalized bytes of the two 32,237,056-byte executables matched. All 24 streams extracted from the released ZIP matched the expected sizes and hashes.

The installer routines from the EXE extracted from the ZIP were exercised in a disposable game directory. Stock 27.2.0, original R7, the first R7 patch, R7.1 and R7.1 with the player header patch each installed all 14 expected R7.2 files. Restoration returned all 14 stock hashes. Repeating installation or restoration wrote zero files. An unknown game-file hash was rejected. A separate picture-pack fixture mapped a trophy and restored all three mapping sets.
