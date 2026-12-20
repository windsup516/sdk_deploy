cmake_minimum_required(VERSION 3.5)
project(drdds)
if(POLICY CMP0077)
  cmake_policy(SET CMP0077 NEW)
endif()
include(cmake/native-defaults.cmake)

# Default to C99
if(NOT CMAKE_C_STANDARD)
  set(CMAKE_C_STANDARD 99)
endif()

# Default to C++14
if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 14)
endif()

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

if(POLICY CMP0148)
  cmake_policy(SET CMP0148 OLD)
endif()

option(S10_NATIVE_CONFIG "Reuse native Jazzy Python and path discovery" OFF)
if(S10_NATIVE_CONFIG)
  if(CMAKE_CROSSCOMPILING OR NOT CMAKE_SYSTEM_NAME STREQUAL "Linux"
      OR CMAKE_VERSION VERSION_LESS 3.20 OR NOT "$ENV{ROS_DISTRO}" STREQUAL "jazzy")
    message(FATAL_ERROR "S10_NATIVE_CONFIG requires native Linux, Jazzy and CMake 3.20+")
  endif()
  list(PREPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake/native")
endif()
find_package(ament_cmake REQUIRED)
if(S10_NATIVE_CONFIG)
  include(cmake/native-paths.cmake)
endif()
find_package(rosidl_default_generators REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(std_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)

file(GLOB_RECURSE MSG_FILES RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}/msg" "msg/*.msg")
list(TRANSFORM MSG_FILES PREPEND "msg/")

file(GLOB_RECURSE SRV_FILES RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}/srv" "srv/*.srv")
list(TRANSFORM SRV_FILES PREPEND "srv/")

option(S10_PARALLEL_IDL "Schedule the Jazzy Python generator as soon as the IDLs are available" OFF)
if(S10_PARALLEL_IDL)
  if(NOT "$ENV{ROS_DISTRO}" STREQUAL "jazzy" OR NOT S10_BATCH_GENERATED)
    message(FATAL_ERROR "Use S10_PARALLEL_IDL with S10_BATCH_GENERATED on Jazzy")
  endif()
  include(cmake/early-python.cmake)
endif()

option(S10_SHARE_PARSE "Share the IDL trees within a Jazzy drdds build" OFF)
if(S10_SHARE_PARSE)
  if(NOT S10_PARALLEL_IDL)
    message(FATAL_ERROR "S10_SHARE_PARSE requires S10_PARALLEL_IDL on Jazzy")
  endif()
  include(cmake/parse-once.cmake)
  option(S10_SUPPORT_BATCH "Share one Python interpreter for Jazzy type support" ON)
  if(S10_SUPPORT_BATCH)
    include(cmake/batch-support.cmake)
    set(_s10_orig_extensions "${AMENT_EXTENSIONS_rosidl_generate_idl_interfaces}")
    s10_prepare_support()
  endif()
endif()

option(S10_OVERLAP "Build the adjacent S10 workspace in one shared job pool" OFF)
# Make can otherwise start every small generator before visiting the
# nested application. Submit the long independent units and the headers
# needed by transport first, without serializing any of the support libs.
if(S10_OVERLAP)
  add_custom_target(s10_workspace_front ALL)
endif()

rosidl_generate_interfaces(${PROJECT_NAME}
  ${MSG_FILES}
  ${SRV_FILES}
  DEPENDENCIES geometry_msgs std_msgs sensor_msgs
)

if(S10_SHARE_PARSE AND S10_SUPPORT_BATCH)
  set(AMENT_EXTENSIONS_rosidl_generate_idl_interfaces "${_s10_orig_extensions}")
  unset(_s10_orig_extensions)
  s10_finish_support()
endif()

if(S10_PARALLEL_IDL)
  set(rosidl_generator_py_DIR "${_s10_py_dir}")
  unset(_s10_py_dir)
  include(cmake/description-units.cmake)
endif()

# Batch type support libraries independently of the optional Jazzy
# description wrapper and Python generator changes.
if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.16)
  foreach(_flavour IN ITEMS c fastrtps_c introspection_c)
    set(_support "${PROJECT_NAME}__rosidl_typesupport_${_flavour}")
    if(TARGET "${_support}")
      set_target_properties("${_support}" PROPERTIES
        UNITY_BUILD ON UNITY_BUILD_BATCH_SIZE 24)
    endif()
  endforeach()
endif()

# C++ per-message support may instantiate a template for a field's type.
# Its specialization must live in a separate translation unit. Group only
# siblings in this message graph. Unknown messages stay independent.
if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.18)
  # Generated function bodies have unique message-specific names.
  set(_cgen "${PROJECT_NAME}__rosidl_generator_c")
  if(TARGET "${_cgen}")
    set_target_properties("${_cgen}" PROPERTIES UNITY_BUILD ON UNITY_BUILD_MODE GROUP)
    get_target_property(_c_files "${_cgen}" SOURCES)
    foreach(_file IN LISTS _c_files)
      if(_file MATCHES "__functions[.]c$")
        set_source_files_properties("${_file}" PROPERTIES UNITY_GROUP functions)
      elseif(S10_PARALLEL_IDL AND _file MATCHES "__type_support[.]c$")
        set_source_files_properties("${_file}" PROPERTIES UNITY_GROUP handles)
      endif()
    endforeach()
  endif()
  set(_leaves battery_data_value imu_data_value joint_cmd_value joint_data
    joint_data_cmd joint_value meta_type robot_status std_msg_float32
    std_msg_int32 std_status steer_value)
  set(_values joints_data_cmd_value joints_data_value)
  set(_wrappers battery_data gamepad_data imu_data joints_data joints_data_cmd steer)
  foreach(_flavour IN ITEMS cpp fastrtps_cpp introspection_cpp)
    set(_support "${PROJECT_NAME}__rosidl_typesupport_${_flavour}")
    if(TARGET "${_support}")
      set_target_properties("${_support}" PROPERTIES UNITY_BUILD ON UNITY_BUILD_MODE GROUP)
      get_target_property(_sources "${_support}" SOURCES)
      foreach(_file IN LISTS _sources)
        get_filename_component(_filename "${_file}" NAME)
        if(_filename MATCHES "^([a-z0-9_]+)__type_support[.]cpp$")
          set(_message "${CMAKE_MATCH_1}")
          foreach(_level IN ITEMS _leaves _values _wrappers)
            if(_message IN_LIST ${_level})
              set_source_files_properties("${_file}" PROPERTIES UNITY_GROUP "${_level}")
            endif()
          endforeach()
        endif()
      endforeach()
    endif()
  endforeach()
endif()

option(S10_BATCH_GENERATED "Batch the complete Jazzy type support in dependency order" OFF)
if(S10_BATCH_GENERATED)
  if(NOT "$ENV{ROS_DISTRO}" STREQUAL "jazzy" OR CMAKE_VERSION VERSION_LESS 3.20)
    message(FATAL_ERROR "Ordered generated support is tested with Jazzy and CMake 3.20+")
  endif()
  include(cmake/ordered-support.cmake)
endif()

if(NOT S10_OVERLAP OR NOT S10_STAGE_LINK OR NOT S10_JAZZY_WORKSPACE)
  file(REMOVE "${CMAKE_CURRENT_BINARY_DIR}/s10-stage/native-arm.txt")
endif()
if(S10_OVERLAP)
  set(BUILD_PLATFORM "x86" CACHE STRING "Target platform (x86 or arm)")
  add_subdirectory("../S10_sdk_deploy/cmake/overlap" s10-stage)
  add_dependencies(s10_workspace_front s10_compute s10_transport)
endif()

ament_export_dependencies(rosidl_default_runtime)
ament_package()

