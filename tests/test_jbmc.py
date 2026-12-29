import shutil
import subprocess
from pathlib import Path

import pytest

import cbmcpy as cp

JAVA_DIR = Path(__file__).parent / "java"
DEMO_CLASS = JAVA_DIR / "Demo.class"
DEMO_JAR = JAVA_DIR / "demo.jar"


def test_bundled_jbmc_cli(tmp_path: Path):
    version = subprocess.check_output([cp.jbmc_path, "--version"], text=True)
    assert version.startswith("6.11.0")

    ok = subprocess.run(
        [
            cp.jbmc_path,
            "-cp",
            str(JAVA_DIR),
            "Demo",
            "--function",
            "Demo.add:(II)I",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "VERIFICATION SUCCESSFUL" in ok.stdout

    fail = subprocess.run(
        [
            cp.jbmc_path,
            "-cp",
            str(JAVA_DIR),
            "Demo",
            "--function",
            "Demo.badAssert:(I)I",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert fail.returncode == 10, fail.stdout + fail.stderr
    assert "VERIFICATION FAILED" in fail.stdout

    # Check a GOTO binary written by cbmcpy via `jbmc --gb`.
    model = cp.initialize_java_goto_model(
        [str(DEMO_CLASS)],
        {"function": "Demo.add:(II)I"},
    )
    gb = tmp_path / "demo.gb"
    cp.write_goto_binary(str(gb), model)
    from_gb = subprocess.run(
        [cp.jbmc_path, "--gb", str(gb), "--function", "Demo.add:(II)I"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert from_gb.returncode == 0, from_gb.stdout + from_gb.stderr
    assert "VERIFICATION SUCCESSFUL" in from_gb.stdout


def test_initialize_java_goto_model_sources():
    # Single .class path infers classpath and main_class.
    model = cp.initialize_java_goto_model(
        [str(DEMO_CLASS)],
        {"function": "Demo.add:(II)I"},
    )
    fn = model.goto_functions.function_map["java::Demo.add:(II)I"]
    assert fn.body_available()
    assert any(insn.is_set_return_value() for insn in fn.body.instructions)
    ns = cp.namespacet(model.symbol_table)
    ret = next(
        i.return_value() for i in fn.body.instructions if i.is_set_return_value()
    )
    assert "+" in cp.from_expr(ns, "java::Demo.add:(II)I", ret)

    # Explicit main_class + classpath.
    by_cp = cp.initialize_java_goto_model(
        [],
        {"function": "Demo.countUp:(I)I"},
        main_class="Demo",
        classpath=[str(JAVA_DIR)],
    )
    count_fn = by_cp.goto_functions.function_map["java::Demo.countUp:(I)I"]
    assert len(cp.natural_loops(count_fn.body)) == 1
    assert any(i.is_assert() for i in count_fn.body.instructions)

    # JAR file.
    from_jar = cp.initialize_java_goto_model(
        [str(DEMO_JAR)],
        {"function": "Demo.add:(II)I"},
    )
    assert "java::Demo.add:(II)I" in from_jar.goto_functions.function_map


def test_class_hierarchy_and_individual_passes():
    # Load raw (unprocessed) Java GOTO and run the lowering passes manually.
    model = cp.initialize_java_goto_model(
        [],
        {"function": "Demo.useBox:(IZ)I"},
        main_class="Demo",
        classpath=[str(JAVA_DIR)],
        process=False,
    )
    hierarchy = cp.class_hierarchyt(model.symbol_table)
    assert "java::Demo$Box" in hierarchy.get_parents_trans("java::Demo$DoubleBox")
    assert "java::Demo$DoubleBox" in hierarchy.get_children_trans("java::Demo$Box")
    assert "java::Demo$Box" in hierarchy.class_map
    assert not hierarchy.class_map["java::Demo$Box"].is_abstract
    assert "java::Demo$Box" in str(hierarchy)

    fn = model.goto_functions.function_map["java::Demo.useBox:(IZ)I"]
    stale = fn.body.instructions[0]

    cp.remove_instanceof(model, hierarchy)
    with pytest.raises(RuntimeError, match="stale instructiont"):
        stale.type()

    cp.remove_virtual_functions(model, hierarchy)
    cp.replace_java_nondet(model)
    cp.remove_java_new(model)
    cp.remove_exceptions(model, hierarchy)
    cp.remove_skip(model)
    cp.label_properties(model)

    # After lowering, virtual dispatch and instanceof are lowered to direct calls
    # and comparisons, and no THROW/CATCH instructions remain.
    body = model.goto_functions.function_map["java::Demo.useBox:(IZ)I"].body
    assert not any(i.is_throw() or i.is_catch() for i in body.instructions)
    callees = {
        cp.to_symbol_expr(i.call_function()).identifier()
        for i in body.instructions
        if i.is_function_call() and i.call_function().id() == cp.ID_symbol
    }
    assert "java::Demo$Box.eval:()I" in callees
    assert "java::Demo$DoubleBox.eval:()I" in callees


def test_exceptions_and_runtime_checks():
    # Default options add explicit assertions for division by zero.
    checked = cp.initialize_java_goto_model(
        [],
        {"function": "Demo.div:(II)I"},
        main_class="Demo",
        classpath=[str(JAVA_DIR)],
    )
    div_body = checked.goto_functions.function_map["java::Demo.div:(II)I"].body
    assert any(i.is_assert() for i in div_body.instructions)

    # Catching an exception lowers away THROW/CATCH into @inflight_exception.
    caught = cp.initialize_java_goto_model(
        [],
        {"function": "Demo.catchDiv:(II)I", "throw-runtime-exceptions": True},
        main_class="Demo",
        classpath=[str(JAVA_DIR)],
    )
    catch_body = caught.goto_functions.function_map["java::Demo.catchDiv:(II)I"].body
    assert not any(i.is_throw() or i.is_catch() for i in catch_body.instructions)
    assert "java::@inflight_exception" in caught.symbol_table


def test_java_errors_and_recovery():
    with pytest.raises(ValueError, match="main_class"):
        cp.initialize_java_goto_model([])

    with pytest.raises(cp.CProverError):
        cp.initialize_java_goto_model(["/no/such/Missing.class"])

    with pytest.raises(cp.CProverError):
        cp.initialize_java_goto_model(
            main_class="NoSuchClass", classpath=[str(JAVA_DIR)]
        )

    # Global config is preserved after errors; subsequent calls succeed cleanly.
    cp.config_set(["--classpath", str(JAVA_DIR), "--main-class", "Demo"])
    model = cp.initialize_java_goto_model(
        [],
        {"function": "Demo.add:(II)I"},
        main_class="Demo",
        classpath=[str(JAVA_DIR)],
    )
    assert "java::Demo.add:(II)I" in model.goto_functions.function_map


@pytest.mark.skipif(shutil.which("javac") is None, reason="javac not installed")
def test_compile_fresh_java_class(tmp_path: Path):
    src = tmp_path / "Fresh.java"
    src.write_text(
        "public class Fresh { public static int inc(int x) { return x + 1; } }\n"
    )
    subprocess.run(["javac", str(src)], check=True)
    model = cp.initialize_java_goto_model(
        [str(tmp_path / "Fresh.class")],
        {"function": "Fresh.inc:(I)I"},
    )
    assert "java::Fresh.inc:(I)I" in model.goto_functions.function_map
