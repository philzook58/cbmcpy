"""The test-only goto->z3 interpreter: proofs, and agreement with native C."""

import random
import shutil
import subprocess

import pytest
import z3
from goto_z3 import Interp, summary

import cbmcpy as cp

INT_MIN, INT_MAX = -(2**31), 2**31 - 1


def params(model, name):
    f = model.goto_functions.function_map[name]
    return [
        z3.BitVec(p, model.symbol_table[p].type.get_size_t(cp.ID_width))
        for p in f.parameter_identifiers
    ]


def ret_of(model, name, pre=None):
    paths = Interp(model).run(name, pre=pre)
    return summary(paths), paths


def proved(claim) -> bool:
    s = z3.Solver()
    s.add(z3.Not(claim))
    return s.check() == z3.unsat


def test_max(scalar_model):
    a, b = params(scalar_model, "max")
    r, _ = ret_of(scalar_model, "max")
    assert proved(z3.And(r >= a, r >= b, z3.Or(r == a, r == b)))


def test_clamp(scalar_model):
    x, lo, hi = params(scalar_model, "clamp")
    r, _ = ret_of(scalar_model, "clamp")
    assert proved(z3.Implies(lo <= hi, z3.And(lo <= r, r <= hi)))
    assert proved(z3.Implies(z3.And(lo <= x, x <= hi), r == x))


def test_avg_is_floor_of_mean(scalar_model):
    a, b = params(scalar_model, "avg")
    r, _ = ret_of(scalar_model, "avg")
    wide = (z3.SignExt(1, a) + z3.SignExt(1, b)) >> 1  # exact in 33 bits
    assert proved(z3.SignExt(1, r) == wide)


def test_unsigned_wraparound(scalar_model):
    a, b = params(scalar_model, "wrap")
    r, _ = ret_of(scalar_model, "wrap")
    assert proved(z3.Implies(z3.ULT(a, b), z3.UGT(r, a)))


def test_sumn_bounded_loop(scalar_model):
    (n,) = params(scalar_model, "sumn")
    r, paths = ret_of(scalar_model, "sumn", pre=[0 <= n, n <= 20])
    assert len(paths) == 21  # one path per loop trip count
    assert proved(z3.Implies(z3.And(0 <= n, n <= 20), 2 * r == n * (n + 1)))


def test_popcount_bounded(scalar_model):
    (x,) = params(scalar_model, "popcount")
    r, _ = ret_of(scalar_model, "popcount", pre=[z3.ULT(x, 256)])
    assert proved(z3.Implies(z3.ULT(x, 256), z3.ULE(r, 8)))


def test_call(scalar_model):
    (x,) = params(scalar_model, "call_twice")
    r, _ = ret_of(scalar_model, "call_twice")
    assert proved(r == 2 * x + 1)


def test_goto_check_c_finds_abs_overflow(scalar_model):
    cp.goto_check_c({"signed-overflow-check": True}, scalar_model)
    (x,) = params(scalar_model, "abs_int")
    paths = Interp(scalar_model).run("abs_int")
    vcs = [vc for p in paths for _, vc in p.vcs]
    assert vcs
    s = z3.Solver()
    s.add(z3.Not(z3.And(*vcs)))
    assert s.check() == z3.sat
    assert s.model().eval(x).as_signed_long() == INT_MIN  # the only bad input
    assert proved(z3.Implies(x != INT_MIN, z3.And(*vcs)))


# --- Differential testing against the native compiler -------------------------

