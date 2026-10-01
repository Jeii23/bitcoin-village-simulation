# Bitcoin Core v30.3 static source reading inventory

Read 2026-10-01 from Bitcoin Core v30.3. Full source commit **`49faec4f87f5cd19c88db01a82e5c68b087c8227`** was independently verified by the reviewer and the analyst (operator-supplied provenance under O14); the earlier abbreviation is `49faec4f`. This task fetched the five newly cited source files by that full commit over read-only HTTPS and independently hashed/read their bytes. No new tag-resolution or signed-source authentication is claimed. The byte hashes below pin exactly what was read and must match before future implementation. No binary/RPC execution or runtime observation is implied. Existing four protocol source hashes (wallet/coinselection.cpp, wallet/spend.cpp, wallet/wallet.h, wallet/wallet.cpp) were reproduced byte-for-byte. Approved binary/archive verification remains distinct from these source-file hashes.

[RPC specification](rpc_allowlist.md), [inventory](isolation_inventory.md) and [prototype](o9_prototype_cases.md) cite the source file:line evidence. Every requested RPC and explicit option was checked by reading the declaration plus relevant handler; server whitelist single/batch enforcement and intersections were read in httprpc.cpp:145–189,306–326; wallet routes in wallet/rpc/util.cpp:53–70; getindexinfo in rpc/node.cpp:360; listwallets in wallet/rpc/wallet.cpp:183. Consolidation flag units/default parsing, P2P controls, funding locktime/version/sequence propagation, minimum viable change, discard rate and P2WPKH modeled sizing were read statically. No observer code was fetched or run to author expectations.

Source reading used HTTPS raw source only. Two attempted nonexistent paths (`src/rpc/misc.cpp`, `src/util/settings.cpp`) returned HTTP 404; no evidence is attributed to them. Network-restricted initial read failed DNS resolution; authorized source-only retry succeeded. No other network acquisition, rebuild, image operation or paid call occurred. Temporary source copies are `.txt` reading material outside the repository and are excluded from review packaging; these links and digests make their bytes independently recoverable without including third-party code artifacts in the specification tree.

| Source at v30.3 | SHA-256 of bytes read |
| --- | --- |
| [src/httprpc.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/httprpc.cpp) | `97c85e55a49f4becae1b6eeb9f6e9a02f58400bcf95ca4b8aefa08ced4627cc2` |
| [src/init.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/init.cpp) | `8e29d0aeb20f2c641b8cef974b30275ea8f4038dbba07eff52c7ba28b6b744b4` |
| [src/kernel/chainparams.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/kernel/chainparams.cpp) | `48ba90f3eecc4930e3805cf443c60937283cd0b13d0fc8b203ffa73268e301f5` |
| [src/policy/policy.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/policy/policy.cpp) | `1a25c3eaf07c89d94aecd1c5b7868ec19d2e27643f568b510c529e9c5ab54bf6` |
| [src/rpc/blockchain.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/blockchain.cpp) | `fca73b4c7d59a9dc263c9964ce866cc0eb82ae3387a10b194bafd5b0d0be5714` |
| [src/rpc/client.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/client.cpp) | `7ca24d84c524141d839b786520599766d43452660f2a387f561bfdb4d07679ac` |
| [src/rpc/mempool.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mempool.cpp) | `0d2d9733ea2f7a8fc6d412ea416ce6a4f706d992d5c7cefd048c4baec2697983` |
| [src/rpc/mining.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mining.cpp) | `fabee3290b16155e9c7db3939d702aeb569e75c44689f16dd7e1d0aeab7119bc` |
| [src/rpc/net.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/net.cpp) | `c9e3d52ff0a4c88aa1617f32e4ea2cba5d766696413e8fd517e6705ffb6fec40` |
| [src/rpc/node.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/node.cpp) | `3419f869e17cfb305a3781bd1f0882e4faaeca7c8902c9e086ae2a4b8f5e7b2c` |
| [src/rpc/rawtransaction.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction.cpp) | `3ac9af532b868ec5a9f59d522a501c0cc45a5d1a18bc30559b8ed8dd7c1b2670` |
| [src/rpc/rawtransaction_util.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction_util.cpp) | `310a2ec863bc13dac2b56e5513a6332646a71aff477b357cf0d08ab0448cb71b` |
| [src/rpc/server.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/server.cpp) | `dc6da71f9f2dcc97c8ffa193ade784410b0c0d25fe78436e3c5de7dd7823dcc1` |
| [src/script/descriptor.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/script/descriptor.cpp) | `c0231efe2fefde1136314cd411af7262582c12ac698521f5d74a627eb77bc3f8` |
| [src/wallet/coinselection.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.cpp) | `68222ee41b2a86afee011b72ea8d692854e2b5e58aa298d1678c08988a6c28e0` |
| [src/wallet/coinselection.h](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.h) | `0c5b4ba88aad55d5c8d5c652d3a384f0611e21324a97ceda225222319132e9c1` |
| [src/wallet/fees.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/fees.cpp) | `c5ca9f56656edb01fd1c6ab0b09b801b3ac0954b61cfda4f887c85487146117e` |
| [src/wallet/fees.h](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/fees.h) | `7aca9787eacedcbe311dbe572adfa79af90ce6f3caf3410e473cd9bdee4837a6` |
| [src/wallet/init.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/init.cpp) | `af1fdef9210020a9072561c41fe4861d5e726d1ef21545f5cdd21f2f610b946b` |
| [src/wallet/rpc/addresses.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/addresses.cpp) | `8f6b8fa3a3e24beb6b79978813570f503913fa03f8df53a2eccb7b38c94a2143` |
| [src/wallet/rpc/backup.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/backup.cpp) | `36b432d9e07873eadee6502fbfe91dadb9021ce9a93e9223455e6bea8a3aaa90` |
| [src/wallet/rpc/coins.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/coins.cpp) | `8f48235ddfd6bebe5a67eebd1a8d08efe7f7687867493644b298ad1a5a5f80de` |
| [src/wallet/rpc/spend.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/spend.cpp) | `931ae6babb082c02b9b1a0fa35776dfba806eadb2fe39e7eedb7037cb882e92f` |
| [src/wallet/rpc/util.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/util.cpp) | `800b3922322a204acf30bafb8df361052a019aa4257fc1ed3c941160b0d6d987` |
| [src/wallet/rpc/wallet.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/wallet.cpp) | `e6545f79dec788b8489f1da1fee4cb967424422bdf2f4a7d8159d894c5abb6d2` |
| [src/wallet/scriptpubkeyman.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/scriptpubkeyman.cpp) | `ab64e0a074057ec476df6aa66dab3eca8d9a536979c447fcd0130e94258197af` |
| [src/wallet/spend.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp) | `b4aa0c9e967ce24b9d9a447a0ce53705cae0ffc0a5f4a519870ab891efb36db6` |
| [src/wallet/wallet.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/wallet.cpp) | `724b6ad8d1d4975415f32aa2daf4e51ddb4b06afcd2145f03d8f7f0313c43e74` |
| [src/wallet/wallet.h](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/wallet.h) | `5823e735abda7244f9d2ede69a7597983a2a298bd82edda7df9a1fe25e393001` |

