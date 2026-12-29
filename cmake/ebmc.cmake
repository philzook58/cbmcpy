# EBMC builds with Make upstream. Use the same source lists here to build its
# CLI and share the Verilog front end and CBMC libraries with the bindings.
find_package(BISON REQUIRED)
find_package(FLEX REQUIRED)

# The pinned Makefiles start with an SRC list of continued lines.
function(ebmc_make_sources out module)
  set(makefile "${EBMC_SRC}/${module}/Makefile")
  set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${makefile}")
  file(READ "${makefile}" contents)
  string(REGEX MATCH "^SRC = [^\n]*(\n[ \t]+[^\n]+)*" source_list "${contents}")
  string(REGEX MATCHALL "[a-zA-Z0-9_./-]+\\.cpp" sources "${source_list}")
  if(NOT sources)
    message(FATAL_ERROR "No sources found in ${makefile}")
  endif()
  list(REMOVE_ITEM sources ${ARGN})
  list(TRANSFORM sources PREPEND "${EBMC_SRC}/${module}/")
  set(${out} "${sources}" PARENT_SCOPE)
endfunction()

set(verilog_src "${EBMC_SRC}/verilog")
set(verilog_generated "${CMAKE_CURRENT_BINARY_DIR}/verilog")
file(MAKE_DIRECTORY "${verilog_generated}")
bison_target(verilog_parser "${verilog_src}/parser.y"
  "${verilog_generated}/verilog_y.tab.cpp"
  DEFINES_FILE "${verilog_generated}/verilog_y.tab.h"
  COMPILE_FLAGS "-pyyverilog")
flex_target(verilog_scanner "${verilog_src}/scanner.l"
  "${verilog_generated}/verilog_lex.yy.cpp"
  COMPILE_FLAGS "-Pyyverilog")
flex_target(verilog_preprocessor "${verilog_src}/verilog_preprocessor_tokenizer.l"
  "${verilog_generated}/verilog_preprocessor_lex.yy.cpp"
  COMPILE_FLAGS "-Pyyverilog_preprocessor")
add_flex_bison_dependency(verilog_scanner verilog_parser)

ebmc_make_sources(verilog_sources verilog verilog_y.tab.cpp verilog_lex.yy.cpp
  verilog_preprocessor_lex.yy.cpp)
set(ebmc_shared_sources
  "${EBMC_SRC}/ebmc/ebmc_language.cpp"
  "${EBMC_SRC}/ebmc/show_modules.cpp"
  "${EBMC_SRC}/ebmc/transition_system.cpp"
  "${EBMC_SRC}/temporal-logic/ctl.cpp"
  "${EBMC_SRC}/temporal-logic/ltl.cpp"
  "${EBMC_SRC}/temporal-logic/temporal_logic.cpp"
  "${EBMC_SRC}/trans-word-level/show_module_hierarchy.cpp")
add_library(ebmc-verilog STATIC
  ${verilog_sources}
  ${BISON_verilog_parser_OUTPUTS}
  ${FLEX_verilog_scanner_OUTPUTS}
  ${FLEX_verilog_preprocessor_OUTPUTS}
  ${ebmc_shared_sources})
target_include_directories(ebmc-verilog PRIVATE "${verilog_src}" "${verilog_generated}")
target_link_libraries(ebmc-verilog PRIVATE langapi util)

# Add a front end with a generated parser and scanner to a target.
function(ebmc_parser target module prefix scanner)
  set(source_dir "${EBMC_SRC}/${module}")
  set(generated_dir "${CMAKE_CURRENT_BINARY_DIR}/${module}")
  file(MAKE_DIRECTORY "${generated_dir}")
  bison_target(${prefix}_parser "${source_dir}/parser.y"
    "${generated_dir}/${prefix}_y.tab.cpp"
    DEFINES_FILE "${generated_dir}/${prefix}_y.tab.h"
    COMPILE_FLAGS "-pyy${prefix}")
  string(JOIN " " scanner_flags "-Pyy${prefix}" ${ARGN})
  flex_target(${prefix}_scanner "${source_dir}/scanner.l"
    "${generated_dir}/${scanner}.cpp" COMPILE_FLAGS "${scanner_flags}")
  add_flex_bison_dependency(${prefix}_scanner ${prefix}_parser)
  ebmc_make_sources(sources ${module} "${prefix}_y.tab.cpp" "${scanner}.cpp")
  target_sources(${target} PRIVATE ${sources}
    ${BISON_${prefix}_parser_OUTPUTS} ${FLEX_${prefix}_scanner_OUTPUTS})
  target_include_directories(${target} PRIVATE "${source_dir}" "${generated_dir}")
endfunction()

set(ebmc_version_config "${EBMC_SRC}/config.inc")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${ebmc_version_config}")
file(STRINGS "${ebmc_version_config}" ebmc_version_line REGEX "^EBMC_VERSION = ")
string(REGEX REPLACE "^EBMC_VERSION = " "" ebmc_version "${ebmc_version_line}")
if(NOT ebmc_version)
  message(FATAL_ERROR "EBMC_VERSION not found in ${ebmc_version_config}")
