from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    extras = project["project"]["optional-dependencies"]
    requirements = sorted(
        set(extras.get("core", []))
        | set(extras.get("admin", []))
    )
    if not requirements:
        raise RuntimeError("Runtime dependencies were not found in pyproject.toml")

    with tempfile.TemporaryDirectory(prefix="mohsen-dependency-audit-") as temp_dir:
        requirement_file = Path(temp_dir) / "runtime-requirements.txt"
        requirement_file.write_text("\n".join(requirements) + "\n", encoding="utf-8")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip_audit",
                "--strict",
                "-r",
                str(requirement_file),
                "--extra-index-url",
                "https://download.pytorch.org/whl/cpu",
            ],
            cwd=ROOT,
            check=True,
        )

    print(
        "Dependency audit passed for Core/Admin runtime extras declared in pyproject.toml. "
        "The CPU-only PyTorch build uses a local version suffix and is excluded from the PyPI-based audit."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