CASES = {
    # name: (argument generator, C printf conversion of the result)
    "max": (lambda r: [r.randint(INT_MIN, INT_MAX) for _ in range(2)], "%d"),
    "abs_int": (lambda r: [r.randint(INT_MIN + 1, INT_MAX)], "%d"),
    "clamp": (
        lambda r: [
            r.randint(-100, 100),
            *sorted(r.randint(-100, 100) for _ in range(2)),
        ],
        "%d",
    ),
    "avg": (lambda r: [r.randint(INT_MIN, INT_MAX) for _ in range(2)], "%d"),
    "popcount": (lambda r: [r.randint(0, 2**32 - 1)], "%u"),
    "sumn": (lambda r: [r.randint(-3, 40)], "%d"),
    "wrap": (lambda r: [r.randint(0, 2**32 - 1) for _ in range(2)], "%u"),
    "sdiv": (
        lambda r: [r.randint(-1000, 1000), r.choice([-7, -2, -1, 1, 3, 10])],
        "%d",
    ),
    "smod": (
        lambda r: [r.randint(-1000, 1000), r.choice([-7, -2, -1, 1, 3, 10])],
        "%d",
    ),
    "udiv": (lambda r: [r.randint(0, 2**32 - 1), r.randint(1, 2**32 - 1)], "%u"),
    "narrow": (lambda r: [r.randint(INT_MIN, INT_MAX)], "%d"),
    "widen": (lambda r: [r.randint(INT_MIN, INT_MAX)], "%ld"),
    "widen_u": (lambda r: [r.randint(0, 2**32 - 1)], "%lu"),
    "sar": (lambda r: [r.randint(INT_MIN, INT_MAX), r.randint(0, 31)], "%d"),
    "shl": (lambda r: [r.randint(0, 2**32 - 1), r.randint(0, 31)], "%u"),
    "nonzero": (lambda r: [r.choice([0, 1, -1, 5, INT_MIN])], "%d"),
    "arr_sum": (lambda r: [], "%d"),
    "call_twice": (lambda r: [r.randint(-1000, 1000)], "%d"),
}


@pytest.fixture(scope="module")
def native(tmp_path_factory, c_dir):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("needs a C compiler")
    rng = random.Random(1234)
    inputs = {name: [gen(rng) for _ in range(20)] for name, (gen, _) in CASES.items()}
    lines = []
    for name, (_, fmt) in CASES.items():
        for args in inputs[name]:
            call = (
                f"{name}({', '.join(f'({a})' if a >= 0 else f'({a}LL)' for a in args)})"
            )
            lines.append(f'  printf("{fmt}\\n", {call});')
    src = tmp_path_factory.mktemp("native") / "harness.c"
    src.write_text(
        f'#include <stdio.h>\n#include "{c_dir / "scalar.c"}"\n'
        "int main(void) {\n" + "\n".join(lines) + "\n  return 0;\n}\n"
    )
    exe = src.with_suffix("")
    subprocess.run([cc, "-O0", "-fwrapv", "-o", str(exe), str(src)], check=True)
    out = iter(
        subprocess.run(
            [str(exe)], check=True, capture_output=True, text=True
        ).stdout.split()
    )
    return {name: [(args, int(next(out))) for args in inputs[name]] for name in CASES}


@pytest.mark.parametrize("name", sorted(CASES))
def test_matches_native(scalar_model, native, name):
    interp = Interp(scalar_model)
    f = scalar_model.goto_functions.function_map[name]
    ret_type = cp.to_code_type(scalar_model.symbol_table[name].type).return_type()
    w = ret_type.get_size_t(cp.ID_width)
    for args, expected in native[name]:
        vals = {
            p: z3.BitVecVal(
                a, scalar_model.symbol_table[p].type.get_size_t(cp.ID_width)
            )
            for p, a in zip(f.parameter_identifiers, args)
        }
        r = z3.simplify(summary(interp.run(name, vals)))
        assert z3.is_bv_value(r), (name, args, r)
        assert r.as_long() == expected % 2**w, (name, args)


def test_kdrag_proof(scalar_model):
    kd = pytest.importorskip("kdrag")
    a, b = params(scalar_model, "max")
    r, _ = ret_of(scalar_model, "max")
    pf = kd.prove(z3.ForAll([a, b], r >= a))
    assert pf is not None
