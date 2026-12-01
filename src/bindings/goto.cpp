// Symbols, goto programs and goto models; loading, compiling and saving.
//
// Models own everything. Symbols, functions, programs and instructions are
// returned as references that keep their owner alive. Expressions and types
// read from them are copies (see irep.cpp).
#include "common.h"

#include <nanobind/operators.h>
#include <nanobind/stl/map.h>
#include <nanobind/stl/unordered_set.h>

#include <analyses/natural_loops.h>
#include <ansi-c/ansi_c_language.h>
#include <goto-programs/goto_model.h>
#include <goto-programs/initialize_goto_model.h>
#include <goto-programs/read_goto_binary.h>
#include <goto-programs/write_goto_binary.h>
#include <langapi/language_util.h>
#include <util/c_types.h>
#include <util/config.h>
#include <util/exception_utils.h>
#include <util/find_symbols.h>
#include <util/namespace.h>
#include <util/pointer_offset_size.h>
#include <util/symbol_table.h>

#include <functional>
#include <sstream>
#include <utility>

using instructiont = goto_programt::instructiont;

namespace {

constexpr auto internal = nb::rv_policy::reference_internal;

// --- Instruction handles -------------------------------------------------------
// Passes erase and splice instructions (std::list nodes), so a raw pointer held
// by Python could dangle. Python therefore sees instructions through a small
// handle: the pointer, the pass generation it was read in, and a strong
// reference to its goto_programt wrapper (which keeps the model alive). Every
// pass bumps the generation; using an older handle raises instead of crashing.

std::size_t pass_generation = 0;

struct instruction_reft {
  instructiont *ptr;
  std::size_t generation;
  nb::object program; // the owning goto_programt (Python object)

