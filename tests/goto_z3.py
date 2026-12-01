"""Test-only symbolic interpreter: CBMC goto programs -> z3py.

This is NOT part of the cbmcpy package. It exists to check that the bindings
expose enough to interpret goto programs: blocks, guards, targets, typed
expressions, constants, types and layouts.

Values. Bitvector types (including pointers) are z3 bitvectors, `bool` is a z3
Bool, arrays are z3 arrays, and structs/unions are flat bitvectors laid out as
in memory (CBMC makes padding explicit as `$pad` components).

Memory follows CBMC's object/offset model (`--object-bits 8`): a pointer is a
64-bit vector whose top 8 bits name an object and whose low 56 bits are a byte
offset. Object 0 is NULL's, object 1 is CBMC's "invalid" object. Memory is one
byte array indexed by whole pointers, so each object is a byte range of its
own; per-object `object_size`, `live` and `dynamic` arrays complete the state.
Only variables whose address is taken somewhere live in memory; all others
stay z3 values. Each DECL of such a variable, and each `allocate` (malloc),
creates a fresh object. The pointer checks themselves (`goto_check_c`) and
malloc/free (`link_to_library`) are CBMC's own code, interpreted like any
other.

Other semantics follow CBMC (see goto-lean's COMPATIBILITY.md): DECL yields a
fresh nondeterministic value, division by zero is unconstrained unless
`goto_check_c` added assertions, and shift distances are read as unsigned.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field, replace
from typing import Any

import z3

import cbmcpy as cp

_fresh = itertools.count()


def fresh(name: str, sort: z3.SortRef) -> Any:
    return z3.Const(f"{name}!{next(_fresh)}", sort)


# --- Memory (CBMC's object/offset pointer model) ------------------------------

PTR_BITS, OBJ_BITS = 64, 8
OFF_BITS = PTR_BITS - OBJ_BITS
NULL_OBJ, INVALID_OBJ = 0, 1
Addr = z3.BitVecSort(PTR_BITS)
ObjId = z3.BitVecSort(OBJ_BITS)
Byte = z3.BitVecSort(8)

# The heap a run starts in; preconditions are stated over these.
MEM: Any = z3.Array("mem", Addr, Byte)
SIZE: Any = z3.Array("object_size", ObjId, Addr)
LIVE: Any = z3.Array("live", ObjId, z3.BoolSort())
DYNAMIC: Any = z3.Array("dynamic", ObjId, z3.BoolSort())


def object_of(p: Any) -> Any:
    return z3.Extract(PTR_BITS - 1, OFF_BITS, p)


def offset_of(p: Any) -> Any:
    """The byte offset, sign-extended to 64 bits (CBMC's `pointer_offset`)."""
    return z3.SignExt(OBJ_BITS, z3.Extract(OFF_BITS - 1, 0, p))


def pointer(obj: int, off: int = 0) -> Any:
    return z3.BitVecVal((obj << OFF_BITS) | off, PTR_BITS)


def load_bytes(mem: Any, p: Any, n: int) -> Any:
    """n bytes at p as one little-endian bitvector."""
    bs = [mem[p + i] for i in range(n)]
    return bs[0] if n == 1 else z3.Concat(*reversed(bs))


def store_bytes(mem: Any, p: Any, v: Any) -> Any:
    for i in range(v.size() // 8):
        mem = z3.Store(mem, p + i, z3.Extract(8 * i + 7, 8 * i, v))
    return mem


def in_bounds(p: Any, n: Any, size: Any, live: Any) -> Any:
    """p points into a live object with at least n bytes left (CBMC's r_ok)."""
    n = z3.BitVecVal(n, PTR_BITS) if isinstance(n, int) else n
    o, off = object_of(p), offset_of(p)
    end = z3.ZeroExt(1, off) + z3.ZeroExt(1, n)  # 65 bits: no wraparound
    return z3.And(
        z3.UGT(o, INVALID_OBJ), live[o], off >= 0, z3.ULE(end, z3.ZeroExt(1, size[o]))
    )


MAX_OBJECT_SIZE = 2 ** (OFF_BITS - 1)  # CBMC's __CPROVER_max_malloc_size


def valid(p: Any, n: Any) -> Any:
    """Precondition: p points to n accessible bytes of an object of the
    initial heap (no larger than CBMC allows, so offsets cannot overflow)."""
    return z3.And(
        in_bounds(p, n, SIZE, LIVE), z3.ULE(SIZE[object_of(p)], MAX_OBJECT_SIZE)
    )


def disjoint(p: Any, n: int, q: Any, m: int) -> Any:
    """[p, p+n) and [q, q+m) do not overlap."""
    return z3.Or(
        object_of(p) != object_of(q),
        offset_of(p) + n <= offset_of(q),
        offset_of(q) + m <= offset_of(p),
    )


# --- Types -------------------------------------------------------------------

BV_IDS = {cp.ID_signedbv, cp.ID_unsignedbv, cp.ID_c_bool, cp.ID_bv, cp.ID_pointer}


def width(t: cp.typet) -> int:
    return t.get_size_t(cp.ID_width)


def is_signed(t: cp.typet) -> bool:
    return t.id() == cp.ID_signedbv


def cast(v: Any, src: cp.typet, dst: cp.typet) -> Any:
    """C conversion between scalar types (typecast_exprt). Pointers are
    bitvectors, so pointer/integer casts keep the bits."""
    if dst.id() == cp.ID_bool:
        return v if src.id() == cp.ID_bool else v != 0
    if src.id() == cp.ID_bool:
        return z3.If(v, z3.BitVecVal(1, width(dst)), z3.BitVecVal(0, width(dst)))
    if src.id() not in BV_IDS or dst.id() not in BV_IDS:
        if src == dst:
            return v
        raise NotImplementedError(f"cast {src.id()} -> {dst.id()}")
    if dst.id() == cp.ID_c_bool:  # C's _Bool: any nonzero value becomes 1
        return z3.If(v != 0, z3.BitVecVal(1, width(dst)), z3.BitVecVal(0, width(dst)))
    return resize(v, width(dst), is_signed(src))


def resize(v: Any, w: int, signed: bool = False) -> Any:
    if w < v.size():
        return z3.Extract(w - 1, 0, v)
    if w > v.size():
        return (z3.SignExt if signed else z3.ZeroExt)(w - v.size(), v)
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
    ret: Any  # return value, if any
    vcs: list[tuple[str, Any]] = field(default_factory=list)  # (comment, VC)
    env: dict[str, Any] = field(default_factory=dict)  # variables not in memory
    addr: dict[str, Any] = field(default_factory=dict)  # variables in memory
    mem: Any = MEM
    size: Any = SIZE
    live: Any = LIVE
    dynamic: Any = DYNAMIC
    next_obj: int = INVALID_OBJ + 1

    def fork(self) -> Path:
        return replace(self, env=dict(self.env), addr=dict(self.addr))


class Interp:
    """Path-enumerating symbolic execution. `init` runs `__CPROVER_initialize`
    first, so globals start as C (and CBMC's library) expect."""

    def __init__(self, model: cp.goto_modelt, fuel: int = 100, init: bool = True):
        self.model = model
        self.functions = model.goto_functions.function_map
        self.symbols = model.symbol_table
        self.ns = cp.namespacet(self.symbols)
        self.fuel = fuel
        self.init = init
        self.solver = z3.Solver()
        self.addr_taken = self._address_taken()
        self._global: dict[str, bool] = {}

    # --- types and layout

    def follow(self, t: cp.typet) -> cp.typet:
        if t.id() == cp.ID_struct_tag:
            return self.ns.follow_tag(cp.to_struct_tag_type(t))
        if t.id() == cp.ID_union_tag:
            return self.ns.follow_tag(cp.to_union_tag_type(t))
        return t

    def bits(self, t: cp.typet) -> int:
        t = self.follow(t)
        if t.id() == cp.ID_bool:
            return 1
        if t.id() in BV_IDS:
            return width(t)
        if t.id() == cp.ID_empty:  # void: byte-sized, as in GCC
            return 8
        if t.id() == cp.ID_array:
            at = cp.to_array_type(t)
            n = cp.numeric_cast(at.size())
            if n is None:
                raise NotImplementedError("variable-length array")
            return n * self.bits(at.element_type())
        if t.id() in (cp.ID_struct, cp.ID_union):
            sizes = [
                self.bits(c.type()) for c in cp.to_struct_union_type(t).components()
            ]
            return sum(sizes) if t.id() == cp.ID_struct else max(sizes, default=0)
        raise NotImplementedError(f"size of {t.id()}")

    def nbytes(self, t: cp.typet) -> int:
        b = self.bits(t)
        if b % 8:
            raise NotImplementedError(f"{b}-bit object in memory")
        return b // 8

    def sort_of(self, t: cp.typet) -> z3.SortRef:
        t = self.follow(t)
        if t.id() == cp.ID_bool:
            return z3.BoolSort()
        if t.id() in BV_IDS:
            return z3.BitVecSort(width(t))
        if t.id() == cp.ID_array:
            at = cp.to_array_type(t)
            return z3.ArraySort(
                self.sort_of(at.index_type()), self.sort_of(at.element_type())
            )
        if t.id() in (cp.ID_struct, cp.ID_union):
            return z3.BitVecSort(self.bits(t))
        raise NotImplementedError(f"type {t.id()}")

    def member_offset(self, t: cp.typet, name: str) -> tuple[int, cp.typet]:
        """Bit offset and type of component `name`."""
        t = self.follow(t)
        off = 0
        for c in cp.to_struct_union_type(t).components():
            if c.get_name() == name:
                return off, c.type()
            if t.id() == cp.ID_struct:
                off += self.bits(c.type())
        raise KeyError(name)

    def to_bits(self, v: Any, t: cp.typet) -> Any:
        """A value as its in-memory bit image."""
        t = self.follow(t)
        if t.id() == cp.ID_bool:
            return z3.If(v, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
        if t.id() == cp.ID_array:
            at = cp.to_array_type(t)
            n, iw = cp.numeric_cast(at.size()) or 0, width(at.index_type())
            parts = [
                self.to_bits(z3.Select(v, z3.BitVecVal(i, iw)), at.element_type())
                for i in range(n)
            ]
            return parts[0] if n == 1 else z3.Concat(*reversed(parts))
        return v

    def from_bits(self, b: Any, t: cp.typet) -> Any:
        t = self.follow(t)
        if t.id() == cp.ID_bool:
            return b == 1
        if t.id() == cp.ID_array:
            at = cp.to_array_type(t)
            et, iw = at.element_type(), width(at.index_type())
            n, w = cp.numeric_cast(at.size()) or 0, self.bits(et)
            arr = z3.K(self.sort_of(at.index_type()), fresh("pad", self.sort_of(et)))
            for i in range(n):
                elem = self.from_bits(z3.Extract(w * i + w - 1, w * i, b), et)
                arr = z3.Store(arr, z3.BitVecVal(i, iw), elem)
            return arr
        return b

    def zero(self, t: cp.typet) -> Any:
        return self.from_bits(z3.BitVecVal(0, self.bits(t)), t)

    # --- memory

    def _address_taken(self) -> set[str]:
        """Variables that need to live in memory: those whose address is taken."""
        out: set[str] = set()

        def walk(e: cp.exprt) -> None:
            if e.id() == cp.ID_address_of:
                root = cp.to_address_of_expr(e).object()
                while root.id() in (cp.ID_index, cp.ID_member):
                    root = root.operands()[0]
                if root.id() == cp.ID_symbol and root.type().id() != cp.ID_code:
                    out.add(cp.to_symbol_expr(root).identifier())
            for op in e.operands():
                walk(op)

        for f in self.functions.values():
            for ins in f.body.instructions:
                walk(ins.code())
                if ins.has_condition():
                    walk(ins.condition())
        return out

    def is_global(self, name: str) -> bool:
        if name not in self._global:
            s = self.symbols.lookup(name)
            self._global[name] = s is not None and s.is_static_lifetime
        return self._global[name]

    def allocate(self, p: Path, size: Any, dynamic: bool) -> Any:
        """A fresh object of `size` bytes; returns its base pointer."""
        k = p.next_obj
        if k >= 2**OBJ_BITS:
            raise RuntimeError("out of object ids")
        p.next_obj = k + 1
        o = z3.BitVecVal(k, OBJ_BITS)
        p.cond = p.cond + [z3.Not(p.live[o])]  # not an object the inputs point to
        p.live = z3.Store(p.live, o, True)
        p.size = z3.Store(p.size, o, size)
        p.dynamic = z3.Store(p.dynamic, o, z3.BoolVal(dynamic))
        return pointer(k)

    def in_memory(self, e: cp.exprt) -> bool:
        i = e.id()
        if i == cp.ID_symbol:
            return cp.to_symbol_expr(e).identifier() in self.addr_taken
        if i == cp.ID_dereference:
            return True
        if i in (cp.ID_index, cp.ID_member):
            return self.in_memory(e.operands()[0])
        return False

    def address(self, e: cp.exprt, p: Path) -> Any:
        """The address of an lvalue that lives in memory."""
        i = e.id()
        if i == cp.ID_symbol:
            name = cp.to_symbol_expr(e).identifier()
            if name not in p.addr:
                if not self.is_global(name):
                    raise RuntimeError(f"address of {name} before its DECL")
                p.addr[name] = self.allocate(
                    p, z3.BitVecVal(self.nbytes(e.type()), PTR_BITS), False
                )
            return p.addr[name]
        if i == cp.ID_dereference:
            return self.ev(cp.to_dereference_expr(e).pointer(), p)
        if i == cp.ID_index:
            ie = cp.to_index_expr(e)
            k = self.ev(ie.index(), p)
            step = self.nbytes(e.type())
            return (
                self.address(ie.array(), p)
                + resize(k, PTR_BITS, is_signed(ie.index().type())) * step
            )
        if i == cp.ID_member:
            me = cp.to_member_expr(e)
            off, _ = self.member_offset(me.compound().type(), me.get_component_name())
            return self.address(me.compound(), p) + off // 8
        raise NotImplementedError(f"address of {i}")

    def load(self, p: Path, a: Any, t: cp.typet) -> Any:
        return self.from_bits(load_bytes(p.mem, a, self.nbytes(t)), t)

    def store(self, p: Path, a: Any, v: Any, t: cp.typet) -> None:
        p.mem = store_bytes(p.mem, a, self.to_bits(v, t))

    # --- expressions

    def ev(self, e: cp.exprt, p: Path) -> Any:
        """Evaluate an expression to z3 (z3's Python types are too loose to check)."""
        i, t, ops = e.id(), e.type(), e.operands()

        if i in (cp.ID_symbol, cp.ID_index, cp.ID_member, cp.ID_dereference) and (
            self.in_memory(e)
        ):
            return self.load(p, self.address(e, p), t)
        if i == cp.ID_symbol:
            name = cp.to_symbol_expr(e).identifier()
            if name not in p.env:  # a global no one wrote: C zero-initializes
                zero = self.init and self.is_global(name)
                p.env[name] = self.zero(t) if zero else fresh(name, self.sort_of(t))
            return p.env[name]
        if i == cp.ID_constant:
            value = cp.to_constant_expr(e).get_value()
            if t.id() == cp.ID_bool:
                return z3.BoolVal(value == cp.ID_true)
            if t.id() == cp.ID_pointer and value == cp.ID_NULL:
                return pointer(NULL_OBJ)
            return z3.BitVecVal(
                cp.bvrep2integer(value, width(t), is_signed(t)), width(t)
            )
        if i == cp.ID_side_effect:
            statement = cp.to_side_effect_expr(e).get_statement()
            if statement == cp.ID_nondet:
                return fresh("nondet", self.sort_of(t))
            if statement == cp.ID_allocate:  # malloc's primitive
                size = resize(self.ev(ops[0], p), PTR_BITS)
                base = self.allocate(p, size, dynamic=True)
                zero_init = self.ev(ops[1], p)
                a = z3.Const("a", Addr)
                p.mem = z3.Lambda(
                    [a],
                    z3.If(
                        z3.And(zero_init, object_of(a) == object_of(base)),
                        z3.BitVecVal(0, 8),
                        p.mem[a],
                    ),
                )
                return base
            raise NotImplementedError(f"side effect {statement}")
        if i == cp.ID_nondet_symbol:
            return fresh(cp.to_nondet_symbol_expr(e).get_identifier(), self.sort_of(t))
        if i == cp.ID_address_of:
            return self.address(cp.to_address_of_expr(e).object(), p)
        if i == cp.ID_typecast:
            op = ops[0]
            return cast(self.ev(op, p), op.type(), t)
        if i == cp.ID_if:
            c, a, b = (self.ev(x, p) for x in ops)
            return z3.If(c, a, b)
        if i == cp.ID_member:  # of a struct value
            me = cp.to_member_expr(e)
            off, ct = self.member_offset(me.compound().type(), me.get_component_name())
            whole = self.ev(me.compound(), p)
            return self.from_bits(z3.Extract(off + self.bits(ct) - 1, off, whole), ct)

        xs: list[Any] = [self.ev(x, p) for x in ops]
        signed = bool(ops) and is_signed(ops[0].type())

        if i in (cp.ID_plus, cp.ID_minus) and t.id() == cp.ID_pointer:
            step = self.nbytes(cp.to_pointer_type(t).base_type())
            k = 0 if ops[0].type().id() == cp.ID_pointer else 1
            offs = [
                resize(x, PTR_BITS, is_signed(o.type())) * step
                for j, (x, o) in enumerate(zip(xs, ops))
                if j != k
            ]
            return (
                xs[k] + _fold(lambda a, b: a + b, offs)
                if i == cp.ID_plus
                else (xs[k] - offs[0])
            )
        if i == cp.ID_minus and ops[0].type().id() == cp.ID_pointer:  # p - q
            step = self.nbytes(cp.to_pointer_type(ops[0].type()).base_type())
            return resize((xs[0] - xs[1]) / step, width(t), True)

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
                return z3.K(self.sort_of(cp.to_array_type(t).index_type()), xs[0])
            case cp.ID_array:
                at = cp.to_array_type(t)
                arr = z3.K(
                    self.sort_of(at.index_type()),
                    fresh("pad", self.sort_of(at.element_type())),
                )
                for k, x in enumerate(xs):
                    arr = z3.Store(arr, z3.BitVecVal(k, width(at.index_type())), x)
                return arr
            case cp.ID_struct:
                parts = [self.to_bits(x, o.type()) for x, o in zip(xs, ops)]
                return parts[0] if len(parts) == 1 else z3.Concat(*reversed(parts))
            case cp.ID_overflow_plus:
                return _overflow("+", xs[0], xs[1], ops[0].type())
            case cp.ID_overflow_minus:
                return _overflow("-", xs[0], xs[1], ops[0].type())
            case cp.ID_overflow_mult:
                return _overflow("*", xs[0], xs[1], ops[0].type())
            case cp.ID_pointer_object:
                return resize(object_of(xs[0]), width(t))
            case cp.ID_pointer_offset:
                return resize(offset_of(xs[0]), width(t), True)
            case cp.ID_object_size:
                return resize(p.size[object_of(xs[0])], width(t))
            case cp.ID_is_invalid_pointer:
                return object_of(xs[0]) == INVALID_OBJ
            case cp.ID_is_dynamic_object:
                return p.dynamic[object_of(xs[0])]
            case cp.ID_r_ok | cp.ID_w_ok | cp.ID_rw_ok:
                return in_bounds(xs[0], resize(xs[1], PTR_BITS), p.size, p.live)
        raise NotImplementedError(f"expression {i}: {e}")

    def assign(self, lhs: cp.exprt, value: Any, p: Path) -> None:
        if self.in_memory(lhs):
            self.store(p, self.address(lhs, p), value, lhs.type())
        elif lhs.id() == cp.ID_symbol:
            p.env[cp.to_symbol_expr(lhs).identifier()] = value
        elif lhs.id() == cp.ID_index:
            ie = cp.to_index_expr(lhs)
            arr = self.ev(ie.array(), p)
            self.assign(ie.array(), z3.Store(arr, self.ev(ie.index(), p), value), p)
        elif lhs.id() == cp.ID_member:  # of a struct value: splice the bits
            me = cp.to_member_expr(lhs)
            off, ct = self.member_offset(me.compound().type(), me.get_component_name())
            whole, w = self.ev(me.compound(), p), self.bits(ct)
            parts = [self.to_bits(value, ct)]
            if off + w < whole.size():
                parts.insert(0, z3.Extract(whole.size() - 1, off + w, whole))
            if off > 0:
                parts.append(z3.Extract(off - 1, 0, whole))
            self.assign(
                me.compound(), z3.Concat(*parts) if len(parts) > 1 else parts[0], p
            )
        else:
            raise NotImplementedError(f"lvalue {lhs.id()}")

    def bind(self, p: Path, name: str, value: Any) -> None:
        """Give a parameter its value on function entry."""
        if name in self.addr_taken:
            t = self.symbols[name].type
            p.addr[name] = self.allocate(
                p, z3.BitVecVal(self.nbytes(t), PTR_BITS), False
            )
            self.store(p, p.addr[name], value, t)
        else:
            p.env[name] = value

    # --- execution

    def _feasible(self, cond: list[Any]) -> bool:
        c = z3.simplify(z3.And(*cond)) if cond else z3.BoolVal(True)
        if z3.is_false(c):
            return False
        if z3.is_true(c):
            return True
        return self.solver.check(c) != z3.unsat

    def run(
        self,
        name: str,
        args: dict[str, Any] | None = None,
        pre: list[Any] | None = None,
    ) -> list[Path]:
        """All feasible paths through function `name` under precondition `pre`.
        Missing parameters become free constants named by their identifier."""
        f = self.functions[name]
        starts = [Path(list(pre or []), None)]
        init = self.functions.get("__CPROVER_initialize")
        if self.init and init is not None and init.body_available():
            starts = self._run_blocks(init.body, starts[0])
        out: list[Path] = []
        for p in starts:
            p.ret = None
            for param in f.parameter_identifiers:
                v = (args or {}).get(param)
                if v is None:
                    v = z3.Const(param, self.sort_of(self.symbols[param].type))
                self.bind(p, param, v)
            out += self._run_blocks(f.body, p)
        return out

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
                g = self.ev(last.condition(), p)
                taken = p.fork()
                taken.cond = p.cond + [g]
                if self._feasible(taken.cond):
                    yield last.get_target(), taken
                p.cond = p.cond + [z3.Not(g)]
                if self._feasible(p.cond):
                    yield True, p
            else:
                yield True, p

    def _step(self, ins: cp.instructiont, p: Path) -> list[Path]:
        match ins.type():
            case cp.DECL:
                s = ins.decl_symbol()
                name = s.identifier()
                if name in self.addr_taken:  # a fresh object, contents arbitrary
                    size = z3.BitVecVal(self.nbytes(s.type()), PTR_BITS)
                    p.addr[name] = self.allocate(p, size, False)
                else:
                    p.env[name] = fresh(name, self.sort_of(s.type()))
            case cp.DEAD:
                name = ins.dead_symbol().identifier()
                if name in p.addr:
                    p.live = z3.Store(p.live, object_of(p.addr[name]), False)
            case cp.ASSIGN:
                self.assign(ins.assign_lhs(), self.ev(ins.assign_rhs(), p), p)
            case cp.ASSUME:
                p.cond = p.cond + [self.ev(ins.condition(), p)]
            case cp.ASSERT:
                vc = z3.Implies(z3.And(*p.cond), self.ev(ins.condition(), p))
                p.vcs = p.vcs + [(ins.source_location().get_comment(), vc)]
            case cp.SET_RETURN_VALUE:
                p.ret = self.ev(ins.return_value(), p)
            case cp.FUNCTION_CALL:
                return self._call(ins, p)
            case cp.SKIP | cp.LOCATION | cp.GOTO | cp.END_FUNCTION:
                pass
            case t:
                raise NotImplementedError(f"instruction {t}")
        return [p]

    def _call(self, ins: cp.instructiont, p: Path) -> list[Path]:
        if ins.call_function().id() != cp.ID_symbol:
            raise NotImplementedError("call through a function pointer")
        name = cp.to_symbol_expr(ins.call_function()).identifier()
        lhs = ins.call_lhs()
        args = [self.ev(a, p) for a in ins.call_arguments()]
        if name == "__CPROVER_deallocate":  # as in CBMC's library (stdlib.c)
            tracked = p.env.get("__CPROVER_deallocated", pointer(NULL_OBJ))
            p.env["__CPROVER_deallocated"] = z3.If(
                fresh("record_free", z3.BoolSort()), args[0], tracked
            )
            p.live = z3.Store(p.live, object_of(args[0]), False)
            return [p]
        f = self.functions.get(name)
        if f is None or not f.body_available():  # no body: nondet result
            if lhs.is_not_nil():
                self.assign(lhs, fresh(name, self.sort_of(lhs.type())), p)
            return [p]
        # the callee sees the caller's globals and memory, not its locals
        callee = p.fork()
        callee.ret = None
        callee.env = {k: v for k, v in p.env.items() if self.is_global(k)}
        callee.addr = {k: v for k, v in p.addr.items() if self.is_global(k)}
        for param, v in zip(f.parameter_identifiers, args):
            self.bind(callee, param, v)
        out = []
        for q in self._run_blocks(f.body, callee):
            r = replace(q, ret=p.ret, env=dict(p.env), addr=dict(p.addr))
            r.env.update({k: v for k, v in q.env.items() if self.is_global(k)})
            r.addr.update({k: v for k, v in q.addr.items() if self.is_global(k)})
            if lhs.is_not_nil() and q.ret is not None:
                self.assign(lhs, q.ret, r)
            out.append(r)
        return out


def summary(paths: list[Path]) -> Any:
    """Return value as one expression: nested ifs over the path conditions."""
    rets = [(z3.And(*p.cond), p.ret) for p in paths if p.ret is not None]
    out = rets[-1][1]
    for c, r in reversed(rets[:-1]):
        out = z3.If(c, r, out)
    return out
