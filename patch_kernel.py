import json
import os
import shutil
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


def get_java_path_from_pixi() -> str | None:
    """Try to get java path from pixi. Returns None on failure."""
    try:
        output = subprocess.check_output(["pixi", "run", "which", "java"], text=True)
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    return output.strip() or None


def get_java_path() -> str | None:
    return get_java_path_from_pixi() or shutil.which("java")


def patch_kernel_spec(kernel_json_path: Path, java_path: str) -> bool:
    """
    Patches the kernel.json file to use the specified java path.
    Returns True if patched, False if no change needed.
    Raises: json.JSONDecodeError, KeyError, OSError
    """
    spec: dict[str, Any] = json.loads(kernel_json_path.read_text())

    if spec["argv"][0] == java_path:
        return False

    spec["argv"][0] = java_path
    kernel_json_path.write_text(json.dumps(spec, indent=2))
    return True


def main() -> None:
    kernel_json_path = get_jupyter_data_dir() / "kernels" / "scala" / "kernel.json"

    if not kernel_json_path.exists():
        print(f"Error: Kernel spec not found at {kernel_json_path}")
        subprocess.run(["jupyter", "kernelspec", "list"])
        sys.exit(1)

    java_path = get_java_path()
    if not java_path:
        print("Error: Could not determine java path")
        sys.exit(1)

    try:
        patched = patch_kernel_spec(kernel_json_path, java_path)
    except (json.JSONDecodeError, KeyError, OSError) as e:
        print(f"Error patching {kernel_json_path}: {e}")
        sys.exit(1)

    if patched:
        print(f"Kernel spec updated: argv[0] -> {java_path}")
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

    @patch("subprocess.check_output")
    def test_get_java_path_success(self, mock_check_output: MagicMock) -> None:
        mock_check_output.return_value = "/usr/bin/java\n"
        self.assertEqual(get_java_path(), "/usr/bin/java")

    @patch("shutil.which")
    @patch("subprocess.check_output")
    def test_get_java_path_fallback(
        self, mock_check_output: MagicMock, mock_which: MagicMock
    ) -> None:
        mock_check_output.side_effect = FileNotFoundError
        mock_which.return_value = "/fallback/java"
        self.assertEqual(get_java_path(), "/fallback/java")

    def test_patch_kernel_spec_updates(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "kernel.json"
            p.write_text(
                json.dumps(
                    {
                        "argv": ["old_java", "-jar", "kernel.jar"],
                        "display_name": "Scala",
                        "language": "scala",
                    }
                )
            )

            self.assertTrue(patch_kernel_spec(p, "/new/java"))
            self.assertEqual(json.loads(p.read_text())["argv"][0], "/new/java")

    def test_patch_kernel_spec_no_change(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "kernel.json"
            p.write_text(json.dumps({"argv": ["/same/java"]}))

            self.assertFalse(patch_kernel_spec(p, "/same/java"))


if __name__ == "__main__":
    main()
