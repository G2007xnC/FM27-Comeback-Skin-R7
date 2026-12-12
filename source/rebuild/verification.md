# R7.6 installer verification

The English installer ZIP contains only `ComebackSkinSetup.exe`, file version `7.6.0.0`, product version `R7.6`.

| Artifact | SHA-256 |
| --- | --- |
| Installer ZIP | `7ea92c687245d68393e84d8d13dd919578ab9ae838ec975a43ded7e9d704aa8c` |
| Released EXE | `f1e1372b64d1195fe48eb804255b2bdb335b4494e259b6f8897873cb5ddadfc7` |
| EXE after normalizing compiler timestamp and module identifiers | `6159502f72a126a71bb01a1c6cf315488984bbe5366d8ee962a0301ad5fd3e82` |

The [rebuild](README.md) reproduced all 28 embedded resources. Both executables were 37,367,296 bytes and matched after normalization. The [resource reader](../installer/Export-LinkedResources.ps1) checks each embedded stream against [expected.json](expected.json) without running setup.

In a disposable game directory, 53 installation, switching, repeat and restore operations each matched all 14 expected hashes. Inputs included stock 27.2.0, R4, R7 through R7.5, an early R7.4 build, the optional R7.5 trophy and map patches individually and together, and both manual R7.6 variants. Switching variants wrote three files. Repeating an operation wrote none. Setup rejected an unknown modification. An interrupted switch rolled back to its starting state.

The [picture mapping tests](Test-Pictures.ps1) passed 78 assertions. A separate trophy fixture verified setup and restoration of all three mapping sets. These checks ran offline. In-game rendering and hover behaviour still need confirmation.