endif()
set(ebmc_version_cpp "${CMAKE_CURRENT_BINARY_DIR}/ebmc_version.cpp")
file(CONFIGURE OUTPUT "${ebmc_version_cpp}"
  CONTENT "const char *EBMC_VERSION = \"@ebmc_version@ (ebmc-@ebmc_version@)\";\n"
  @ONLY)

add_executable(ebmc "${ebmc_version_cpp}")
set_target_properties(ebmc PROPERTIES
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/bin")
foreach(module IN ITEMS ebmc aiger btor interpolation lean-frontend temporal-logic
    trans-word-level trans-netlist)
  ebmc_make_sources(sources ${module} ebmc_version.cpp)
  list(REMOVE_ITEM sources ${ebmc_shared_sources})
  target_sources(ebmc PRIVATE ${sources})
endforeach()
ebmc_parser(ebmc vhdl vhdl vhdl_lex.yy -i)

# The TLA+ front end, shared with the bindings. It prints expressions with the
# SMV front end. Its parser is handwritten; only its scanner is generated.
set(tla_src "${EBMC_SRC}/tlalang")
set(tla_generated "${CMAKE_CURRENT_BINARY_DIR}/tlalang")
file(MAKE_DIRECTORY "${tla_generated}")
flex_target(tla_scanner "${tla_src}/tla_scanner.l"
  "${tla_generated}/tla_lex.yy.cpp" COMPILE_FLAGS "-Pyytla")
ebmc_make_sources(tla_sources tlalang tla_lex.yy.cpp)
add_library(ebmc-tla STATIC ${tla_sources} ${FLEX_tla_scanner_OUTPUTS})
target_include_directories(ebmc-tla PRIVATE "${tla_src}")
target_link_libraries(ebmc-tla PRIVATE ebmc-verilog langapi util)
ebmc_parser(ebmc-tla smvlang smv lex.yy)

# EBMC's stub for builds without the Lean front end (--lean-frontend).
target_sources(ebmc PRIVATE "${EBMC_SRC}/lean-frontend/lean_bridge_stub.c")

set(vhdl_standard "${EBMC_SRC}/vhdl/libraries/standard.vhdl")
set(vhdl_library "${CMAKE_CURRENT_BINARY_DIR}/vhdl/library_standard.inc")
add_custom_command(OUTPUT "${vhdl_library}"
  COMMAND file_converter "${vhdl_standard}" > "${vhdl_library}"
  DEPENDS file_converter "${vhdl_standard}"
  VERBATIM)
target_sources(ebmc PRIVATE "${vhdl_library}")
target_link_libraries(ebmc PRIVATE ebmc-tla ebmc-verilog goto-programs json solvers)

if(NOT MSVC)
  target_sources(ebmc PRIVATE
    "${EBMC_SRC}/aiger/aiger_ebmc_language.cpp"
    "${EBMC_SRC}/ebmc/output_aiger.cpp"
    "${ebmc_SOURCE_DIR}/3p/aiger-1.9/aiger.c")
  target_include_directories(ebmc PRIVATE "${ebmc_SOURCE_DIR}/3p")
  install(FILES "${ebmc_SOURCE_DIR}/3p/copyright.aiger-1.9"
    DESTINATION cbmcpy RENAME AIGER-LICENSE COMPONENT cbmcpy)
endif()

# IC3 on Unix uses EBMC's vendored MiniSAT fork (IctMinisat), separate from
# the default solver provided by the CBMC solvers target.
if(NOT WIN32)
  set(old_ic3 "${EBMC_SRC}/old-ic3")
  set(ic3_minisat "${old_ic3}/minisat/minisat")
  file(GLOB old_ic3_sources
    "${old_ic3}/*.cc" "${old_ic3}/build_prob/*.cc" "${old_ic3}/seq_circ/*.cc")
  ebmc_make_sources(ic3_sources ic3)
  add_library(ebmc-ic3 STATIC ${ic3_sources} ${old_ic3_sources}
    "${ic3_minisat}/utils/Options.cc" "${ic3_minisat}/utils/System.cc"
    "${ic3_minisat}/core/Solver.cc" "${ic3_minisat}/simp/SimpSolver.cc")
  target_include_directories(ebmc-ic3 PRIVATE
    "${old_ic3}" "${old_ic3}/build_prob" "${old_ic3}/seq_circ" "${old_ic3}/minisat")
  target_compile_options(ebmc-ic3 PRIVATE -Wno-write-strings)
  target_compile_definitions(ebmc-ic3 PRIVATE __STDC_LIMIT_MACROS __STDC_FORMAT_MACROS)
  target_link_libraries(ebmc-ic3 PRIVATE solvers)
  target_link_libraries(ebmc PRIVATE ebmc-ic3)
  install(FILES "${old_ic3}/minisat/LICENSE"
    DESTINATION cbmcpy RENAME EBMC-MINISAT-LICENSE COMPONENT cbmcpy)
endif()
