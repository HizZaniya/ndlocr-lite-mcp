import subprocess

import pytest

from ndlocr_lite_mcp.setup import ensure_installed


def test_does_nothing_when_already_installed(mocker):
    mocker.patch("shutil.which", return_value="/usr/bin/ndlocr-lite")
    mock_run = mocker.patch("subprocess.run")

    ensure_installed()

    mock_run.assert_not_called()


def test_installs_via_uv_when_missing(mocker):
    mocker.patch("shutil.which", return_value=None)
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")

    ensure_installed()

    mock_run.assert_called_once_with(
        ["uv", "tool", "install", "git+https://github.com/ndl-lab/ndlocr-lite"],
        capture_output=True,
        text=True,
    )


def test_raises_on_install_failure(mocker):
    mocker.patch("shutil.which", return_value=None)
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=1, stdout="", stderr="error details"
    )

    with pytest.raises(RuntimeError, match="Failed to install ndlocr-lite"):
        ensure_installed()
