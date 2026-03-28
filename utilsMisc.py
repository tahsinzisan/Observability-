import os
import json
import time

def LoadConfig(path):
    with open(path, 'r') as f:
        return json.load(f)

def get_pid_cgroup(pid):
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

_fd_history = {}
FD_LEAK_THRESHOLD = 50

def check_fd_leak(pid):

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