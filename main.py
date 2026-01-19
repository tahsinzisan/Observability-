import sys
import time
import threading

# Imports with new filenames
from utilsMisc import LoadConfig, get_pid_cgroup, log_event
from cgroupTracker import CgroupWatcher
from analze import inspect_container_net, check_mounts
from psiMonitorv2 import check_global_pressure

CONFIG = LoadConfig("configTemp.json")

def monitor_pid(pid):
    """Worker thread per PID"""
    log_event("INFO", f"Starting monitor for PID {pid}")
    
    # 1. Inspect Namespaces (One-off)
    inspect_container_net(pid)
    check_mounts(pid)
    
    # 2. Find Cgroup
    cg_path = get_pid_cgroup(pid)
    if not cg_path:
        log_event("ERR", f"Could not find cgroup for {pid}")
        return

    log_event("INFO", f"PID {pid} is in cgroup: {cg_path}")
    watcher = CgroupWatcher(cg_path)

    # 3. Loop monitor
    while True:
        watcher.check_memory()
        watcher.get_pressure()
        throttle = watcher.check_cpu_throttling()
        
        if throttle['throttled']:
            if throttle['count'] % 10 == 0:
                print(f"[PID {pid}] CPU Throttled! Count: {throttle['count']}")
        
        time.sleep(CONFIG['scan_interval'])

def global_telemetry():
    """Background PSI agent"""
    print("--- Telemetry Agent Started ---")
    while True:
        check_global_pressure()
        time.sleep(1)

if __name__ == "__main__":
    targets = []
    
    # Simple arg parsing
    if len(sys.argv) > 1:
        target_pid = int(sys.argv[1])
        targets = [target_pid]
    else:
        print("Usage: sudo python3 main.py <PID>")
        print("No PID provided. Running generic telemetry only.")

    # Start Global Telemetry
    t_agent = threading.Thread(target=global_telemetry)
    t_agent.daemon = True
    t_agent.start()

    # Start PID monitors
    threads = []
    for pid in targets:
        t = threading.Thread(target=monitor_pid, args=(pid,))
        t.start()
        threads.append(t)

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        print("Shutting down...")