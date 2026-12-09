cmake_minimum_required(VERSION 3.24)
project(cbmcpy LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# CBMC's static libraries get linked into a Python extension (a shared object).
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# --- CBMC --------------------------------------------------------------------
# Pinned to the release that matches `cbmc --version` 6.11.0, so goto binaries
# made by a system goto-cc load. For hacking on CBMC itself, point FetchContent
# at a local tree: -DFETCHCONTENT_SOURCE_DIR_CBMC=/path/to/cbmc
include(FetchContent)
set(CBMCPY_CBMC_URL
    "https://github.com/diffblue/cbmc/archive/refs/tags/cbmc-6.11.0.tar.gz"
    CACHE STRING "CBMC source tarball")
set(CBMCPY_CBMC_SHA256
    "217e5ed631bbd4b39659fde37a603482003605abd4cb2586b09c2da344d925db"
    CACHE STRING "SHA256 of the CBMC source tarball")
set(FETCHCONTENT_UPDATES_DISCONNECTED ON)
set(WITH_JBMC OFF CACHE BOOL "" FORCE)
set(WITH_MEMORY_ANALYZER OFF CACHE BOOL "" FORCE)
set(enable_cbmc_tests OFF CACHE BOOL "" FORCE)
FetchContent_Declare(cbmc
  URL "${CBMCPY_CBMC_URL}"
  URL_HASH "SHA256=${CBMCPY_CBMC_SHA256}"
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
# Git would report cbmcpy's revision from inside the extracted release archive.
# CBMC's Windows build uses Git to find Git Bash, so leave that lookup enabled.
if(NOT WIN32 AND NOT FETCHCONTENT_SOURCE_DIR_CBMC)
  set(CMAKE_DISABLE_FIND_PACKAGE_Git TRUE)
endif()
FetchContent_MakeAvailable(cbmc)
# Build the CLI and the libraries needed by it and the extension.
set_property(DIRECTORY "${cbmc_SOURCE_DIR}" PROPERTY EXCLUDE_FROM_ALL TRUE)
set_property(TARGET cbmc PROPERTY EXCLUDE_FROM_ALL FALSE)

# --- Extension module --------------------------------------------------------
find_package(Python 3.12 REQUIRED
  COMPONENTS Interpreter Development.Module ${SKBUILD_SABI_COMPONENT})
execute_process(
  COMMAND "${Python_EXECUTABLE}" -m nanobind --cmake_dir
  OUTPUT_STRIP_TRAILING_WHITESPACE OUTPUT_VARIABLE nanobind_ROOT)
find_package(nanobind CONFIG REQUIRED)

nanobind_add_module(_cbmcpy STABLE_ABI NB_STATIC
  src/bindings/module.cpp
  src/bindings/irep.cpp
  src/bindings/goto.cpp
  src/bindings/passes.cpp)
target_link_libraries(_cbmcpy PRIVATE goto-instrument-lib analyses goto-programs ansi-c langapi linking util big-int)
target_compile_options(_cbmcpy PRIVATE
  $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-Wall -Wno-unused-parameter>)

# Type stubs are generated from the compiled module, never written by hand.
# The stub is written into the package source directory, where it is committed
# (so type checkers and IDEs work on a fresh checkout) and shipped in the wheel;
# CI fails if the committed copy is stale.
nanobind_add_stub(_cbmcpy_stub
  MODULE _cbmcpy
  OUTPUT "${CMAKE_CURRENT_SOURCE_DIR}/src/cbmcpy/_cbmcpy.pyi"
  PYTHON_PATH $<TARGET_FILE_DIR:_cbmcpy>
  DEPENDS _cbmcpy)

install(TARGETS _cbmcpy LIBRARY DESTINATION cbmcpy COMPONENT cbmcpy)
install(TARGETS cbmc RUNTIME DESTINATION cbmcpy COMPONENT cbmcpy)
install(FILES "${cbmc_SOURCE_DIR}/LICENSE"
  DESTINATION cbmcpy RENAME CBMC-LICENSE COMPONENT cbmcpy)
