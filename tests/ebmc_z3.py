"""Interpret the Boolean and bitvector fragment of EBMC's word-level IR."""

from functools import reduce
from operator import add
from typing import Any

import z3
from goto_z3 import cast, is_signed, resize, width

import cbmcpy as cp

BITVECTOR_IDS = {cp.ID_unsignedbv, cp.ID_signedbv, cp.ID_bv}


def sort(typ: cp.typet) -> z3.SortRef:
    if typ.id() == cp.ID_bool:
        return z3.BoolSort()
    if typ.id() in BITVECTOR_IDS:
        return z3.BitVecSort(width(typ))
    raise NotImplementedError(f"EBMC type {typ.id()}")


def as_bits(value: Any) -> z3.BitVecRef:
    if z3.is_bool(value):
        return z3.If(value, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
    return value


class TransitionSystem:
    def __init__(self, system: cp.transition_systemt):
        self.system = system
        self.relation = system.trans_expr
        self.assumptions: dict[str, cp.exprt] = {}
        self.assertions: dict[str, cp.exprt] = {}
        self._terms: dict[tuple[cp.exprt, int], Any] = {}

        for name in sorted(system.symbol_table):
            symbol = system.symbol_table[name]
            if not symbol.is_property or symbol.module != system.main_symbol.name:
                continue
            prop = symbol.value
            properties = self.assertions
            if prop.id() == cp.ID_sva_assume:
                (prop,) = prop.operands()
                properties = self.assumptions
            if prop.id() not in (cp.ID_sva_always, cp.ID_G):
                raise NotImplementedError(f"property {name}: {prop.id()}")
            (body,) = prop.operands()
            properties[symbol.pretty_name] = body

    def signal(self, name: str, cycle: int) -> Any:
        full_name = f"{self.system.main_symbol.name}.{name}"
        return self.term(self.system.symbol_table[full_name].symbol_expr(), cycle)

    def term(self, expr: cp.exprt, cycle: int) -> Any:
        key = (expr, cycle)
        if key not in self._terms:
            self._terms[key] = self._translate(expr, cycle)
        return self._terms[key]

    def _translate(self, expr: cp.exprt, cycle: int) -> Any:
        op = expr.id()
        typ = expr.type()
        operands = expr.operands()
        match op:
            case cp.ID_symbol | cp.ID_next_symbol | cp.ID_nondet_symbol:
                identifier = expr.get(cp.ID_identifier)
                if op == cp.ID_nondet_symbol:
                    identifier = f"nondet::{identifier}"
                return z3.Const(
                    f"{identifier}@{cycle + (op == cp.ID_next_symbol)}", sort(typ)
                )
            case cp.ID_constant:
                if typ.id() == cp.ID_bool:
                    return z3.BoolVal(expr.get(cp.ID_value) == cp.ID_true)
                if (
                    typ.id() in BITVECTOR_IDS
                    and (value := cp.numeric_cast(expr)) is not None
                ):
                    return z3.BitVecVal(value, width(typ))
            case cp.ID_extractbit | cp.ID_extractbits:
                source, index = operands
                value = self.term(source, cycle)
                offset = cp.numeric_cast(index)
                if op == cp.ID_extractbits:
                    if offset is None or not 0 <= offset <= value.size() - width(typ):
                        raise NotImplementedError(f"unsupported slice {expr.pretty()}")
                    return z3.Extract(offset + width(typ) - 1, offset, value)
                if offset is not None and 0 <= offset < value.size():
                    return z3.Extract(offset, offset, value) == 1
                # EBMC treats an out-of-range bit select as a free Boolean.
                result = z3.FreshBool("out_of_range_bit")
                if offset is None:
                    bit_index = self.term(index, cycle)
                    signed_index = is_signed(index.type())
                    min_width = (value.size() - 1).bit_length() + int(signed_index)
                    bit_index = resize(
                        bit_index,
                        max(bit_index.size(), min_width),
                        signed_index,
                    )
                    for bit in range(value.size()):
                        result = z3.If(
                            bit_index == bit, z3.Extract(bit, bit, value) == 1, result
                        )
                return result
            case _:
                args = [self.term(child, cycle) for child in operands]
                match op:
                    case cp.ID_equal:
                        return args[0] == args[1]
                    case cp.ID_notequal:
                        return args[0] != args[1]
                    case cp.ID_and:
                        return z3.And(*args)
                    case cp.ID_or:
                        return z3.Or(*args)
                    case cp.ID_not:
                        return z3.Not(*args)
                    case cp.ID_if:
                        return z3.If(*args)
                    case cp.ID_typecast:
                        return cast(args[0], operands[0].type(), typ)
                    case cp.ID_le:
                        signed = is_signed(operands[0].type())
                        return args[0] <= args[1] if signed else z3.ULE(*args)
                    case cp.ID_ge:
                        signed = is_signed(operands[0].type())
                        return args[0] >= args[1] if signed else z3.UGE(*args)
                    case cp.ID_plus:
                        return reduce(add, args)
                    case cp.ID_concatenation:
                        return z3.Concat(*(as_bits(arg) for arg in args))
        raise NotImplementedError(f"EBMC expression {op} of type {typ.id()}")

    def find_counterexample(
        self,
        bound: int,
        *,
        active_low_reset: str | None = None,
        property_name: str | None = None,
    ) -> tuple[int, z3.ModelRef] | None:
        """Check the assertions at each frame of a feasible prefix through bound."""
        if bound < 0 or not self.assertions:
            raise ValueError("expected a nonnegative bound and at least one assertion")
        properties = (
            list(self.assertions.values())
            if property_name is None
            else [self.assertions[property_name]]
        )
        solver = z3.Solver()
        solver.add(self.term(self.relation.init(), 0))
        for cycle in range(bound + 1):
            if cycle:
                solver.add(self.term(self.relation.trans(), cycle - 1))
            solver.add(self.term(self.relation.invar(), cycle))
            solver.add(*(self.term(prop, cycle) for prop in self.assumptions.values()))
            if active_low_reset is not None:
                solver.add(self.signal(active_low_reset, cycle) == (cycle != 0))

            assertions = [self.term(prop, cycle) for prop in properties]
            status = solver.check(z3.Not(z3.And(*assertions)))
            if status == z3.sat:
                return cycle, solver.model()
            if status == z3.unknown:
                raise RuntimeError(solver.reason_unknown())
            # A successful check makes these facts available to the next frame.
            solver.add(*assertions)

        if solver.check() != z3.sat:
            raise RuntimeError(f"could not establish a feasible trace through {bound}")
        return None
