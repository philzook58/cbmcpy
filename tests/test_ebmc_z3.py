from pathlib import Path

from ebmc_z3 import TransitionSystem

import cbmcpy as cp


def test_bounded_check_with_reset_and_assumption(tmp_path: Path):
    source = tmp_path / "select.sv"
    source.write_text("""\
module main(input clk, notreset, sel, input [1:0] bits);
  reg q;
  always @(posedge clk or negedge notreset)
    if (!notreset) q <= 0;
    else q <= bits[sel];

  low: assert property (!notreset || !q);
`ifdef RESTRICT_INPUT
  zero: assume property (bits == 0);
`endif
endmodule
""")
    files = [str(source)]
    design = TransitionSystem(cp.get_transition_system(files))
    counterexample = design.find_counterexample(
        2, active_low_reset="main.notreset", property_name="main.low"
    )
    assert counterexample is not None
    cycle, model = counterexample
    assert cycle == 2
    bits = model.eval(design.signal("main.bits", 1), model_completion=True).as_long()
    select = model.eval(design.signal("main.sel", 1), model_completion=True)
    assert (bits >> int(bool(select))) & 1 == 1

    restricted = TransitionSystem(
        cp.get_transition_system(files, defines=["RESTRICT_INPUT"])
    )
    assert restricted.find_counterexample(4, active_low_reset="main.notreset") is None


def test_signed_dynamic_bit_select_negative_index(tmp_path: Path):
    source = tmp_path / "signed_select.sv"
    source.write_text("""\
module main(input clk, input signed [1:0] idx, input [2:0] bits);
  wire selected = bits[idx];
  all_zero: assume property (bits == 3'b000);
  neg_idx: assume property (idx == 2'sb10);
  must_be_zero: assert property (!selected);
endmodule
""")
    design = TransitionSystem(cp.get_transition_system([str(source)]))
    # Negative index -2 is out of range for bits[2:0] and must not wrap to bit 2
    # (which is 0); EBMC leaves an out-of-range bit select unconstrained.
    counterexample = design.find_counterexample(0)
    assert counterexample is not None
