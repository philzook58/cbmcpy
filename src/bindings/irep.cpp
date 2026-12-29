// irept / exprt / typet, typed views, the ID_* table, arithmetic helpers.
//
// Everything in CBMC's IR is an irept: an id, a list of unnamed children
// (`get_sub`) and a sorted map of named children (`get_named_sub`). The
// generic accessors therefore reach every node; the typed views below are
// conveniences that mirror CBMC's `to_*_expr` / `to_*_type` casts.
//
// Python objects hold copies of ireps (copy-on-write, so copying is a
// reference-count bump). Mutating a Python copy never changes a goto model.
#include "common.h"

#include <nanobind/operators.h>

#include <util/arith_tools.h>
#include <util/bitvector_types.h>
#include <util/c_types.h>
#include <util/format_expr.h>
#include <util/format_type.h>
#include <util/irep.h>
#include <util/mathematical_expr.h>
#include <util/namespace.h>
#include <util/pointer_expr.h>
#include <util/source_location.h>
#include <util/std_code.h>
#include <util/std_expr.h>
#include <util/std_types.h>

#include <sstream>

namespace {

template <class T> std::string format_string(const T &x) {
  std::ostringstream out;
  out << format(x);
  return out.str();
}

/// Bind a typed view `T` (Python base class `Base`) plus its checked cast
/// function from any `Root` (exprt or typet), mirroring CBMC's
/// `to_symbol_expr` etc. `can_cast` decides validity, as in CBMC.
template <class T, class Base, class Root, class CanCast>
nb::class_<T, Base> bind_view(nb::module_ &m, const char *name,
                              const char *cast_name, CanCast can_cast) {
  nb::class_<T, Base> cls(m, name);
  m.def(
    cast_name,
    [can_cast, name](const Root &x) -> T {
      if (!can_cast(x))
        throw nb::type_error(
          (std::string("cannot cast '") + id2string(x.id()) + "' to " + name)
            .c_str());
      return static_cast<const T &>(x);
    },
    nb::arg("x"));
  return cls;
}

template <class T, class Base = exprt>
nb::class_<T, Base> bind_expr(nb::module_ &m, const char *name,
                              const char *cast_name) {
  return bind_view<T, Base, exprt>(
    m, name, cast_name, [](const exprt &e) { return can_cast_expr<T>(e); });
}

template <class T, class Base = typet>
nb::class_<T, Base> bind_type(nb::module_ &m, const char *name,
                              const char *cast_name) {
  return bind_view<T, Base, typet>(
    m, name, cast_name, [](const typet &t) { return can_cast_type<T>(t); });
}

/// `self == other` for any Python `other`, as Python expects of __eq__.
/// Mirrors CBMC: ireps compare structurally (ignoring '#' comments), and
/// `expr == true` / `expr == 0` / `expr == 1` test for those constants
/// (util/std_expr.h). Anything else is NotImplemented.
nb::object irep_eq(const irept &self, nb::handle other) {
  if (nb::isinstance<irept>(other))
    return nb::bool_(self == nb::cast<const irept &>(other));
  const exprt &e = static_cast<const exprt &>(self);
  if (nb::isinstance<nb::bool_>(other))
    return nb::bool_(e == nb::cast<bool>(other));
  if (nb::isinstance<nb::int_>(other)) {
    const int i = nb::cast<int>(other);
    if (i == 0 || i == 1)
      return nb::bool_(e == i);
  }
  return nb::borrow(Py_NotImplemented);
}

nb::object irep_ne(const irept &self, nb::handle other) {
  nb::object eq = irep_eq(self, other);
  if (eq.is(Py_NotImplemented))
    return eq;
  return nb::bool_(!nb::cast<bool>(eq));
}

} // namespace

