from collections import Counter

import pytest
from goto_z3 import basic_blocks

import cbmcpy as cp


def instruction_types(model, name):
    return [i.type() for i in model.goto_functions.function_map[name].body.instructions]


def test_sumn_shape(scalar_model):
    prog = scalar_model.goto_functions.function_map["sumn"].body
    kinds = Counter(i.type() for i in prog.instructions)
    assert kinds[cp.DECL] == 2 and kinds[cp.SET_RETURN_VALUE] == 1
    assert prog.instructions[-1].is_end_function()
    assert any(i.is_backwards_goto() for i in prog.instructions)


def test_successors_targets_and_is_target(scalar_model):
    for f in scalar_model.goto_functions.function_map.values():
        ins = f.body.instructions
        targeted = {t for i in ins for t in i.targets}
        for k, i in enumerate(ins):
            succ = f.body.get_successors(i)
            nxt = ins[k + 1 : k + 2]
            if i.is_end_function():
                assert succ == []
            elif i.is_goto():
                expected = list(i.targets) + ([] if i.condition() == True else nxt)
                assert set(succ) == set(expected)
            elif i.is_assume() and i.condition() == False:
                assert succ == []
            else:
                assert succ == nxt
            assert i.is_target() == (i in targeted)


def test_incoming_edges(scalar_model):
    prog = scalar_model.goto_functions.function_map["popcount"].body
    prog.compute_incoming_edges()
    for i in prog.instructions:
        for s in prog.get_successors(i):
            assert i in s.incoming_edges


def test_basic_blocks(scalar_model):
    prog = scalar_model.goto_functions.function_map["popcount"].body
    blocks = basic_blocks(prog)
    assert [i for b in blocks for i in b] == prog.instructions
    leaders = {b[0] for b in blocks}
    for b in blocks:
        for i in b[:-1]:  # inside a block control just falls through
            assert len(prog.get_successors(i)) == 1
        for s in prog.get_successors(b[-1]):
            assert s in leaders


def test_instruction_accessors(scalar_model):
    ins = scalar_model.goto_functions.function_map["clamp"].body.instructions
    assign = next(i for i in ins if i.is_set_return_value())
    assert assign.return_value().type() == cp.signedbv_typet(32)
    loc = assign.source_location()
    assert loc.get_file().endswith("scalar.c") and int(loc.get_line()) > 0
    assert all(isinstance(i.location_number, int) for i in ins)
    assert "clamp" in str(scalar_model.goto_functions.function_map["clamp"].body)


def test_remove_returns(scalar_model):
    cp.remove_returns(scalar_model)
    assert cp.SET_RETURN_VALUE not in instruction_types(scalar_model, "max")
    assert "max#return_value" in scalar_model.symbol_table
    cp.restore_returns(scalar_model)
    assert cp.SET_RETURN_VALUE in instruction_types(scalar_model, "max")


def test_goto_check_c_adds_assertions(scalar_model):
    before = instruction_types(scalar_model, "abs_int").count(cp.ASSERT)
    cp.goto_check_c({"signed-overflow-check": True}, scalar_model)
    after = instruction_types(scalar_model, "abs_int").count(cp.ASSERT)
    assert after > before


def test_goto_inline(c_dir):
    model = cp.initialize_goto_model(
        [str(c_dir / "scalar.c")], {"function": "call_twice"}
    )
    start = cp.goto_functionst.entry_point()
    assert cp.FUNCTION_CALL in instruction_types(model, "call_twice")
    cp.goto_inline(model)  # inlines everything reachable from the entry point
    calls = [
        i
        for i in model.goto_functions.function_map[start].body.instructions
        if i.is_function_call()
    ]
    names = {cp.to_symbol_expr(i.call_function()).identifier() for i in calls}
    assert not names & {"call_twice", "twice"}


def test_goto_partial_inline(scalar_model):
    cp.goto_partial_inline(scalar_model, 100)
    assert cp.FUNCTION_CALL not in instruction_types(scalar_model, "call_twice")


