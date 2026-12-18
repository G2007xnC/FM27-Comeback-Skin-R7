# R7.6.2 installer verification

The English installer ZIP contains only `ComebackSkinSetup.exe`, file version `7.6.2.0`, product version `R7.6.2`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `493abfc063cc69afc00a8fc3b774f517eba9220d21c56835dc16c052a5b3808f` |
| Released EXE | `adc8384c362e9684f23a080736fd25ef81172304277a3ef6677695c9858d2b01` |
| EXE after normalizing compiler timestamp and module identifiers | `b75c217f5945109c074a3ca4cc19379b9e10c266557aeef8d02ccd55652c2aef` |

The installer contains 37 compressed resources. The [build steps](README.md) check the inputs, resource hashes and reconstruction plans. The [resource reader](../installer/Export-LinkedResources.ps1) checks the released ZIP and embedded resources against [expected.json](expected.json) without running setup.

Use the normalized checksum when comparing a local build. The Windows compiler assigns a new timestamp and module ID on each build. File checks cannot establish in-game rendering or input behaviour.
