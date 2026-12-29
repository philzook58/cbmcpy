cmake_minimum_required(VERSION 3.24)
project(cbmcpy LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# CBMC's static libraries get linked into a Python extension (a shared object).
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

include(FetchContent)
set(FETCHCONTENT_UPDATES_DISCONNECTED ON)

# Use the CBMC revision pinned by EBMC 6.5 so both front ends share one IR.
# Local overrides: FETCHCONTENT_SOURCE_DIR_CBMC and FETCHCONTENT_SOURCE_DIR_EBMC.
FetchContent_Declare(ebmc
  URL "https://codeload.github.com/diffblue/hw-cbmc/tar.gz/refs/tags/ebmc-6.5"
  URL_HASH "SHA256=14f5a14c76906d363637a130e738c3a8d1f41052b9cd8f1840aa134550886578"
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_MakeAvailable(ebmc)
set(EBMC_SRC "${ebmc_SOURCE_DIR}/src")
# Apply the extra IDs to all CBMC translation units, including the bindings.
include_directories("${EBMC_SRC}")
add_compile_definitions("LOCAL_IREP_IDS=<hw_cbmc_irep_ids.h>")

set(WITH_JBMC OFF CACHE BOOL "" FORCE)
set(WITH_MEMORY_ANALYZER OFF CACHE BOOL "" FORCE)
set(enable_cbmc_tests OFF CACHE BOOL "" FORCE)
FetchContent_Declare(cbmc
  URL "https://codeload.github.com/diffblue/cbmc/tar.gz/f17df18eaf4a84e7ab7b4e8f60bac1685ad05045"
  URL_HASH "SHA256=21b550a22e0641c8a14109600f6c785a4ec83e95cdff33c85cbc48195467254f"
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

include(cmake/ebmc.cmake)
include(cmake/jbmc.cmake)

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
  src/bindings/passes.cpp
  src/bindings/ebmc.cpp
  src/bindings/jbmc.cpp)
target_link_libraries(_cbmcpy PRIVATE ebmc-tla ebmc-verilog java_bytecode miniz pointer-analysis goto-instrument-lib analyses goto-programs ansi-c langapi linking util big-int)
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
install(TARGETS cbmc ebmc jbmc RUNTIME DESTINATION cbmcpy COMPONENT cbmcpy)
install(FILES "${cbmc_SOURCE_DIR}/LICENSE"
  DESTINATION cbmcpy RENAME CBMC-LICENSE COMPONENT cbmcpy)
install(FILES "${ebmc_SOURCE_DIR}/LICENSE"
  DESTINATION cbmcpy RENAME EBMC-LICENSE COMPONENT cbmcpy)
