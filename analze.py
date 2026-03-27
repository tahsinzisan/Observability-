import ctypes
import os

# Load libc for raw syscalls
libc = ctypes.CDLL('libc.so.6', use_errno=True)

# Syscall constants (x86_64)
CLONE_NEWNS = 0x00020000  # mount namespace

# Mount points that should not appear in a container — flag if seen
ANOMALOUS_MOUNTS = {"/proc/sysrq-trigger", "/proc/kcore", "/sys/firmware"}

def setns(fd, nstype):
    # int setns(int fd, int nstype);
    ret = libc.setns(fd, nstype)
    if ret != 0:
        errno = ctypes.get_errno()
        raise OSError(errno, f"Failed to setns: {os.strerror(errno)}")

def inspect_mount_ns(pid):
    """
    Enters the mount namespace of a PID and inspects its mountinfo
    for anomalous mount points that should not be present in isolated containers.
    """
    print(f"--- Inspecting Mount NS for PID {pid} ---")

    # Save our own mount namespace fd so we can restore it
    my_mnt = open("/proc/self/ns/mnt", "r")

    target_path = f"/proc/{pid}/ns/mnt"
    if not os.path.exists(target_path):
        print("Target PID mount ns not found")
        my_mnt.close()
        return

    try:
        tgt_fd = open(target_path, "r")

        # Enter the container's mount namespace
        setns(tgt_fd.fileno(), CLONE_NEWNS)

        # Read mountinfo from inside the namespace
        with open(f"/proc/{pid}/mountinfo", "r") as f:
            lines = f.readlines()

        check_mounts(pid, lines)

    except Exception as e:
        print(f"Error entering mount NS: {e}")

    finally:
        # Restore original mount namespace (Critical!)
        setns(my_mnt.fileno(), CLONE_NEWNS)
        my_mnt.close()
        if 'tgt_fd' in locals():
            tgt_fd.close()

def check_mounts(pid, lines=None):
    """
    Parses mountinfo lines and flags anomalous mount points
    that indicate over-privileged or misconfigured containers.
    """
    print(f"--- Mount Anomaly Check for PID {pid} ---")
    if lines is None:
        try:
            with open(f"/proc/{pid}/mountinfo", "r") as f:
                lines = f.readlines()
        except Exception:
            print("Access denied")
            return

    flagged = []
    for line in lines:
        # mountinfo field 5 is the mount point
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        mount_point = parts[4]
        if mount_point in ANOMALOUS_MOUNTS:
            flagged.append(mount_point)

    if flagged:
        print(f"[WARN] Anomalous mounts detected in PID {pid}: {flagged}")
    else:
        print(f"[OK] No anomalous mounts in PID {pid}")