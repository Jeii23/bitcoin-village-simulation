# Bounded read-only host capability probe

Date: 2026-10-01. Authorized by O14 for capability evidence only. No sudo, Docker, Core, package installation or network traffic. Only this report is written by the probe. No runtime root is created. The existing results below were obtained inside the agent execution sandbox and do not establish a future launch guarantee. Each command has a 15-second external timeout.

## `uname -sr`

Exit code: 0.

```text
Linux 7.2.5-200.fc44.x86_64
```

## `. /etc/os-release && echo "$ID $VERSION_ID"`

Exit code: 0.

```text
fedora 44
```

## `id -u`

Exit code: 0.

```text
1000
```

## `id -g`

Exit code: 0.

```text
1000
```

## `cat /proc/sys/kernel/unprivileged_userns_clone`

Exit code: 1.

```text
cat: /proc/sys/kernel/unprivileged_userns_clone: No such file or directory
```

## `cat /proc/sys/user/max_user_namespaces`

Exit code: 0.

```text
2147483647
```

## `cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns`

Exit code: 1.

```text
cat: /proc/sys/kernel/apparmor_restrict_unprivileged_userns: No such file or directory
```

## `stat -fc %T /sys/fs/cgroup`

Exit code: 0.

```text
cgroup2fs
```

## `cat /sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service/cgroup.controllers`

Exit code: 0.

```text
cpu io memory pids
```

## `findmnt -no FSTYPE,OPTIONS /tmp`

Exit code: 0.

```text
tmpfs ro,nosuid,nodev,seclabel,nr_inodes=1048576,inode64,usrquota
tmpfs rw,nosuid,nodev,seclabel,nr_inodes=1048576,inode64,usrquota
```

## `df -B1 --output=avail /tmp | tail -1`

Exit code: 0.

```text
16638717952
```

## `command -v unshare nsenter ip systemd-run setpriv prlimit`

Exit code: 0.

```text
/usr/bin/unshare
/usr/bin/nsenter
/usr/bin/ip
/usr/bin/systemd-run
/usr/bin/setpriv
/usr/bin/prlimit
```

## `unshare --user --map-root-user --net --pid --fork --mount --mount-proc sh -c 'ip link set lo up && ip -o -4 addr show lo && echo NS_OK'`

Exit code: 1.

```text
Cannot open netlink socket: Operation not permitted
```

## `systemd-run --user --scope --quiet -p MemoryMax=64M -p CPUQuota=50% true; echo $?`

Exit code: 0.

```text
1
Failed to connect to user scope bus via local transport: Operation not permitted (consider using --machine=<user>@.host --user to connect to bus of other user)
```

## `test -e /tmp/bvs-paper01-stage-minus1a-runtime && echo EXISTS || echo ABSENT`

Exit code: 0.

```text
ABSENT
```

## Implications

Native user/network/PID/mount namespaces and user-scope cpu/memory/io/pids limits are available on the host according to the operator terminal evidence below. Agent-sandbox EPERM does not establish host namespace unavailability. Execution remains blocked by unresolved enforcement, provisioning and authorization. O15 directs one rootless instrument sandbox with application-level role separation, a 1,792 MiB kernel size-limited working tmpfs charged within 4 GiB memory, and the operator-owned durable evidence leaf `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/` capped at 256 MiB by the trusted supervisor at write time with a pre-allocated journal reservation. Retention is event-based; no calendar deletion dates. The revised [inventory](isolation_inventory.md) proposes an operator-run unshare/systemd-scope launcher outside the agent sandbox and lists exact staged attestations. Requests 2–3 remain deferred; neither launcher nor storage enforcement is implemented or tested here. The existing /tmp observation establishes RAM backing/volatility only in the probed view, not enforcement or identity of the future private mount. No runtime or evidence destination is created/accessed; no provisioning or execution authority follows.
## Operator terminal probe (outside the agent sandbox), 2026-10-01

Status: **PRESENT IN EVIDENCE**. Operator-supplied terminal results, distinct from the agent-sandbox results above; not rerun by the agent.

- kernel Linux 7.2.5-200.fc44.x86_64; os fedora 44
- /proc/sys/kernel/unprivileged_userns_clone absent
- /proc/sys/user/max_user_namespaces 126257
- /proc/sys/kernel/apparmor_restrict_unprivileged_userns absent
- cgroupfs cgroup2fs; user-service controllers cpu io memory pids
- unshare --user --map-root-user --net --pid --fork --mount --mount-proc with loopback up → NS_OK, exit 0
- systemd-run --user --scope -p MemoryMax=64M -p CPUQuota=50% true → exit 0
- bwrap present

## /tmp filesystem follow-up (inside the agent sandbox), 2026-10-01

Status: **PRESENT IN EVIDENCE**. Read-only command `findmnt -no FSTYPE /tmp`; exit code 0.

```text
tmpfs
tmpfs
```

These are the agent-sandbox mount views, not an operator terminal measurement. The outside-sandbox /tmp filesystem type and the selected launch mount identity remain OPEN; if that mount is tmpfs, its RAM backing, volatility and memory-cgroup charging must be included in the reviewed resource inventory. O15 specifies the later storage design direction; this observation does not attest its enforcement or authorize execution.
