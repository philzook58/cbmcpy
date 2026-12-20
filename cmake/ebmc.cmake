# EBMC builds with Make upstream. Use the same source lists here to build its
# Verilog front end against the same CBMC libraries as the bindings.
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