def test_remove_skip(scalar_model):
    before = len(scalar_model.goto_functions.function_map["sumn"].body)
    cp.remove_skip(scalar_model)
    after_types = instruction_types(scalar_model, "sumn")
    assert cp.SKIP not in after_types and len(after_types) < before


def test_link_to_library(c_dir):
    # like CBMC, only functions reachable from the entry point are linked
    model = cp.initialize_goto_model([str(c_dir / "misc.c")], {"function": "alloc"})
    fm = model.goto_functions.function_map
    assert "malloc" not in fm or not fm["malloc"].body_available()
    cp.link_to_library(model)
    assert model.goto_functions.function_map["malloc"].body_available()


def test_symbols(c_dir):
    model = cp.initialize_goto_model([str(c_dir / "misc.c")])
    st = model.symbol_table
    g = st["global_counter"]
    assert g.is_static_lifetime and not g.is_function()
    assert g.base_name == "global_counter" and g.mode == "C"
    assert st.lookup("no_such_symbol") is None
    assert cp.to_symbol_expr(g.symbol_expr()).identifier() == "global_counter"
    assert len(st) == len(list(st))


def test_instructions_go_stale_after_a_pass(scalar_model):
    prog = scalar_model.goto_functions.function_map["sumn"].body
    old = prog.instructions
    skip = next(i for i in old if i.is_skip())
    cp.remove_skip(scalar_model)  # erases that instruction from the list
    with pytest.raises(RuntimeError, match="stale instructiont"):
        skip.is_skip()
    with pytest.raises(RuntimeError, match="stale instructiont"):
        old[0].type()
    fresh = prog.instructions  # reading again is fine; the program is still valid
    assert not any(i.is_skip() for i in fresh)


def test_instruction_keeps_model_alive(c_dir):
    import gc

    model = cp.initialize_goto_model([str(c_dir / "sumn.c")], {"function": "sumn"})
    ins = model.goto_functions.function_map["sumn"].body.instructions[4]
    del model
    gc.collect()
    assert ins.is_goto() and str(ins.condition())


def test_layout(c_dir):
    model = cp.initialize_goto_model([str(c_dir / "mem.c")])
    ns = cp.namespacet(model.symbol_table)
    tag = model.symbol_table["norm1::p"].type
    assert cp.pointer_offset_bits(tag, ns) == 64
    assert cp.pointer_offset_size(tag, ns) == 8
    point = cp.to_struct_type(ns.follow_tag(cp.to_struct_tag_type(tag)))
    assert cp.member_offset_bits(point, "y", ns) == 32
    assert cp.member_offset(point, "y", ns) == 4
    size = cp.size_of_expr(tag, ns)
    assert size is not None and cp.numeric_cast(size) == 8
    int_ptr = model.symbol_table["deref::p"].type
    assert cp.pointer_offset_bits(int_ptr, ns) == 64


def test_find_symbols(scalar_model):
    body = scalar_model.goto_functions.function_map["clamp"].body
    guard = next(i for i in body.instructions if i.is_goto() and i.has_condition())
    assert cp.find_symbol_identifiers(guard.condition()) == {"clamp::x", "clamp::lo"}
    syms = cp.find_symbols(guard.condition())
    assert sorted(s.identifier() for s in syms) == ["clamp::lo", "clamp::x"]


def test_natural_loops(scalar_model):
    fm = scalar_model.goto_functions.function_map
    assert cp.natural_loops(fm["max"].body) == {}
    body = fm["sumn"].body
    ((head, loop),) = cp.natural_loops(body).items()
    instructions = body.instructions
    assert loop[0] == head and head.is_target()
    assert loop[-1].is_backwards_goto() and loop[-1].get_target() == head
    locs = [i.location_number for i in loop]
    assert locs == sorted(locs)
    assert all(i in instructions for i in loop)
