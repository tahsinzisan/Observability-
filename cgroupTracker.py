import os
from utilsMisc import read_file_safe, log_event

class CgroupWatcher:
    def __init__(self, cgroup_path):
        self.base = f"/sys/fs/cgroup{cgroup_path}"

    def check_memory(self):
        curr = read_file_safe(f"{self.base}/memory.current")
        mx = read_file_safe(f"{self.base}/memory.max")
        if curr and mx and mx != "max":
            try:
                usage_pct = (int(curr) / int(mx)) * 100
                if usage_pct > 85:
                    log_event("WARN", f"Memory usage high: {usage_pct:.2f}%")
            except ValueError:
                pass
        return curr

    def check_cpu_throttling(self):
        stats = read_file_safe(f"{self.base}/cpu.stat")
        if stats:
            data = {k: v for k, v in (line.split() for line in stats.split('\n') if line)}
            nr_throttled = int(data.get('nr_throttled', 0))
            throttled_usec = int(data.get('throttled_usec', 0))
            if nr_throttled > 0:
                return {"throttled": True, "count": nr_throttled, "time": throttled_usec}
        return {"throttled": False}

    def get_pressure(self):
        content = read_file_safe(f"{self.base}/memory.pressure")
        if content:
            avg10 = float(content.split('\n')[0].split()[1].split('=')[1])
            if avg10 > 5.0:
                log_event("PRESSURE", f"High group memory pressure: avg10={avg10}")
                self.check_oom_events()

    def check_oom_events(self):
        content = read_file_safe(f"{self.base}/memory.events")
        if not content:
            return
        events = {k: int(v) for k, v in (line.split() for line in content.split('\n') if line)}
        oom_kill = events.get('oom_kill', 0)
        oom_group_kill = events.get('oom_group_kill', 0)
        if oom_kill > 0 or oom_group_kill > 0:
            log_event("CRITICAL", f"OOM kills detected — oom_kill={oom_kill}, oom_group_kill={oom_group_kill}")
        elif events.get('oom', 0) > 0:
            log_event("WARN", f"Pre-OOM saturation: oom_events={events.get('oom')}")