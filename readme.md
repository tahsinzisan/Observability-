# Resource Isolation Monitoring Agent

Monitors containerized processes for CPU throttling, memory pressure, OOM events, fd leaks, and filesystem usage using cgroupsv2 and Linux kernel interfaces.

```
sudo python3 main.py <PID>
```

---

## Files Checked

| File | Purpose |
|---|---|
| `/proc/<pid>/cgroup` | Finds the cgroupv2 path the process belongs to |
| `/proc/<pid>/ns/mnt` | File descriptor handle to the process's mount namespace |
| `/proc/<pid>/fd/*` | Symlinks to all files the process has open |
| `/proc/pressure/cpu` | System-wide CPU pressure stall information |
| `/proc/pressure/memory` | System-wide memory pressure stall information |
| `/sys/fs/cgroup/<path>/memory.current` | Current memory usage of the cgroup |
| `/sys/fs/cgroup/<path>/memory.max` | Memory limit of the cgroup |
| `/sys/fs/cgroup/<path>/memory.pressure` | Memory PSI metrics scoped to the cgroup |
| `/sys/fs/cgroup/<path>/memory.events` | OOM kill counters for the cgroup |
| `/sys/fs/cgroup/<path>/cpu.stat` | CPU throttle count and throttled time |

---

## OS Functions Used

| Function | Used For |
|---|---|
| `os.listdir()` | Lists open fd entries under `/proc/<pid>/fd` |
| `os.readlink()` | Resolves each fd symlink to the real file path |
| `os.statvfs()` | Gets filesystem usage for the filesystem a file sits on |
| `os.path.exists()` | Checks namespace and cgroup paths exist before opening |
| `os.strerror()` | Converts errno integer to human readable error message |
| `ctypes.CDLL / libc.setns` | Calls the `setns` syscall to enter the process's mount namespace |