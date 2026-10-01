# RPC method and option proposal — request 4

Status: revised specification READY_FOR_REVIEW; request 4 approved as design only under O15/O16; no configuration or execution authority; static v30.3 source reading only, execution NOT REPRODUCED. No method is authorized by this specification. Bind every request to the literal resources in [isolation inventory](isolation_inventory.md). Source file digests are in [source evidence](source_evidence.md); references below are v30.3 file:line locations. Controllers and P use typed sanitized adapter results, never RPC credentials/handles.

## Method roles and exact resource binding

Core server-side `rpcwhitelistdefault=1` is mandatory. Explicit usernames are `paper01_preparer`, `paper01_quoter`, `paper01_validator`, `paper01_lifecycle`; secrets are newly generated later inside the four inventoried credential files. Their server method lists are exactly the union of their requested rows below. The adapter additionally enforces lifecycle state, namespace/process/socket/datadir identity, exact wallet route, parameters, input set, address ownership, proposal hash and approved fixture/mining target. Deny batches and notifications in the adapter; test Core's independent batch denial later. Core's whitelist does not constrain wallet paths or arguments ([httprpc.cpp:145–189,306–326](https://github.com/bitcoin/bitcoin/blob/v30.3/src/httprpc.cpp#L145-L189)). Wallet URI decoding is in [wallet/rpc/util.cpp:53–70](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/util.cpp#L53-L70), so raw/encoded arbitrary wallet routes are forbidden.

Role abbreviations: PREP=preparation namespace only; QUOTE=one sealed `S1-c10` through `S4-c1` source; VALID=validation clone only; LIFE=exact active context. Root route is `/`; wallet route is `/wallet/technical` or `/wallet/S1`, `/wallet/S2`, `/wallet/S3`, `/wallet/S4` only as authorized for that context. No root-wallet auto-selection is used for wallet methods. Startup resource identity is verified locally before these RPCs; regtest alone does not establish identity.

The following table is the complete requested method/option set. Any omitted option is forbidden unless the table expressly pins omission to the source default. Options involving amounts are exact decimal strings interpreted without binary floating-point conversion; internal amounts and fees remain integer sats.

| Requested method; roles | Purpose, exact options and inventoried binding | v30.3 source |
| --- | --- | --- |
| getnetworkinfo; PREP,QUOTE,VALID,LIFE | No params; exact active root; version=300300, networkactive=false, connections=0 | [rpc/net.cpp:627](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/net.cpp#L627) |
| getblockchaininfo; PREP,QUOTE,VALID,LIFE | No params; exact active root; chain/tip/headers/IBD gate | [rpc/blockchain.cpp:1336](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/blockchain.cpp#L1336) |
| getblockhash; PREP,QUOTE,VALID | height=0 for genesis, or literal known manifest height; active root | [rpc/blockchain.cpp:544](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/blockchain.cpp#L544) |
| getblock; PREP,QUOTE,VALID | blockhash from current manifest/verified chain; verbosity=2; full public transactions and order | [rpc/blockchain.cpp:740](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/blockchain.cpp#L740) |
| getindexinfo; PREP,QUOTE,VALID | index_name="txindex"; require synced/height; active root | [rpc/node.cpp:360](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/node.cpp#L360) |
| getmempoolinfo; PREP,QUOTE,VALID | No params; active root; readiness, emptiness and policy fields | [rpc/mempool.cpp:697](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mempool.cpp#L697) |
| listwallets; PREP,QUOTE,VALID,LIFE | No params; exact active root, compare exact stage wallet set | [wallet/rpc/wallet.cpp:183](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/wallet.cpp#L183) |
| createwallet; PREP | Root route; wallet_name one of technical,S1,S2,S3,S4, absent exact wallet child; disable_private_keys=false, blank=false, passphrase omitted (unencrypted proposal), avoid_reuse=false, descriptors=true, load_on_startup=false, external_signer=false | [wallet/rpc/wallet.cpp:347–361](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/wallet.cpp#L347-L361) |
| loadwallet; QUOTE,VALID | Root; filename exact state's existing child, load_on_startup=false; no absolute/alternate path, only after exact snapshot restore | [wallet/rpc/wallet.cpp:214](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/wallet.cpp#L214) |
| unloadwallet; PREP,QUOTE,VALID,LIFE | Root; exact loaded child, load_on_startup=false; before offline copy/close only | [wallet/rpc/wallet.cpp:438](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/wallet.cpp#L438) |
| getwalletinfo; PREP,QUOTE,VALID | No params, exact wallet route; descriptor/reuse/private-key flags, balance and lastprocessedblock tip | [wallet/rpc/wallet.cpp:33–109](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/wallet.cpp#L33-L109) |
| getnewaddress; PREP | Exact wallet route, label exact manifest issuance ID, address_type="bech32"; owner/purpose registered before selection; never invoked by quote/retry | [wallet/rpc/addresses.cpp:21](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/addresses.cpp#L21) |
| getaddressinfo; PREP,QUOTE,VALID | address exact issuance/intent registry entry; exact owned wallet route; verify ismine/script/type; sanitize response, omit key-origin/descriptor fields from public export | [wallet/rpc/addresses.cpp:368](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/addresses.cpp#L368) |
| listunspent; PREP,QUOTE,VALID | Exact wallet; minconf=1,maxconf=9999999,addresses=[] (all own),include_unsafe=false,query_options={} with no count/value truncation; compare full fixture inventory | [wallet/rpc/coins.cpp:457–509](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/coins.cpp#L457-L509) |
| listlockunspent; PREP,QUOTE,VALID | No params, exact wallet; verify zero locks/reservations and quote side effects | [wallet/rpc/coins.cpp:348](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/coins.cpp#L348) |
| gettxout; PREP,QUOTE,VALID | txid,n exact manifest candidate; include_mempool=true (empty mempool); active root; verify value/script/confirmations | [rpc/blockchain.cpp:1154](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/blockchain.cpp#L1154) |
| getrawtransaction; PREP,QUOTE,VALID | txid exact observed fixture/proposal ID,verbosity=2,blockhash exact containing block for confirmed prehistory; active root | [rpc/rawtransaction.cpp:257](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction.cpp#L257) |
| createpsbt; PREP | Root; exact declared preparation outpoints/ordered outputs, locktime=0,replaceable=false,version=2; exact sequences=4294967294; never selects inputs or invents change; no secrets/descriptors in params | [rpc/rawtransaction.cpp:1663–1685](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction.cpp#L1663-L1685) |
| walletcreatefundedpsbt; QUOTE | Exact state wallet; D versus exact-set request contract below, every call charged to 32 cap before dispatch; never used for preparation | [wallet/rpc/spend.cpp:1705–1833](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/spend.cpp#L1705-L1833) |
| decodepsbt; PREP,QUOTE,VALID | Root; only current inventoried PSBT; inspect unsigned inputs/ordered outputs/fee evidence; no raw PSBT in public/model logs | [rpc/rawtransaction.cpp:1055](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction.cpp#L1055) |
| walletprocesspsbt; PREP,VALID | Exact input-owning wallet; PSBT identity from preparation manifest or accepted cache; sign=true,sighashtype="ALL",bip32derivs=false,finalize=false; never QUOTE or model authority | [wallet/rpc/spend.cpp:1621–1699](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/spend.cpp#L1621-L1699) |
| finalizepsbt; PREP,VALID | Root; exact current signed PSBT,extract=true; require complete; cannot replace/fund/repair | [rpc/rawtransaction.cpp:1606](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction.cpp#L1606) |
| decoderawtransaction; PREP,VALID | Root; exact finalized raw transaction,iswitness=true; final weight/vsize and unchanged structure/fee | [rpc/rawtransaction.cpp:450](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction.cpp#L450) |
| testmempoolaccept; PREP,VALID | Root; rawtxs=[one exact finalized fixture/proposal],maxfeerate="0.00100000" BTC/kvB (100 sat/vB safety ceiling, not funding target); no mutation or arbitrary package | [rpc/mempool.cpp:110–131](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mempool.cpp#L110-L131) |
| sendrawtransaction; PREP | Root; only sealed preparation transaction, maxfeerate="0.00100000",maxburnamount="0.00000000"; isolated local node, no peers; validation proposals need no broadcast | [rpc/mempool.cpp:42–65](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mempool.cpp#L42-L65) |
| generatetoaddress; PREP | Root; nblocks exact preparation manifest count, address registered technical mining target,maxtries=1000000; no arbitrary target or subsequent quote mining | [rpc/mining.cpp:264](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mining.cpp#L264) |
| stop; LIFE | No params, root; exact owned active process only, after snapshot/evidence guards | [rpc/server.cpp:147](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/server.cpp#L147) |

Role lists are method-based server grants and must be narrowed by the lifecycle adapter. A PREP credential cannot be used in a quote context; credential identity, context and namespace are bound together before authentication. Validators receive no send/mining method. LIFE can read identity then unload/stop; it cannot create/fund/sign. No role may call arbitrary administrative, key export, descriptor export, network-enable or fee-policy mutation RPCs.

## Assisted funding option contract

For every logical state/settings/intent registration and replication namespace, D calls walletcreatefundedpsbt once with inputs=[], `add_inputs=true`. ON/P and exact-D-set comparisons supply the complete canonical `(txid,vout)`-sorted list, each sequence=4294967294, with `add_inputs=false`; no omissions, additions, replacement or silent dropping. A foreign, spent, duplicate, locked or otherwise ineligible input is rejected with retained original proposal/error before funding. The separately traced exact-D-set call is charged separately even when its output matches D. Do not copy D to claim construction parity.

All modes pin: fixed outputs=[{registered_recipient: exact BTC decimal amount}]; top-level locktime=0,version=2,bip32derivs=false; options fee_rate=1 (sat/vB, NOT feeRate BTC/kvB), lockUnspents=false, include_unsafe=false,minconf=1,maxconf=9999999,registered changeAddress, intent-keyed changePosition=0 or 1, replaceable=false,subtractFeeFromOutputs=[],max_tx_weight=400000. Keys select position identically across matched arms/retries; both positions are prospectively represented in the prototype. Registered recipient/change are distinct P2WPKH scripts. Do not set change_type with changeAddress, and omit feeRate,conf_target,estimate_mode,includeWatching,solving_data,input weight overrides and every unspecified option; omission is deliberate, not default endpoint discovery. These controls are prospective proposals, not additional D-register decisions.

Option evidence: declared inputs/sequence [spend.cpp:1713–1726](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/spend.cpp#L1713-L1726); output/locktime/options [1729–1768](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/spend.cpp#L1729-L1768); replaceable definition [FundTxDoc:475–489](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/spend.cpp#L475-L489); option handling [535–640](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/spend.cpp#L535-L640). Top-level version is available in v30.3; it is not an invented `options.version` field. `includeWatching` is deprecated/no longer used; exclude it.

FundTransaction explicitly passes raw locktime/version into coin control [wallet/spend.cpp:1465–1500](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L1465-L1500). Automatic non-RBF inputs get sequence=4294967294; explicit ON sequences use the same value [1265–1289](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L1265-L1289). Explicit locktime=0 is still a set optional value and disables anti-fee-sniping. Compare actual decoded serialization; do not infer successful parity from source alone. No claim that replaceable=false disables Core's full-RBF mempool policy is made.

For input order: exact requests are canonicalized before funding; automatic output retains the original trace and is normalized by sorting inputs with all per-input metadata together, before any signature. Prove decoded selected-set, outputs/order/values, fee, version, locktime and sequence preservation; output order is never normalized away. The complete proposed byte/PSBT normalization procedure below is ready for review; no implementation is authorized and no asymmetry may be hidden by it. Funding input shuffle versus constrained ordering is explicit source behavior [wallet/spend.cpp:1236–1255](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L1236-L1255).

Requested rate=1 sat/vB; realized rate and surplus are measured, not promised exact. Return PSBT/fee/changepos, decode and retain complete sanitized selected inputs/ordered outputs/fee/registration/settings/request-response provenance, modeled signed size, proposal hash, selection/construction keys and independent-draw namespace. Return `changepos=-1` as no change, retaining unused registered destination. Quotes never sign, accept into mempool, mine, lock or register another address. Before/after state and cache invariants are mandatory. Accept/repeat/concurrent identical-key retrievals dispatch no extra funding call; failed quotes are cached as failures, transient errors stay unresolved, no reroll.

## Candidate methods, not requested

| Candidate, not requested | Why not yet necessary; exact options would require later review | Source declaration |
| --- | --- | --- |
| importdescriptors | All prototype wallets generate local fixture material; no imports needed. Later deterministic descriptor fixture may need timestamp/range/internal/active contract, none requested now | [wallet/rpc/backup.cpp:295](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/backup.cpp#L295) |
| lockunspent | Prototype has zero reservations and checks locks read-only; reservation perturbation belongs to later complete contract suite | [wallet/rpc/coins.cpp:215](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/coins.cpp#L215) |
| getmempoolentry | No pending state/ancestry in this bounded prototype; later case 10 needs exact ancestor hashes and scoped policy checks | [rpc/mempool.cpp:561](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mempool.cpp#L561) |
| utxoupdatepsbt | Walletprocesspsbt already updates the wholly owned local fixture inputs; no extra updater demonstrated necessary | [rpc/rawtransaction.cpp:1774](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/rawtransaction.cpp#L1774) |
| setnetworkactive | Network enable/disable mutation unnecessary with isolated namespace and networkactive=0; remains forbidden | [rpc/net.cpp:890](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/net.cpp#L890) |

Walletpassphrase, walletlock, dump/export methods, alternate fund/send RPCs, settxfee, arbitrary imports, raw signing with keys, node connections and paid/model/provider calls are not requested. Candidate status supplies no server whitelist entry and no execution authority.

## Exact Core v30.3 named-parameter objects

Each object below is the entire allowed `params` object; the earlier role/route table also applies. Uppercase strings (`TXID`, `BLOCK_HASH`, `PSBT`, `RAW_TX`, `REGISTERED_ADDRESS`, `REGISTERED_RECIPIENT`, `REGISTERED_CHANGE`, `ISSUANCE_ID`) are schema metavariables substituted exclusively from the sealed current-context registry, never caller-selected arbitrary values. Numeric height/nblocks/vout/changePosition/amount examples expand only to the exact precommitted manifest values; key names/types/omissions remain identical. Wallet name is literally one inventoried technical/S1/S2/S3/S4 child. Decimal amounts are strings parsed as exact base-10 sats. No unspecified parameter or positional fallback is accepted.

| Method | Entire named params template |
| --- | --- |
| getnetworkinfo | `{}` |
| getblockchaininfo | `{}` |
| getblockhash | `{"height":0}` (or exact sealed height) |
| getblock | `{"blockhash":"BLOCK_HASH","verbosity":2}` |
| getindexinfo | `{"index_name":"txindex"}` |
| getmempoolinfo | `{}` |
| listwallets | `{}` |
| createwallet | `{"wallet_name":"S1","disable_private_keys":false,"blank":false,"avoid_reuse":false,"descriptors":true,"load_on_startup":false,"external_signer":false}` (passphrase deliberately omitted) |
| loadwallet | `{"filename":"S1","load_on_startup":false}` |
| unloadwallet | `{"wallet_name":"S1","load_on_startup":false}` |
| getwalletinfo | `{}` |
| getnewaddress | `{"label":"ISSUANCE_ID","address_type":"bech32"}` |
| getaddressinfo | `{"address":"REGISTERED_ADDRESS"}` |
| listunspent | `{"minconf":1,"maxconf":9999999,"addresses":[],"include_unsafe":false,"query_options":{}}` |
| listlockunspent | `{}` |
| gettxout | `{"txid":"TXID","n":0,"include_mempool":true}` |
| getrawtransaction | `{"txid":"TXID","verbosity":2,"blockhash":"BLOCK_HASH"}` (confirmed fixture history only) |
| createpsbt | Complete 23-output preparation object below; its sole input is the sealed first mature technical coinbase outpoint |
| walletcreatefundedpsbt | Complete D or exact object below |
| decodepsbt | `{"psbt":"PSBT"}` |
| walletprocesspsbt | `{"psbt":"PSBT","sign":true,"sighashtype":"ALL","bip32derivs":false,"finalize":false}` |
| finalizepsbt | `{"psbt":"PSBT","extract":true}` |
| decoderawtransaction | `{"hexstring":"RAW_TX","iswitness":true}` |
| testmempoolaccept | `{"rawtxs":["RAW_TX"],"maxfeerate":"0.00100000"}` |
| sendrawtransaction | `{"hexstring":"RAW_TX","maxfeerate":"0.00100000","maxburnamount":"0.00000000"}` (sole preparation transfer only) |
| generatetoaddress | `{"nblocks":101,"address":"REGISTERED_ADDRESS","maxtries":1000000}` (101 initial blocks or one declared confirming block) |
| stop | `{}` |

Complete preparation `createpsbt` object (address keys substitute only registered issuance scripts, preserving this exact order and every amount):

```json
{"inputs":[{"txid":"PREPARATION_COINBASE_TXID","vout":0,"sequence":4294967294}],"outputs":[{"S1_A1":"0.00010110"},{"S1_A2":"0.00003450"},{"S1_A3":"0.00003450"},{"S1_A4":"0.00003450"},{"S2_A1":"0.00010150"},{"S3_A1":"0.00014000"},{"S4_A01":"0.00002000"},{"S4_A02":"0.00002000"},{"S4_A03":"0.00002000"},{"S4_A04":"0.00002000"},{"S4_A05":"0.00002000"},{"S4_A06":"0.00002000"},{"S4_A07":"0.00002000"},{"S4_A08":"0.00002000"},{"S4_A09":"0.00002000"},{"S4_A10":"0.00002000"},{"S4_A11":"0.00002000"},{"S4_A12":"0.00002000"},{"S4_A13":"0.00002000"},{"S4_A14":"0.00002000"},{"S4_A15":"0.00002000"},{"S4_A16":"0.00002000"},{"TECHNICAL_CHANGE":"49.99922390"}],"locktime":0,"replaceable":false,"version":2}
```

D automatic object (position and amount replaced only by sealed intent):

```json
{"inputs":[],"outputs":[{"REGISTERED_RECIPIENT":"0.00010000"}],"locktime":0,"options":{"add_inputs":true,"include_unsafe":false,"minconf":1,"maxconf":9999999,"changeAddress":"REGISTERED_CHANGE","changePosition":0,"lockUnspents":false,"fee_rate":1,"subtractFeeFromOutputs":[],"max_tx_weight":400000,"replaceable":false},"bip32derivs":false,"version":2}
```

Exact-set object (expand the entire sorted declared set; no weight override):

```json
{"inputs":[{"txid":"TXID","vout":0,"sequence":4294967294}],"outputs":[{"REGISTERED_RECIPIENT":"0.00010000"}],"locktime":0,"options":{"add_inputs":false,"include_unsafe":false,"minconf":1,"maxconf":9999999,"changeAddress":"REGISTERED_CHANGE","changePosition":0,"lockUnspents":false,"fee_rate":1,"subtractFeeFromOutputs":[],"max_tx_weight":400000,"replaceable":false},"bip32derivs":false,"version":2}
```

`createwallet.wallet_name`, `loadwallet.filename` and `gettxout.n` are the source-declared names, not interchangeable adapter labels. Candidate methods remain unrequested and have no callable payload/whitelist grant. This table is specification text only, not a script or RPC dispatch.

## Literal server whitelist and credential policy proposal

These are the four literal method lines, with no extra method or wildcard:

```text
rpcwhitelistdefault=1
rpcwhitelist=paper01_preparer:getnetworkinfo,getblockchaininfo,getblockhash,getblock,getindexinfo,getmempoolinfo,listwallets,createwallet,unloadwallet,getwalletinfo,getnewaddress,getaddressinfo,listunspent,listlockunspent,gettxout,getrawtransaction,createpsbt,decodepsbt,walletprocesspsbt,finalizepsbt,decoderawtransaction,testmempoolaccept,sendrawtransaction,generatetoaddress
rpcwhitelist=paper01_quoter:getnetworkinfo,getblockchaininfo,getblockhash,getblock,getindexinfo,getmempoolinfo,listwallets,loadwallet,unloadwallet,getwalletinfo,getaddressinfo,listunspent,listlockunspent,gettxout,getrawtransaction,walletcreatefundedpsbt,decodepsbt
rpcwhitelist=paper01_validator:getnetworkinfo,getblockchaininfo,getblockhash,getblock,getindexinfo,getmempoolinfo,listwallets,loadwallet,unloadwallet,getwalletinfo,getaddressinfo,listunspent,listlockunspent,gettxout,getrawtransaction,decodepsbt,walletprocesspsbt,finalizepsbt,decoderawtransaction,testmempoolaccept
rpcwhitelist=paper01_lifecycle:getnetworkinfo,getblockchaininfo,listwallets,unloadwallet,stop
```

Instantiate only PREP+LIFE in preparation, QUOTE+LIFE in each quote context, VALID+LIFE in a validation clone; the corresponding literal lines above are selected without editing their method lists. Other usernames have no rpcauth entry and no whitelist. Each context uses independently generated passwords/verifiers, never shared across contexts or restored from a chain snapshot. Exact credential directories are `R/credentials/preparation/`, `R/credentials/S1-c10/`, `R/credentials/S1-c1/`, `R/credentials/S2-c10/`, `R/credentials/S2-c1/`, `R/credentials/S3-c10/`, `R/credentials/S3-c1/`, `R/credentials/S4-c10/`, `R/credentials/S4-c1/`, `R/credentials/validation/`; each contains `server-auth.conf` and only its two `<role>.json` files (preparer/quoter/validator plus lifecycle). This replaces the earlier shared credential-file layout. One owned validation clone at a time; credentials regenerated for each clone and never enter cache keys or exports as secret values.

Choose **`-norpccookiefile`** to eliminate an unnecessary cookie authority and file surface: [rpc/request.cpp:115](https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/request.cpp#L115) returns DISABLED for an empty cookie-file path. Explicit per-context rpcauth remains mandatory. Test absence of cookie files plus no cookie/unspecified-user fallback, without creating or using production credentials. Configuration is still deferred and unauthorized by this specification. Core's method whitelist supplies no wallet/argument isolation; the separate typed adapter and process boundary remain necessary.

## Selected-input eligibility enforcement

Core's automatic minconf/include_unsafe filters do **not** establish preselected-input eligibility: [wallet/spend.cpp:269–315](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L269-L315) fetches preset inputs and gives them synthetic depth/safety defaults rather than automatic selection filtering. Before every exact-set dispatch the adapter must independently enforce: exact current wallet ownership and known signing-capable script registry; gettxout unspentness/value/script and matching exact confirmed history; coinbase maturity from decoded origin/height; confirmations >=1 and <=9999999; safe/solvable status; no Core locks or application reservation; no duplicate outpoint; complete canonical input set with no omitted/foreign input. Revalidate at validation signing in the restored clone. Record stale/ineligible failures without funding or reselection. A missing field is an unresolved validation error, not permission to assume eligibility.

`listunspent.spendable` is deprecated and **always true** in [wallet/rpc/coins.cpp:501](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/rpc/coins.cpp#L501). It cannot prove keys/signing. Use sealed local wallet creation provenance (`disable_private_keys=false`, descriptor wallet, no external signer), getwalletinfo.private_keys_enabled, getaddressinfo.ismine plus registry/script verification and solvability; actual signing capability is evidenced only by the named preparation/validation walletprocesspsbt+finalizepsbt checks within the four-attempt cap. Unchecked quotes retain capability evidence level as source/configuration/ownership, not a claim that every quote was signed. No key/descriptor export or extra signing canary is added.

## Complete PSBT normalization procedure proposal

Pinned structural reference: [psbt.h](https://github.com/bitcoin/bitcoin/blob/v30.3/src/psbt.h) defines the unsigned tx plus parallel input/output maps, and [psbt.cpp](https://github.com/bitcoin/bitcoin/blob/v30.3/src/psbt.cpp) the update/sign/finalize behavior; hashes are in source evidence. This is an algorithm specification for future review, not implementation.

1. Preserve original Core response bytes/PSBT privately with its hash and response/draw identity. Decode strictly as supported PSBT v0: reject invalid/duplicate keys, unsupported version/transaction-modifiable controls, mismatched input/output map counts, unknown transaction serialization, duplicate outpoints and trailing bytes. Never repair malformed PSBTs. Preserve all well-formed global, input and output metadata, including unknown/proprietary fields; if unsupported by the future parser, fail rather than discard. Metadata differences remain visible in private provenance and sanitized field-presence/digest reports.
2. Require an unsigned transaction with empty scriptSig/witness. Before normalization reject every partial signature, final_scriptSig/final_scriptWitness, taproot/MuSig signature field and any pre-existing sighash field (including ALL); the funding phase expected none. A signed PSBT cannot be normalized. Planned signing uses ALL later; no prior sighash can override it.
3. Build a bijective permutation sorting whole `(vin[i], PSBTInput[i])` records by displayed lowercase fixed-length txid bytes, then numeric vout. Pin this display-txid lexicographic rule (not reversed wire-byte order). Move every input's UTXO data, script data, key-origin data, proprietary and unknown fields, and all other metadata together with its vin; preserve sequence. Retain old-to-new indices and original order. Never reorder only vin or only metadata.
4. Leave ordered vout and each matching PSBTOutput map in the exact original order. Preserve each amount/script byte, recipient, registered change/position or absence, version=2, locktime=0, sequence=4294967294, input set, funded fee and chosen serialization controls. No output normalization, change repair, replacement or fee adjustment. Serialization uses canonical PSBT map key encoding/ordering while preserving key/value bytes; duplicate/unsupported keys are rejected, never silently removed.
5. Re-encode, independently strict-decode, compare canonical tx fields/unsigned bytes and all metadata under the recorded permutation. Bind a normalized unsigned-transaction hash and full normalized-PSBT hash separately. Recompute fee by verified input values minus preserved ordered outputs; require exact Core-reported funded fee. Hashes exclude secret credentials but include all selection/construction-relevant fields. Retain original bytes privately for audit; public/controller exports stay allowlisted and omit PSBT/key-origin material.
6. Normalize D and the **separately funded** X_D independently, with distinct original hashes and funding dispatch IDs. Compare input set/canonical order, ordered output scripts/values, change position, fee, version/locktime/sequence, unsigned transaction bytes, PSBT metadata and modeled size. Report every difference, including harmless metadata-only differences, with explicit classification. Structural/construction differences fail O9; metadata differences require explanation and review, never hiding by copying D or stripping fields. Signing binds the accepted normalized PSBT and verifies final structure/fee again.
