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


@pytest.fixture
def mem_model() -> cp.goto_modelt:
    """tests/c/mem.c with CBMC's pointer checks and C library (malloc, free)."""
    model = cp.initialize_goto_model([str(C_DIR / "mem.c")], {"function": "unbox"})
    cp.goto_check_c({"pointer-check": True, "bounds-check": True}, model)
    cp.link_to_library(model)
    return model
