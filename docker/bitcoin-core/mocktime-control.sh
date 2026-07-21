#!/bin/sh
set -eu

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

[ "${1-}" = set ] || fail mocktime_operation_invalid
requested=${2-}
case "$requested" in
    ''|*[!0-9]*) fail mocktime_value_invalid ;;
esac
[ "${#requested}" -le 10 ] || fail mocktime_value_unsupported
[ "$requested" -gt 0 ] 2>/dev/null || fail mocktime_value_invalid
[ "$requested" -le 4102444800 ] 2>/dev/null || fail mocktime_value_unsupported

marker=/var/lib/bitcoin/.bvs-mocktime
[ -f "$marker" ] || fail mocktime_marker_missing
current=$(cat "$marker") || fail mocktime_marker_unreadable
case "$current" in
    ''|*[!0-9]*) fail mocktime_marker_invalid ;;
esac
[ "$requested" -ge "$current" ] 2>/dev/null || fail mocktime_decrease_forbidden

cli='/usr/local/bin/bitcoin-cli -conf=/etc/bitcoin/bitcoin.conf -datadir=/var/lib/bitcoin'
$cli setmocktime "$requested" >/dev/null 2>&1 || fail mocktime_rpc_failed
template=$($cli getblocktemplate '{"rules":["segwit"]}' 2>/dev/null) || fail mocktime_template_failed
printf '%s' "$template" | grep -E "\"curtime\"[[:space:]]*:[[:space:]]*${requested}([,[:space:]]|$)" >/dev/null || fail mocktime_template_mismatch

temporary=/var/lib/bitcoin/.bvs-mocktime.new
[ ! -e "$temporary" ] || fail mocktime_temporary_exists
umask 077
printf '%s\n' "$requested" > "$temporary" || fail mocktime_marker_write_failed
chmod 0600 "$temporary" || fail mocktime_marker_mode_failed
mv "$temporary" "$marker" || fail mocktime_marker_publish_failed
