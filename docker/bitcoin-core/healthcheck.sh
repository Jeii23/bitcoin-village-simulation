#!/bin/sh
set -eu

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

cli() {
    /usr/local/bin/bitcoin-cli \
        -conf=/etc/bitcoin/bitcoin.conf \
        -datadir=/var/lib/bitcoin \
        -rpcwait \
        -rpcwaittimeout=5 \
        "$@"
}

/usr/local/bin/bitcoind -datadir=/var/lib/bitcoin --version 2>/dev/null | head -n 1 | grep -Fx 'Bitcoin Core daemon version v30.3.0 bitcoind' >/dev/null || fail health_binary_version
/usr/local/bin/bitcoin-cli --version 2>/dev/null | head -n 1 | grep -Fx 'Bitcoin Core RPC client version v30.3.0' >/dev/null || fail health_cli_version

network=$(cli getnetworkinfo 2>/dev/null) || fail health_rpc_unavailable
printf '%s' "$network" | grep -E '"version"[[:space:]]*:[[:space:]]*300300' >/dev/null || fail health_rpc_version
printf '%s' "$network" | grep -F '"subversion": "/Satoshi:30.3.0/"' >/dev/null || fail health_subversion

chain=$(cli getblockchaininfo 2>/dev/null) || fail health_chain_unavailable
printf '%s' "$chain" | grep -F '"chain": "regtest"' >/dev/null || fail health_wrong_chain
printf '%s' "$chain" | grep -E '"blocks"[[:space:]]*:[[:space:]]*0' >/dev/null || fail health_wrong_height
printf '%s' "$chain" | grep -F '"bestblockhash": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206"' >/dev/null || fail health_wrong_genesis

index=$(cli getindexinfo txindex 2>/dev/null) || fail health_txindex_unavailable
printf '%s' "$index" | grep -F '"txindex"' >/dev/null || fail health_txindex_missing
printf '%s' "$index" | grep -E '"synced"[[:space:]]*:[[:space:]]*true' >/dev/null || fail health_txindex_unsynchronized
printf '%s' "$index" | grep -E '"best_block_height"[[:space:]]*:[[:space:]]*0' >/dev/null || fail health_txindex_height

wallets=$(cli listwallets 2>/dev/null) || fail health_wallet_rpc_unavailable
[ "$(printf '%s' "$wallets" | tr -d '[:space:]')" = '[]' ] || fail health_wallet_present
