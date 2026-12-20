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
