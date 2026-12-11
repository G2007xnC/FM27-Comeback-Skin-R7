# R7.1 installer verification

The release ZIP contains one entry, `ComebackSkinSetup.exe`. Its file version is `7.1.0.0`, and its product version is `R7.1`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `6229578a3d58048eda4355cac9323e12cc907af1e28b985a6e734810d7c4646d` |
| Released EXE | `dc90a3f1a7afeb409ada1eed483c8b162239190ec3ba20e0ec6fac2eb2fa521b` |
| EXE with compiler timestamp and module identifier fields normalized | `6d828aeba8e899914dd131d26bee96b4ce26b1ad9557ce645d7739d88f337761` |

An independent build regenerated all 24 embedded resources and compiled the same source. The normalized bytes of the two 32,235,520-byte executables matched. All 24 streams extracted from the released ZIP matched the expected sizes and hashes.

The installer routines from the EXE extracted from the ZIP were exercised in a disposable game directory. Stock 27.2.0, original R7 and the first R7 patch each installed all 14 expected R7.1 files. Restoration returned all 14 stock hashes. Repeating installation or restoration wrote zero files. An unknown game-file hash was rejected. A separate picture-pack fixture mapped a trophy and restored all three mapping sets.
