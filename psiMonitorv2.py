from utilsMisc import log_event

CPU_STALL_THRESHOLD = 20.00 
MEM_FULL_THRESHOLD = 10.00

def parse_psi_line(line):
    # format: some avg10=0.00 avg60=0.00 ...
    parts = line.strip().split()
    avg10_str = parts[1].split("=")[1]
    return float(avg10_str)

def check_global_pressure():
    results = {}
    
    # Check CPU (Thundering herd / contention)
    try:
        with open("/proc/pressure/cpu", "r") as f:
            lines = f.readlines()
            some_val = parse_psi_line(lines[0])
            if some_val > CPU_STALL_THRESHOLD:
                log_event("CRITICAL", f"Thundering Herd / CPU Stall: {some_val}")
                results['cpu_pressure'] = True
    except FileNotFoundError:
        pass 

    # Check Memory (OOM Precursor)
    try:
        with open("/proc/pressure/memory", "r") as f:
            lines = f.readlines()
            # check 'full' line for inevitable stalls
            if len(lines) > 1:
                full_val = parse_psi_line(lines[1])
                if full_val > MEM_FULL_THRESHOLD:
                    log_event("DANGER", f"OOM Risk High (Full Stall): {full_val}")
                    results['oom_risk'] = True
    except:
        pass
        
    return results