# Original Windows 1.9.6 files examined locally

The available evidence does not establish that the original author added malware to the Windows files examined. This finding is limited to these samples.

| File | Bytes | SHA-256 | Verification |
| --- | ---: | --- | --- |
| Original 1.9.6 `FM27 Comeback Skin.exe` | 133,632 | `361d3b572ac4578b4682a9dacefb307324487e9df0f89426eb08ecfa4509c9d2` | Recomputed from the local executable |
| Original 1.9.6 Windows ZIP | Unknown | `a0af437018365fd8fe7f627bd879ca8458e6aa244f0a8ae3dff4d25780862b10` | Publisher value reported in an earlier record. Neither local review obtained and verified an archive with this hash. |
| R7 `ComebackSkinSetup.exe` | 32,026,624 | `e52459d19b88701123b25ea0c98cc1e49e3cc6e39c3182f82c4a04ff5d9e6bc5` | Recomputed for the R7 executable and its ZIP entry |
| R7 English setup ZIP | 31,938,263 | `73a9f99dd1b1f544a55acb3d5766daf1839310148ca4eea094072eba2a81eab0` | Retained ZIP matches the release record |

## Findings

- All 19 original files in the local inventory matched their recorded SHA-256 values. Windows returned `NotSigned` for both executables. The original installer and R7 installer are separate programs.
- A retained static review of original 1.9.6 identified game-file replacement and backup, picture mappings, hard links and optional elevation. The code reviewed showed no direct evidence of credential collection, user-file uploads, downloading and executing remote code, or logon persistence. All 12 Unity bundles parsed. There was no additional executable plugin among the inventoried skin files. Separately obtained optional components were outside the review.
- A retained Microsoft Defender log reported no threats and exit code 0 for five targets covering the original executable, two accompanying text files, the picture-data directory and the skin directory. The log did not record hashes, the engine version or the signature version. No new scan was performed for this verification.
- These were local static and inventory reviews. No dynamic malware test or independently verified multi-engine result was available. The earlier ZIP hash alone cannot authenticate the extracted executable. No conclusion here guarantees the safety of other downloads or excludes undetected behavior.
