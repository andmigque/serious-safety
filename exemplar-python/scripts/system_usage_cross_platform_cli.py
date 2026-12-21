"""Print the disk usage of the current directory's filesystem, memory usage, and CPU metrics on Linux or Windows."""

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
    """System memory usage in bytes.

    >>> MemoryUsageRecord(total=200, available=50)
    MemoryUsageRecord(total=200, available=50)
    """

    total: int
    available: int


@dataclass(frozen=True)
class CpuUsageRecord:
    """CPU count and 1, 5, and 15 minute load averages.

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
    """Raised when the system memory usage cannot be read."""


class CpuUsageError(Exception):
    """Raised when the CPU count or load averages cannot be read."""


class UnsupportedPlatformError(Exception):
    """Raised when a metric does not support the current operating system."""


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

    @classmethod
    def get_bytes(cls) -> DiskUsageRecord:
        """Return total, used, and free bytes for the current directory's filesystem.

        Returns:
            DiskUsageRecord: The total, used, and free bytes.

        Raises:
            DiskUsageError: If the current directory cannot be read.
            UnsupportedPlatformError: If the current OS is not Windows or Linux.
        """
        if sys.platform.startswith("win"):
            return cls._get_bytes_windows()
        if sys.platform.startswith("linux"):
            return cls._get_bytes_linux()
        raise UnsupportedPlatformError(f"Unsupported platform for disk usage: {sys.platform}")

    # Private because callers use get_bytes, which routes here on Windows.
    @staticmethod
    def _get_bytes_windows() -> DiskUsageRecord:
        """Read disk usage for "." on Windows via shutil.disk_usage.

        Returns:
            DiskUsageRecord: The total, used, and free bytes.

        Raises:
            DiskUsageError: If the current directory cannot be read. The
                original OSError is chained as the cause.
        """
        try:
            usage = disk_usage(".")
        except OSError as error:
            # "from error" chains the original exception as __cause__, so the
            # traceback shows the OS error first, then this message.
            raise DiskUsageError(f"Cannot read disk usage: {error}") from error
        return DiskUsageRecord(usage.total, usage.used, usage.free)

    # Private because callers use get_bytes, which routes here on Linux.
    @staticmethod
    def _get_bytes_linux() -> DiskUsageRecord:
        """Read disk usage for "." on Linux via shutil.disk_usage.

        Returns:
            DiskUsageRecord: The total, used, and free bytes.

        Raises:
            DiskUsageError: If the current directory cannot be read. The
                original OSError is chained as the cause.
        """
        try:
            usage = disk_usage(".")
        except OSError as error:
            # "from error" chains the original exception as __cause__, so the
            # traceback shows the OS error first, then this message.
            raise DiskUsageError(f"Cannot read disk usage: {error}") from error
        return DiskUsageRecord(usage.total, usage.used, usage.free)


class MemoryUsage:
    """Read system memory usage across Windows and Linux."""

    @classmethod
    def get_bytes(cls) -> MemoryUsageRecord:
        """Return total and available system memory in bytes.

        Returns:
            MemoryUsageRecord: The total and available bytes.

        Raises:
            MemoryUsageError: If system memory cannot be read.
            UnsupportedPlatformError: If the current OS is not Windows or Linux.
        """
        if sys.platform.startswith("win"):
            return cls._get_bytes_windows()
        if sys.platform.startswith("linux"):
            return cls._get_bytes_linux()
        raise UnsupportedPlatformError(
            f"Unsupported platform for memory usage: {sys.platform}"
        )

    # Private because callers use get_bytes, which routes here on Windows.
    @staticmethod
    def _get_bytes_windows() -> MemoryUsageRecord:
        """Read total and available physical memory on Windows via GlobalMemoryStatusEx.

        Returns:
            MemoryUsageRecord: The total and available bytes.

        Raises:
            MemoryUsageError: If GlobalMemoryStatusEx fails or is unavailable.
                The original error is chained as the cause.
        """
        try:
            kernel32 = ctypes.windll.kernel32
            status = _MemoryStatusEx()
            # GlobalMemoryStatusEx requires dwLength set to the structure size in bytes.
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

    # Private because callers use get_bytes, which routes here on Linux.
    @staticmethod
    def _get_bytes_linux() -> MemoryUsageRecord:
        """Read total and available memory on Linux from /proc/meminfo.

        Available memory is the kernel's estimate of what new work can use
        without swapping, including reclaimable cache.

        Returns:
            MemoryUsageRecord: The total and available bytes.

        Raises:
            MemoryUsageError: If /proc/meminfo cannot be read or lacks the
                MemTotal or MemAvailable line. The original error is chained.
        """
        try:
            with open("/proc/meminfo", encoding="ascii") as meminfo:
                # Each line reads "Name:   value kB"; the kernel reports kibibytes.
                kibibytes = {
                    name.rstrip(":"): int(value)
                    for name, value, *_ in (line.split() for line in meminfo)
                }
            return MemoryUsageRecord(
                kibibytes["MemTotal"] * 1024, kibibytes["MemAvailable"] * 1024
            )
        except (OSError, KeyError, ValueError) as error:
            raise MemoryUsageError(f"Cannot read memory usage: {error!r}") from error


class CpuUsage:
    """Read CPU count and load averages across Windows and Linux."""

    @classmethod
    def get_load(cls) -> CpuUsageRecord:
        """Return CPU count and 1, 5, and 15 minute load averages.

        Returns:
            CpuUsageRecord: The CPU count and the 1, 5, and 15 minute load averages.

        Raises:
            CpuUsageError: If CPU count or load averages cannot be read.
            UnsupportedPlatformError: If the current OS is not Windows or Linux.
        """
        if sys.platform.startswith("win"):
            return cls._get_load_windows()
        if sys.platform.startswith("linux"):
            return cls._get_load_linux()
        raise UnsupportedPlatformError(f"Unsupported platform for CPU load: {sys.platform}")

    # Private because callers use get_load, which routes here on Windows.
    @staticmethod
    def _get_load_windows() -> CpuUsageRecord:
        """Read logical CPU count and load averages on Windows.

        Returns:
            CpuUsageRecord: The CPU count and the 1, 5, and 15 minute load averages.

        Raises:
            CpuUsageError: If CPU count or load averages cannot be read.
                The original error is chained as the cause.
        """
        try:
            logical_cpus = os.cpu_count()
            if not isinstance(logical_cpus, int) or logical_cpus < 1:
                raise OSError("Logical CPU count is unavailable")
            load_1, load_5, load_15 = os.getloadavg()
        except (OSError, AttributeError, ValueError) as error:
            raise CpuUsageError(f"Cannot read CPU load: {error}") from error
        return CpuUsageRecord(logical_cpus, load_1, load_5, load_15)

    # Private because callers use get_load, which routes here on Linux.
    @staticmethod
    def _get_load_linux() -> CpuUsageRecord:
        """Read scheduler-allowed CPU count and load averages on Linux.

        The count comes from the scheduler affinity mask, so it reflects the
        CPUs a container or cgroup allows this process to use.

        Returns:
            CpuUsageRecord: The CPU count and the 1, 5, and 15 minute load averages.

        Raises:
            CpuUsageError: If the system does not report the affinity mask
                or the load averages. The original OSError is chained.
        """
        try:
            cpus = len(os.sched_getaffinity(0))
            load_1, load_5, load_15 = os.getloadavg()
        except OSError as error:
            raise CpuUsageError(f"Cannot read CPU load: {error}") from error
        return CpuUsageRecord(cpus, load_1, load_5, load_15)


def main() -> int:
    """Print the disk, memory, and CPU records and return the exit status.

    Args:
        Takes no arguments.

    Returns:
        0 after printing all three records, or 1 after writing the
        reason to standard error when any of them cannot be read.

    Raises:
        Nothing. It catches DiskUsageError, MemoryUsageError, CpuUsageError, and UnsupportedPlatformError.
    """
    try:
        disk = DiskUsage.get_bytes()
        memory = MemoryUsage.get_bytes()
        cpu = CpuUsage.get_load()
    except (
        DiskUsageError,
        MemoryUsageError,
        CpuUsageError,
        UnsupportedPlatformError,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    print(disk)
    print(memory)
    print(cpu)
    return 0


if __name__ == "__main__":
    sys.exit(main())
