import subprocess
import sys
from pathlib import Path

import pytest

import cbmcpy as cp


def test_bundled_ebmc(tmp_path: Path):
    source = tmp_path / "toggle.sv"
    source.write_text("""\
module toggle(input logic clk);
  logic q = 0;
  always @(posedge clk) q <= ~q;
  stays_low: assert property (@(posedge clk) q == 0);
  always_valid: assert property (@(posedge clk) q == 0 || q == 1);
endmodule
""")
    version = subprocess.check_output([cp.ebmc_path, "--version"], text=True)
    assert version.startswith("6.5")
    result = subprocess.run(
        [cp.ebmc_path, str(source), "--top", "toggle", "--bound", "2"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 10, result.stdout + result.stderr
    assert "[toggle.stays_low]" in result.stdout and "REFUTED" in result.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="IC3 and AIGER are Unix-only")
def test_bundled_ebmc_ic3_and_aiger(tmp_path: Path):
    source = tmp_path / "toggle.sv"
    source.write_text("""\
module toggle(input logic clk);
  logic q = 0;
  always @(posedge clk) q <= ~q;
  stays_low: assert property (@(posedge clk) q == 0);
  always_valid: assert property (@(posedge clk) q == 0 || q == 1);
endmodule
""")
    ic3 = subprocess.run(
        [
            cp.ebmc_path,
            str(source),
            "--top",
            "toggle",
            "--ic3",
            "--property",
            "toggle.always_valid",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert ic3.returncode == 0, ic3.stdout + ic3.stderr
    assert "[toggle.always_valid]" in ic3.stdout and "PROVED" in ic3.stdout

    aiger_file = tmp_path / "toggle.aig"
    export = subprocess.run(
        [
            cp.ebmc_path,
            str(source),
            "--top",
            "toggle",
            "--aiger",
            "--outfile",
            str(aiger_file),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert export.returncode == 0, export.stdout + export.stderr
    assert aiger_file.stat().st_size > 0

    check_aig = subprocess.run(
        [cp.ebmc_path, str(aiger_file), "--bound", "2"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert check_aig.returncode == 10, check_aig.stdout + check_aig.stderr
    assert "REFUTED" in check_aig.stdout


def test_bundled_ebmc_smv_and_vhdl(tmp_path: Path):
    smv = tmp_path / "counter.smv"
    smv.write_text("""\
MODULE main
VAR
  x : boolean;
ASSIGN
  init(x) := FALSE;
  next(x) := !x;
SPEC AG x
""")
    smv_res = subprocess.run(
        [cp.ebmc_path, str(smv), "--bound", "2"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert smv_res.returncode == 10, smv_res.stdout + smv_res.stderr
    assert "REFUTED" in smv_res.stdout

    vhdl = tmp_path / "inv.vhdl"
    vhdl.write_text("""\
entity inv is
  port (a : in bit; y : out bit);
end entity inv;
architecture rtl of inv is
begin
  y <= not a;
end architecture rtl;
""")
    vhdl_res = subprocess.run(
        [cp.ebmc_path, str(vhdl), "--show-modules"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert vhdl_res.returncode == 0, vhdl_res.stdout + vhdl_res.stderr
    assert "inv" in vhdl_res.stdout


def test_bundled_ebmc_tla(tmp_path: Path):
    spec = tmp_path / "HourClock.tla"
    spec.write_text("""\
---- MODULE HourClock ----
EXTENDS Naturals
VARIABLE hr
Init == hr \\in 1 .. 12
Next == hr' = IF hr = 12 THEN 1 ELSE hr + 1
InRange == hr \\in 1 .. 12
NotSeven == hr # 7
====
""")
    spec.with_suffix(".cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT InRange\nINVARIANT NotSeven\n"
    )
    result = subprocess.run(
        [cp.ebmc_path, str(spec), "--ic3"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 10, result.stdout + result.stderr
    assert "invariant InRange: PROVED" in result.stdout
    assert "invariant NotSeven: REFUTED" in result.stdout
