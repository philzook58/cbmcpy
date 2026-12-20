import subprocess
from pathlib import Path

import cbmcpy as cp


def test_bundled_ebmc(tmp_path: Path):
    source = tmp_path / "toggle.sv"
    source.write_text("""\
module toggle(input logic clk);
  logic q = 0;
  always @(posedge clk) q <= ~q;
  stays_low: assert property (@(posedge clk) q == 0);
endmodule
""")
    version = subprocess.check_output([cp.ebmc_path, "--version"], text=True)
    assert version.startswith("6.4")
    result = subprocess.run(
        [cp.ebmc_path, str(source), "--top", "toggle", "--bound", "2"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 10, result.stdout + result.stderr
    assert "[toggle.stays_low]" in result.stdout and "REFUTED" in result.stdout
