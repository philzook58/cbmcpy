from pathlib import Path

import pytest

import cbmcpy as cp

C_DIR = Path(__file__).parent / "c"


@pytest.fixture(scope="session")
def c_dir() -> Path:
    return C_DIR


@pytest.fixture
def scalar_model() -> cp.goto_modelt:
    return cp.initialize_goto_model([str(C_DIR / "scalar.c")])
