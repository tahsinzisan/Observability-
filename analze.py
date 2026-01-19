import ctypes
import os
import subprocess

# Load libc for raw syscalls
libc = ctypes.CDLL('libc.so.6', use_errno=True)

# Syscall constants (x86_64)
CLONE_NEWNET = 0x40000000

def setns(fd, nstype):
    # int setns(int fd, int nstype);
    ret = libc.setns(fd, nstype)
    if ret != 0:
        errno = ctypes.get_errno()
        raise OSError(errno, f"Failed to setns: {os.strerror(errno)}")

def inspect_container_net(pid):
    """
    Jumps into the network namespace of a PID and runs 'ip a'
    """
    print(f"--- Inspecting Net NS for PID {pid} ---")
    
    # Save current ns
    my_net = open("/proc/self/ns/net", "r")
    
    target_path = f"/proc/{pid}/ns/net"
    if not os.path.exists(target_path):
        print("Target PID ns not found")
        return

    try:
        tgt_fd = open(target_path, "r")
        
        # Switch Namespace
        setns(tgt_fd.fileno(), CLONE_NEWNET)
        
        # Run command inside that namespace
        res = subprocess.run(["ip", "-br", "addr"], capture_output=True, text=True)
        print(res.stdout)
        
    except Exception as e:
        print(f"Error switching NS: {e}")
        
    finally:
        # Restore original namespace (Critical!)
        setns(my_net.fileno(), CLONE_NEWNET)
        my_net.close()
        if 'tgt_fd' in locals(): tgt_fd.close()

def check_mounts(pid):
    # Reads mountinfo
    print(f"--- Mounts for PID {pid} (Top 3) ---")
    try:
        with open(f"/proc/{pid}/mountinfo", "r") as f:
            lines = f.readlines()
            for l in lines[:3]:
                print(l.strip())
    except:
        print("Access denied")