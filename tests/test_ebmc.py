from pathlib import Path

import pytest

import cbmcpy as cp


def test_elaborate_verilog(tmp_path: Path):
    include = tmp_path / "hdl headers"
    include.mkdir()
    (include / "params.vh").write_text("`define WIDTH 4\n")
    counter = tmp_path / "counter.v"
    counter.write_text("""\
`include "params.vh"
module counter(input clk, en, output reg [`WIDTH-1:0] count);
  initial count = `START;
  always @(posedge clk)
    if (en) count <= count + 1'b1;
endmodule
""")
    top = tmp_path / "top.sv"
    top.write_text("""\
module top(input logic clk, en, output logic [3:0] count);
  counter dut(.clk(clk), .en(en), .count(count));
  p: assert property (@(posedge clk) count != 4'd15);
endmodule
module unused(output logic out);
  assign out = 1'b1;
endmodule
""")

    system = cp.get_transition_system(
        [str(counter), str(top)],
        top="top",
        include_dirs=[str(include)],
        defines=["START=3"],
    )
    table = system.symbol_table
    main = system.main_symbol
    relation = system.trans_expr
    assert str(system).startswith("State variables:\n\n  top.dut.count\n")
    assert {inp.identifier() for inp in system.inputs()} == {
        f"{main.name}.top.clk",
        f"{main.name}.top.en",
    }
    (count,) = system.state_variables()
    assert count.identifier() == f"{main.name}.top.dut.count"
    assert cp.to_bitvector_type(count.type()).get_width() == 4
    assert table[count.identifier()].is_state_var
    assert table[f"{main.name}.top.p"].is_property
    assert f"{main.name}.unused" not in table

    assert relation.init().id() == cp.ID_equal
    initial_lhs, initial_rhs = relation.init().operands()
    assert initial_lhs == count
    assert cp.numeric_cast(initial_rhs) == 3
    assert relation.invar().id() == cp.ID_and
    assert relation.trans().id() == cp.ID_equal
    next_count, rhs = relation.trans().operands()
    assert next_count.id() == cp.ID_next_symbol
    assert next_count.get(cp.ID_identifier) == count.identifier()
    assert rhs.id() == cp.ID_if

    # The table and symbol views keep their model alive and the IR is copied.
    del system
    assert table[main.name].name == main.name
    assert cp.from_expr(cp.namespacet(table), main.name, relation.init())
    assert cp.to_trans_expr(relation).trans().id() == cp.ID_equal


def test_elaboration_errors_and_retry(tmp_path: Path):
    with pytest.raises(ValueError, match="at least one Verilog source file"):
        cp.get_transition_system([])

    source = tmp_path / "test.sv"
    source.write_text("module valid(input logic enable;\n")
    with pytest.raises(cp.CProverError, match=r"(?s)test\.sv.*syntax error"):
        cp.get_transition_system([str(source)])

    source.write_text("module valid(input logic enable); endmodule\n")
    with pytest.raises(cp.CProverError, match="module 'missing' not found"):
        cp.get_transition_system([str(source)], top="missing")

    # Reentering elaboration from a message callback is rejected cleanly.
    reentered = False

    def reenter(_level: int, _text: str) -> None:
        nonlocal reentered
        if not reentered:
            reentered = True
            cp.get_transition_system([str(source)])

    old_verbosity = cp.get_verbosity()
    cp.set_verbosity(10)
    cp.set_message_callback(reenter)
    try:
        with pytest.raises(
            RuntimeError, match="Verilog elaboration is already running"
        ):
            cp.get_transition_system([str(source)])
    finally:
        cp.set_verbosity(old_verbosity)
        cp.set_message_callback(None)
    assert reentered

    system = cp.get_transition_system([str(source)])
    assert [inp.identifier() for inp in system.inputs()] == [
        f"{system.main_symbol.name}.valid.enable"
    ]
    assert not system.state_variables()
