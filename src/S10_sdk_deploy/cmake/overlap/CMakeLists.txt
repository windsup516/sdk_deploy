# Loaded only in an explicit, single-config, native workspace build.
# Use the same build graph as rosidl so Make's jobserver is shared. Nothing
# here is installed by drdds. The deploy package owns the final executable.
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

# Generate one thin source per message, with neither Eigen nor ONNX.
# Keep each template definition independent from the state machine.
function(s10_input package name file)
  set(topic_type "${package}::msg::${name}")
  set(topic_path "${package}/msg/${file}.hpp")
  configure_file(topic.cpp.in "${file}.cpp" @ONLY)
  set(_inputs ${_inputs} "${CMAKE_CURRENT_BINARY_DIR}/${file}.cpp" PARENT_SCOPE)
endfunction()
set(_inputs "")
s10_input(drdds JointsData joints_data)
s10_input(drdds ImuData imu_data)
s10_input(drdds BatteryData battery_data)
s10_input(drdds Steer steer)
s10_input(std_msgs String string)
include_directories("${CMAKE_CURRENT_SOURCE_DIR}")
add_library(s10_transport OBJECT ${_inputs} ${_dds})
target_compile_definitions(s10_transport PRIVATE S10_TOPIC_UNITS=1)
# This dependency supplies the actual ROSIDL headers and their generation
# order. Linking the type support libraries waits until the deploy step.
target_link_libraries(s10_transport drdds__rosidl_generator_cpp)
add_library(s10_compute OBJECT "${_sdk}/main.cpp" "${_parts}/gamepad.cpp" ${_sources})
foreach(_group IN ITEMS s10_transport s10_compute)
  target_compile_definitions(${_group} PRIVATE S10_SEPARATE_GAINS=1 S10_SPLIT_COMPONENTS=1)
  ament_target_dependencies(${_group} rclcpp std_msgs)
endforeach()

add_subdirectory("${_sdk}/interface" interface)
# A build-tree-only manifest works with isolated and merged installs.
# Objects are inputs to the final linker and changes trigger relinking.
file(GENERATE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/inputs.cmake" CONTENT
"set(s10_tree [==[${_sdk}]==])
set(s10_platform [==[${BUILD_PLATFORM}]==])
set(s10_profile [==[${CMAKE_BUILD_TYPE}]==])
set(s10_prebuilt_objects [==[$<TARGET_OBJECTS:s10_transport>;$<TARGET_OBJECTS:s10_compute>]==])
set(s10_interface [==[$<TARGET_FILE:interface>]==])
")
