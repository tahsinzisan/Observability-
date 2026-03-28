from utilsMisc import log_event

CPU_STALL_THRESHOLD = 20.00
MEM_FULL_THRESHOLD = 10.00

def parse_psi_line(line):
    return float(line.strip().split()[1].split("=")[1])

def check_global_pressure():
    try:
        with open("/proc/pressure/cpu", "r") as f:
            lines = f.readlines()
            if parse_psi_line(lines[0]) > CPU_STALL_THRESHOLD:
                log_event("CRITICAL", f"CPU stall detected")
    except FileNotFoundError:
        pass

    try:
        with open("/proc/pressure/memory", "r") as f:
            lines = f.readlines()
            if len(lines) > 1 and parse_psi_line(lines[1]) > MEM_FULL_THRESHOLD:
                log_event("DANGER", f"OOM risk high")
    except:
        pass