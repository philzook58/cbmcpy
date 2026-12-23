// Shared declarations for the cbmcpy nanobind module.
//
// The bindings are deliberately thin: classes and functions keep their CBMC
// C++ names, so CBMC's doxygen documentation applies directly.
#pragma once

#include <nanobind/nanobind.h>
#include <nanobind/stl/list.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/vector.h>

#include <util/dstring.h>
#include <util/message.h>
#include <util/mp_arith.h>
#include <util/options.h>

#include <functional>
#include <optional>
#include <string>
#include <type_traits>
#include <vector>

namespace nb = nanobind;

// --- Automatic conversions ---------------------------------------------------
// irep_idt (dstringt) <-> str and mp_integer (BigInt) <-> int. Every bound
// function using these types converts without per-function code.
namespace nanobind::detail {

template <> struct type_caster<dstringt> {
  NB_TYPE_CASTER(dstringt, const_name("str"))

  bool from_python(handle src, uint8_t, cleanup_list *) noexcept {
    Py_ssize_t size;
    const char *str = PyUnicode_AsUTF8AndSize(src.ptr(), &size);
    if (!str) {
      PyErr_Clear();
      return false;
    }
    value = dstringt(std::string(str, static_cast<std::size_t>(size)));
    return true;
  }

  static handle from_cpp(const dstringt &v, rv_policy, cleanup_list *) noexcept {
    const std::string &s = ::as_string(v);
    return PyUnicode_FromStringAndSize(s.data(), static_cast<Py_ssize_t>(s.size()));
  }
};

template <> struct type_caster<mp_integer> {
  NB_TYPE_CASTER(mp_integer, const_name("int"))

  bool from_python(handle src, uint8_t, cleanup_list *) noexcept {
    if (!PyLong_Check(src.ptr()))
      return false;
    PyObject *hex = PyNumber_ToBase(src.ptr(), 16); // "0x1f" or "-0x1f"
    if (!hex) {
      PyErr_Clear();
      return false;
    }
    Py_ssize_t size;
    const char *str = PyUnicode_AsUTF8AndSize(hex, &size);
    std::string s(str, static_cast<std::size_t>(size));
    Py_DECREF(hex);
    const bool negative = s[0] == '-';
    value = string2integer(s.substr(negative ? 3 : 2), 16);
    if (negative)
      value = -value;
    return true;
  }

  static handle from_cpp(const mp_integer &v, rv_policy, cleanup_list *) noexcept {
    const std::string s = integer2string(v, 16);
    return PyLong_FromString(s.c_str(), nullptr, 16);
  }
};

} // namespace nanobind::detail

// --- Messages and errors -----------------------------------------------------

/// Forwards CBMC messages to a Python callback (or sys.stderr), and keeps the
/// error messages of the current call so exceptions can include them.
class py_message_handlert : public message_handlert {
public:
  py_message_handlert() { verbosity = messaget::M_WARNING; }

  void print(unsigned level, const std::string &message) override;
  void print(unsigned, const xmlt &) override {}
  void print(unsigned, const jsont &) override {}
  void flush(unsigned) override {}

  nb::object callback; // None/unset: print to sys.stderr
  std::vector<std::string> errors;
};

/// The single process-wide message handler (CBMC state is global anyway).
py_message_handlert &message_handler();

/// Run `f` with fresh error collection; CBMC exceptions escaping `f` are
/// re-raised as Python exceptions that include the collected error messages.
void run_cbmc_impl(const std::function<void()> &f);

template <class F> auto run_cbmc(F &&f) {
  using R = decltype(f());
  if constexpr (std::is_void_v<R>) {
    run_cbmc_impl(f);
  } else {
    std::optional<R> result;
    run_cbmc_impl([&] { result.emplace(f()); });
    return std::move(*result);
  }
}

/// Build an optionst from a Python dict of str -> bool | int | str | list[str].
optionst to_options(const nb::dict &d);

/// Lazily configure the C front end (gcc version probing) before first use.
void ensure_c_frontend();

/// Called by every pass: instruction handles read before it become stale.
void invalidate_instructions();

void init_irep(nb::module_ &m);
void init_goto(nb::module_ &m);
void init_passes(nb::module_ &m);
void init_ebmc(nb::module_ &m);
void init_jbmc(nb::module_ &m);
