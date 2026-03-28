import ctypes
import os

# Load libc for raw syscalls
libc = ctypes.CDLL('libc.so.6', use_errno=True)

CLONE_NEWNS = 0x00020000

FS_USAGE_WARN_PCT = 90.0

def setns(fd, nstype):
    # int setns(int fd, int nstype);
    ret = libc.setns(fd, nstype)
    if ret != 0:
        errno = ctypes.get_errno()
        raise OSError(errno, f"Failed to setns: {os.strerror(errno)}")

def inspect_mount_ns(pid):

    print(f"--- Inspecting Mount NS for PID {pid} ---")

    my_mnt = open("/proc/self/ns/mnt", "r")

    target_path = f"/proc/{pid}/ns/mnt"
    if not os.path.exists(target_path):
        print("Target PID mount ns not found")
        my_mnt.close()
        return

    tgt_fd = open(target_path, "r")
    setns(tgt_fd.fileno(), CLONE_NEWNS)
    _check_fd_fs_usage(pid)


    setns(my_mnt.fileno(), CLONE_NEWNS)
    my_mnt.close()
    if 'tgt_fd' in locals():
        tgt_fd.close()


def _check_fd_fs_usage(pid):
    """
    1. os.listdir(/proc/<pid>/fd)
    2. os.readlink()
    3. os.statvfs()
    Warns if any filesystem the process has open fds on is over threshold.
    """
    fd_dir = f"/proc/{pid}/fd"
    try:
        fds = os.listdir(fd_dir)
    except PermissionError:
        print(f"  [ERR] Cannot read fd dir for PID {pid} — insufficient permissions")
        return

    seen_fs = set()

    for fd_name in fds:
        try:
            real_path = os.readlink(os.path.join(fd_dir, fd_name))
        except OSError:
            continue

        if not real_path.startswith("/"):
            continue

        try:
            vfs = os.statvfs(real_path)
        except OSError:
            continue

        total = vfs.f_blocks * vfs.f_frsize
        if total == 0:
            continue

        key = (vfs.f_fsid, total)
        if key in seen_fs:
            continue
        seen_fs.add(key)

        used = total - (vfs.f_bfree * vfs.f_frsize)
        used_pct = (used / total) * 100

        if used_pct > FS_USAGE_WARN_PCT:
            print(f"  [WARN] {real_path} is on a filesystem that is "
                  f"{used_pct:.1f}% full — dangerous to write")