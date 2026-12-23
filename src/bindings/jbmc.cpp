// JBMC's Java bytecode front end, class hierarchy, and Java lowering passes.
#include "common.h"

#include <nanobind/stl/map.h>

#include <ansi-c/goto-conversion/goto_convert_functions.h>
#include <goto-programs/adjust_float_expressions.h>
#include <goto-programs/class_hierarchy.h>
#include <goto-programs/goto_check.h>
#include <goto-programs/goto_model.h>
#include <goto-programs/instrument_preconditions.h>
#include <goto-programs/remove_skip.h>
#include <goto-programs/remove_virtual_functions.h>
#include <goto-programs/set_properties.h>
#include <java_bytecode/convert_java_nondet.h>
#include <java_bytecode/java_bytecode_language.h>
#include <java_bytecode/java_object_factory_parameters.h>
#include <java_bytecode/lazy_goto_model.h>
#include <java_bytecode/remove_exceptions.h>
#include <java_bytecode/remove_instanceof.h>
#include <java_bytecode/remove_java_new.h>
#include <java_bytecode/replace_java_nondet.h>
#include <java_bytecode/simple_method_stubbing.h>
#include <langapi/mode.h>
#include <linking/static_lifetime_init.h>
#include <pointer-analysis/add_failed_symbols.h>
#include <util/config.h>
#include <util/exception_utils.h>
#include <util/journalling_symbol_table.h>
#include <util/namespace.h>
#include <util/prefix.h>
#include <util/suffix.h>

#include <algorithm>
#include <filesystem>
#include <memory>
#include <optional>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace {

// Save and restore CBMC's global Java/entry config across one load call so
// repeated calls in the same Python process do not leak classpath or main_class.
struct java_config_guardt {
  std::list<std::string> saved_classpath;
  irep_idt saved_main_class;
  std::optional<std::string> saved_main;

  java_config_guardt()
      : saved_classpath(config.java.classpath),
        saved_main_class(config.java.main_class),
        saved_main(config.main) {}

  ~java_config_guardt() {
    config.java.classpath = std::move(saved_classpath);
    config.java.main_class = saved_main_class;
    config.main = std::move(saved_main);
  }
};

struct java_loader_handlert {
  optionst options;
  java_object_factory_parameterst object_factory_params;
  bool process;
  bool stub_missing;
  bool stub_objects_are_not_null;
  std::unique_ptr<class_hierarchyt> class_hierarchy;

  java_loader_handlert(optionst opts, bool process_passes, bool stub)
      : options(std::move(opts)),
        process(process_passes),
        stub_missing(stub),
        stub_objects_are_not_null(
          options.get_bool_option("java-assume-inputs-non-null")) {
    object_factory_params.set(options);
  }

  void process_goto_function(goto_model_functiont &function,
                             const abstract_goto_modelt &,
                             const optionst &opts) {
    if (!process)
      return;

    journalling_symbol_tablet &symbol_table = function.get_symbol_table();
    namespacet ns(symbol_table);
    goto_functionst::goto_functiont &goto_function =
      function.get_goto_function();

    remove_instanceof(function.get_function_id(), goto_function, symbol_table,
                      *class_hierarchy, message_handler());
    remove_virtual_functions(function, *class_hierarchy);
    replace_java_nondet(function);
    convert_nondet(function, message_handler(), object_factory_params, ID_java);
    transform_assertions_assumptions(opts, goto_function.body);
    remove_java_new(function.get_function_id(), goto_function, symbol_table,
                    message_handler());
    adjust_float_expressions(goto_function, ns);

    const journalling_symbol_tablet::changesett new_symbols =
      symbol_table.get_inserted();
    for (const irep_idt &new_symbol_name : new_symbols) {
      add_failed_symbol_if_needed(symbol_table.lookup_ref(new_symbol_name),
                                  symbol_table);
    }
  }

  bool process_goto_functions(goto_modelt &goto_model, const optionst &) {
    if (!process) {
      goto_model.goto_functions.update();
      return false;
    }

    remove_exceptions(goto_model, *class_hierarchy, message_handler());
    instrument_preconditions(goto_model);
    goto_model.goto_functions.update();
    remove_skip(goto_model);
    label_properties(goto_model);
    return false;
  }

  bool can_generate_function_body(const irep_idt &name) const {
    if (!stub_missing)
      return false;
    static const irep_idt initialize_id = INITIALIZE_FUNCTION;
    return name != goto_functionst::entry_point() && name != initialize_id;
  }

  bool generate_function_body(const irep_idt &function_name,
                              symbol_table_baset &symbol_table,
                              goto_functiont &function,
                              bool body_available) {
    if (body_available || !can_generate_function_body(function_name))
      return false;

    if (symbol_table.lookup_ref(function_name).mode == ID_java) {
      java_generate_simple_method_stub(function_name, symbol_table,
                                       stub_objects_are_not_null,
                                       object_factory_params,
                                       message_handler());
      goto_convert_functionst converter(symbol_table, message_handler());
      converter.convert_function(function_name, function);
      return true;
    }
    return false;
  }
};

optionst java_default_options(const nb::dict &user_options) {
  optionst opts = to_options(user_options);
  for (const char *key : {"assertions", "assumptions", "built-in-assertions",
                          "uncaught-exception-check"}) {
    if (!opts.is_set(key))
      opts.set_option(key, true);
  }
  return opts;
}

std::string normalize_class_name(std::string name) {
  std::replace(name.begin(), name.end(), '/', '.');
  if (has_suffix(name, ".class"))
    name.resize(name.size() - 6);
  return name;
}

} // namespace

