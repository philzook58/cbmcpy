"""The test-only interpreter's memory model (CBMC's object/offset pointers).

Each test runs CBMC's own pointer checks (`goto_check_c`) and malloc/free
models (`link_to_library`) through the interpreter, and checks the results
with z3."""

import z3
from goto_z3 import MEM, Interp, disjoint, load_bytes, summary, valid


def failing(paths) -> list[str]:
    """Comments of the assertions that do not hold on some path."""
    out = set()
    for p in paths:
        for comment, vc in p.vcs:
            s = z3.Solver()
            s.add(z3.Not(vc))
            if s.check() != z3.unsat:
                out.add(comment)
    return sorted(out)


def proved(claim) -> bool:
    s = z3.Solver()
    s.add(z3.Not(claim))
    return s.check() == z3.unsat


def ptr(name):
    return z3.BitVec(name, 64)


def int_at(mem, p):
    return load_bytes(mem, p, 4)


def test_locals_whose_address_is_taken(mem_model):
    it = Interp(mem_model)
    for name, expected in [("swap_local", 21), ("local_array", 3)]:
        paths = it.run(name)
        assert failing(paths) == []
        assert z3.simplify(summary(paths)).as_signed_long() == expected


def test_parameter_bytes_are_little_endian(mem_model):
    x = z3.BitVec("low_byte::x", 32)
    paths = Interp(mem_model).run("low_byte")
    assert failing(paths) == []
    assert proved(summary(paths) == x & 0xFF)


def test_swap(mem_model):
    a, b = ptr("swap::a"), ptr("swap::b")
    sep = z3.Or(a == b, disjoint(a, 4, b, 4))
    (p,) = Interp(mem_model).run("swap", pre=[valid(a, 4), valid(b, 4), sep])
    assert failing([p]) == []
    pre = z3.And(*p.cond)
    assert proved(z3.Implies(pre, int_at(p.mem, a) == int_at(MEM, b)))
    assert proved(z3.Implies(pre, int_at(p.mem, b) == int_at(MEM, a)))
    # without the preconditions, CBMC's checks fail
    assert "dereference failure: pointer NULL in *a" in failing(
        Interp(mem_model).run("swap")
    )


def test_swap_partial_overlap_is_not_a_swap(mem_model):
    a, b = ptr("swap::a"), ptr("swap::b")
    (p,) = Interp(mem_model).run("swap", pre=[valid(a, 4), valid(b, 4), b == a + 1])
    assert failing([p]) == []  # memory safe ...
    # *b is written last, so *a was partly overwritten
    assert not proved(z3.Implies(z3.And(*p.cond), int_at(p.mem, a) == int_at(MEM, b)))


def test_struct_through_pointer(mem_model):
    s, dx = ptr("move::p"), z3.BitVec("move::dx", 32)
    (p,) = Interp(mem_model).run("move", pre=[valid(s, 8)])
    assert failing([p]) == []
    assert proved(int_at(p.mem, s) == int_at(MEM, s) + dx)
    assert proved(int_at(p.mem, s + 4) == int_at(MEM, s + 4))


def test_struct_values(mem_model):
    it = Interp(mem_model)
    pt = z3.BitVec("norm1::p", 64)
    r = summary(it.run("norm1"))
    assert proved(r == z3.Extract(31, 0, pt) + z3.Extract(63, 32, pt))
    x, y = z3.BitVecs("make::x make::y", 32)
    r = summary(it.run("make"))
    assert proved(r == z3.Concat(y + 1, x))  # y is the high half: little endian


def test_array_access_in_bounds(mem_model):
    a, i = ptr("get::a"), z3.BitVec("get::i", 32)
    pre = [valid(a, 40), 0 <= i, i < 10]
    paths = Interp(mem_model).run("get", pre=pre)
    assert failing(paths) == []
    assert proved(
        z3.Implies(
            z3.And(*pre), summary(paths) == int_at(MEM, a + 4 * z3.SignExt(32, i))
        )
    )
    # one element past the end is caught by the bounds check
    paths = Interp(mem_model).run("get", pre=[valid(a, 40), i == 10])
    assert failing(paths) == [
        "dereference failure: pointer outside object bounds in a[(signed long int)i]"
    ]


def test_copy_loop(mem_model):
    dst, src, n = ptr("copy::dst"), ptr("copy::src"), z3.BitVec("copy::n", 32)
    pre = [0 <= n, n <= 4, valid(dst, 4), valid(src, 4), disjoint(dst, 4, src, 4)]
    paths = Interp(mem_model).run("copy", pre=pre)
    assert failing(paths) == []
    for p in paths:
        for k in range(4):
            same = p.mem[dst + k] == MEM[src + k]
            assert proved(z3.Implies(z3.And(*p.cond), z3.Implies(k < n, same)))


def test_malloc_and_free(mem_model):
    v = z3.BitVec("unbox::v", 32)
    paths = Interp(mem_model).run("unbox")
    assert len(paths) > 1  # malloc may fail: CBMC's library returns NULL then
    assert failing(paths) == []  # including free's own preconditions
    assert proved(z3.Or(summary(paths) == v, summary(paths) == 0))
    assert not proved(summary(paths) == v)


def test_use_after_free_and_dangling_pointer(mem_model):
    it = Interp(mem_model)
    assert failing(it.run("use_after_free")) == [
        "dereference failure: deallocated dynamic object in *p"
    ]
    assert failing(it.run("read_dangling")) == [
        "dereference failure: dead object in *p"
    ]
