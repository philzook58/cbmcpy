import shutil
import subprocess

import pytest

import cbmcpy as cp


def bodies(model: cp.goto_modelt) -> dict[str, list[str]]:
    return {
        name: [str(i) for i in f.body.instructions]
        for name, f in model.goto_functions.function_map.items()
    }


def test_initialize_goto_model(c_dir):
    model = cp.initialize_goto_model([str(c_dir / "arith.c")])
    fm = model.goto_functions.function_map
    assert {"main", "add", cp.goto_functionst.entry_point()} <= set(fm)
    assert fm["add"].parameter_identifiers == ["add::a", "add::b"]
    assert "add" in model.symbol_table
    assert model.symbol_table["add"].is_function()
    model.validate()


def test_entry_point_option(c_dir):
    model = cp.initialize_goto_model([str(c_dir / "sumn.c")], {"function": "sumn"})
    start = model.goto_functions.function_map[cp.goto_functionst.entry_point()]
    calls = [i for i in start.body.instructions if i.is_function_call()]
    names = [cp.to_symbol_expr(i.call_function()).identifier() for i in calls]
    assert "sumn" in names


def test_write_read_roundtrip(c_dir, tmp_path):
    model = cp.initialize_goto_model([str(c_dir / "sumn.c")], {"function": "sumn"})
    path = tmp_path / "sumn.gb"
    cp.write_goto_binary(str(path), model)
    assert cp.is_goto_binary(str(path))
    again = cp.read_goto_binary(str(path))
    assert bodies(again) == bodies(model)
    assert set(again.symbol_table) == set(model.symbol_table)


def test_bundled_cbmc_reads_goto_binary(c_dir, tmp_path):
    model = cp.initialize_goto_model([str(c_dir / "assertions.c")])
    path = tmp_path / "assertions.gb"
    cp.write_goto_binary(str(path), model)

    result = subprocess.run(
        [cp.cbmc_path, str(path)], check=False, capture_output=True, text=True
    )
    assert result.returncode == 10, result.stdout + result.stderr
    assert "expected failure: last element is 3: FAILURE" in result.stdout


@pytest.mark.skipif(shutil.which("goto-cc") is None, reason="needs system goto-cc")
def test_read_system_goto_cc(c_dir, tmp_path):
    gb = tmp_path / "arith.gb"
    subprocess.run(["goto-cc", str(c_dir / "arith.c"), "-o", str(gb)], check=True)
    model = cp.read_goto_binary(str(gb))
    assert "add" in model.goto_functions.function_map


def test_compile_error_raises_with_messages(tmp_path):
    bad = tmp_path / "bad.c"
    bad.write_text("int f(int x) { return y; }\n")
    cp.set_message_callback(lambda level, text: None)
    try:
        with pytest.raises(cp.CProverError, match="failed to find symbol 'y'"):
            cp.initialize_goto_model([str(bad)], {"function": "f"})
    finally:
        cp.set_message_callback(None)


def test_missing_file():
    with pytest.raises(cp.CProverError):
        cp.initialize_goto_model(["/nonexistent/file.c"])
    with pytest.raises(cp.CProverError):
        cp.read_goto_binary("/nonexistent/file.gb")


def test_message_callback(tmp_path):
    src = tmp_path / "warn.c"
    src.write_text("int f(void) { int x; return x; }\n")
    seen: list[tuple[int, str]] = []
    cp.set_message_callback(lambda level, text: seen.append((level, text)))
    old = cp.get_verbosity()
    cp.set_verbosity(10)
    try:
        cp.initialize_goto_model([str(src)], {"function": "f"})
    finally:
        cp.set_verbosity(old)
        cp.set_message_callback(None)
    assert seen and all(isinstance(level, int) for level, _ in seen)


def test_config_set(c_dir):
    cp.config_set(["-D", "N=7"])
    try:
        src = c_dir.parent / "c" / "scalar.c"
        model = cp.initialize_goto_model([str(src)])
        assert "max" in model.goto_functions.function_map
    finally:
        cp.config_set([])
