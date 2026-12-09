"""cbmcpy: thin nanobind bindings to CBMC's goto programs.

Names follow CBMC's C++ API (``goto_modelt``, ``goto_programt``, ``exprt``,
``to_symbol_expr``, ``ID_plus``, ...), so CBMC's own documentation applies.
"""

from pathlib import Path as _Path
from sys import platform as _platform

from . import _cbmcpy
from ._cbmcpy import *
from ._cbmcpy import CProverError, InvariantFailed  # noqa: F401

# Editable installs can load this file from source and the extension from the wheel.
cbmc_path = str(
    _Path(_cbmcpy.__file__).with_name("cbmc.exe" if _platform == "win32" else "cbmc")
)
