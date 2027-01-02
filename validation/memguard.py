#!/usr/bin/env python3
"""Run a command under a memory, time and system-pressure guard that works on macOS and Linux.

    memguard.py [--per-proc-mb 256] [--total-mb 1024] [--min-avail-mb 4096] [--timeout 600]
                [--interval 0.05] [--report FILE] -- COMMAND [ARGS...]

The command runs in its own session. The guard polls the memory of every process of the
session, also of those that move to a process group of their own (ninja does that with every
compiler it starts). A process that leaves the session (setsid, a daemon) is not seen any
more, so do not guard commands that do that. On macOS the guard reads the physical footprint,
which includes compressed memory, so a process cannot hide from the guard by being compressed
or swapped. If one process or the whole session exceeds its budget, if the system's available
memory falls below the floor, or if the time limit passes, all processes of the session are
killed with SIGKILL and the guard exits with status 99. `ulimit -v` is not used: macOS does
not enforce it.

Exit status: that of the command, 99 if the guard killed it, 98 if the guard refused to
start because the system was already short of memory, 97 for a usage error.
"""
import argparse
import ctypes
import ctypes.util
import json
import os
import signal
import subprocess
import sys
import time

MAC = sys.platform == "darwin"

if MAC:
    _libproc = ctypes.CDLL(ctypes.util.find_library("proc"), use_errno=True)
    _libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)

    class _RUsageInfoV2(ctypes.Structure):
        _fields_ = [("ri_uuid", ctypes.c_uint8 * 16)] + [
            (name, ctypes.c_uint64)
            for name in (
                "ri_user_time", "ri_system_time", "ri_pkg_idle_wkups", "ri_interrupt_wkups",
                "ri_pageins", "ri_wired_size", "ri_resident_size", "ri_phys_footprint",
                "ri_proc_start_abstime", "ri_proc_exit_abstime", "ri_child_user_time",
                "ri_child_system_time", "ri_child_pkg_idle_wkups", "ri_child_interrupt_wkups",
                "ri_child_pageins", "ri_child_elapsed_abstime", "ri_diskio_bytesread",
                "ri_diskio_byteswritten",
            )
        ]

    def session_pids(sid):
        buf = (ctypes.c_int * 16384)()
        n = _libproc.proc_listallpids(buf, ctypes.sizeof(buf))
        if n <= 0:
            raise OSError("cannot list the processes")
        pids = []
        for i in range(n):
            try:
                if buf[i] > 0 and os.getsid(buf[i]) == sid:
                    pids.append(buf[i])
            except OSError:
                pass  # ended, or not ours
        return pids

    def footprint(pid):
        info = _RUsageInfoV2()
        if _libproc.proc_pid_rusage(pid, 2, ctypes.byref(info)) != 0:
            return 0  # the process has ended
        return max(info.ri_phys_footprint, info.ri_resident_size)

    def available():
        # percentage of memory that the kernel counts as available, as used for memory pressure
        level = ctypes.c_int(0)
        size = ctypes.c_size_t(ctypes.sizeof(level))
        if _libc.sysctlbyname(b"kern.memorystatus_level", ctypes.byref(level), ctypes.byref(size), None, 0) != 0:
            raise OSError("cannot read kern.memorystatus_level")
        total = ctypes.c_uint64(0)
        size = ctypes.c_size_t(ctypes.sizeof(total))
        if _libc.sysctlbyname(b"hw.memsize", ctypes.byref(total), ctypes.byref(size), None, 0) != 0:
            raise OSError("cannot read hw.memsize")
        return total.value * level.value // 100

else:

    def session_pids(sid):
        pids = []
        for name in os.listdir("/proc"):
            if name.isdigit():
                try:
                    with open(f"/proc/{name}/stat") as f:
                        fields = f.read().rsplit(")", 1)[1].split()
                    if int(fields[3]) == sid:
                        pids.append(int(name))
                except (OSError, IndexError, ValueError):
                    pass
        return pids

    def footprint(pid):
        total = 0
        try:
            with open(f"/proc/{pid}/status") as f:
                for line in f:
                    if line.startswith(("VmRSS:", "VmSwap:")):
                        total += int(line.split()[1]) * 1024
        except OSError:
            pass
        return total

    def available():
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
        raise OSError("cannot read MemAvailable")


