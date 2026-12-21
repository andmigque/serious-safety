"""Print the disk usage of the current directory's filesystem, the memory usage, and the CPU load."""

import os
import sys
from dataclasses import dataclass
from shutil import disk_usage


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
    """Memory usage in bytes, as the Linux kernel reports it in /proc/meminfo.

    >>> MemoryUsageRecord(total=200, available=50)
    MemoryUsageRecord(total=200, available=50)
    """

    total: int
    available: int


@dataclass(frozen=True)
class CpuUsageRecord:
    """CPU load averages, with the number of CPUs this process may run on.

    Each load is the average number of processes running or waiting to run
    over the last 1, 5, and 15 minutes. A load equal to cpus means every
    usable CPU stayed busy.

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
    """Raised when the memory usage cannot be read from /proc/meminfo."""


class CpuUsageError(Exception):
    """Raised when the CPU count or load averages cannot be read."""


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
            # "from error" chains the original exception as __cause__, so the
            # traceback shows the OS error first, then this message.
            raise DiskUsageError(f"Cannot read disk usage: {error}") from error
        return DiskUsageRecord(usage.total, usage.used, usage.free)


class MemoryUsage:
    """Read the system memory usage from the Linux kernel."""

    @staticmethod
    def get_bytes() -> MemoryUsageRecord:
        """Return the total and available bytes of system memory.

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
    """Read the CPU load of the system."""

    @staticmethod
    def get_load() -> CpuUsageRecord:
        """Return the usable CPU count and the 1, 5, and 15 minute load averages.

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
