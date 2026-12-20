// EBMC's Verilog/SystemVerilog front end and word-level transition system.
#include "common.h"

#include <util/cmdline.h>

#include <ebmc/ebmc_error.h>
#include <ebmc/transition_system.h>
#include <langapi/mode.h>
#include <verilog/verilog_ebmc_language.h>
#include <verilog/verilog_language.h>

#include <sstream>
#include <stdexcept>

namespace {

// EBMC's generated Verilog parser and scanner have process-wide state.
// The GIL serializes normal calls, but a message callback can reenter Python.
struct verilog_parse_guardt {
  static bool active;

  verilog_parse_guardt() {
    if (active)
      throw std::runtime_error("Verilog elaboration is already running");
    active = true;
  }

  ~verilog_parse_guardt() { active = false; }
};

bool verilog_parse_guardt::active = false;

} // namespace

void init_ebmc(nb::module_ &m) {
  register_language(new_verilog_language);

  // transition_systemt::main_symbol points into symbol_table; only move
  // transition_systemt in C++ (never copy it).
  nb::class_<transition_systemt>(m, "transition_systemt")
    .def_prop_ro("symbol_table",
                 [](const transition_systemt &t) -> const symbol_tablet & {
                   return t.symbol_table;
                 }, nb::rv_policy::reference_internal)
    .def_prop_ro("main_symbol",
                 [](const transition_systemt &t) -> const symbolt & {
                   if (!t.main_symbol)
                     throw std::runtime_error("transition system has no main symbol");
                   return *t.main_symbol;
                 }, nb::rv_policy::reference_internal)
    .def_prop_ro("trans_expr", [](const transition_systemt &t) { return t.trans_expr; })
    .def("state_variables", &transition_systemt::state_variables)
    .def("inputs", &transition_systemt::inputs)
    .def("__str__", [](const transition_systemt &t) {
      return run_cbmc([&] {
        std::ostringstream out;
        t.output(out);
        return out.str();
      });
    });

  m.def(
    "get_transition_system",
    [](const std::vector<std::string> &files,
       const std::optional<std::string> &top,
       const std::vector<std::string> &include_dirs,
       const std::vector<std::string> &defines) {
      if (files.empty())
        throw nb::value_error("expected at least one Verilog source file");

      verilog_parse_guardt guard;
      return run_cbmc([&] {
        const char *argv[] = {"cbmcpy", nullptr};
        cmdlinet cmdline;
        cmdline.parse(1, argv, "(top):I:D:");
        cmdline.args = files;
        if (top)
          cmdline.set("top", *top);
        for (const auto &dir : include_dirs)
          cmdline.set('I', dir);
        for (const auto &define : defines)
          cmdline.set('D', define);

        auto system =
          verilog_ebmc_languaget{cmdline, message_handler()}.transition_system();
        if (!system)
          throw ebmc_errort{} << "EBMC did not produce a transition system";
        return std::move(*system);
      });
    },
    nb::arg("files"), nb::kw_only(), nb::arg("top") = nb::none(),
    nb::arg("include_dirs") = std::vector<std::string>{},
    nb::arg("defines") = std::vector<std::string>{},
    "Elaborate Verilog (.v) and SystemVerilog (.sv) files in-process. "
    "EBMC infers the top-level modules when top is None.");
}
