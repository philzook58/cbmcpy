// Symbols, goto programs and goto models; loading, compiling and saving.
//
// Models own everything. Symbols, functions, programs and instructions are
// returned as references that keep their owner alive. Expressions and types
// read from them are copies (see irep.cpp).
#include "common.h"

#include <nanobind/operators.h>
#include <nanobind/stl/map.h>

#include <ansi-c/ansi_c_language.h>
#include <goto-programs/goto_model.h>
#include <goto-programs/initialize_goto_model.h>
#include <goto-programs/read_goto_binary.h>
#include <goto-programs/write_goto_binary.h>
#include <langapi/language_util.h>
#include <util/c_types.h>
#include <util/config.h>
#include <util/exception_utils.h>
#include <util/namespace.h>
#include <util/symbol_table.h>

#include <sstream>

using instructiont = goto_programt::instructiont;

namespace {

constexpr auto internal = nb::rv_policy::reference_internal;

/// Instructions referenced by iterators (targets, successors, incoming edges),
/// as pointers so nanobind returns references that keep `self` alive.
template <class Targets> std::vector<instructiont *> pointers(const Targets &ts) {
  std::vector<instructiont *> out;
  for (const auto &t : ts)
    out.push_back(const_cast<instructiont *>(&*t));
  return out;
}

goto_programt::const_targett find_instruction(const goto_programt &p,
                                              const instructiont &ins) {
  for (auto it = p.instructions.begin(); it != p.instructions.end(); ++it)
    if (&*it == &ins)
      return it;
  throw nb::value_error("instruction is not part of this goto program");
}

template <class T> std::string output_string(const T &x) {
  std::ostringstream out;
  x.output(out);
  return out.str();
}

} // namespace