def main():
    argv = sys.argv[1:]
    if "--" not in argv:
        print(__doc__, file=sys.stderr)
        return 97
    split = argv.index("--")
    command = argv[split + 1 :]
    parser = argparse.ArgumentParser(prog="memguard.py")
    parser.add_argument("--per-proc-mb", type=float, default=256)
    parser.add_argument("--total-mb", type=float, default=1024)
    parser.add_argument("--min-avail-mb", type=float, default=4096)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--interval", type=float, default=0.05)
    parser.add_argument("--report")
    args = parser.parse_args(argv[:split])
    if not command or min(args.per_proc_mb, args.total_mb, args.timeout, args.interval) <= 0:
        print("memguard: a command and positive limits are required", file=sys.stderr)
        return 97
    mb = 1 << 20
    avail = available()  # raises if the guard cannot see the system: never run blind
    if avail < args.min_avail_mb * mb:
        print(f"memguard: not started, only {avail / mb:.0f} MB available, floor {args.min_avail_mb:.0f} MB", file=sys.stderr)
        return 98

    proc = subprocess.Popen(command, start_new_session=True)
    sid = proc.pid  # the leader of the new session and of its first process group
    peak_proc = peak_total = 0
    low_avail = avail
    reason = None
    start = time.monotonic()

    def kill_group():
        # killpg fails with EPERM on macOS if only zombies are left, so also kill one by one
        for _ in range(40):
            try:
                os.killpg(sid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            leader_done = proc.poll() is not None  # also reaps the leader, which is a zombie until then
            alive = [pid for pid in session_pids(sid) if footprint(pid) > 0 and not (leader_done and pid == proc.pid)]
            for pid in alive:
                try:
                    os.kill(pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
            if not alive:
                return
            time.sleep(0.05)
        print(f"memguard: WARNING, processes of session {sid} are still alive: {alive}", file=sys.stderr)

    def on_signal(signum, frame):
        kill_group()
        sys.exit(128 + signum)

    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, on_signal)
    try:
        last_avail = 0.0
        while proc.poll() is None:
            sizes = [footprint(pid) for pid in session_pids(sid)]
            biggest, total = max(sizes, default=0), sum(sizes)
            peak_proc, peak_total = max(peak_proc, biggest), max(peak_total, total)
            now = time.monotonic()
            if now - last_avail > 0.5:
                last_avail = now
                low_avail = min(low_avail, available())
            if biggest > args.per_proc_mb * mb:
                reason = f"one process used {biggest / mb:.0f} MB, limit {args.per_proc_mb:.0f} MB"
            elif total > args.total_mb * mb:
                reason = f"the session used {total / mb:.0f} MB, limit {args.total_mb:.0f} MB"
            elif low_avail < args.min_avail_mb * mb / 2:
                reason = f"the system has only {low_avail / mb:.0f} MB available"
            elif now - start > args.timeout:
                reason = f"time limit of {args.timeout:.0f} s passed"
            if reason:
                kill_group()
                proc.wait()
                break
            time.sleep(args.interval)
    finally:
        kill_group()  # no process of the session outlives the guard
    status = 99 if reason else proc.returncode
    summary = {
        "command": command[:6],
        "status": status,
        "killed": reason,
        "peak_process_mb": round(peak_proc / mb, 1),
        "peak_group_mb": round(peak_total / mb, 1),
        "lowest_available_mb": round(low_avail / mb),
        "seconds": round(time.monotonic() - start, 2),
    }
    if args.report:
        with open(args.report, "a") as f:
            f.write(json.dumps(summary) + "\n")
    tag = f"KILLED: {reason}" if reason else f"exit {status}"
    print(
        f"memguard: {tag}; peak {summary['peak_process_mb']} MB per process, {summary['peak_group_mb']} MB in all; "
        f"{summary['seconds']} s; lowest available {summary['lowest_available_mb']} MB",
        file=sys.stderr,
    )
    if status is not None and status < 0:
        return 128 - status
    return status


if __name__ == "__main__":
    sys.exit(main())
