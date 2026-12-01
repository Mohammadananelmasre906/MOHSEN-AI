from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str]) -> None:
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    run([sys.executable, "-m", "build", "--sdist", "--wheel"])
    wheels = sorted((ROOT / "dist").glob("*.whl"))
    if len(wheels) != 1:
        raise RuntimeError(f"expected exactly one wheel, found {len(wheels)}")

    with tempfile.TemporaryDirectory(prefix="mohsen-wheel-install-") as temp_dir:
        environment = Path(temp_dir) / "venv"
        venv.EnvBuilder(with_pip=True).create(environment)
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        wheel_requirement = f"{wheels[0].resolve()}[core,admin]"
        run([str(python), "-m", "pip", "install", wheel_requirement])
        run([str(python), "-m", "pip", "check"])

        modules = ["mohsen_core.main", "mohsen_admin.main"]
        optional_modules = {
            "mohsen_core.modeling.tokenizer": ROOT
            / "apps"
            / "mohsen-core"
            / "mohsen_core"
            / "modeling"
            / "tokenizer.py",
            "mohsen_core.training.data": ROOT
            / "apps"
            / "mohsen-core"
            / "mohsen_core"
            / "training"
            / "data.py",
        }
        modules.extend(name for name, path in optional_modules.items() if path.is_file())
        code = "; ".join(f"import {module}" for module in modules)
        run([str(python), "-c", code])

    print("Source distribution and wheel built; clean venv installed Core/Admin and imports passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
