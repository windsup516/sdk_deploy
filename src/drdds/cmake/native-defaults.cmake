# A fresh two-package workspace on the S10 uses the usual colcon command.
# A stand-alone message package and cross builds keep their ordinary graph.
set(_s10_pair OFF)
if(BUILD_PLATFORM STREQUAL "arm" AND "$ENV{ROS_DISTRO}" STREQUAL "jazzy"
    AND CMAKE_SYSTEM_NAME STREQUAL "Linux" AND NOT CMAKE_CROSSCOMPILING
    AND CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64)$"
    AND CMAKE_GENERATOR STREQUAL "Unix Makefiles"
    AND CMAKE_VERSION VERSION_GREATER_EQUAL 3.20
    AND EXISTS "${CMAKE_CURRENT_LIST_DIR}/../../S10_sdk_deploy/cmake/overlap/CMakeLists.txt")
  set(_s10_pair ON)
endif()
option(S10_JAZZY_WORKSPACE "Use the native two-package ARM build" ${_s10_pair})
if(S10_JAZZY_WORKSPACE AND _s10_pair)
  foreach(_option OVERLAP STAGE_LINK COMPACT_ENDPOINTS BATCH_GENERATED
      PARALLEL_IDL SHARE_PARSE TEMPLATE_SCAN NATIVE_CONFIG)
    if(NOT DEFINED S10_${_option})
      set(S10_${_option} ON)
    endif()
  endforeach()
  message(STATUS "S10 native ARM workspace selected")
endif()
unset(_s10_pair)