void init_jbmc(nb::module_ &m) {
  register_language(new_java_bytecode_language);

  nb::class_<class_hierarchyt::entryt>(m, "class_hierarchy_entryt")
    .def_ro("parents", &class_hierarchyt::entryt::parents)
    .def_ro("children", &class_hierarchyt::entryt::children)
    .def_ro("is_abstract", &class_hierarchyt::entryt::is_abstract);

  nb::class_<class_hierarchyt>(m, "class_hierarchyt")
    .def(nb::init<const symbol_tablet &>(), nb::arg("symbol_table"))
    .def_ro("class_map", &class_hierarchyt::class_map)
    .def("get_children_trans", &class_hierarchyt::get_children_trans,
         nb::arg("id"))
    .def("get_parents_trans", &class_hierarchyt::get_parents_trans,
         nb::arg("id"))
    .def("__str__", [](const class_hierarchyt &h) {
      std::ostringstream out;
      h.output(out, false);
      return out.str();
    });

  m.def(
    "initialize_java_goto_model",
    [](const std::vector<std::string> &files,
       const nb::dict &options,
       const std::optional<std::string> &main_class,
       const std::vector<std::string> &classpath,
       bool process,
       bool stub_missing) {
      java_config_guardt guard;
      const optionst opts = java_default_options(options);

      std::vector<std::string> input_files = files;
      std::vector<std::string> cp_entries = classpath;
      std::string resolved_main_class =
        main_class ? normalize_class_name(*main_class) : std::string{};

      // Convenience: a single .class file path sets its directory on the
      // classpath and its stem as main_class when main_class is not given.
      if (resolved_main_class.empty() && input_files.size() == 1 &&
          has_suffix(input_files[0], ".class")) {
        const std::filesystem::path p(input_files[0]);
        if (!std::filesystem::exists(p))
          throw system_exceptiont("cannot read class file: " + input_files[0]);
        const std::filesystem::path dir =
          p.has_parent_path() ? p.parent_path() : std::filesystem::path(".");
        cp_entries.insert(cp_entries.begin(), dir.string());
        resolved_main_class = p.stem().string();
        input_files.clear();
      }

      if (input_files.empty() && resolved_main_class.empty())
        throw nb::value_error(
          "expected at least one .class/.jar/.gb file or a main_class");

      if (!cp_entries.empty()) {
        config.java.classpath.clear();
        for (const auto &entry : cp_entries)
          config.java.classpath.push_back(entry);
      }
      config.java.main_class = resolved_main_class;

      if (opts.is_set("function"))
        config.main = opts.get_option("function");
      else
        config.main.reset();

      return run_cbmc([&] {
        java_loader_handlert handler(opts, process, stub_missing);
        lazy_goto_modelt lazy_model = lazy_goto_modelt::from_handler_object(
          handler, opts, message_handler());
        lazy_model.initialize(input_files, opts);
        handler.class_hierarchy =
          std::make_unique<class_hierarchyt>(lazy_model.symbol_table);
        add_failed_symbols(lazy_model.symbol_table);
        lazy_model.load_all_functions();

        std::unique_ptr<goto_modelt> model =
          lazy_goto_modelt::process_whole_model_and_freeze(
            std::move(lazy_model));
        if (!model)
          throw system_exceptiont("JBMC failed to finalize goto model");
        return std::move(*model);
      });
    },
    nb::arg("files") = std::vector<std::string>{},
    nb::arg("options") = nb::dict(),
    nb::kw_only(),
    nb::arg("main_class") = nb::none(),
    nb::arg("classpath") = std::vector<std::string>{},
    nb::arg("process") = true,
    nb::arg("stub_missing") = true,
    "Load Java bytecode (.class, .jar, or main_class on classpath) into a "
    "goto_modelt using JBMC's lazy loader. When process=True (default), runs "
    "JBMC's Java lowering passes (instanceof, virtual dispatch, nondet, "
    "java_new, exceptions) while keeping SET_RETURN_VALUE intact.");

  // --- Individual Java passes ------------------------------------------------
  m.def(
    "remove_instanceof",
    [](goto_modelt &model, const class_hierarchyt *hierarchy) {
      invalidate_instructions();
      run_cbmc([&] {
        if (hierarchy) {
          remove_instanceof(model, *hierarchy, message_handler());
        } else {
          class_hierarchyt h(model.symbol_table);
          remove_instanceof(model, h, message_handler());
        }
      });
    },
    nb::arg("model"), nb::arg("class_hierarchy") = nb::none());

  m.def(
    "remove_virtual_functions",
    [](goto_modelt &model, const class_hierarchyt *hierarchy) {
      invalidate_instructions();
      run_cbmc([&] {
        if (hierarchy)
          remove_virtual_functions(model, *hierarchy);
        else
          remove_virtual_functions(model);
      });
    },
    nb::arg("model"), nb::arg("class_hierarchy") = nb::none());

  m.def(
    "remove_java_new",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] { remove_java_new(model, message_handler()); });
    },
    nb::arg("model"));

  m.def(
    "remove_exceptions",
    [](goto_modelt &model, const class_hierarchyt *hierarchy) {
      invalidate_instructions();
      run_cbmc([&] {
        if (hierarchy) {
          remove_exceptions(model, *hierarchy, message_handler());
        } else {
          class_hierarchyt h(model.symbol_table);
          remove_exceptions(model, h, message_handler());
        }
      });
    },
    nb::arg("model"), nb::arg("class_hierarchy") = nb::none());

  m.def(
    "replace_java_nondet",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] { replace_java_nondet(model); });
    },
    nb::arg("model"));

  m.def(
    "label_properties",
    [](goto_modelt &model) {
      invalidate_instructions();
      run_cbmc([&] { label_properties(model); });
    },
    nb::arg("model"));
}
