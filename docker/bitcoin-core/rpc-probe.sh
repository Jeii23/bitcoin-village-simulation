#!/bin/sh
set -eu

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

mode=${1-}
case "$mode" in
    positive|wrong-password|unauthenticated) ;;
    *) fail probe_mode_invalid ;;
esac

source_file=/run/secrets/bitcoin-gateway.env
user_value=
password_value=
if [ "$mode" != unauthenticated ]; then
    [ -f "$source_file" ] && [ -r "$source_file" ] || fail probe_credentials_unavailable
    while IFS='=' read -r name value; do
        case "$name" in
            BITCOIN_CORE_RPC_USER) user_value=$value ;;
            BITCOIN_CORE_RPC_PASSWORD) password_value=$value ;;
            '') ;;
            *) fail probe_credentials_invalid ;;
        esac
    done < "$source_file"
    [ -n "$user_value" ] && [ -n "$password_value" ] || fail probe_credentials_invalid
fi

configuration=/run/probe/bitcoin.conf
umask 077
{
    printf '%s\n' 'regtest=1' 'rpcconnect=bitcoin-core' 'rpcport=18443'
    if [ "$mode" != unauthenticated ]; then
        printf 'rpcuser=%s\n' "$user_value"
        if [ "$mode" = wrong-password ]; then
            printf 'rpcpassword=%sx\n' "$password_value"
        else
            printf 'rpcpassword=%s\n' "$password_value"
        fi
    fi
} > "$configuration" || fail probe_configuration_failed
chmod 0600 "$configuration" || fail probe_configuration_mode_failed

if /usr/local/bin/bitcoin-cli -conf="$configuration" -rpcclienttimeout=5 getblockchaininfo >/dev/null 2>&1; then
    rm -f "$configuration"
    if [ "$mode" = positive ]; then
        printf '%s\n' probe_positive_ok
        exit 0
    fi
    fail probe_negative_accepted
fi

rm -f "$configuration"
if [ "$mode" = positive ]; then
    fail probe_positive_failed
fi
printf '%s\n' probe_negative_rejected