These hashes identify source evidence only, not credentials, wallet material or runtime secrets. No claim of execution acceptance, stochastic policy characterization or full historical review finding closure is made. All open D-register items remain unchanged. O14 accepts request 5 encoding only; requests 2, 3, 4 and 6 remain deferred, and no configuration or execution is authorized.

## O14 newly cited source evidence

Source-only HTTPS fetch attempted inside the restricted environment failed DNS resolution; the authorized source-only retry succeeded for exactly these files at the full commit. No Core binary, package, RPC endpoint or runtime was accessed. The commit identifies source; the independently verified archive/daemon/client digests in the inventory identify binaries and remain distinct.

| Source at pinned commit | SHA-256 of bytes read | Newly used claim |
| --- | --- | --- |
| [src/validation.cpp](https://github.com/bitcoin/bitcoin/blob/49faec4f87f5cd19c88db01a82e5c68b087c8227/src/validation.cpp) | `70315aaf66fdf39a5eb02f02fb86f46cfd60844df48944451e43ea0e2e0ef37a` | new-process IBD latch and stale-tip test, 2005–2027 |
| [src/kernel/chainstatemanager_opts.h](https://github.com/bitcoin/bitcoin/blob/49faec4f87f5cd19c88db01a82e5c68b087c8227/src/kernel/chainstatemanager_opts.h) | `ae7a98d03fbf2ad0b8b71271f3dde25113fb3e785e1f52037c8f878b0ef611c9` | 24-hour default max tip age, line 24 |
| [src/rpc/request.cpp](https://github.com/bitcoin/bitcoin/blob/49faec4f87f5cd19c88db01a82e5c68b087c8227/src/rpc/request.cpp) | `0e4d3ca359dd2f77a20851028d530c3e1d71703bd1d809685103ac278fea1edf` | -norpccookiefile disables cookie generation, line 115 |
| [src/psbt.h](https://github.com/bitcoin/bitcoin/blob/49faec4f87f5cd19c88db01a82e5c68b087c8227/src/psbt.h) | `24c017bc6c054732e22176eb016701960e39b987998c2b2d8b7df817ce22d20f` | unsigned transaction with parallel PSBTInput/PSBTOutput metadata; signature/sighash fields |
| [src/psbt.cpp](https://github.com/bitcoin/bitcoin/blob/49faec4f87f5cd19c88db01a82e5c68b087c8227/src/psbt.cpp) | `71a3066d2bf4c2932302d022b6fc784613bc50e731febd958a23d817a5f355a7` | PSBT update/sign/finalize structural reference |

Previously inventoried sources newly re-read: wallet/spend.cpp (preset inputs, selection algorithms, whole-transaction change adjustment), wallet/coinselection.cpp and .h (BnB/Knapsack/SRD, waste, change target), wallet/rpc/wallet.cpp (wallet_name versus filename), wallet/rpc/coins.cpp (deprecated spendable), wallet/rpc/spend.cpp (named funding/signing options), rpc/blockchain.cpp (gettxout.n), init.cpp (timing alternatives). Their SHA-256 values remain those in the original table. The source-only arithmetic is development evidence; execution NOT REPRODUCED.
