# This package still owns its ament index, package.xml and executable.
# All native targets have been configured and built by the shared job pool.
if(NOT S10_OVERLAP)
  message(FATAL_ERROR "S10_STAGE_LINK requires S10_OVERLAP")
endif()
find_package(ament_cmake REQUIRED)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(BUILD_PLATFORM "x86" CACHE STRING "Target platform (x86 or arm)")
set(_stage "${CMAKE_BINARY_DIR}/../drdds/s10-stage")
if(NOT EXISTS "${_stage}/app.cmake")
  message(FATAL_ERROR "Build both packages together with --packages-up-to s10_sdk_deploy")
endif()
include("${_stage}/app.cmake")
get_filename_component(_here "${CMAKE_CURRENT_SOURCE_DIR}" REALPATH)
if(NOT _here STREQUAL s10_tree OR NOT BUILD_PLATFORM STREQUAL s10_platform
    OR NOT CMAKE_BUILD_TYPE STREQUAL s10_profile OR NOT EXISTS "${s10_program}")
  message(FATAL_ERROR "Expected the executable from the matching native workspace build")
endif()
# colcon can select just the app on subsequent builds. In that case
# ask the original CMake graph to check all compiler dependencies, too.
# With both packages selected, this traverses an up-to-date graph.
get_filename_component(_s10_stage_build "${_stage}" DIRECTORY)
if(CMAKE_GENERATOR STREQUAL "Unix Makefiles")
  # Recursive make uses the parent's token pool. A second cmake --build
  # would reapply CMAKE_BUILD_PARALLEL_LEVEL, starting another -j pool.
  set(_s10_refresh $(MAKE) -C "${_s10_stage_build}" rl_deploy)
else()
  set(_s10_refresh "${CMAKE_COMMAND}" --build "${_s10_stage_build}" --target rl_deploy)
endif()
add_custom_target(s10_refresh_app ALL
  COMMAND ${_s10_refresh} VERBATIM
  COMMENT "Checking the staged S10 executable and its dependencies")

# A small gain change can relink the program within the same second.
# CMake's timestamp-only install test can then leave the old gains in
# place. Keep the usual PROGRAMS rule, permissions, prefix and manifest,
# but force this one executable to be installed even if mtimes match.
install(CODE [[
  if(DEFINED ENV{CMAKE_INSTALL_ALWAYS})
    set(_s10_saved_install "$ENV{CMAKE_INSTALL_ALWAYS}")
  endif()
  set(ENV{CMAKE_INSTALL_ALWAYS} 1)
]])
install(PROGRAMS "${s10_program}" DESTINATION lib/${PROJECT_NAME})
install(CODE [[
  if(DEFINED _s10_saved_install)
    set(ENV{CMAKE_INSTALL_ALWAYS} "${_s10_saved_install}")
    unset(_s10_saved_install)
  else()
    unset(ENV{CMAKE_INSTALL_ALWAYS})
  endif()
]])
