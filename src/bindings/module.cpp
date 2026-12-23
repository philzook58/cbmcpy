// Module entry point: global CBMC setup, messages, exceptions, config.
#include "common.h"

#include <nanobind/stl/function.h>

#include <ansi-c/ansi_c_language.h>
#include <ansi-c/gcc_version.h>
#include <ebmc/ebmc_error.h>
#include <langapi/mode.h>
#include <util/cmdline.h>
#include <util/config.h>
#include <util/exception_utils.h>
#include <util/invariant.h>

namespace {

// Raw (intentionally leaked) references: statics must not outlive Python.
PyObject *cprover_error = nullptr;    // cbmcpy.CProverError
PyObject *invariant_failed = nullptr; // cbmcpy.InvariantFailed

std::string with_errors(std::string what) {
  const auto &errors = message_handler().errors;
  for (const auto &e : errors)
    what += "\n" + e;
  return what;
}

/// Translate the exception types CBMC throws into Python exceptions.
void translate(const std::exception_ptr &p) {
  try {
    std::rethrow_exception(p);
  } catch (const invariant_failedt &e) {
    PyErr_SetString(invariant_failed, with_errors(e.what()).c_str());
  } catch (const ebmc_errort &e) {
    auto what = e.what();
    if (what.empty())
      what = "EBMC error";
    if (e.location().is_not_nil())
      what = e.location().as_string() + ": " + what;
    PyErr_SetString(cprover_error, with_errors(what).c_str());
  } catch (const cprover_exception_baset &e) {
    PyErr_SetString(cprover_error, with_errors(e.what()).c_str());
  } catch (const char *e) {
    PyErr_SetString(cprover_error, with_errors(e).c_str());
  } catch (const std::string &e) {
    PyErr_SetString(cprover_error, with_errors(e).c_str());
  } catch (int) { // some front-end paths `throw 0` after reporting an error
    PyErr_SetString(cprover_error, with_errors("CBMC error").c_str());
  }
}

bool c_frontend_ready = false;

} // namespace

void py_message_handlert::print(unsigned level, const std::string &message) {
  message_handlert::print(level, message);
  if (level == messaget::M_ERROR)
    errors.push_back(message);
  if (level > verbosity)
    return;
  if (callback.is_valid() && !callback.is_none()) {
    callback(level, message);
  } else {
    nb::module_ sys = nb::module_::import_("sys");
    sys.attr("stderr").attr("write")(message + "\n");
  }
}

py_message_handlert &message_handler() {
  static py_message_handlert handler;
  return handler;
}

void run_cbmc_impl(const std::function<void()> &f) {
  message_handler().errors.clear();
  f(); // exceptions propagate to `translate`, which appends `errors`
}

optionst to_options(const nb::dict &d) {
  optionst options;
  for (auto [k, v] : d) {
    const std::string key = nb::cast<std::string>(k);
    if (nb::isinstance<nb::bool_>(v))
      options.set_option(key, nb::cast<bool>(v));
    else if (nb::isinstance<nb::int_>(v))
      options.set_option(key, nb::cast<int>(v));
    else if (nb::isinstance<nb::str>(v))
      options.set_option(key, nb::cast<std::string>(v));
    else
      options.set_option(key, nb::cast<std::list<std::string>>(v));
  }
  return options;
}

void ensure_c_frontend() {
  if (c_frontend_ready)
    return;
  // As in libcprover-cpp's api_sessiont constructor.
  if (config.ansi_c.preprocessor == configt::ansi_ct::preprocessort::GCC) {
    gcc_versiont gcc_version;
    gcc_version.get("gcc");
    configure_gcc(gcc_version);
  }
  c_frontend_ready = true;
}

NB_MODULE(_cbmcpy, m) {
  m.doc() = "Thin nanobind bindings to CBMC and EBMC.";

  // Invariant violations throw (and become Python exceptions) instead of
  // calling abort() and taking the interpreter down with them.
  cbmc_invariants_should_throw = true;

  const std::string module_name = nb::cast<std::string>(m.attr("__name__"));
  cprover_error = PyErr_NewException(
    (module_name + ".CProverError").c_str(), PyExc_RuntimeError, nullptr);
  invariant_failed = PyErr_NewException(
    (module_name + ".InvariantFailed").c_str(), PyExc_RuntimeError, nullptr);
  m.attr("CProverError") = nb::handle(cprover_error);
  m.attr("InvariantFailed") = nb::handle(invariant_failed);
  nb::register_exception_translator(
    [](const std::exception_ptr &p, void *) { translate(p); });

  // Global configuration, as cbmc/goto-cc do at startup.
  config.set(cmdlinet{});
  register_language(new_ansi_c_language);

  m.def(
    "config_set",
    [](const std::vector<std::string> &args) {
      std::vector<const char *> argv{"cbmcpy"};
      for (const auto &a : args)
        argv.push_back(a.c_str());
      cmdlinet cmdline;
      if (cmdline.parse(
            static_cast<int>(argv.size()), argv.data(),
            "(function):(classpath):(cp):(main-class):" OPT_CONFIG_C_CPP
              OPT_CONFIG_PLATFORM OPT_CONFIG_BACKEND OPT_CONFIG_LIBRARY)) {
        throw invalid_command_line_argument_exceptiont(
          "cannot parse configuration options", "args");
      }
      config.java.classpath.clear();
      config.java.main_class = irep_idt{};
      if (config.set(cmdline))
        throw invalid_command_line_argument_exceptiont(
          "invalid configuration options", "args");
      c_frontend_ready = false;
    },
    nb::arg("args"),
    "Set CBMC's global `config` from command-line style options, e.g.\n"
    "``config_set(['-D', 'N=3', '--32', '-I', 'include'])``.");

  m.def(
    "set_message_callback",
    [](nb::object callback) { message_handler().callback = callback; },
    nb::arg("callback").none(),
    "Route CBMC messages to ``callback(level, text)``; None prints to "
    "sys.stderr.");
  m.def(
    "set_verbosity",
    [](unsigned v) { message_handler().set_verbosity(v); },
    nb::arg("verbosity"),
    "Message levels: 1 error, 2 warning, 4 result, 6 status, 8 statistics, "
    "9 progress, 10 debug.");
  m.def("get_verbosity", [] { return message_handler().get_verbosity(); });

  init_irep(m);
  init_goto(m);
  init_passes(m);
  init_ebmc(m);
  init_jbmc(m);

  // Release Python references held in statics before interpreter shutdown.
  nb::module_::import_("atexit").attr("register")(nb::cpp_function([] {
    message_handler().callback = nb::object();
  }));
}
