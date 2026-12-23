# Working on cbmcpy

nanobind bindings to CBMC, JBMC, and EBMC (pinned: EBMC 6.4 and CBMC/JBMC
6.11.0, see `CMakeLists.txt`). Import name `cbmcpy`, PyPI name `kdrag-cbmc`.

## Principles

- Thin wrappers that keep CBMC's C++ names and argument order (minus the
  message handler). Don't invent abstractions that CBMC doesn't have.
- Derive instead of writing by hand: `ID_*` from `util/irep_ids.def`, type
  casters for `irep_idt`/`mp_integer`, generated `.pyi`. New typed views are one
  `bind_expr<T>` / `bind_type<T>` line in `src/bindings/irep.cpp`.
- Don't bind APIs CBMC marks deprecated (e.g. `exprt::is_true`, use `== True`;
  `symbol_exprt::get_identifier`, use `identifier()`).
- z3 code belongs in tests only (`tests/goto_z3.py`), not in the package.

## Reading the bindings

About 900 lines of C++ in `src/bindings/`. Most of it is one pattern repeated:
`.def("python_name", <C++ function or lambda>)` registers a method; nanobind
converts arguments and results.

| file | what's in it |
|---|---|
| `common.h` | the two automatic conversions (`irep_idt`↔`str`, `mp_integer`↔`int`), the message handler, `run_cbmc`, `to_options` |
| `module.cpp` | module init: CBMC globals, exception translation, `config_set`, messages |
| `irep.cpp` | `irept`/`exprt`/`typet`, the generated `ID_*` constants, typed views (`to_*`), arithmetic helpers |
| `goto.cpp` | symbols, `namespacet`, layout and `find_symbols`, instructions (as checked handles), programs, `natural_loops`, functions, models; load/compile/save |
| `passes.cpp` | one `m.def` per CBMC pass; `code_contractst` (goto-instrument contracts without dynamic frames, linked from `goto-instrument-lib`) |
| `ebmc.cpp` | Verilog elaboration and `transition_systemt` |
| `jbmc.cpp` | Java bytecode loader (`lazy_goto_modelt`), `class_hierarchyt`, and Java lowering passes |

The nanobind idioms that recur:

- **Value vs reference.** A lambda returning `exprt`/`typet` *by value* gives
  Python a copy (cheap: ireps are refcounted). Returning `T &` / `T *` with
  `internal` (`rv_policy::reference_internal`) gives a view into the model that
  keeps its parent Python object alive. Rule: IR → copies; symbols, functions,
  programs → references.
- **Instructions** are `instruction_reft` handles (pointer + pass generation +
  owning program). `on(f)` adapts any `f(const instructiont &)` to a handle and
  checks that no pass ran since the handle was made. Every pass calls
  `invalidate_instructions()`.
- **Lambdas instead of member pointers** when the C++ member is overloaded or
  returns a reference we want copied: `[](const exprt &e) { return e.type(); }`.
- **`nb::sig`** only where the generated stub would otherwise be wrong
  (`__eq__(self, other: object)`, `list[instructiont]` built from handles).

### Adding a binding (worked example)

To expose `plus_exprt` (CBMC: `util/std_expr.h`, `to_plus_expr`), add one line
to `irep.cpp` next to the other `bind_expr` calls:

```cpp
bind_expr<plus_exprt>(m, "plus_exprt", "to_plus_expr");
```

That registers the Python class and a `to_plus_expr(e)` that raises
`TypeError` unless CBMC's `can_cast_expr<plus_exprt>` accepts `e`. Add methods
with `.def(...)` as needed. A new pass is one `m.def` in `passes.cpp` that
calls `invalidate_instructions()` then `run_cbmc([&] { the_pass(...); })`.
Rebuild; the stub picks it up; commit the stub; add a test.

## Build and test

CBMC sources live in `build/<tag>/_deps/cbmc-src` after a build. Builds are
memory hungry; cap them.

```bash
# fast dev loop: plain CMake build + a scratch package dir on PYTHONPATH
cmake -S . -B build/dev -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DPython_EXECUTABLE=$PWD/.venv/bin/python -DSKBUILD_SABI_COMPONENT=Development.SABIModule
systemd-run --user --scope -q -p MemoryMax=16G cmake --build build/dev -j 8
# (link src/cbmcpy/__init__.py, build/dev/_cbmcpy.abi3.so, and build/dev/bin/cbmc
# into some dir/cbmcpy/)

# the real install path, as CI does it
uv sync --no-editable && uv run --no-sync pytest -q
uvx ruff check && uvx ruff format --check && uvx ty check --python .venv
```

ALWAYS run the tests, ruff and ty. `tests/test_tutorial.py` executes
`tutorial.ipynb`; re-run and save the notebook when output changes. The build regenerates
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
- Return expressions/types by value (copies); return symbols, functions and
  programs by `reference_internal` (typed pointers/refs, not `nb::object`, so
  the generated stub is precise). Instructions go through `instruction_reft`.
- nanobind reuses the Python wrapper for a C++ address it has seen, even after
  the object behind it was freed; that is why instructions are handles rather
  than plain references.
- CBMC's CMake adds `-Werror` inside its own directory only; `-fPIC` comes from
  `CMAKE_POSITION_INDEPENDENT_CODE`.

## EBMC and JBMC

- **EBMC:** `cmake/ebmc.cmake` builds hw-cbmc's Verilog front end and CLI on
  the shared CBMC IR (`-DLOCAL_IREP_IDS=<hw_cbmc_irep_ids.h>`). Update the
  EBMC and CBMC pins together.
- **JBMC:** `cmake/jbmc.cmake` builds JBMC's pure-C++ libraries (`miniz`,
  `java_bytecode`, `jbmc-lib`) and the `jbmc` CLI directly from
  `${cbmc_SOURCE_DIR}/jbmc/src` so wheel builds do not require Maven or a JDK.
  Java test fixtures in `tests/java/` include precompiled Java 8 `.class` /
  `.jar` files so `pytest` runs in containers without `javac`.
