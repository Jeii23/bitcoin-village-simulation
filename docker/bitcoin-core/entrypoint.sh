#!/bin/sh
set -eu

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

validate_identifier() {
    value=$1
    label=$2
    case "$value" in
        ''|*[!0-9]*) fail "${label}_invalid" ;;
    esac
    [ "${#value}" -le 10 ] || fail "${label}_unsupported"
    [ "$value" -gt 0 ] 2>/dev/null || fail "${label}_invalid"
    [ "$value" -le 2147483647 ] 2>/dev/null || fail "${label}_unsupported"
}

validate_identifier "${BVS_UID-}" bvs_uid
validate_identifier "${BVS_GID-}" bvs_gid
[ "$(id -u)" != "0" ] || fail root_runtime_forbidden
[ "$(id -u)" = "$BVS_UID" ] || fail runtime_uid_mismatch
[ "$(id -g)" = "$BVS_GID" ] || fail runtime_gid_mismatch
[ "$(stat -c %u /var/lib/bitcoin 2>/dev/null)" = "$BVS_UID" ] || fail data_owner_mismatch
[ "$(stat -c %g /var/lib/bitcoin 2>/dev/null)" = "$BVS_GID" ] || fail data_group_mismatch

rpcauth=/run/secrets/bitcoin-core-rpcauth.conf
[ -f "$rpcauth" ] || fail rpcauth_missing
[ -r "$rpcauth" ] || fail rpcauth_unreadable
[ "$(stat -c %u "$rpcauth" 2>/dev/null)" = "$BVS_UID" ] || fail rpcauth_owner_mismatch
[ "$(stat -c %g "$rpcauth" 2>/dev/null)" = "$BVS_GID" ] || fail rpcauth_group_mismatch
[ "$(stat -c %a "$rpcauth" 2>/dev/null)" = "600" ] || fail rpcauth_mode_mismatch

marker=/var/lib/bitcoin/.bvs-mocktime
[ -f "$marker" ] || fail mocktime_marker_missing
epoch=$(cat "$marker") || fail mocktime_marker_unreadable
case "$epoch" in
    ''|*[!0-9]*) fail mocktime_marker_invalid ;;
esac
[ "$epoch" -gt 0 ] 2>/dev/null || fail mocktime_marker_invalid
[ "$epoch" -le 4102444800 ] 2>/dev/null || fail mocktime_marker_unsupported

exec /usr/local/bin/bitcoind \
    -conf=/etc/bitcoin/bitcoin.conf \
    -datadir=/var/lib/bitcoin \
    -mocktime="$epoch" \
    "$@"
