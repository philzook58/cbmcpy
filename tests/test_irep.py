import pytest

import cbmcpy as cp


def all_exprs(model: cp.goto_modelt):
    for f in model.goto_functions.function_map.values():
        for ins in f.body.instructions:
            yield ins.code()
            if ins.has_condition():
                yield ins.condition()


def walk(i: cp.irept):
    """Generic traversal via id/get_sub/get_named_sub only."""
    yield i
    for s in i.get_sub():
        yield from walk(s)
    for s in i.get_named_sub().values():
        yield from walk(s)


def test_id_table_is_generated():
    ids = {n for n in dir(cp) if n.startswith("ID_")}
    assert len(ids) > 900
    assert cp.ID_plus == "+"
    assert cp.ID_unary_minus == "unary-"
    assert cp.ID_C_source_location == "#source_location"
    assert cp.ID_symbol == "symbol"


def test_generic_walk_reaches_everything(scalar_model):
    nodes = [n for e in all_exprs(scalar_model) for n in walk(e)]
    assert len(nodes) > 1000
    assert all(isinstance(n.id(), str) for n in nodes)
    assert any(n.id() == cp.ID_signedbv for n in nodes)


def test_operands_are_unnamed_subs(scalar_model):
    for e in all_exprs(scalar_model):
        assert [o.id() for o in e.operands()] == [s.id() for s in e.get_sub()]


def test_named_attributes():
    t = cp.signedbv_typet(32)
    assert t.get(cp.ID_width) == "32"
    assert t.get_size_t(cp.ID_width) == 32
    assert cp.to_bitvector_type(t).get_width() == 32
    assert cp.to_signedbv_type(t).smallest() == -(2**31)
    assert cp.to_signedbv_type(t).largest() == 2**31 - 1


@pytest.mark.parametrize(
    "value,width,signed",
    [
        (0, 8, True),
        (-1, 8, True),
        (-128, 8, True),
        (255, 8, False),
        (-(2**127), 128, True),
        (2**128 - 1, 128, False),
        (12345678901234567890, 64, False),
    ],
)
def test_bvrep_roundtrip(value, width, signed):
    rep = cp.integer2bvrep(value, width)
    assert cp.bvrep2integer(rep, width, signed) == value


def test_constants():
    c = cp.from_integer(-5, cp.signedbv_typet(8))
    assert c.id() == cp.ID_constant
    assert cp.to_constant_expr(c).get_value() == "FB"
    assert cp.numeric_cast(c) == -5
    assert cp.numeric_cast(cp.symbol_exprt("x", cp.signedbv_typet(8))) is None


def test_construct_and_print():
    t = cp.signedbv_typet(32)
    x, y = cp.symbol_exprt("x", t), cp.symbol_exprt("y", t)
    e = cp.exprt(cp.ID_plus, t, [x, y])
    assert str(e) == "x + y"
    assert cp.from_expr(e) == "x + y"
    assert [cp.to_symbol_expr(o).identifier() for o in e.operands()] == ["x", "y"]


def test_equality_and_hash_ignore_comments():
    t = cp.signedbv_typet(32)
    a = cp.symbol_exprt("x", t)
    b = cp.symbol_exprt("x", t)
    b.set(cp.ID_C_source_location, "somewhere")  # '#' attributes are comments
    assert a == b and hash(a) == hash(b)
    assert not a.full_eq(b)
    assert a != cp.symbol_exprt("y", t)


def test_python_copies_are_independent(scalar_model):
    ins = scalar_model.goto_functions.function_map["max"].body.instructions
    rv = next(i for i in ins if i.is_set_return_value())
    e = rv.return_value()
    e.set("comment_free_attr", "changed")
    assert rv.return_value() != e


def test_bad_cast_is_type_error():
    c = cp.from_integer(1, cp.signedbv_typet(8))
    with pytest.raises(TypeError, match="cannot cast 'constant'"):
        cp.to_symbol_expr(c)


def test_invariant_violation_raises_instead_of_abort(scalar_model):
    ins = scalar_model.goto_functions.function_map["max"].body.instructions
    decl_or_other = next(i for i in ins if not i.is_assign())
    with pytest.raises(cp.InvariantFailed):
        decl_or_other.assign_lhs()
    # the interpreter is still alive and the model is still usable
    assert len(ins) > 0


def test_struct_types_via_namespace(c_dir):
    model = cp.initialize_goto_model([str(c_dir / "misc.c")])
    ns = cp.namespacet(model.symbol_table)
    param = model.symbol_table["norm1::p"]
    tag = cp.to_struct_tag_type(param.type)
    st = cp.to_struct_type(ns.follow_tag(tag))
    assert [c.get_name() for c in st.components()] == ["x", "y"]
    assert cp.from_type(ns, "norm1", param.type) == "struct point"


def test_function_contract_clauses(c_dir):
    model = cp.initialize_goto_model([str(c_dir / "contract.c")])
    # The C front end keeps contracts on a separate `contract::` symbol.
    assert not cp.to_code_with_contract_type(
        model.symbol_table["inc"].type
    ).has_contract()
    contract = cp.to_code_with_contract_type(model.symbol_table["contract::inc"].type)
    assert contract.has_contract()
    (requires,) = contract.c_requires()
    (ensures,) = contract.c_ensures()
    clause = cp.to_lambda_expr(ensures)
    assert [v.identifier() for v in clause.variables()] == [
        "__CPROVER_return_value",
        "inc::x",
    ]
    assert str(clause.where()) == "__CPROVER_return_value = inc::x + 1"
    assert str(cp.to_lambda_expr(requires).where()) == "inc::x < 100"


def test_enforce_contract_and_rewrite_rw_ok(c_dir):
    model = cp.initialize_goto_model([str(c_dir / "contract.c")], {"function": "bump"})
    cp.remove_function_pointers(model)
    cp.ensure_one_backedge_per_target(model)
    contracts = cp.code_contractst(model, cp.loop_contract_configt())
    contracts.enforce_contracts({"bump"})
    # The wrapper keeps the name; the original body is renamed.
    functions = model.goto_functions.function_map
    assert "__CPROVER_contracts_original_bump" in functions
    comments = [
        i.source_location().get_comment()
        for i in functions["__CPROVER_contracts_original_bump"].body.instructions
        if i.is_assert()
    ]
    assert "Check that *p is assignable" in comments

    cp.rewrite_rw_ok(model)
    (assume,) = [i for i in functions["bump"].body.instructions if i.is_assume()]
    rw_ok = cp.to_prophecy_r_or_w_ok_expr(assume.condition())
    assert str(rw_ok.pointer()) == "bump::tmp_cc"
    lowered = str(rw_ok.lower(cp.namespacet(model.symbol_table)))
    assert "__CPROVER_dead_object" in lowered and "object_size" in lowered
