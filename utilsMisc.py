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