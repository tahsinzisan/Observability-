import os
import json
import time

def LoadConfig(path):
    # todo: handle missing file
    with open(path, 'r') as f:
        return json.load(f)

def get_pid_cgroup(pid):
    """Reads /proc/pid/cgroup to find the slice"""
    try:
        with open(f"/proc/{pid}/cgroup", "r") as f:
            for line in f:
                # cgroup v2 format is 0::/path
                if line.startswith("0::"):
                    return line.strip().split("::")[1]
    except:
        return None
    return "/"

def log_event(type, msg):
    ts = time.time()
    print(f"[{ts}] [{type.upper()}] {msg}")

def read_file_safe(path):
    if os.path.exists(path):
        with open(path, 'r') as f:
            return f.read().strip()
    return None

# Tracks fd counts across calls to detect monotonic growth (leaks)
_fd_history = {}
FD_LEAK_THRESHOLD = 50  # alert if fd count grows by this many since last check

def check_fd_leak(pid):
    """
    Reads /proc/<pid>/fd to count open file descriptors and inode metadata.
    Detects fd leaks by comparing count against previous sample — a monotonically
    growing fd count indicates the process opens files without closing them.
    """
    fd_dir = f"/proc/{pid}/fd"
    try:
        fds = os.listdir(fd_dir)
    except PermissionError:
        log_event("WARN", f"Cannot read fd dir for PID {pid} — insufficient permissions")
        return
    except FileNotFoundError:
        return  # process exited

    current_count = len(fds)
    prev_count = _fd_history.get(pid, None)
    _fd_history[pid] = current_count

    if prev_count is not None:
        delta = current_count - prev_count
        if delta >= FD_LEAK_THRESHOLD:
            log_event("WARN", f"FD leak suspected in PID {pid}: "
                              f"{prev_count} -> {current_count} (+{delta} fds)")
        else:
            log_event("INFO", f"PID {pid} fd count: {current_count} (delta={delta:+d})")
    else:
        log_event("INFO", f"PID {pid} fd baseline: {current_count} open fds")