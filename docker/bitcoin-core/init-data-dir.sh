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

[ "$(id -u)" = "0" ] || fail init_requires_root
[ -d /var/lib/bitcoin ] || fail data_directory_missing

chown -R "${BVS_UID}:${BVS_GID}" /var/lib/bitcoin || fail data_ownership_failed
[ "$(stat -c %u /var/lib/bitcoin 2>/dev/null)" = "$BVS_UID" ] || fail data_owner_unenforced
[ "$(stat -c %g /var/lib/bitcoin 2>/dev/null)" = "$BVS_GID" ] || fail data_group_unenforced

marker=/var/lib/bitcoin/.bvs-mocktime
if [ ! -e "$marker" ]; then
    umask 077
    temporary=/var/lib/bitcoin/.bvs-mocktime.new
    [ ! -e "$temporary" ] || fail mocktime_temporary_exists
    printf '%s\n' "$(cat /usr/local/share/bitcoin-village/mocktime.initial)" > "$temporary" || fail mocktime_create_failed
    chown "${BVS_UID}:${BVS_GID}" "$temporary" || fail mocktime_ownership_failed
    chmod 0600 "$temporary" || fail mocktime_mode_failed
    mv "$temporary" "$marker" || fail mocktime_publish_failed
fi

[ -f "$marker" ] || fail mocktime_marker_invalid
[ "$(stat -c %u "$marker" 2>/dev/null)" = "$BVS_UID" ] || fail mocktime_owner_unenforced
[ "$(stat -c %g "$marker" 2>/dev/null)" = "$BVS_GID" ] || fail mocktime_group_unenforced
[ "$(stat -c %a "$marker" 2>/dev/null)" = "600" ] || fail mocktime_mode_unenforced