  instructiont &get() const {
    if (generation != pass_generation)
      throw std::runtime_error(
        "stale instructiont: a pass transformed the goto model after this "
        "instruction was read; read it again from the program");
    return *ptr;
  }
};

instruction_reft make_ref(const instructiont &i, nb::handle program) {
  return {const_cast<instructiont *>(&i), pass_generation, nb::borrow(program)};
}

template <class Targets>
std::vector<instruction_reft> make_refs(const Targets &ts, nb::handle program) {
  std::vector<instruction_reft> out;
  for (const auto &t : ts)
    out.push_back(make_ref(*t, program));
  return out;
}

/// Adapt `f(const instructiont &)` (a lambda or member pointer) to a handle.
template <class F> auto on(F f) {
  return [f](const instruction_reft &r) { return std::invoke(f, std::as_const(r.get())); };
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

void invalidate_instructions() { ++pass_generation; }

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

  // --- Layout (util/pointer_offset_size.h): None when not a constant ---------
  m.def("pointer_offset_bits",
        [](const typet &t, const namespacet &ns) {
          return run_cbmc([&] { return pointer_offset_bits(t, ns); });
        }, nb::arg("type"), nb::arg("ns"), "Size of `type` in bits (CBMC's layout).");
  m.def("pointer_offset_size",
        [](const typet &t, const namespacet &ns) {
          return run_cbmc([&] { return pointer_offset_size(t, ns); });
        }, nb::arg("type"), nb::arg("ns"), "Size of `type` in bytes.");
  m.def("member_offset_bits",
        [](const struct_typet &t, const irep_idt &member, const namespacet &ns) {
          return run_cbmc([&] { return member_offset_bits(t, member, ns); });
        }, nb::arg("type"), nb::arg("member"), nb::arg("ns"));
  m.def("member_offset",
        [](const struct_typet &t, const irep_idt &member, const namespacet &ns) {
          return run_cbmc([&] { return member_offset(t, member, ns); });
        }, nb::arg("type"), nb::arg("member"), nb::arg("ns"), "Offset in bytes.");
  m.def("size_of_expr",
        [](const typet &t, const namespacet &ns) {
          return run_cbmc([&] { return size_of_expr(t, ns); });
        }, nb::arg("type"), nb::arg("ns"),
        "`sizeof(type)` as an expression (also for variable-length arrays).");

  // --- Symbols in expressions (util/find_symbols.h) ---------------------------
  m.def("find_symbols",
        [](const exprt &e) {
          const auto syms = find_symbols(e);
          return std::vector<symbol_exprt>(syms.begin(), syms.end());
        }, nb::arg("expr"));
  m.def("find_symbol_identifiers",
        [](const exprt &e) { return find_symbol_identifiers(e); }, nb::arg("expr"));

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

  // Python's `instructiont` is an instruction_reft handle (see above).
  nb::class_<instruction_reft>(m, "instructiont")
    .def("type", on(&instructiont::type))
    .def("code", on([](const instructiont &i) -> exprt { return i.code(); }))
    .def("source_location", on([](const instructiont &i) { return i.source_location(); }))
    .def("has_condition", on(&instructiont::has_condition))
    .def("condition", on([](const instructiont &i) { return i.condition(); }))
    .def("assign_lhs", on([](const instructiont &i) { return i.assign_lhs(); }))
    .def("assign_rhs", on([](const instructiont &i) { return i.assign_rhs(); }))
    .def("decl_symbol", on([](const instructiont &i) { return i.decl_symbol(); }))
    .def("dead_symbol", on([](const instructiont &i) { return i.dead_symbol(); }))
    .def("return_value", on([](const instructiont &i) { return i.return_value(); }))
    .def("call_function", on([](const instructiont &i) { return i.call_function(); }))
    .def("call_lhs", on([](const instructiont &i) { return i.call_lhs(); }))
    .def("call_arguments", on([](const instructiont &i) { return i.call_arguments(); }))
    .def("get_other", on([](const instructiont &i) -> exprt { return i.get_other(); }))
    .def_prop_ro("targets", [](const instruction_reft &r) {
      return make_refs(r.get().targets, r.program);
    })
    .def("get_target", [](const instruction_reft &r) {
      return make_ref(*r.get().get_target(), r.program);
    })
    .def("has_target", on(&instructiont::has_target))
    .def_prop_ro("incoming_edges", [](const instruction_reft &r) {
      return make_refs(r.get().incoming_edges, r.program);
    })
    .def("is_target", on(&instructiont::is_target))
    .def("is_backwards_goto", on(&instructiont::is_backwards_goto))
    .def_prop_ro("labels", on([](const instructiont &i) { return i.labels; }))
    .def_prop_ro("location_number", on([](const instructiont &i) { return i.location_number; }))
    .def_prop_ro("loop_number", on([](const instructiont &i) { return i.loop_number; }))
    .def_prop_ro("target_number", on([](const instructiont &i) { return i.target_number; }))
    .def("is_goto", on(&instructiont::is_goto))
    .def("is_set_return_value", on(&instructiont::is_set_return_value))
    .def("is_assign", on(&instructiont::is_assign))
    .def("is_function_call", on(&instructiont::is_function_call))
    .def("is_throw", on(&instructiont::is_throw))
    .def("is_catch", on(&instructiont::is_catch))
    .def("is_skip", on(&instructiont::is_skip))
    .def("is_location", on(&instructiont::is_location))
    .def("is_other", on(&instructiont::is_other))
    .def("is_decl", on(&instructiont::is_decl))
    .def("is_dead", on(&instructiont::is_dead))
    .def("is_assume", on(&instructiont::is_assume))
    .def("is_assert", on(&instructiont::is_assert))
    .def("is_atomic_begin", on(&instructiont::is_atomic_begin))
    .def("is_atomic_end", on(&instructiont::is_atomic_end))
    .def("is_start_thread", on(&instructiont::is_start_thread))
    .def("is_end_thread", on(&instructiont::is_end_thread))
    .def("is_end_function", on(&instructiont::is_end_function))
    .def("is_incomplete_goto", on(&instructiont::is_incomplete_goto))
    .def("to_string", on(&instructiont::to_string))
    .def("__str__", on(&output_string<instructiont>))
    // Identity of the underlying C++ object, like iterator equality in C++.
    .def("__eq__",
         [](const instruction_reft &a, nb::handle b) -> nb::object {
           if (!nb::isinstance<instruction_reft>(b))
             return nb::borrow(Py_NotImplemented);
           return nb::bool_(a.ptr == nb::cast<const instruction_reft &>(b).ptr);
         },
         nb::is_operator(), nb::sig("def __eq__(self, other: object, /) -> bool"))
    .def("__ne__",
         [](const instruction_reft &a, nb::handle b) -> nb::object {
           if (!nb::isinstance<instruction_reft>(b))
             return nb::borrow(Py_NotImplemented);
           return nb::bool_(a.ptr != nb::cast<const instruction_reft &>(b).ptr);
         },
         nb::is_operator(), nb::sig("def __ne__(self, other: object, /) -> bool"))
    .def("__hash__",
         [](const instruction_reft &a) { return reinterpret_cast<std::uintptr_t>(a.ptr); });

  // --- Programs, functions, models ------------------------------------------
  nb::class_<goto_programt>(m, "goto_programt")
    .def_prop_ro("instructions",
                 [](nb::handle self) {
                   std::vector<instruction_reft> v;
                   for (auto &i : nb::cast<goto_programt &>(self).instructions)
                     v.push_back(make_ref(i, self));
                   return v;
                 }, nb::sig("def instructions(self) -> list[instructiont]"))
    .def("get_successors",
         [](nb::handle self, const instruction_reft &r) {
           const auto &p = nb::cast<const goto_programt &>(self);
           return make_refs(p.get_successors(find_instruction(p, r.get())), self);
         }, nb::arg("instruction"),
         nb::sig("def get_successors(self, instruction: instructiont) -> list[instructiont]"))
    .def("get_end_function",
         [](nb::handle self) {
           return make_ref(*nb::cast<const goto_programt &>(self).get_end_function(), self);
         }, nb::sig("def get_end_function(self) -> instructiont"))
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

  // --- Loops (analyses/natural_loops.h) --------------------------------------
  m.def("natural_loops",
        [](nb::handle program) {
          const auto &p = nb::cast<const goto_programt &>(program);
          natural_loopst loops;
          run_cbmc([&] { loops(p); });
          nb::dict out;
          for (const auto &[head, loop] : loops.loop_map) {
            nb::list body;
            for (auto it = p.instructions.begin(); it != p.instructions.end(); ++it)
              if (loop.contains(it))
                body.append(nb::cast(make_ref(*it, program)));
            out[nb::cast(make_ref(*head, program))] = body;
          }
          return out;
        }, nb::arg("program"),
        nb::sig("def natural_loops(program: goto_programt) -> "
                "dict[instructiont, list[instructiont]]"),
        "Loop head -> the instructions of its natural loop, in program order.");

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
