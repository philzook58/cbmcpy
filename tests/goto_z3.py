"""Test-only symbolic interpreter: CBMC goto programs -> z3py.

This is NOT part of the cbmcpy package. It exists to check that the bindings
expose enough to interpret goto programs: blocks, guards, targets, typed
expressions and constants. Scope: scalar bitvectors, bools and value arrays;
no pointers or heap.

Semantics follow CBMC (see goto-lean's COMPATIBILITY.md): DECL yields a fresh
nondeterministic value, division by zero is unconstrained unless
`goto_check_c` added assertions, and shift distances are read as unsigned.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Any

import z3

import cbmcpy as cp

_fresh = itertools.count()


def fresh(name: str, sort: z3.SortRef) -> z3.ExprRef:
    return z3.Const(f"{name}!{next(_fresh)}", sort)


# --- Types -------------------------------------------------------------------

BV_IDS = {cp.ID_signedbv, cp.ID_unsignedbv, cp.ID_c_bool, cp.ID_bv}


def width(t: cp.typet) -> int:
    return t.get_size_t(cp.ID_width)


def is_signed(t: cp.typet) -> bool:
    return t.id() == cp.ID_signedbv


def sort_of(t: cp.typet) -> z3.SortRef:
    if t.id() == cp.ID_bool:
        return z3.BoolSort()
    if t.id() in BV_IDS:
        return z3.BitVecSort(width(t))
    if t.id() == cp.ID_array:
        at = cp.to_array_type(t)
        return z3.ArraySort(sort_of(at.index_type()), sort_of(at.element_type()))
    raise NotImplementedError(f"type {t.id()}")


def cast(v: Any, src: cp.typet, dst: cp.typet) -> Any:
    """C conversion between scalar types (typecast_exprt)."""
    if dst.id() == cp.ID_bool:
        return v if src.id() == cp.ID_bool else v != 0
    if src.id() == cp.ID_bool:
        return z3.If(v, z3.BitVecVal(1, width(dst)), z3.BitVecVal(0, width(dst)))
    if dst.id() == cp.ID_c_bool:  # C's _Bool: any nonzero value becomes 1
        return z3.If(v != 0, z3.BitVecVal(1, width(dst)), z3.BitVecVal(0, width(dst)))
    w_src, w_dst = width(src), width(dst)
    if w_dst < w_src:
        return z3.Extract(w_dst - 1, 0, v)
    if w_dst > w_src:
        ext = z3.SignExt if is_signed(src) else z3.ZeroExt
        return ext(w_dst - w_src, v)
    return v


# --- Expressions -------------------------------------------------------------


def _fold(f, xs):
    out = xs[0]
    for x in xs[1:]:
        out = f(out, x)
    return out


def _shift_distance(d: Any, w: int) -> Any:
    dw = d.size()
    if dw < w:
        return z3.ZeroExt(w - dw, d)
    if dw > w:  # distances >= w are UB anyway; keep the low bits' meaning
        return z3.If(z3.ULT(d, w), z3.Extract(w - 1, 0, d), z3.BitVecVal(w, w))
    return d


def _overflow(op: str, a: Any, b: Any, t: cp.typet) -> Any:
    w = width(t)
    ext = (lambda x: z3.SignExt(w, x)) if is_signed(t) else (lambda x: z3.ZeroExt(w, x))
    wide = {
        "+": lambda: ext(a) + ext(b),
        "-": lambda: ext(a) - ext(b),
        "*": lambda: ext(a) * ext(b),
    }[op]()
    narrow = {"+": a + b, "-": a - b, "*": a * b}[op]
    return wide != ext(narrow)


def ev(e: cp.exprt, env: dict[str, Any]) -> Any:
    """Evaluate an expression to z3 (z3's Python types are too loose to check)."""
    i, t, ops = e.id(), e.type(), e.operands()

    if i == cp.ID_symbol:
        name = cp.to_symbol_expr(e).identifier()
        if name not in env:  # unknown globals start out arbitrary
            env[name] = fresh(name, sort_of(t))
        return env[name]
    if i == cp.ID_constant:
        if t.id() == cp.ID_bool:
            return z3.BoolVal(cp.to_constant_expr(e).get_value() == cp.ID_true)
        value = cp.bvrep2integer(
            cp.to_constant_expr(e).get_value(), width(t), is_signed(t)
        )
        return z3.BitVecVal(value, width(t))
    if (
        i == cp.ID_side_effect
        and cp.to_side_effect_expr(e).get_statement() == cp.ID_nondet
    ):
        return fresh("nondet", sort_of(t))
    if i == cp.ID_nondet_symbol:
        return fresh(cp.to_nondet_symbol_expr(e).get_identifier(), sort_of(t))
    if i == cp.ID_typecast:
        op = ops[0]
        return cast(ev(op, env), op.type(), t)
    if i == cp.ID_if:
        c, a, b = (ev(x, env) for x in ops)
        return z3.If(c, a, b)

    xs: list[Any] = [ev(x, env) for x in ops]
    signed = bool(ops) and is_signed(ops[0].type())

    match i:
        case cp.ID_plus:
            return _fold(lambda a, b: a + b, xs)
        case cp.ID_minus:
            return xs[0] - xs[1]
        case cp.ID_mult:
            return _fold(lambda a, b: a * b, xs)
        case cp.ID_div:
            return xs[0] / xs[1] if signed else z3.UDiv(xs[0], xs[1])
        case cp.ID_mod:
            return z3.SRem(xs[0], xs[1]) if signed else z3.URem(xs[0], xs[1])
        case cp.ID_unary_minus:
            return -xs[0]
        case cp.ID_bitand:
            return _fold(lambda a, b: a & b, xs)
        case cp.ID_bitor:
            return _fold(lambda a, b: a | b, xs)
        case cp.ID_bitxor:
            return _fold(lambda a, b: a ^ b, xs)
        case cp.ID_bitnot:
            return ~xs[0]
        case cp.ID_shl:
            return xs[0] << _shift_distance(xs[1], width(t))
        case cp.ID_ashr:
            return xs[0] >> _shift_distance(xs[1], width(t))
        case cp.ID_lshr:
            return z3.LShR(xs[0], _shift_distance(xs[1], width(t)))
        case cp.ID_lt:
            return xs[0] < xs[1] if signed else z3.ULT(xs[0], xs[1])
        case cp.ID_le:
            return xs[0] <= xs[1] if signed else z3.ULE(xs[0], xs[1])
        case cp.ID_gt:
            return xs[0] > xs[1] if signed else z3.UGT(xs[0], xs[1])
        case cp.ID_ge:
            return xs[0] >= xs[1] if signed else z3.UGE(xs[0], xs[1])
        case cp.ID_equal:
            return xs[0] == xs[1]
        case cp.ID_notequal:
            return xs[0] != xs[1]
        case cp.ID_and:
            return z3.And(*xs)
        case cp.ID_or:
            return z3.Or(*xs)
        case cp.ID_not:
            return z3.Not(xs[0])
        case cp.ID_implies:
            return z3.Implies(xs[0], xs[1])
        case cp.ID_xor:
            return _fold(z3.Xor, xs)
        case cp.ID_index:
            return z3.Select(xs[0], xs[1])
        case cp.ID_with:
            return z3.Store(xs[0], xs[1], xs[2])
        case cp.ID_array_of:
            return z3.K(sort_of(cp.to_array_type(t).index_type()), xs[0])
        case cp.ID_array:
            at = cp.to_array_type(t)
            arr = z3.K(
                sort_of(at.index_type()), fresh("pad", sort_of(at.element_type()))
            )
            for k, x in enumerate(xs):
                arr = z3.Store(arr, z3.BitVecVal(k, width(at.index_type())), x)
            return arr
        case cp.ID_overflow_plus:
            return _overflow("+", xs[0], xs[1], ops[0].type())
        case cp.ID_overflow_minus:
            return _overflow("-", xs[0], xs[1], ops[0].type())
        case cp.ID_overflow_mult:
            return _overflow("*", xs[0], xs[1], ops[0].type())
    raise NotImplementedError(f"expression {i}: {e}")


def assign(lhs: cp.exprt, value: z3.ExprRef, env: dict[str, z3.ExprRef]) -> None:
    if lhs.id() == cp.ID_symbol:
        env[cp.to_symbol_expr(lhs).identifier()] = value
    elif lhs.id() == cp.ID_index:
        ie = cp.to_index_expr(lhs)
        assign(
            ie.array(), z3.Store(ev(ie.array(), env), ev(ie.index(), env), value), env
        )
    else:
        raise NotImplementedError(f"lvalue {lhs.id()}")


# --- Control flow ------------------------------------------------------------


def basic_blocks(prog: cp.goto_programt) -> list[list[cp.instructiont]]:
    """Split a program into basic blocks: a block starts at the entry, at a
    jump target, and after a goto or call; it ends just before the next."""
    blocks: list[list[cp.instructiont]] = []
    prev = None
    for ins in prog.instructions:
        if prev is None or ins.is_target() or prev.is_goto() or prev.is_function_call():
            blocks.append([])
        blocks[-1].append(ins)
        prev = ins
    return blocks


@dataclass
class Path:
    cond: list[Any]  # path condition (conjunction of z3 Bools)
    ret: z3.ExprRef | None  # return value, if any
    vcs: list[tuple[str, z3.BoolRef]] = field(default_factory=list)  # (comment, VC)
    env: dict[str, z3.ExprRef] = field(default_factory=dict)


class Interp:
    def __init__(self, model: cp.goto_modelt, fuel: int = 100):
        self.model = model
        self.functions = model.goto_functions.function_map
        self.fuel = fuel
        self.solver = z3.Solver()

    def _feasible(self, cond: list[z3.BoolRef]) -> bool:
        c = z3.simplify(z3.And(*cond)) if cond else z3.BoolVal(True)
        if z3.is_false(c):
            return False
        if z3.is_true(c):
            return True
        return self.solver.check(c) != z3.unsat

    def run(
        self,
        name: str,
        args: dict[str, z3.ExprRef] | None = None,
        pre: list[z3.BoolRef] | None = None,
    ) -> list[Path]:
        """All feasible paths through function `name` under precondition `pre`.
        Missing parameters become free constants named by their identifier."""
        f = self.functions[name]
        env: dict[str, z3.ExprRef] = {}
        sym_type = {p: self.model.symbol_table[p].type for p in f.parameter_identifiers}
        for p in f.parameter_identifiers:
            env[p] = (args or {}).get(p, z3.Const(p, sort_of(sym_type[p])))
        return self._run_blocks(f.body, Path(list(pre or []), None, env=env))

    def _run_blocks(self, prog: cp.goto_programt, start: Path) -> list[Path]:
        blocks = basic_blocks(prog)
        block_of = {b[0]: k for k, b in enumerate(blocks)}
        done: list[Path] = []
        work = [(0, start, 0)]  # (block index, path, blocks visited on path)
        while work:
            k, path, visits = work.pop()
            if visits > self.fuel:
                raise RuntimeError("fuel exhausted (unbounded loop?)")
            for succ, p in self._run_block(blocks[k], path):
                if succ is None:
                    done.append(p)
                else:
                    # a goto names its target; otherwise fall through to block k+1
                    work.append(
                        (block_of[succ] if succ is not True else k + 1, p, visits + 1)
                    )
        return done

    def _run_block(self, block: list[cp.instructiont], path: Path):
        """Execute one block; yield (successor, path) pairs where successor is
        the target instruction, True for fall-through, or None at the end."""
        paths = [path]
        for ins in block:
            nxt = []
            for p in paths:
                nxt.extend(self._step(ins, p))
            paths = [p for p in nxt if self._feasible(p.cond)]
        last = block[-1]
        for p in paths:
            if last.is_end_function():
                yield None, p
            elif last.is_goto():
                g = ev(last.condition(), p.env)
                taken = Path(p.cond + [g], p.ret, list(p.vcs), dict(p.env))
                if self._feasible(taken.cond):
                    yield last.get_target(), taken
                p.cond = p.cond + [z3.Not(g)]
                if self._feasible(p.cond):
                    yield True, p
            else:
                yield True, p

    def _step(self, ins: cp.instructiont, p: Path) -> list[Path]:
        env = p.env
        match ins.type():
            case cp.DECL:
                s = ins.decl_symbol()
                env[s.identifier()] = fresh(s.identifier(), sort_of(s.type()))
            case cp.ASSIGN:
                assign(ins.assign_lhs(), ev(ins.assign_rhs(), env), env)
            case cp.ASSUME:
                p.cond = p.cond + [ev(ins.condition(), env)]
            case cp.ASSERT:
                vc = z3.Implies(z3.And(*p.cond), ev(ins.condition(), env))
                p.vcs = p.vcs + [(ins.source_location().get_comment(), vc)]
            case cp.SET_RETURN_VALUE:
                p.ret = ev(ins.return_value(), env)
            case cp.FUNCTION_CALL:
                return self._call(ins, p)
            case cp.DEAD | cp.SKIP | cp.LOCATION | cp.GOTO | cp.END_FUNCTION:
                pass
            case t:
                raise NotImplementedError(f"instruction {t}")
        return [p]

    def _call(self, ins: cp.instructiont, p: Path) -> list[Path]:
        name = cp.to_symbol_expr(ins.call_function()).identifier()
        lhs = ins.call_lhs()
        f = self.functions.get(name)
        if f is None or not f.body_available():  # no body: nondet result
            if lhs.is_not_nil():
                assign(lhs, fresh(name, sort_of(lhs.type())), p.env)
            return [p]
        args = [ev(a, p.env) for a in ins.call_arguments()]
        callee_env = dict(zip(f.parameter_identifiers, args))
        out = []
        for q in self._run_blocks(f.body, Path(p.cond, None, list(p.vcs), callee_env)):
            env = dict(p.env)
            env.update({k: v for k, v in q.env.items() if k not in callee_env})
            if lhs.is_not_nil() and q.ret is not None:
                assign(lhs, q.ret, env)
            out.append(Path(q.cond, p.ret, q.vcs, env))
        return out


def summary(paths: list[Path]) -> z3.ExprRef:
    """Return value as one expression: nested ifs over the path conditions."""
    rets = [(z3.And(*p.cond), p.ret) for p in paths if p.ret is not None]
    out = rets[-1][1]
    for c, r in reversed(rets[:-1]):
        out = z3.If(c, r, out)
    return out
