"""Dependency-light hardware inspection and conservative model sizing."""

from __future__ import annotations

import os
import sys
from typing import Any


def _available_memory_bytes() -> int | None:
    if sys.platform.startswith("linux") or sys.platform == "darwin":
        try:
            pages = os.sysconf("SC_AVPHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                return int(pages * page_size)
        except (AttributeError, OSError, ValueError):
            return None
    if sys.platform == "win32":  # pragma: no cover
        try:
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MemoryStatus()
            status.dwLength = ctypes.sizeof(status)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            return int(status.ullAvailPhys)
        except (AttributeError, OSError):
            return None
    return None


def _torch_available() -> bool:
    try:
        import torch  # noqa: F401
        return True
    except ImportError:
        return False


def inspect_compute() -> dict[str, Any]:
    """Return conservative CPU/RAM guidance without requiring PyTorch."""
    memory = _available_memory_bytes()
    low_memory = memory is not None and memory < 8 * 1024**3
    return {
        "cpu_count": os.cpu_count() or 1,
        "available_memory_bytes": memory,
        "torch_available": _torch_available(),
        "recommended_profile": "low_memory_cpu" if low_memory else "small_cpu_or_gpu",
        "recommended_model": {
            "d_model": 32 if low_memory else 64,
            "n_heads": 2 if low_memory else 4,
            "n_layers": 1 if low_memory else 2,
            "max_seq_len": 64 if low_memory else 128,
            "batch_size": 1 if low_memory else 2,
            "sequence_length": 32 if low_memory else 64,
        },
        "note": "This profile is for smoke tests and experiments, not useful-scale pretraining.",
    }
