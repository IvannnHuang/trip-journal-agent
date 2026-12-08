# ADDED [PROMPT #50]: U6 machine description without personal details (BR-R4, BR-R5, N-5, N-6).
"""OS, CPU, cores and memory of the laptop, and the app commit. Never a host or user name."""

from __future__ import annotations

import os
import platform
import re
import subprocess
from pathlib import Path

from pydantic import BaseModel, ConfigDict

UNKNOWN = "unknown"
_TIMEOUT_S = 3.0


class MachineInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    os: str
    cpu: str
    cores: int | None
    memory_gb: float | None

    def label(self) -> str:
        memory = f"{self.memory_gb:g} GB" if self.memory_gb is not None else "memory unknown"
        cores = f"{self.cores} cores" if self.cores is not None else "cores unknown"
        return f"{self.os} · {self.cpu} · {cores} · {memory}"


def _run(args: list[str]) -> str | None:
    try:
        done = subprocess.run(  # noqa: S603 - fixed read-only system queries
            args, capture_output=True, text=True, timeout=_TIMEOUT_S, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else None


def _gb(value_bytes: int) -> float:
    return round(value_bytes / 1024**3)


def _os_name() -> str:
    system = platform.system() or UNKNOWN
    if system == "Darwin":
        version = platform.mac_ver()[0]
        return f"macOS {version}" if version else "macOS"
    if system == "Windows":
        return f"Windows {platform.release()}".strip()
    return f"{system} {platform.release()}".strip()


def _mac() -> tuple[str | None, float | None]:
    cpu = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
    memory = _run(["sysctl", "-n", "hw.memsize"])
    return cpu, _gb(int(memory)) if memory and memory.isdigit() else None


def _linux() -> tuple[str | None, float | None]:
    cpu = memory = None
    try:
        info = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
        found = re.search(r"^model name\s*:\s*(.+)$", info, re.MULTILINE)
        cpu = found.group(1).strip() if found else None
        meminfo = Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace")
        total = re.search(r"^MemTotal:\s*(\d+)\s*kB", meminfo, re.MULTILINE)
        memory = _gb(int(total.group(1)) * 1024) if total else None
    except OSError:
        pass
    return cpu, memory


def _windows() -> tuple[str | None, float | None]:
    cpu = platform.processor() or None
    memory = None
    raw = _run(["wmic", "ComputerSystem", "get", "TotalPhysicalMemory", "/value"])
    if raw:
        found = re.search(r"TotalPhysicalMemory=(\d+)", raw)
        memory = _gb(int(found.group(1))) if found else None
    return cpu, memory


def describe_machine() -> MachineInfo:
    """N-5: standard library plus one read-only query per OS; any failure gives unknown."""
    system = platform.system()
    if system == "Darwin":
        cpu, memory = _mac()
    elif system == "Linux":
        cpu, memory = _linux()
    elif system == "Windows":
        cpu, memory = _windows()
    else:
        cpu, memory = None, None
    return MachineInfo(
        os=_os_name(),
        cpu=cpu or platform.machine() or UNKNOWN,
        cores=os.cpu_count(),
        memory_gb=memory,
    )


def app_commit(root: Path) -> str:
    """N-6: short git hash of the checked-out code, or unknown."""
    return _run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"]) or UNKNOWN
