// goto-program transformations. Each mutates the model in place and keeps the
// C++ argument order, minus the message handler (always cbmcpy's). Each one
// also invalidates instruction handles read before it (see goto.cpp).
#include "common.h"

#include <ansi-c/cprover_library.h>
#include <ansi-c/goto-conversion/goto_check_c.h>
#include <ansi-c/goto-conversion/link_to_library.h>
#include <goto-instrument/contracts/contracts.h>
#include <goto-instrument/contracts/loop_contract_config.h>
#include <goto-programs/ensure_one_backedge_per_target.h>
#include <goto-programs/goto_inline.h>
#include <goto-programs/goto_model.h>
#include <goto-programs/remove_function_pointers.h>
#include <goto-programs/remove_returns.h>
#include <goto-programs/remove_skip.h>
#include <goto-programs/rewrite_rw_ok.h>

#include <nanobind/stl/set.h>

#include <set>
#include <string>

// code_contractst keeps a reference to its messaget, so the binding owns one.
struct py_code_contractst {
  messaget log;
  code_contractst contracts;
  py_code_contractst(goto_modelt &model, const loop_contract_configt &config)
      : log(message_handler()), contracts(model, log, config) {}
};

void init_passes(nb::module_ &m) {
  m.def(
    "remove_returns",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] { remove_returns(model); });
    },
    nb::arg("model"),
    "Replace SET_RETURN_VALUE by assignments to `<function>#return_value`.");

  m.def(
    "restore_returns",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] { restore_returns(model); });
    },
    nb::arg("model"));

  m.def(
    "remove_function_pointers",
    [](goto_modelt &model, bool only_remove_const_fps) {
      invalidate_instructions();
      run_cbmc([&] {
        remove_function_pointers(message_handler(), model, only_remove_const_fps);
      });
    },
    nb::arg("model"), nb::arg("only_remove_const_fps") = false);

  m.def(
    "goto_inline",
    [](goto_modelt &model, bool adjust_function) {
      invalidate_instructions();
      run_cbmc([&] { goto_inline(model, message_handler(), adjust_function); });
    },
    nb::arg("model"), nb::arg("adjust_function") = false);

  m.def(
    "goto_partial_inline",
    [](goto_modelt &model, unsigned smallfunc_limit, bool adjust_function) {
      invalidate_instructions();
      run_cbmc([&] {
        goto_partial_inline(model, message_handler(), smallfunc_limit,
                            adjust_function);
      });
    },
    nb::arg("model"), nb::arg("smallfunc_limit") = 0,
    nb::arg("adjust_function") = false);

  m.def(
    "remove_skip",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] { remove_skip(model); });
    },
    nb::arg("model"));

  m.def(
    "goto_check_c",
    [](const nb::dict &options, goto_modelt &model) {
      const optionst opts = to_options(options);
      invalidate_instructions();
      run_cbmc([&] { goto_check_c(opts, model, message_handler()); });
    },
    nb::arg("options"), nb::arg("model"),
    "Add assertions for undefined behaviour, as `goto-instrument` does. "
    "Options use CBMC's names, e.g. ``{'bounds-check': True, "
    "'signed-overflow-check': True, 'div-by-zero-check': True}``.");

  m.def(
    "link_to_library",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] {
        link_to_library(model, message_handler(), cprover_c_library_factory);
      });
    },
    nb::arg("model"),
    "Add bodies for CBMC's C library models (malloc, memcpy, ...) that the "
    "program uses.");

  m.def(
    "rewrite_rw_ok",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] { rewrite_rw_ok(model); });
    },
    nb::arg("model"),
    "Rewrite r_ok/w_ok/rw_ok into prophecy expressions that name the dead and "
    "deallocated objects, as cbmc does before symex.");

  m.def(
    "ensure_one_backedge_per_target",
    [](goto_modelt &model) {
      invalidate_instructions();
      return run_cbmc([&] { return ensure_one_backedge_per_target(model); });
    },
    nb::arg("model"));

  // --- Code contracts (goto-instrument/contracts, without dynamic frames) ---
  nb::class_<loop_contract_configt>(m, "loop_contract_configt")
    .def(nb::init<>())
    .def_rw("apply_loop_contracts", &loop_contract_configt::apply_loop_contracts)
    .def_rw("unwind_transformed_loops",
            &loop_contract_configt::unwind_transformed_loops)
    .def_rw("check_side_effect", &loop_contract_configt::check_side_effect);

  // goto-instrument runs replace_calls, then enforce_contracts, then
  // apply_loop_contracts, after removing function pointers and calling
  // ensure_one_backedge_per_target.
  nb::class_<py_code_contractst>(m, "code_contractst")
    .def(nb::init<goto_modelt &, const loop_contract_configt &>(),
         nb::arg("goto_model"), nb::arg("loop_contract_config"),
         nb::keep_alive<1, 2>())
    .def(
      "replace_calls",
      [](py_code_contractst &c, const std::set<std::string> &to_replace) {
        invalidate_instructions();
        run_cbmc([&] { c.contracts.replace_calls(to_replace); });
      },
      nb::arg("to_replace"))
    .def(
      "enforce_contracts",
      [](py_code_contractst &c, const std::set<std::string> &to_enforce,
         const std::set<std::string> &to_exclude_from_nondet_init) {
        invalidate_instructions();
        run_cbmc([&] {
          c.contracts.enforce_contracts(to_enforce, to_exclude_from_nondet_init);
        });
      },
      nb::arg("to_enforce"),
      nb::arg("to_exclude_from_nondet_init") = std::set<std::string>{})
    .def(
      "apply_loop_contracts",
      [](py_code_contractst &c,
         const std::set<std::string> &to_exclude_from_nondet_init) {
        invalidate_instructions();
        run_cbmc(
          [&] { c.contracts.apply_loop_contracts(to_exclude_from_nondet_init); });
      },
      nb::arg("to_exclude_from_nondet_init") = std::set<std::string>{});
}
