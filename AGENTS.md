# Working on cbmcpy

nanobind bindings to CBMC (pinned: cbmc-6.11.0, see `CMakeLists.txt`). Import
name `cbmcpy`, PyPI name `kdrag-cbmc`.

## Principles

- Thin wrappers that keep CBMC's C++ names and argument order (minus the
  message handler). Don't invent abstractions that CBMC doesn't have.
- Derive instead of writing by hand: `ID_*` from `util/irep_ids.def`, type
  casters for `irep_idt`/`mp_integer`, generated `.pyi`. New typed views are one
  `bind_expr<T>` / `bind_type<T>` line in `src/bindings/irep.cpp`.
- Don't bind APIs CBMC marks deprecated (e.g. `exprt::is_true`, use `== True`;
  `symbol_exprt::get_identifier`, use `identifier()`).
- z3 code belongs in tests only (`tests/goto_z3.py`), not in the package.

## Build and test

CBMC sources live in `build/<tag>/_deps/cbmc-src` after a build. Builds are
memory hungry; cap them.

```bash
# fast dev loop: plain CMake build + a scratch package dir on PYTHONPATH
cmake -S . -B build/dev -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DPython_EXECUTABLE=$PWD/.venv/bin/python -DSKBUILD_SABI_COMPONENT=Development.SABIModule
systemd-run --user --scope -q -p MemoryMax=16G cmake --build build/dev -j 8
# (link src/cbmcpy/__init__.py and build/dev/_cbmcpy.abi3.so into some dir/cbmcpy/)

# the real install path, as CI does it
uv sync --no-editable && uv run --no-sync pytest -q
uvx ruff check && uvx ruff format --check && uvx ty check --python .venv
```

ALWAYS run the tests, ruff and ty. The build regenerates
`src/cbmcpy/_cbmcpy.pyi`; commit it (CI fails if it is stale). Never edit it by hand.

## Gotchas

- `initialize_goto_model(files, {"function": f})`: CBMC's C entry-point
  generator reads the global `config.main`, not the option; the binding sets
  both, as the cbmc CLI does.
- `link_to_library` and `goto_inline` only reach functions called from the
  entry point (`__CPROVER__start`), which needs `main` or `"function"`.
- Overloaded C++ members (`irept::id`, `symbol_exprt::identifier`,
  `source_locationt::as_string`) need lambdas, not member pointers.
- `cbmc_invariants_should_throw = true` is set at import; invariant failures
  become `InvariantFailed`. CBMC also throws `const char *`, `std::string` and
  `int`; all are translated in `module.cpp`.
- Return expressions/types by value (copies); return symbols, functions,
  programs and instructions by `reference_internal` (typed pointers/refs, not
  `nb::object`, so the generated stub is precise).
- CBMC's CMake adds `-Werror` inside its own directory only; `-fPIC` comes from
  `CMAKE_POSITION_INDEPENDENT_CODE`.

## Planned: EBMC

hw-cbmc (EBMC) can join the same extension module (one CBMC copy per process):
pin hw-cbmc's CBMC submodule, compile CBMC with
`-DLOCAL_IREP_IDS=<hw_cbmc_irep_ids.h>`, build hw-cbmc's Makefile-only
directories via a CMake shim, and bind `transition_systemt`.
