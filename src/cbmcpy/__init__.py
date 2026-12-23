"""cbmcpy: thin nanobind bindings to CBMC, JBMC, and EBMC.

Names follow CBMC's C++ API (``goto_modelt``, ``goto_programt``, ``exprt``,
``to_symbol_expr``, ``ID_plus``, ...), so CBMC's own documentation applies.
"""

from pathlib import Path as _Path
from sys import platform as _platform

from . import _cbmcpy
from ._cbmcpy import *
from ._cbmcpy import CProverError, InvariantFailed  # noqa: F401

# Editable installs can load this file from source and the extension from the wheel.
_extension_path = _Path(_cbmcpy.__file__)
_exe_suffix = ".exe" if _platform == "win32" else ""
cbmc_path = str(_extension_path.with_name(f"cbmc{_exe_suffix}"))
ebmc_path = str(_extension_path.with_name(f"ebmc{_exe_suffix}"))
jbmc_path = str(_extension_path.with_name(f"jbmc{_exe_suffix}"))
