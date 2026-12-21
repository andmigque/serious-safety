"""Print the disk usage of the current directory's filesystem, memory usage, and CPU metrics on Windows."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import os
from shutil import disk_usage
import sys


@dataclass(frozen=True)
class DiskUsageRecord:
    """Disk usage in bytes, as shutil.disk_usage reports it.

    >>> DiskUsageRecord(total=200, used=150, free=50)
    DiskUsageRecord(total=200, used=150, free=50)
    """

    total: int
    used: int
    free: int


@dataclass(frozen=True)
class MemoryUsageRecord:
    """Physical memory usage in bytes, as Windows GlobalMemoryStatusEx reports it.

    >>> MemoryUsageRecord(total=200, available=50)
    MemoryUsageRecord(total=200, available=50)
    """

    total: int
    available: int


@dataclass(frozen=True)
class CpuUsageRecord:
    """Logical CPU count and system load averages (1, 5, and 15 minutes).

    >>> CpuUsageRecord(cpus=4, load_1=2.0, load_5=1.5, load_15=1.0)
    CpuUsageRecord(cpus=4, load_1=2.0, load_5=1.5, load_15=1.0)
    """

    cpus: int
    load_1: float
    load_5: float
    load_15: float


class DiskUsageError(Exception):
    """Raised when the disk usage of the current directory cannot be read."""


class MemoryUsageError(Exception):
    """Raised when physical memory usage cannot be read from Windows."""


class CpuUsageError(Exception):
    """Raised when the CPU count or load averages cannot be read."""


class _MemoryStatusEx(ctypes.Structure):
    """Win32 MEMORYSTATUSEX structure for GlobalMemoryStatusEx."""

    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class DiskUsage:
    """Read the disk usage of the filesystem that holds the current directory."""

    @staticmethod
    def get_bytes() -> DiskUsageRecord:
        """Return the total, used, and free bytes of the filesystem that holds ".".

        Returns:
            DiskUsageRecord: The total, used, and free bytes.

        Raises:
            DiskUsageError: If the current directory cannot be read. The
                original OSError is chained as the cause.
        """
        try:
            usage = disk_usage(".")
        except OSError as error:
            raise DiskUsageError(f"Cannot read disk usage: {error}") from error
        return DiskUsageRecord(usage.total, usage.used, usage.free)


class MemoryUsage:
    """Read physical memory usage on Windows via GlobalMemoryStatusEx."""

    @staticmethod
    def get_bytes() -> MemoryUsageRecord:
        """Return total and available physical memory in bytes.

        Returns:
            MemoryUsageRecord: The total and available bytes.

        Raises:
            MemoryUsageError: If GlobalMemoryStatusEx fails or is unavailable.
        """
        try:
            kernel32 = ctypes.windll.kernel32
            status = _MemoryStatusEx()
            status.dwLength = ctypes.sizeof(_MemoryStatusEx)
            ok = kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            if not ok:
                win_error = ctypes.GetLastError()
                raise OSError(win_error, f"GlobalMemoryStatusEx failed ({win_error})")
        except (AttributeError, OSError, ctypes.ArgumentError) as error:
            raise MemoryUsageError(f"Cannot read memory usage: {error}") from error
        return MemoryUsageRecord(
            int(status.ullTotalPhys), int(status.ullAvailPhys)
        )


class CpuUsage:
    """Read CPU count and load averages on Windows."""

    @staticmethod
    def get_load() -> CpuUsageRecord:
        """Return logical CPU count and 1, 5, and 15 minute load averages.

        Returns:
            CpuUsageRecord: The CPU count and the 1, 5, and 15 minute load averages.

        Raises:
            CpuUsageError: If CPU count or load averages cannot be read.
        """
        try:
            logical_cpus = os.cpu_count()
            if not isinstance(logical_cpus, int) or logical_cpus < 1:
                raise OSError("Logical CPU count is unavailable")
            load_1, load_5, load_15 = os.getloadavg()
        except (OSError, AttributeError, ValueError) as error:
            raise CpuUsageError(f"Cannot read CPU load: {error}") from error
        return CpuUsageRecord(logical_cpus, load_1, load_5, load_15)


def main() -> int:
    """Print the disk, memory, and CPU records and return the exit status.

    Args:
        Takes no arguments.

    Returns:
        0 after printing all three records, or 1 after writing the
        reason to standard error when any of them cannot be read.

    Raises:
        Nothing. It catches DiskUsageError, MemoryUsageError, and CpuUsageError.
    """
    try:
        disk = DiskUsage.get_bytes()
        memory = MemoryUsage.get_bytes()
        cpu = CpuUsage.get_load()
    except (DiskUsageError, MemoryUsageError, CpuUsageError) as error:
        print(error, file=sys.stderr)
        return 1
    print(disk)
    print(memory)
    print(cpu)
    return 0


if __name__ == "__main__":
    sys.exit(main())
