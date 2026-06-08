import shutil
import subprocess


def ensure_installed() -> None:
    if shutil.which("ndlocr-lite") is not None:
        return
    result = subprocess.run(
        ["uv", "tool", "install", "git+https://github.com/ndl-lab/ndlocr-lite"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Failed to install ndlocr-lite:\n{result.stderr}")
