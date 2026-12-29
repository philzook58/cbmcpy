# Build JBMC's C++ libraries and CLI from the pinned CBMC tree without Maven/JDK.
# Upstream jbmc/CMakeLists.txt requires Maven to build java-models-library and
# the Java regression suite; here we build only the C/C++ targets directly.

set(JBMC_SRC "${cbmc_SOURCE_DIR}/jbmc/src")

function(jbmc_include_dirs target)
  target_include_directories(${target} PUBLIC
    "${JBMC_SRC}"
    "${cbmc_SOURCE_DIR}/src"
    "${cbmc_BINARY_DIR}/src")
endfunction()

# miniz (ZIP/JAR reader)
file(GLOB_RECURSE miniz_sources "${JBMC_SRC}/miniz/*.cpp" "${JBMC_SRC}/miniz/*.h")
add_library(miniz STATIC ${miniz_sources})
jbmc_include_dirs(miniz)

# miniz's MIT notice is the first comment of its source file.
file(READ "${JBMC_SRC}/miniz/miniz.cpp" miniz_license)
string(FIND "${miniz_license}" "/*" miniz_license_begin)
string(FIND "${miniz_license}" "*/" miniz_license_end)
math(EXPR miniz_license_length "${miniz_license_end} + 2 - ${miniz_license_begin}")
string(SUBSTRING "${miniz_license}" ${miniz_license_begin} ${miniz_license_length}
  miniz_license)
if(NOT miniz_license MATCHES "Permission is hereby granted")
  message(FATAL_ERROR "miniz license not found in miniz.cpp")
endif()
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/MINIZ-LICENSE" "${miniz_license}\n")
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/MINIZ-LICENSE"
  DESTINATION cbmcpy COMPONENT cbmcpy)

# java_bytecode front end
file(GLOB java_bytecode_sources "${JBMC_SRC}/java_bytecode/*.cpp")
file(GLOB_RECURSE java_bytecode_headers "${JBMC_SRC}/java_bytecode/*.h")
add_library(java_bytecode STATIC ${java_bytecode_sources} ${java_bytecode_headers})
jbmc_include_dirs(java_bytecode)
target_link_libraries(java_bytecode PUBLIC util goto-programs miniz json ansi-c)

# jbmc-lib and jbmc CLI executable
file(GLOB_RECURSE jbmc_sources "${JBMC_SRC}/jbmc/*.cpp" "${JBMC_SRC}/jbmc/*.h")
list(REMOVE_ITEM jbmc_sources "${JBMC_SRC}/jbmc/jbmc_main.cpp")
add_library(jbmc-lib STATIC ${jbmc_sources})
jbmc_include_dirs(jbmc-lib)
target_link_libraries(jbmc-lib PUBLIC
  ansi-c
  assembler
  big-int
  cbmc-lib
  goto-checker
  goto-instrument-lib
  goto-programs
  goto-symex
  java_bytecode
  json
  langapi
  linking
  miniz
  pointer-analysis
  solvers
  util
  xml)

add_executable(jbmc "${JBMC_SRC}/jbmc/jbmc_main.cpp")
set_target_properties(jbmc PROPERTIES
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/bin")
target_link_libraries(jbmc PRIVATE jbmc-lib)
