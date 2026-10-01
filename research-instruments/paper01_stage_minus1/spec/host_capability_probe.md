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

Native user/network/PID/mount namespaces and user-scope cpu/memory/io/pids limits are available on the host according to the operator terminal evidence below. The namespace/loopback and user-scope failures recorded inside the agent execution sandbox are attributed to that sandbox. A future execution step must run where these capabilities exist, outside the agent sandbox or via an operator-run launcher; the revised inventory must specify that execution location and attest its capabilities and reviewed limits before provisioning. Storage-cap enforcement and the outside-sandbox /tmp filesystem type/mount identity remain OPEN. The read-only findmnt follow-up below reports tmpfs inside the agent sandbox: RAM-backed, volatile storage whose allocated pages are charged to the relevant memory cgroup. Free bytes do not establish a hard directory budget or reserved evidence capacity; aggregate cgroup/storage enforcement, evidence reservation and approved durable retention still require evidence. /tmp is disposable working state only; no proposed retained evidence destination was created or accessed. No mechanism is chosen.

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

These are the agent-sandbox mount views, not an operator terminal measurement. The outside-sandbox /tmp filesystem type and the selected launch mount identity remain OPEN; if that mount is tmpfs, its RAM backing, volatility and memory-cgroup charging must be included in the reviewed resource inventory. This observation chooses no storage-cap or execution mechanism.
