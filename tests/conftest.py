import tomllib
from pathlib import Path

import pytest

_ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def pyproject():
    return tomllib.loads((_ROOT / "pyproject.toml").read_text())
