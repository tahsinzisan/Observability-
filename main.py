import sys
import time
import threading

from utilsMisc import LoadConfig, get_pid_cgroup, log_event, check_fd_leak
from cgroupTracker import CgroupWatcher
from analze import inspect_mount_ns
from psiMonitorv2 import check_global_pressure

CONFIG = LoadConfig("configTemp.json")

def monitor_pid(pid):
    log_event("INFO", f"Starting monitor for PID {pid}")
    inspect_mount_ns(pid)

    cg_path = get_pid_cgroup(pid)
    if not cg_path:
        log_event("ERR", f"Could not find cgroup for {pid}")
        return

    log_event("INFO", f"PID {pid} is in cgroup: {cg_path}")
    watcher = CgroupWatcher(cg_path)

    while True:
        watcher.check_memory()
        watcher.get_pressure()
        throttle = watcher.check_cpu_throttling()
        check_fd_leak(pid)

        if throttle['throttled'] and throttle['count'] % 10 == 0:
            print(f"[PID {pid}] CPU Throttled! Count: {throttle['count']}")

        time.sleep(CONFIG['scan_interval'])

def global_telemetry():
    print("--- Telemetry Agent Started ---")
    while True:
        check_global_pressure()
        time.sleep(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: sudo python3 main.py <PID>")
        sys.exit(1)

    target_pid = int(sys.argv[1])

    t_agent = threading.Thread(target=global_telemetry, daemon=True)
    t_agent.start()

    t = threading.Thread(target=monitor_pid, args=(target_pid,))
    t.start()
    t.join()