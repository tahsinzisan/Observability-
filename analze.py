import ctypes
import os

libc = ctypes.CDLL('libc.so.6', use_errno=True)
CLONE_NEWNS = 0x00020000
FS_USAGE_WARN_PCT = 90.0

def setns(fd, nstype):
    ret = libc.setns(fd, nstype)
    if ret != 0:
        errno = ctypes.get_errno()
        raise OSError(errno, os.strerror(errno))

def inspect_mount_ns(pid):
    my_mnt = open("/proc/self/ns/mnt", "r")
    tgt_fd = open(f"/proc/{pid}/ns/mnt", "r")
    try:
        setns(tgt_fd.fileno(), CLONE_NEWNS)
        _check_fd_fs_usage(pid)
    except Exception as e:
        print(f"Error entering mount NS: {e}")
    finally:
        setns(my_mnt.fileno(), CLONE_NEWNS)
        my_mnt.close()
        tgt_fd.close()

def _check_fd_fs_usage(pid):
    fd_dir = f"/proc/{pid}/fd"
    fds = os.listdir(fd_dir)
    seen_fs = set()

    for fd_name in fds:
        try:
            real_path = os.readlink(f"{fd_dir}/{fd_name}")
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

        used_pct = ((total - vfs.f_bfree * vfs.f_frsize) / total) * 100
        if used_pct > FS_USAGE_WARN_PCT:
            print(f"[WARN] {real_path} is on a filesystem that is {used_pct:.1f}% full")