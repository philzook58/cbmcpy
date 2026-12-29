from pathlib import Path

import pytest
import z3
from ebmc_z3 import TransitionSystem

import cbmcpy as cp

MUTEX = """\
---- MODULE Mutex ----
EXTENDS Naturals
CONSTANT N
VARIABLES pc, lock
Proc == 1 .. N
Init == pc = [p \\in Proc |-> "idle"] /\\ lock = FALSE
Enter(p) == /\\ pc[p] = "idle" /\\ ~lock
            /\\ lock' = TRUE /\\ pc' = [pc EXCEPT ![p] = "cs"]
Leave(p) == /\\ pc[p] = "cs"
            /\\ lock' = FALSE /\\ pc' = [pc EXCEPT ![p] = "idle"]
Next == \\E p \\in Proc : Enter(p) \\/ Leave(p)
Mutex == \\A p, q \\in Proc : pc[p] = "cs" /\\ pc[q] = "cs" => p = q
Locked == \\A p \\in Proc : pc[p] = "cs" => lock
====
"""

COUNTER = """\
---- MODULE Counter ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x' = x + 1
TypeOK == x \\in 0 .. 3
====
"""


def is_inductive(system: cp.transition_systemt) -> bool:
    design = TransitionSystem(system)
    relation = design.relation
    invariant = [
        z3.And(*(design.term(p, cycle) for p in design.assertions.values()))
        for cycle in (0, 1)
    ]
    constraints = [design.term(relation.invar(), cycle) for cycle in (0, 1)]
    initial = z3.Solver()
    initial.add(design.term(relation.init(), 0), constraints[0])
    initial.add(z3.Not(invariant[0]))
    step = z3.Solver()
    step.add(design.term(relation.trans(), 0), *constraints)
    step.add(invariant[0], z3.Not(invariant[1]))
    return initial.check() == z3.unsat and step.check() == z3.unsat


def test_tla_inductive_invariant(tmp_path: Path):
    spec = tmp_path / "Mutex.tla"
    spec.write_text(MUTEX)
    config = "INIT Init\nNEXT Next\nCONSTANT N = 3\nINVARIANT Mutex\n"
    spec.with_suffix(".cfg").write_text(config)
    system = cp.get_tla_transition_system(str(spec))
    main = system.main_symbol.name
    assert {v.identifier() for v in system.state_variables()} == {
        f"{main}::var::{name}" for name in ("pc[1]", "pc[2]", "pc[3]", "lock")
    }
    assert "next(lock)" in str(system)
    assert not is_inductive(system)

    strengthened = tmp_path / "strengthened.cfg"
    strengthened.write_text(config + "INVARIANT Locked\n")
    assert is_inductive(
        cp.get_tla_transition_system(str(spec), config=str(strengthened))
    )


def test_tla_counterexample(tmp_path: Path):
    spec = tmp_path / "Counter.tla"
    spec.write_text(COUNTER)
    spec.with_suffix(".cfg").write_text("INIT Init\nNEXT Next\nINVARIANT TypeOK\n")
    design = TransitionSystem(cp.get_tla_transition_system(str(spec)))
    assert design.find_counterexample(2) is None
    # EBMC checks a type invariant on the value about to be assigned: 3 + 1.
    counterexample = design.find_counterexample(3)
    assert counterexample is not None and counterexample[0] == 3


def test_tla_errors(tmp_path: Path):
    spec = tmp_path / "Counter.tla"
    spec.write_text(COUNTER)
    with pytest.raises(cp.CProverError, match="Counter.cfg not found"):
        cp.get_tla_transition_system(str(spec))
    spec.with_suffix(".cfg").write_text("INIT Init\nNEXT Next\n")
    with pytest.raises(cp.CProverError, match="tla-int-width"):
        cp.get_tla_transition_system(str(spec), int_width=99)
