# cbmcpy

Python bindings to [CBMC](https://github.com/diffblue/cbmc)'s goto programs,
built with [nanobind](https://github.com/wjakob/nanobind). The distribution
name is `kdrag-cbmc`; the import name is `cbmcpy`.

The wheel includes the CBMC 6.11.0 executable. Use `cbmc_path` to run it.

```python
import subprocess
from cbmcpy import cbmc_path

subprocess.run([cbmc_path, "--version"], check=True)
```

The bindings are thin. Classes and functions keep their CBMC C++ names
(`goto_modelt`, `goto_programt`, `instructiont`, `exprt`, `to_symbol_expr`,
`ID_plus`, ...), so CBMC's own documentation applies. Wherever possible the
Python side is derived mechanically rather than written by hand:

- the ~940 `ID_*` constants come from CBMC's `irep_ids.def`;
- `irep_idt` converts to and from `str`, and `mp_integer` to and from `int`, everywhere;
- the type stub `_cbmcpy.pyi` is generated from the compiled module.

[`tutorial.ipynb`](tutorial.ipynb) walks from a C file to a z3 proof.

The intended use is reading C programs into z3py, for example for manual
proofs in [knuckledragger](https://github.com/philzook58/knuckledragger). The
package itself contains no z3 code. `tests/goto_z3.py` is a small test-only
interpreter showing the API is enough for that. It covers integers, structs,
arrays and CBMC's own pointer model:
- pointers are object/offset bitvectors, and memory is a byte array;
- malloc and free run CBMC's C library models;
- the pointer checks are the ones `goto_check_c` adds.

See `tests/test_z3_memory.py` for proofs about `swap`, a copy loop and
malloc/free, and for the counterexamples it finds for use-after-free and dangling
pointers.

```python
import cbmcpy as cp

model = cp.initialize_goto_model(["sumn.c"], {"function": "sumn"})  # compiles in-process
prog = model.goto_functions.function_map["sumn"].body

for ins in prog.instructions:
    if ins.is_assign():
        print(ins.assign_lhs(), ":=", ins.assign_rhs())
    elif ins.is_goto():
        print("if", ins.condition(), "goto", [t.location_number for t in ins.targets])

rhs = prog.instructions[1].assign_rhs()
rhs.id() == cp.ID_constant                      # True
cp.numeric_cast(rhs)                            # 0, a Python int
cp.from_expr(cp.namespacet(model.symbol_table), "sumn", rhs)  # C syntax
```

## What's there

- **Loading and saving.**
  - `initialize_goto_model(files, options)` compiles C in-process, like `cbmc file.c`. It uses the system C preprocessor.
  - `read_goto_binary` / `write_goto_binary` handle `.gb` files. The bundled CBMC is 6.11.0, so binaries from a matching `goto-cc` load.
  - `config_set([...])` takes `-D`, `-I`, `--32`, ... like the command line.
- **IR.** `irept`, `exprt`, `typet` and `source_locationt` have generic accessors (`id()`, `get_sub()`, `get_named_sub()`, `get()`, `operands()`, `type()`), so every node is reachable.
  - Typed views come with checked casts: `to_symbol_expr`, `to_constant_expr`, `to_array_type`, ...
  - `bvrep2integer` and `from_integer` handle constant values.
  - CBMC-style comparisons work: `expr == True`, `expr == 0`.
- **Goto programs.** Symbol tables, `namespacet`, functions and instructions.
  - Instructions have `targets`, `get_successors`, `is_target`, `incoming_edges` and the typed accessors (`assign_lhs()`, `condition()`, `call_arguments()`, ...).
  - Instructions compare and hash by identity, so they work as dict keys for CFGs.
- **Analyses.**
  - `natural_loops(program)` maps each loop head to the instructions of its loop.
  - `find_symbols` / `find_symbol_identifiers` list the symbols in an expression.
  - CBMC's layout: `pointer_offset_bits`, `pointer_offset_size`, `member_offset_bits`, `member_offset`, `size_of_expr`.
- **Passes** (mutate the model in place): `remove_returns`, `remove_function_pointers`, `goto_inline`, `goto_partial_inline`, `remove_skip`, `goto_check_c` (undefined-behaviour assertions) and `link_to_library`.
- **Errors.**
  - CBMC errors raise `cbmcpy.CProverError`, with CBMC's error messages attached.
  - Failed invariants raise `cbmcpy.InvariantFailed` instead of aborting the interpreter.
  - `set_message_callback` / `set_verbosity` route CBMC's messages.

Semantics worth knowing:
- Expressions and types are copies. CBMC ireps are copy-on-write, so copying is cheap, and changing a copy never changes the model.
- Symbols, functions, programs and instructions are references that keep their model alive.
- Passes may free instructions, so instructions read before a pass are stale: using one raises `RuntimeError`. Read them again from the program.
- CBMC's state (`config`, the string table) is global to the process, and none of it is thread-safe.

## Building from source

You need a C++17 compiler, CMake ≥ 3.24, flex and bison. The build downloads
the CBMC 6.11.0 sources and compiles the bindings and executable. This takes a
few minutes and a few GB of RAM.

```bash
uv sync --no-editable          # build + install into .venv
uv run --no-sync pytest -q
```

To work against a local CBMC checkout, pass
`-C cmake.define.FETCHCONTENT_SOURCE_DIR_CBMC=/path/to/cbmc`.

Wheels (`cp312-abi3`, Linux x86_64/aarch64, macOS arm64) are built by
`.github/workflows/wheels.yml` with cibuildwheel.

## Related

- [diffblue/hw-cbmc#1848](https://github.com/diffblue/hw-cbmc/pull/1848): RFC for `pyebmc`, whose `pyebmc.cprover` IR layer is meant to become a standalone package.
- [diffblue/cbmc#5484](https://github.com/diffblue/cbmc/issues/5484): irep specs and Python bindings.
- An earlier JSON-based version of this repository is on the `json-legacy` branch.

## License

cbmcpy is BSD-3-Clause licensed; see [LICENSE](LICENSE). The wheel bundles CBMC, whose license is shipped as `cbmcpy/CBMC-LICENSE`.
