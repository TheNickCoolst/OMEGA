"""Shared fixtures for PROJECT OMEGA tests."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.init_memory import initialize_memory  # noqa: E402


def make_repo(tmp_path: Path) -> Path:
    """Create a minimal trusted copy of the repository for isolated tests."""
    for rel in ("config", "datasets", ".github", "dashboard"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    (tmp_path / "models").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "models" / "registry.json", tmp_path / "models" / "registry.json")
    for rel in ("reports", "theories", "failures", "hypotheses", "prompts", "prompts/generated", "memory", "proofs/lean"):
        (tmp_path / rel).mkdir(parents=True, exist_ok=True)
    initialize_memory(tmp_path)
    return tmp_path


@pytest.fixture
def fresh_repo(tmp_path: Path) -> Path:
    return make_repo(tmp_path)


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return ROOT
