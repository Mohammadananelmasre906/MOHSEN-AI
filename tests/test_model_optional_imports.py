import subprocess
import sys
from pathlib import Path


def test_tokenizer_and_dataset_readers_do_not_require_torch():
    core_path = Path(__file__).parents[1] / "apps" / "mohsen-core"
    script = (
        "import sys; "
        f"sys.path.insert(0, {str(core_path)!r}); "
        "import mohsen_core.modeling.tokenizer; "
        "import mohsen_core.training.data"
    )
    completed = subprocess.run(
        [sys.executable, "-S", "-c", script],
        capture_output=True, text=True, check=False,
    )
    assert completed.returncode == 0, completed.stderr
