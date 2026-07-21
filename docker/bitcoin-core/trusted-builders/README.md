# Trusted Bitcoin Core 30.3 builder keys

These three ASCII-armored OpenPGP public-key files are pinned Phase 2 verification inputs from `bitcoin-core/guix.sigs` commit `11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1`.

| File | Immutable source | SHA-256 | Required primary fingerprint | Required 30.3 signing fingerprint |
| --- | --- | --- | --- | --- |
| `achow101.gpg` | `https://raw.githubusercontent.com/bitcoin-core/guix.sigs/11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1/builder-keys/achow101.gpg` | `1b31ab2e336d5ee44dd4d9f5703ad4445798fcee3b1352ab75afa145e737224a` | `152812300785C96444D3334D17565732E08E5E41` | `152812300785C96444D3334D17565732E08E5E41` |
| `fanquake.gpg` | `https://raw.githubusercontent.com/bitcoin-core/guix.sigs/11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1/builder-keys/fanquake.gpg` | `d9d6d89f5d9da0811ed94469f790d5bd0e185b7ee678e7ca7b3121995ded3d26` | `E777299FC265DD04793070EB944D35F9AC3DB76A` | `CFB16E21C950F67FA95E558F2EEB9F5CC09526C1` |
| `Sjors.gpg` | `https://raw.githubusercontent.com/bitcoin-core/guix.sigs/11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1/builder-keys/Sjors.gpg` | `f7d0c746d69686302cb8465bddd4faf2e1930a22785dfc98c6f0cd149d0cfb13` | `ED9BDF7AD6A55E232E84524257FF9BDBCC301009` | `ED9BDF7AD6A55E232E84524257FF9BDBCC301009` |

The verification helper recomputes the file hashes and both primary/signing fingerprints on every online or offline verification. Filenames are not trusted as identity. Changing any key byte, source commit, hash, or fingerprint requires a reviewed plan amendment.
