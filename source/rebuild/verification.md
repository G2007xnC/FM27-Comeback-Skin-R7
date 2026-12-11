# R7.3 installer verification

The release ZIP contains one entry, `ComebackSkinSetup.exe`. Its file version is `7.3.0.0`, and its product version is `R7.3`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `328176a1d86450a316411b0153f8f924f81f75b70b159d44f97645116701f1e5` |
| Released EXE | `324c718e0e8bd977c9ba84f3580de6fb77761bed38edeefe99ec76078a9a3bba` |
| EXE with compiler timestamp and module identifier fields normalized | `c028a1935588202cfe782fd1abf4e2dd37106b1ef601d37922cfe6dd85d47e86` |

An independent build regenerated all 24 embedded resources and compiled the same source. The normalized bytes of the two 32,236,032-byte executables matched. All 24 streams extracted from the released ZIP matched the expected sizes and hashes.

The installer routines from the EXE extracted from the ZIP were exercised in a disposable game directory. Stock 27.2.0, original R7, the first R7 patch, R7.1, R7.1 with the player header patch and R7.2 each installed all 14 expected R7.3 files. Restoration returned all 14 stock hashes. Repeating installation or restoration wrote zero files. An unknown game-file hash was rejected. A separate picture-pack fixture mapped a trophy and restored all three mapping sets.
