import os
from utilsMisc import read_file_safe, log_event

class CgroupWatcher:
    def __init__(self, cgroup_path):
        # mount point usually /sys/fs/cgroup
        self.base = f"/sys/fs/cgroup{cgroup_path}"
        
    def check_memory(self):
        # memory.current vs memory.max
        curr = read_file_safe(os.path.join(self.base, "memory.current"))
        mx = read_file_safe(os.path.join(self.base, "memory.max"))
        
        if curr and mx and mx != "max":
            try:
                usage_pct = (int(curr) / int(mx)) * 100
                if usage_pct > 85:
                    log_event("WARN", f"Memory usage high: {usage_pct:.2f}%")
            except ValueError:
                pass
        return curr

    def check_cpu_throttling(self):
        # cpu.stat contains nr_throttled
        stats = read_file_safe(os.path.join(self.base, "cpu.stat"))
        if stats:
            lines = stats.split('\n')
            # dict comp to parse stats
            data = {k: v for k, v in (line.split() for line in lines)}
            
            throttled_usec = int(data.get('throttled_usec', 0))
            nr_throttled = int(data.get('nr_throttled', 0))
            
            if nr_throttled > 0:
                return {"throttled": True, "count": nr_throttled, "time": throttled_usec}
        return {"throttled": False}

    def get_pressure(self):
        # memory.pressure specific to this group
        content = read_file_safe(os.path.join(self.base, "memory.pressure"))
        if content:
            line = content.split('\n')[0] 
            parts = line.split()
            # extract avg10
            avg10 = float(parts[1].split('=')[1])
            if avg10 > 5.0:
                 log_event("PRESSURE", f"High Group Memory Pressure: {avg10}")