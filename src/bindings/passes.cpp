// goto-program transformations. Each mutates the model in place and keeps the
// C++ argument order, minus the message handler (always cbmcpy's). Each one
// also invalidates instruction handles read before it (see goto.cpp).
#include "common.h"

#include <ansi-c/cprover_library.h>
#include <ansi-c/goto-conversion/goto_check_c.h>
#include <ansi-c/goto-conversion/link_to_library.h>
#include <goto-programs/goto_inline.h>
#include <goto-programs/goto_model.h>
#include <goto-programs/remove_function_pointers.h>
#include <goto-programs/remove_returns.h>
#include <goto-programs/remove_skip.h>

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
}
