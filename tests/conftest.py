from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

AS_OF = date(2026, 12, 23)


@pytest.fixture
def repo_root() -> Path:
    return ROOT


@pytest.fixture
def data_dir(repo_root: Path) -> Path:
    return repo_root / "data"


@pytest.fixture
def as_of() -> date:
    return AS_OF
