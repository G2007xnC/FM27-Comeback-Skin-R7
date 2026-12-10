# R7 source correspondence results

| Check | Observed result |
|---|---|
| Target | R7 English installer, 32,026,624 bytes. Released EXE SHA-256 `e52459d19b88701123b25ea0c98cc1e49e3cc6e39c3182f82c4a04ff5d9e6bc5`. |
| Fresh payload construction | Read 14 local stock asset copies, 14 published R7 skin assets, the original mapping data, placeholders and font notice. The generated plans matched the published source. All 23 compressed streams matched the release's recorded sizes and SHA-256 values. The released EXE was not an input to construction. Stock bytes were checked against the catalog and were not freshly downloaded during this test. |
| Static method comparison | A prior comparison using the release's embedded streams found 98 matching managed method-definition rows on name, signature blob and method flags. All 97 complete methods with managed bodies matched byte for byte. All 23 named data streams also matched. |
| Build from independently regenerated streams | Compiled the seven released C# files linking streams in ordinal order. The newly built EXE was 32,026,624 bytes. After normalizing the timestamp and two representations of the same compiler-generated MVID, the complete file matched the release. The normalized SHA-256 was `037c6468f6883aa481145faf9d4018063eac7d1e9ab13aad7c16c5ca3d684eef`. |
| Direct byte comparison | In the fresh end-to-end run, 47 bytes differed, all in the three identified fields. No other bytes differed. In a separate build, 49 bytes differed in those same fields. The number varies with the generated ID and build time. |
| Failure checks | A second attempt to write an existing output directory was refused. A one-byte change in a payload prevented compilation. A one-byte change outside the normalized PE fields failed executable verification. |

The installers were neither executed nor loaded as .NET assemblies for these checks. No file was uploaded. Antivirus detection names, counts and vendor rationales are outside the scope of source correspondence.