void init_goto(nb::module_ &m) {
  // --- Symbols -------------------------------------------------------------
  nb::class_<symbolt>(m, "symbolt")
    .def_prop_ro("name", [](const symbolt &s) { return s.name; })
    .def_prop_ro("base_name", [](const symbolt &s) { return s.base_name; })
    .def_prop_ro("pretty_name", [](const symbolt &s) { return s.pretty_name; })
    .def_prop_ro("module", [](const symbolt &s) { return s.module; })
    .def_prop_ro("mode", [](const symbolt &s) { return s.mode; })
    .def_prop_ro("type", [](const symbolt &s) { return s.type; })
    .def_prop_ro("value", [](const symbolt &s) { return s.value; })
    .def_prop_ro("location", [](const symbolt &s) { return s.location; })
    .def_ro("is_type", &symbolt::is_type)
    .def_ro("is_macro", &symbolt::is_macro)
    .def_ro("is_exported", &symbolt::is_exported)
    .def_ro("is_input", &symbolt::is_input)
    .def_ro("is_output", &symbolt::is_output)
    .def_ro("is_state_var", &symbolt::is_state_var)
    .def_ro("is_property", &symbolt::is_property)
    .def_ro("is_static_lifetime", &symbolt::is_static_lifetime)
    .def_ro("is_thread_local", &symbolt::is_thread_local)
    .def_ro("is_lvalue", &symbolt::is_lvalue)
    .def_ro("is_file_local", &symbolt::is_file_local)
    .def_ro("is_extern", &symbolt::is_extern)
    .def_ro("is_volatile", &symbolt::is_volatile)
    .def_ro("is_parameter", &symbolt::is_parameter)
    .def_ro("is_auxiliary", &symbolt::is_auxiliary)
    .def_ro("is_weak", &symbolt::is_weak)
    .def("is_function", &symbolt::is_function)
    .def("symbol_expr", &symbolt::symbol_expr)
    .def("__repr__", [](const symbolt &s) { return "symbolt(" + id2string(s.name) + ")"; });

  nb::class_<symbol_tablet>(m, "symbol_tablet")
    .def("__len__", [](const symbol_tablet &t) { return t.symbols.size(); })
    .def("__contains__", &symbol_tablet::has_symbol, nb::arg("name"))
    .def("has_symbol", &symbol_tablet::has_symbol, nb::arg("name"))
    .def("__getitem__",
         [](const symbol_tablet &t, const irep_idt &name) -> const symbolt & {
           const symbolt *s = t.lookup(name);
           if (!s)
             throw nb::key_error(id2string(name).c_str());
           return *s;
         }, nb::arg("name"), internal)
    .def("lookup",
         [](const symbol_tablet &t, const irep_idt &name) { return t.lookup(name); },
         nb::arg("name"), internal,
         nb::sig("def lookup(self, name: str) -> symbolt | None"))
    .def("keys",
         [](const symbol_tablet &t) {
           std::vector<irep_idt> names;
           names.reserve(t.symbols.size());
           for (const auto &entry : t.symbols)
             names.push_back(entry.first);
           return names;
         })
    .def("__iter__", [](nb::handle self) { return nb::iter(self.attr("keys")()); },
         nb::sig("def __iter__(self) -> collections.abc.Iterator[str]"));

  nb::class_<namespacet>(m, "namespacet")
    .def(nb::init<const symbol_tablet &>(), nb::arg("symbol_table"),
         nb::keep_alive<1, 2>())
    .def("lookup",
         [](const namespacet &ns, const irep_idt &name) -> const symbolt & {
           const symbolt *s = nullptr;
           if (ns.lookup(name, s))
             throw nb::key_error(id2string(name).c_str());
           return *s;
         }, nb::arg("name"), internal)
    .def("follow_tag",
         [](const namespacet &ns, const struct_tag_typet &t) -> typet {
           return ns.follow_tag(t);
         }, nb::arg("type"))
    .def("follow_tag",
         [](const namespacet &ns, const union_tag_typet &t) -> typet {
           return static_cast<const typet &>(ns.follow_tag(t));
         }, nb::arg("type"))
    .def("follow_tag",
         [](const namespacet &ns, const c_enum_tag_typet &t) -> typet {
           return static_cast<const typet &>(ns.follow_tag(t));
         }, nb::arg("type"));

  // C syntax printing (langapi); needs the ansi-c language, registered at init.
  m.def("from_expr",
        [](const namespacet &ns, const irep_idt &id, const exprt &e) {
          return from_expr(ns, id, e);
        }, nb::arg("ns"), nb::arg("identifier"), nb::arg("expr"));
  m.def("from_expr", [](const exprt &e) { return from_expr(e); }, nb::arg("expr"));
  m.def("from_type",
        [](const namespacet &ns, const irep_idt &id, const typet &t) {
          return from_type(ns, id, t);
        }, nb::arg("ns"), nb::arg("identifier"), nb::arg("type"));
  m.def("from_type", [](const typet &t) { return from_type(t); }, nb::arg("type"));

  // --- Instructions ----------------------------------------------------------
  nb::enum_<goto_program_instruction_typet>(m, "goto_program_instruction_typet")
    .value("NO_INSTRUCTION_TYPE", NO_INSTRUCTION_TYPE)
    .value("GOTO", GOTO)
    .value("ASSUME", ASSUME)
    .value("ASSERT", ASSERT)
    .value("OTHER", OTHER)
    .value("SKIP", SKIP)
    .value("START_THREAD", START_THREAD)
    .value("END_THREAD", END_THREAD)
    .value("LOCATION", LOCATION)
    .value("END_FUNCTION", END_FUNCTION)
    .value("ATOMIC_BEGIN", ATOMIC_BEGIN)
    .value("ATOMIC_END", ATOMIC_END)
    .value("SET_RETURN_VALUE", SET_RETURN_VALUE)
    .value("ASSIGN", ASSIGN)
    .value("DECL", DECL)
    .value("DEAD", DEAD)
    .value("FUNCTION_CALL", FUNCTION_CALL)
    .value("THROW", THROW)
    .value("CATCH", CATCH)
    .value("INCOMPLETE_GOTO", INCOMPLETE_GOTO)
    .export_values();

  nb::class_<instructiont>(m, "instructiont")
    .def("type", &instructiont::type)
    .def("code", [](const instructiont &i) -> exprt { return i.code(); })
    .def("source_location", [](const instructiont &i) { return i.source_location(); })
    .def("has_condition", &instructiont::has_condition)
    .def("condition", [](const instructiont &i) { return i.condition(); })
    .def("assign_lhs", [](const instructiont &i) { return i.assign_lhs(); })
    .def("assign_rhs", [](const instructiont &i) { return i.assign_rhs(); })
    .def("decl_symbol", [](const instructiont &i) { return i.decl_symbol(); })
    .def("dead_symbol", [](const instructiont &i) { return i.dead_symbol(); })
    .def("return_value", [](const instructiont &i) { return i.return_value(); })
    .def("call_function", [](const instructiont &i) { return i.call_function(); })
    .def("call_lhs", [](const instructiont &i) { return i.call_lhs(); })
    .def("call_arguments", [](const instructiont &i) { return i.call_arguments(); })
    .def("get_other", [](const instructiont &i) -> exprt { return i.get_other(); })
    .def_prop_ro("targets",
                 [](const instructiont &i) { return pointers(i.targets); }, internal)
    .def("get_target",
         [](instructiont &i) -> instructiont & { return *i.get_target(); }, internal)
    .def("has_target", &instructiont::has_target)
    .def_prop_ro("incoming_edges",
                 [](const instructiont &i) { return pointers(i.incoming_edges); },
                 internal)
    .def("is_target", &instructiont::is_target)
    .def("is_backwards_goto", &instructiont::is_backwards_goto)
    .def_prop_ro("labels", [](const instructiont &i) { return i.labels; })
    .def_ro("location_number", &instructiont::location_number)
    .def_ro("loop_number", &instructiont::loop_number)
    .def_ro("target_number", &instructiont::target_number)
    .def("is_goto", &instructiont::is_goto)
    .def("is_set_return_value", &instructiont::is_set_return_value)
    .def("is_assign", &instructiont::is_assign)
    .def("is_function_call", &instructiont::is_function_call)
    .def("is_throw", &instructiont::is_throw)
    .def("is_catch", &instructiont::is_catch)
    .def("is_skip", &instructiont::is_skip)
    .def("is_location", &instructiont::is_location)
    .def("is_other", &instructiont::is_other)
    .def("is_decl", &instructiont::is_decl)
    .def("is_dead", &instructiont::is_dead)
    .def("is_assume", &instructiont::is_assume)
    .def("is_assert", &instructiont::is_assert)
    .def("is_atomic_begin", &instructiont::is_atomic_begin)
    .def("is_atomic_end", &instructiont::is_atomic_end)
    .def("is_start_thread", &instructiont::is_start_thread)
    .def("is_end_thread", &instructiont::is_end_thread)
    .def("is_end_function", &instructiont::is_end_function)
    .def("is_incomplete_goto", &instructiont::is_incomplete_goto)
    .def("to_string", &instructiont::to_string)
    .def("__str__", &output_string<instructiont>)
    // Identity of the underlying C++ object, like iterator equality in C++.
    .def("__eq__",
         [](const instructiont &a, nb::handle b) -> nb::object {
           if (!nb::isinstance<instructiont>(b))
             return nb::borrow(Py_NotImplemented);
           return nb::bool_(&a == &nb::cast<const instructiont &>(b));
         },
         nb::is_operator(), nb::sig("def __eq__(self, other: object, /) -> bool"))
    .def("__ne__",
         [](const instructiont &a, nb::handle b) -> nb::object {
           if (!nb::isinstance<instructiont>(b))
             return nb::borrow(Py_NotImplemented);
           return nb::bool_(&a != &nb::cast<const instructiont &>(b));
         },
         nb::is_operator(), nb::sig("def __ne__(self, other: object, /) -> bool"))
    .def("__hash__",
         [](const instructiont &a) { return reinterpret_cast<std::uintptr_t>(&a); });

  // --- Programs, functions, models ------------------------------------------
  nb::class_<goto_programt>(m, "goto_programt")
    .def_prop_ro("instructions",
                 [](goto_programt &p) {
                   std::vector<instructiont *> v;
                   for (auto &i : p.instructions)
                     v.push_back(&i);
                   return v;
                 }, internal)
    .def("get_successors",
         [](const goto_programt &p, const instructiont &ins) {
           return pointers(p.get_successors(find_instruction(p, ins)));
         }, nb::arg("instruction"), internal)
    .def("get_end_function",
         [](goto_programt &p) -> instructiont & { return *p.get_end_function(); },
         internal)
    .def("empty", &goto_programt::empty)
    .def("compute_incoming_edges", &goto_programt::compute_incoming_edges)
    .def("compute_target_numbers", &goto_programt::compute_target_numbers)
    .def("compute_location_numbers",
         nb::overload_cast<>(&goto_programt::compute_location_numbers))
    .def("compute_loop_numbers", &goto_programt::compute_loop_numbers)
    .def("update", &goto_programt::update)
    .def("__len__", [](const goto_programt &p) { return p.instructions.size(); })
    .def("__str__", &output_string<goto_programt>);

  nb::class_<goto_functiont>(m, "goto_functiont")
    .def_prop_ro("body", [](goto_functiont &f) -> goto_programt & { return f.body; },
                 internal)
    .def_prop_ro("parameter_identifiers",
                 [](const goto_functiont &f) { return f.parameter_identifiers; })
    .def("is_hidden", &goto_functiont::is_hidden)
    .def("body_available", &goto_functiont::body_available);

  nb::class_<goto_functionst>(m, "goto_functionst")
    .def_prop_ro("function_map",
                 [](goto_functionst &fs) {
                   std::map<irep_idt, goto_functiont *> d;
                   for (auto &[name, f] : fs.function_map)
                     d.emplace(name, &f);
                   return d;
                 }, internal,
                 "A dict snapshot: function name -> goto_functiont (by reference).")
    .def("update", &goto_functionst::update)
    .def("compute_location_numbers",
         nb::overload_cast<>(&goto_functionst::compute_location_numbers))
    .def_static("entry_point", &goto_functionst::entry_point);

  nb::class_<goto_modelt>(m, "goto_modelt")
    .def_prop_ro("symbol_table",
                 [](goto_modelt &m) -> symbol_tablet & { return m.symbol_table; },
                 internal)
    .def_prop_ro("goto_functions",
                 [](goto_modelt &m) -> goto_functionst & { return m.goto_functions; },
                 internal)
    .def("validate", [](const goto_modelt &model) {
      run_cbmc([&] { model.validate(validation_modet::EXCEPTION); });
    });

  // --- Loading, compiling, saving --------------------------------------------
  m.def(
    "read_goto_binary",
    [](const std::string &path) {
      return run_cbmc([&] {
        std::optional<goto_modelt> model = read_goto_binary(path, message_handler());
        if (!model)
          throw system_exceptiont("cannot read goto binary: " + path);
        config.set_from_symbol_table(model->symbol_table);
        return std::move(*model);
      });
    },
    nb::arg("path"));

  m.def(
    "is_goto_binary",
    [](const std::string &path) { return is_goto_binary(path, message_handler()); },
    nb::arg("path"));

  m.def(
    "initialize_goto_model",
    [](const std::vector<std::string> &files, const nb::dict &options) {
      ensure_c_frontend();
      const optionst opts = to_options(options);
      // The CLI's --function sets both the option and the global config.main,
      // which the C entry-point generator reads.
      if (opts.is_set("function"))
        config.main = opts.get_option("function");
      else
        config.main.reset();
      return run_cbmc(
        [&] { return initialize_goto_model(files, message_handler(), opts); });
    },
    nb::arg("files"), nb::arg("options") = nb::dict(),
    "Compile (preprocess, parse, typecheck, link, goto-convert) source files "
    "in-process, as `cbmc file.c` does. `options` become CBMC optionst, e.g. "
    "``{'function': 'foo'}`` to pick the entry point.");

  m.def(
    "write_goto_binary",
    [](const std::string &path, const goto_modelt &model) {
      run_cbmc([&] {
        if (write_goto_binary(path, model, message_handler()))
          throw system_exceptiont("cannot write goto binary: " + path);
      });
    },
    nb::arg("path"), nb::arg("model"));
}
