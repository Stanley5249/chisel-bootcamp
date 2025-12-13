import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch


def get_jupyter_data_dir_from_command() -> Path | None:
    """Try to get jupyter data dir from command. Returns None on failure."""
    try:
        output = subprocess.check_output(["jupyter", "--data-dir"], text=True)
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    return Path(output.strip())


def get_jupyter_data_dir_fallback() -> Path:
    """Platform-specific fallback for jupyter data directory."""
    if sys.platform == "win32":
        app_data = os.environ.get("APPDATA")
        base = Path(app_data) if app_data else Path.home() / "AppData" / "Roaming"
        return base / "jupyter"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Jupyter"
    return Path.home() / ".local" / "share" / "jupyter"


def get_jupyter_data_dir() -> Path:
    return get_jupyter_data_dir_from_command() or get_jupyter_data_dir_fallback()


def patch_kernel_spec(kernel_json_path: Path) -> bool:
    """
    Patches the kernel.json file to prepend 'pixi run' to the argv.
    Returns True if patched, False if no change needed.
    Raises: json.JSONDecodeError, KeyError, OSError
    """
    spec: dict[str, Any] = json.loads(kernel_json_path.read_text())

    # Prepend pixi run to the existing argv
    spec["argv"][:0] = ["pixi", "run"]
    kernel_json_path.write_text(json.dumps(spec, indent=2))
    return True


def main() -> None:
    kernel_json_path = get_jupyter_data_dir() / "kernels" / "scala" / "kernel.json"

    if not kernel_json_path.exists():
        print(f"Error: Kernel spec not found at {kernel_json_path}")
        subprocess.run(["jupyter", "kernelspec", "list"])
        sys.exit(1)

    try:
        patched = patch_kernel_spec(kernel_json_path)
    except (json.JSONDecodeError, KeyError, OSError) as e:
        print(f"Error patching {kernel_json_path}: {e}")
        sys.exit(1)

    if patched:
        print("Kernel spec updated: argv prepended with ['pixi', 'run']")
    else:
        print("Kernel spec already up to date.")


class TestKernelPatch(unittest.TestCase):
    @patch("subprocess.check_output")
    def test_get_jupyter_data_dir_success(self, mock_check_output: MagicMock) -> None:
        mock_check_output.return_value = "/tmp/jupyter_data\n"
        self.assertEqual(get_jupyter_data_dir(), Path("/tmp/jupyter_data"))

    @patch("subprocess.check_output")
    def test_get_jupyter_data_dir_fallback(self, mock_check_output: MagicMock) -> None:
        mock_check_output.side_effect = FileNotFoundError
        result = get_jupyter_data_dir()
        self.assertIsInstance(result, Path)
        self.assertTrue(str(result).endswith("jupyter"))

    def test_patch_kernel_spec_updates(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "kernel.json"
            p.write_text(
                json.dumps(
                    {
                        "argv": ["java", "-jar", "kernel.jar"],
                        "display_name": "Scala",
                        "language": "scala",
                    }
                )
            )

            self.assertTrue(patch_kernel_spec(p))
            self.assertEqual(
                json.loads(p.read_text())["argv"],
                ["pixi", "run", "java", "-jar", "kernel.jar"],
            )


if __name__ == "__main__":
    main()
