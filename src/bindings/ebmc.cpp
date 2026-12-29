// EBMC's Verilog/SystemVerilog and TLA+ front ends and word-level transition system.
#include "common.h"

#include <util/cmdline.h>

#include <ebmc/ebmc_error.h>
#include <ebmc/transition_system.h>
#include <langapi/mode.h>
#include <tlalang/tla_ebmc_language.h>
#include <tlalang/tla_language.h>
#include <verilog/verilog_ebmc_language.h>
#include <verilog/verilog_language.h>

#include <sstream>
#include <stdexcept>

namespace {

// EBMC's generated parsers and scanners have process-wide state.
// The GIL serializes normal calls, but a message callback can reenter Python.
struct parse_guardt {
  static bool active;

  parse_guardt() {
    if (active)
      throw std::runtime_error("EBMC elaboration is already running");
    active = true;
  }

  ~parse_guardt() { active = false; }
};

bool parse_guardt::active = false;

} // namespace

void init_ebmc(nb::module_ &m) {
  register_language(new_verilog_language);
  register_language(new_tla_language);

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

      parse_guardt guard;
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

  m.def(
    "get_tla_transition_system",
    [](const std::string &file, const std::optional<std::string> &config,
       std::optional<unsigned> int_width, bool strict) {
      parse_guardt guard;
      return run_cbmc([&] {
        const char *argv[] = {"cbmcpy", nullptr};
        cmdlinet cmdline;
        cmdline.parse(1, argv, "(tla-config):(tla-int-width):(tla-strict)");
        cmdline.args = {file};
        if (config)
          cmdline.set("tla-config", *config);
        if (int_width)
          cmdline.set("tla-int-width", std::to_string(*int_width));
        if (strict)
          cmdline.set("tla-strict");

        auto system =
          tla_ebmc_languaget{cmdline, message_handler()}.transition_system();
        if (!system)
          throw ebmc_errort{} << "EBMC did not produce a transition system";
        return std::move(*system);
      });
    },
    nb::arg("file"), nb::kw_only(), nb::arg("config") = nb::none(),
    nb::arg("int_width") = nb::none(), nb::arg("strict") = false,
    "Translate a finite TLA+ model in-process. The TLC configuration defaults "
    "to the .cfg file next to the module; int_width defaults to 32.");
}