void init_irep(nb::module_ &m) {
  // --- ID_* constants, generated from CBMC's own id table ------------------
#define IREP_ID_ONE(the_id) m.attr("ID_" #the_id) = #the_id;
#define IREP_ID_TWO(the_id, str) m.attr("ID_" #the_id) = #str;
#include <util/irep_ids.def>

  // --- irept -----------------------------------------------------------------
  nb::class_<irept>(m, "irept")
    .def(nb::init<>())
    .def(nb::init<const irep_idt &>(), nb::arg("id"))
    .def("id", [](const irept &i) { return i.id(); })
    .def("is_nil", &irept::is_nil)
    .def("is_not_nil", &irept::is_not_nil)
    .def("get_sub", [](const irept &i) { return i.get_sub(); })
    .def("get_named_sub",
         [](const irept &i) {
           nb::dict d;
           for (const auto &[name, sub] : i.get_named_sub())
             d[nb::cast(name)] = nb::cast(sub);
           return d;
         })
    .def("find", [](const irept &i, const irep_idt &name) { return i.find(name); },
         nb::arg("name"))
    .def("get", &irept::get, nb::arg("name"))
    .def("get_bool", &irept::get_bool, nb::arg("name"))
    .def("get_size_t", &irept::get_size_t, nb::arg("name"))
    .def("get_long_long", &irept::get_long_long, nb::arg("name"))
    .def("set", nb::overload_cast<const irep_idt &, const irep_idt &>(&irept::set),
         nb::arg("name"), nb::arg("value"))
    .def("add", [](irept &i, const irep_idt &name, const irept &sub) {
           i.add(name, sub);
         }, nb::arg("name"), nb::arg("sub"))
    .def("remove", nb::overload_cast<const irep_idt &>(&irept::remove),
         nb::arg("name"))
    .def("pretty", &irept::pretty, nb::arg("indent") = 0, nb::arg("max_indent") = 0)
    .def("full_eq", &irept::full_eq, nb::arg("other"))
    .def_static("is_comment", &irept::is_comment, nb::arg("name"))
    .def("__eq__", &irep_eq, nb::is_operator(),
         nb::sig("def __eq__(self, other: object, /) -> bool"))
    .def("__ne__", &irep_ne, nb::is_operator(),
         nb::sig("def __ne__(self, other: object, /) -> bool"))
    .def("__hash__", &irept::hash)
    .def("__repr__", [](const irept &i) { return "irept(" + i.pretty() + ")"; });

  // --- typet / exprt / source_locationt -------------------------------------
  nb::class_<typet, irept>(m, "typet")
    .def(nb::init<const irep_idt &>(), nb::arg("id"))
    .def("__str__", &format_string<typet>)
    .def("__repr__",
         [](const typet &t) { return "typet(" + format_string(t) + ")"; });

  nb::class_<source_locationt, irept>(m, "source_locationt")
    .def("get_file", &source_locationt::get_file)
    .def("get_line", &source_locationt::get_line)
    .def("get_column", &source_locationt::get_column)
    .def("get_comment", &source_locationt::get_comment)
    .def("get_property_id", &source_locationt::get_property_id)
    .def("get_property_class", &source_locationt::get_property_class)
    .def("__str__", [](const source_locationt &l) { return l.as_string(); });

  nb::class_<exprt, irept>(m, "exprt")
    .def(nb::init<const irep_idt &>(), nb::arg("id"))
    .def("__init__",
         [](exprt *e, const irep_idt &id, const typet &type,
            std::vector<exprt> operands) {
           new (e) exprt(id, type, std::move(operands));
         },
         nb::arg("id"), nb::arg("type"), nb::arg("operands") = std::vector<exprt>{})
    .def("type", [](const exprt &e) { return e.type(); })
    .def("operands", [](const exprt &e) { return e.operands(); })
    .def("has_operands", &exprt::has_operands)
    .def("find_expr",
         [](const exprt &e, const irep_idt &name) -> exprt {
           return static_cast<const exprt &>(e.find(name));
         }, nb::arg("name"))
    .def("source_location", [](const exprt &e) { return e.source_location(); })
    .def("is_constant", &exprt::is_constant)
    .def("is_boolean", &exprt::is_boolean)
    .def("__str__", &format_string<exprt>)
    .def("__repr__",
         [](const exprt &e) { return "exprt(" + format_string(e) + ")"; });

  // --- Typed views: expressions ---------------------------------------------
  bind_expr<symbol_exprt>(m, "symbol_exprt", "to_symbol_expr")
    .def(nb::init<const irep_idt &, typet>(), nb::arg("identifier"), nb::arg("type"))
    .def("identifier", [](const symbol_exprt &e) { return e.identifier(); });
  bind_expr<nondet_symbol_exprt>(m, "nondet_symbol_exprt", "to_nondet_symbol_expr")
    .def("get_identifier", &nondet_symbol_exprt::get_identifier);
  bind_expr<constant_exprt>(m, "constant_exprt", "to_constant_expr")
    .def(nb::init<const irep_idt &, typet>(), nb::arg("value"), nb::arg("type"))
    .def("get_value", &constant_exprt::get_value);
  bind_expr<typecast_exprt>(m, "typecast_exprt", "to_typecast_expr")
    .def("op", [](const typecast_exprt &e) { return e.op(); });
  bind_expr<if_exprt>(m, "if_exprt", "to_if_expr")
    .def("cond", [](const if_exprt &e) { return e.cond(); })
    .def("true_case", [](const if_exprt &e) { return e.true_case(); })
    .def("false_case", [](const if_exprt &e) { return e.false_case(); });
  bind_expr<index_exprt>(m, "index_exprt", "to_index_expr")
    .def("array", [](const index_exprt &e) { return e.array(); })
    .def("index", [](const index_exprt &e) { return e.index(); });
  bind_expr<member_exprt>(m, "member_exprt", "to_member_expr")
    .def("compound", [](const member_exprt &e) { return e.compound(); })
    .def("get_component_name", &member_exprt::get_component_name);
  bind_expr<address_of_exprt>(m, "address_of_exprt", "to_address_of_expr")
    .def("object", [](const address_of_exprt &e) { return e.object(); });
  bind_expr<dereference_exprt>(m, "dereference_exprt", "to_dereference_expr")
    .def("pointer", [](const dereference_exprt &e) { return e.pointer(); });
  bind_expr<side_effect_exprt>(m, "side_effect_exprt", "to_side_effect_expr")
    .def("get_statement", &side_effect_exprt::get_statement);
  bind_expr<with_exprt>(m, "with_exprt", "to_with_expr")
    .def("old", [](const with_exprt &e) { return e.old(); })
    .def("where", [](const with_exprt &e) { return e.where(); })
    .def("new_value", [](const with_exprt &e) { return e.new_value(); });
  bind_expr<prophecy_r_or_w_ok_exprt>(m, "prophecy_r_or_w_ok_exprt",
                                      "to_prophecy_r_or_w_ok_expr")
    .def("pointer", [](const prophecy_r_or_w_ok_exprt &e) { return e.pointer(); })
    .def("size", [](const prophecy_r_or_w_ok_exprt &e) { return e.size(); })
    .def("lower", [](const prophecy_r_or_w_ok_exprt &e, const namespacet &ns) {
      return e.lower(ns);
    }, nb::arg("ns"));
  bind_expr<lambda_exprt>(m, "lambda_exprt", "to_lambda_expr")
    .def("variables", [](const lambda_exprt &e) { return e.variables(); })
    .def("where", [](const lambda_exprt &e) { return e.where(); });

  // --- Typed views: types ----------------------------------------------------
  bind_type<bool_typet>(m, "bool_typet", "to_bool_type").def(nb::init<>());
  bind_type<bitvector_typet>(m, "bitvector_typet", "to_bitvector_type")
    .def("get_width", &bitvector_typet::get_width);
  bind_type<integer_bitvector_typet, bitvector_typet>(
    m, "integer_bitvector_typet", "to_integer_bitvector_type")
    .def("smallest", &integer_bitvector_typet::smallest)
    .def("largest", &integer_bitvector_typet::largest);
  bind_type<signedbv_typet, integer_bitvector_typet>(m, "signedbv_typet",
                                                     "to_signedbv_type")
    .def(nb::init<std::size_t>(), nb::arg("width"));
  bind_type<unsignedbv_typet, integer_bitvector_typet>(m, "unsignedbv_typet",
                                                       "to_unsignedbv_type")
    .def(nb::init<std::size_t>(), nb::arg("width"));
  bind_type<c_bool_typet, bitvector_typet>(m, "c_bool_typet", "to_c_bool_type");
  bind_type<pointer_typet, bitvector_typet>(m, "pointer_typet", "to_pointer_type")
    .def("base_type", [](const pointer_typet &t) { return t.base_type(); });
  bind_type<array_typet>(m, "array_typet", "to_array_type")
    .def("size", [](const array_typet &t) { return t.size(); })
    .def("element_type", [](const array_typet &t) { return t.element_type(); })
    .def("index_type", &array_typet::index_type)
    .def("is_complete", &array_typet::is_complete);

  nb::class_<struct_union_typet::componentt, exprt>(m, "componentt")
    .def("get_name", &struct_union_typet::componentt::get_name)
    .def("get_base_name", &struct_union_typet::componentt::get_base_name);
  bind_type<struct_union_typet>(m, "struct_union_typet", "to_struct_union_type")
    .def("components", [](const struct_union_typet &t) { return t.components(); })
    .def("get_tag", &struct_union_typet::get_tag);
  bind_type<struct_typet, struct_union_typet>(m, "struct_typet", "to_struct_type");
  bind_type<union_typet, struct_union_typet>(m, "union_typet", "to_union_type");
  bind_type<tag_typet>(m, "tag_typet", "to_tag_type")
    .def("get_identifier", &tag_typet::get_identifier);
  bind_type<struct_tag_typet, tag_typet>(m, "struct_tag_typet", "to_struct_tag_type");
  bind_type<union_tag_typet, tag_typet>(m, "union_tag_typet", "to_union_tag_type");
  bind_type<c_enum_tag_typet, tag_typet>(m, "c_enum_tag_typet", "to_c_enum_tag_type");
  bind_type<c_enum_typet>(m, "c_enum_typet", "to_c_enum_type")
    .def("underlying_type",
         [](const c_enum_typet &t) { return t.underlying_type(); });

  nb::class_<code_typet::parametert, exprt>(m, "parametert")
    .def("get_identifier", &code_typet::parametert::get_identifier)
    .def("get_base_name", &code_typet::parametert::get_base_name);
  bind_type<code_typet>(m, "code_typet", "to_code_type")
    .def("parameters", [](const code_typet &t) { return t.parameters(); })
    .def("return_type", [](const code_typet &t) { return t.return_type(); })
    .def("has_ellipsis", &code_typet::has_ellipsis);
  // Contract clauses are lambdas over __CPROVER_return_value and the
  // parameters. The C front end stores them on the `contract::<name>` symbol.
  bind_type<code_with_contract_typet, code_typet>(
    m, "code_with_contract_typet", "to_code_with_contract_type")
    .def("has_contract", &code_with_contract_typet::has_contract)
    .def("c_requires",
         [](const code_with_contract_typet &t) { return t.c_requires(); })
    .def("c_ensures",
         [](const code_with_contract_typet &t) { return t.c_ensures(); })
    .def("c_assigns",
         [](const code_with_contract_typet &t) { return t.c_assigns(); })
    .def("c_frees",
         [](const code_with_contract_typet &t) { return t.c_frees(); });

  bind_expr<transt>(m, "transt", "to_trans_expr")
    .def("init", [](const transt &t) { return t.init(); })
    .def("invar", [](const transt &t) { return t.invar(); })
    .def("trans", [](const transt &t) { return t.trans(); });

  // --- Arithmetic helpers (util/arith_tools.h) ------------------------------
  m.def("bvrep2integer", &bvrep2integer, nb::arg("value"), nb::arg("width"),
        nb::arg("is_signed"));
  m.def("integer2bvrep", &integer2bvrep, nb::arg("value"), nb::arg("width"));
  m.def("from_integer",
        [](const mp_integer &i, const typet &t) { return from_integer(i, t); },
        nb::arg("value"), nb::arg("type"));
  m.def("numeric_cast",
        [](const exprt &e) { return numeric_cast<mp_integer>(e); },
        nb::arg("expr"),
        "The integer value of a constant expression, or None.");
}
