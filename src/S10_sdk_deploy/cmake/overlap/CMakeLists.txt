# Loaded only in an explicit, single-config, native workspace build.
# Use the same build graph as rosidl so Make's jobserver is shared. Nothing
# here is installed by drdds. The deploy package owns installation.
if(NOT TARGET drdds__rosidl_generator_cpp OR CMAKE_CONFIGURATION_TYPES)
  message(FATAL_ERROR "S10_OVERLAP requires the ROSIDL C++ generator and a single-config build")
endif()
if(CMAKE_CROSSCOMPILING OR (BUILD_PLATFORM STREQUAL "arm" AND
   NOT CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64)$"))
  message(FATAL_ERROR "Use the normal standalone packages for cross compilation")
endif()
get_filename_component(_sdk "${CMAKE_CURRENT_SOURCE_DIR}/../.." REALPATH)
set(THIRD_PARTY "${_sdk}/third_party")
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
# Apply the application flags in this directory only. Do not leak -O3/-w
# to the message support targets, which retain their upstream defaults.
set_property(DIRECTORY PROPERTY COMPILE_OPTIONS -w -fPIC)
find_package(rclcpp REQUIRED)
include_directories(
  "${_sdk}/include/types" "${_sdk}/include/utils"
  "${_sdk}/interface/robot" "${_sdk}/interface/user_command"
  "${_sdk}/interface/network" "${_sdk}/state_machine" "${_sdk}/run_policy"
  "${THIRD_PARTY}/eigen" "${THIRD_PARTY}/gamepad/include"
  "${THIRD_PARTY}/onnxruntime/${BUILD_PLATFORM}/include")

set(_parts "${_sdk}/state_machine/quadruped_wheel/components")
set(_dds "${_parts}/hardware.cpp" "${_parts}/dds_command.cpp")
file(GLOB_RECURSE _sources CONFIGURE_DEPENDS "${_sdk}/state_machine/*.c*")
list(REMOVE_ITEM _sources ${_dds} "${_parts}/gamepad.cpp")

option(S10_COMPACT_ENDPOINTS "Use one typed, inter-process executor adapter on Jazzy" OFF)
if(S10_COMPACT_ENDPOINTS)
  if(NOT "$ENV{ROS_DISTRO}" STREQUAL "jazzy")
    message(FATAL_ERROR "S10_COMPACT_ENDPOINTS is specific to ROS 2 Jazzy")
  endif()
  add_compile_definitions(S10_COMPACT_ENDPOINTS=1)
  # This unit has no dependency on generated drdds headers.
  add_library(s10_executor OBJECT native_node.cpp)
  ament_target_dependencies(s10_executor rclcpp)
  # Schedule this unit independently of IDL conversion. The transport
  # target below still depends on the generated drdds C++ headers.
  set(_extra_objects ";$<TARGET_OBJECTS:s10_executor>")
endif()

add_library(s10_transport OBJECT ${_dds})
# This dependency supplies the actual ROSIDL headers and their generation
# order. Linking the type support libraries waits until the deploy step.
target_link_libraries(s10_transport drdds__rosidl_generator_cpp)
add_library(s10_compute OBJECT "${_sdk}/main.cpp" "${_parts}/gamepad.cpp" ${_sources})
foreach(_group IN ITEMS s10_transport s10_compute)
  target_compile_definitions(${_group} PRIVATE S10_SEPARATE_GAINS=1 S10_SPLIT_COMPONENTS=1)
  ament_target_dependencies(${_group} rclcpp std_msgs)
endforeach()

add_subdirectory("${_sdk}/interface" interface)
if(S10_BATCH_GENERATED)
  # The ROS callbacks and the hardware interface share the same type
  # includes. The controller stays independent from message generation.
  set_target_properties(s10_transport interface PROPERTIES
    UNITY_BUILD ON UNITY_BUILD_BATCH_SIZE 8)
  # Only transport and the controller need Eigen. Compile the parameter
  # definitions with the controller, and query its existing feedback
  # object without pulling matrix templates into the JSON input unit.
  target_compile_definitions(s10_transport PRIVATE S10_COMPONENT_CORE_ONLY=1)
  target_sources(s10_compute PRIVATE feedback.cpp)
  set_target_properties(s10_compute PROPERTIES UNITY_BUILD ON UNITY_BUILD_MODE GROUP
    UNITY_BUILD_CODE_BEFORE_INCLUDE "#define S10_CONTROL_MATH 1")
  set_source_files_properties("${_sdk}/main.cpp" feedback.cpp
    "${_sdk}/state_machine/parameters/s10_control_parameters.cpp"
    PROPERTIES UNITY_GROUP controller)
  set_source_files_properties("${_parts}/gamepad.cpp"
    PROPERTIES SKIP_UNITY_BUILD_INCLUSION ON COMPILE_DEFINITIONS S10_GAMEPAD_INPUT=1)
endif()
option(S10_STAGE_LINK "Link the executable in the shared native build" OFF)
if(S10_STAGE_LINK)
  if(S10_JAZZY_WORKSPACE AND BUILD_PLATFORM STREQUAL "arm")
    file(GENERATE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/native-arm.txt" CONTENT "${_sdk}")
  endif()
  # rclcpp and std_msgs have already been resolved in this directory.
  # The local ROSIDL targets replace the installed drdds imports.
  add_library(s10_ort SHARED IMPORTED)
  set_target_properties(s10_ort PROPERTIES
    IMPORTED_LOCATION "${THIRD_PARTY}/onnxruntime/${BUILD_PLATFORM}/lib/libonnxruntime.so")
  set(CMAKE_EXE_LINKER_FLAGS "-Wl,--disable-new-dtags")
  set(CMAKE_BUILD_WITH_INSTALL_RPATH TRUE)
  set(CMAKE_INSTALL_RPATH_USE_LINK_PATH TRUE)
  set(CMAKE_INSTALL_RPATH "${THIRD_PARTY}/onnxruntime/${BUILD_PLATFORM}/lib/"
    ../lib/onnxruntime/ "${CMAKE_INSTALL_PREFIX}/lib")
  add_executable(rl_deploy "${_sdk}/run_policy/s10_gains.cpp")
  target_compile_definitions(rl_deploy PRIVATE S10_SEPARATE_GAINS=1 S10_SPLIT_COMPONENTS=1)
  ament_target_dependencies(rl_deploy rclcpp std_msgs)
  target_link_libraries(rl_deploy s10_transport s10_compute)
  if(TARGET s10_executor)
    target_link_libraries(rl_deploy s10_executor)
  endif()
  target_link_libraries(rl_deploy drdds__rosidl_typesupport_cpp
    interface s10_ort -lpthread -lm -lrt -ldl -lstdc++)
  file(GENERATE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/app.cmake" CONTENT
"set(s10_tree [==[${_sdk}]==])
set(s10_platform [==[${BUILD_PLATFORM}]==])
set(s10_profile [==[${CMAKE_BUILD_TYPE}]==])
set(s10_program [==[$<TARGET_FILE:rl_deploy>]==])
")
  return()
endif()

# A build-tree-only manifest works with isolated and merged installs.
# Objects are inputs to the final linker and changes trigger relinking.
file(GENERATE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/inputs.cmake" CONTENT
"set(s10_tree [==[${_sdk}]==])
set(s10_platform [==[${BUILD_PLATFORM}]==])
set(s10_profile [==[${CMAKE_BUILD_TYPE}]==])
set(s10_prebuilt_objects [==[$<TARGET_OBJECTS:s10_transport>;$<TARGET_OBJECTS:s10_compute>${_extra_objects}]==])
set(s10_interface [==[$<TARGET_FILE:interface>]==])
")
