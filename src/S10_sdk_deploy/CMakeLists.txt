cmake_minimum_required(VERSION 3.10)

# Only reuse a stage explicitly advertised by this adjacent drdds build.
# A standalone app, a different platform or an opt-out uses the normal path.
set(_s10_native "${CMAKE_BINARY_DIR}/../drdds/s10-stage/native-arm.txt")
if(BUILD_PLATFORM STREQUAL "arm" AND "$ENV{ROS_DISTRO}" STREQUAL "jazzy"
    AND EXISTS "${_s10_native}" AND NOT DEFINED S10_STAGE_LINK
    AND NOT DEFINED S10_OVERLAP
    AND (NOT DEFINED S10_JAZZY_WORKSPACE OR S10_JAZZY_WORKSPACE))
  file(READ "${_s10_native}" _s10_origin)
  get_filename_component(_s10_here "${CMAKE_CURRENT_SOURCE_DIR}" REALPATH)
  if(_s10_origin STREQUAL _s10_here)
    set(S10_STAGE_LINK ON)
    set(S10_OVERLAP ON)
    cmake_policy(SET CMP0077 NEW)
    message(STATUS "Installing the S10 native ARM workspace build")
  endif()
endif()

option(S10_STAGE_LINK "Link the executable in the shared native build" OFF)
if(S10_STAGE_LINK)
  project(s10_sdk_deploy LANGUAGES NONE)
  include(cmake/install-stage.cmake)
  ament_package()
  return()
endif()

project(s10_sdk_deploy)

# 设置C++标准
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# 默认构建类型
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
# 警告忽略和编译选项
add_definitions(-w)
add_compile_options(-fPIC)

# 配置选项
set(BUILD_PLATFORM "x86" CACHE STRING "Target platform (x86 or arm)")

if(BUILD_PLATFORM STREQUAL "arm")
  set(CMAKE_C_COMPILER "aarch64-linux-gnu-gcc")
  set(CMAKE_CXX_COMPILER "aarch64-linux-gnu-g++") 
endif()

# 查找依赖包
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(std_msgs REQUIRED)
find_package(drdds REQUIRED)

set(THIRD_PARTY ${CMAKE_CURRENT_SOURCE_DIR}/third_party)

include_directories(
  include/types
  include/utils
  interface/robot
  interface/user_command
  interface/network
  state_machine
  run_policy
  ${THIRD_PARTY}/eigen/
  ${THIRD_PARTY}/gamepad/include
  ${THIRD_PARTY}/onnxruntime/${BUILD_PLATFORM}/include
)

option(S10_OVERLAP "Use objects built during the workspace drdds step" OFF)
if(S10_OVERLAP)
  set(_manifest "${CMAKE_BINARY_DIR}/../drdds/s10-stage/inputs.cmake")
  if(NOT EXISTS "${_manifest}")
    message(FATAL_ERROR "Run colcon build --packages-up-to s10_sdk_deploy with S10_OVERLAP=ON")
  endif()
  include("${_manifest}")
  get_filename_component(_here "${CMAKE_CURRENT_SOURCE_DIR}" REALPATH)
  if(NOT _here STREQUAL s10_tree OR NOT BUILD_PLATFORM STREQUAL s10_platform
      OR NOT CMAKE_BUILD_TYPE STREQUAL s10_profile)
    message(FATAL_ERROR "The drdds and S10 application builds must have the same source and options")
  endif()
  foreach(_input IN LISTS s10_prebuilt_objects s10_interface)
    if(NOT EXISTS "${_input}")
      message(FATAL_ERROR "Missing ${_input}. Build the complete workspace first.")
    endif()
  endforeach()
  add_library(interface STATIC IMPORTED)
  set_target_properties(interface PROPERTIES IMPORTED_LOCATION "${s10_interface}")
else()
  add_subdirectory(interface)
endif()

# 运行时路径设置
set(CMAKE_EXE_LINKER_FLAGS "-Wl,--disable-new-dtags")
set(CMAKE_BUILD_WITH_INSTALL_RPATH TRUE)
set(CMAKE_INSTALL_RPATH_USE_LINK_PATH TRUE)


set(CMAKE_INSTALL_RPATH 
  ${THIRD_PARTY}/onnxruntime/${BUILD_PLATFORM}/lib/
  ../lib/onnxruntime/
)

if(S10_OVERLAP)
  set_source_files_properties(${s10_prebuilt_objects} PROPERTIES EXTERNAL_OBJECT TRUE)
  add_executable(rl_deploy ${s10_prebuilt_objects} run_policy/s10_gains.cpp)
else()
  file(GLOB_RECURSE STATE_MACHINE_SRC "state_machine/*.c*")

  # Dispatch the independent, template-heavy transport units first.
  set(_components "${CMAKE_CURRENT_SOURCE_DIR}/state_machine/quadruped_wheel/components")
  set(_startup
    "${_components}/hardware.cpp"
    "${_components}/dds_command.cpp"
    "${_components}/gamepad.cpp"
  )
  list(REMOVE_ITEM STATE_MACHINE_SRC ${_startup})
  add_executable(rl_deploy ${_startup} main.cpp ${STATE_MACHINE_SRC} run_policy/s10_gains.cpp)
endif()
target_compile_definitions(rl_deploy PRIVATE S10_SEPARATE_GAINS=1 S10_SPLIT_COMPONENTS=1)
# Tune the eight constants without re-parsing ROS, Eigen, or ONNX Runtime.
if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.16)
  set_source_files_properties(run_policy/s10_gains.cpp PROPERTIES SKIP_UNITY_BUILD_INCLUSION ON)
endif()

add_library(onnxruntime SHARED IMPORTED)
set_target_properties(onnxruntime PROPERTIES IMPORTED_LOCATION "${THIRD_PARTY}/onnxruntime//${BUILD_PLATFORM}/lib/libonnxruntime.so")

ament_target_dependencies(rl_deploy
  rclcpp
  std_msgs
  drdds
)
if(BUILD_PLATFORM STREQUAL "arm")
  target_link_libraries(rl_deploy
    interface
    onnxruntime
    -lpthread
    -lm
    -lrt
    -ldl
    -lstdc++
  )
else()
  target_link_libraries(rl_deploy
    interface
    onnxruntime
    -lpthread
    -lm
    -lrt
    -ldl
    -lstdc++
  )
endif()


install(TARGETS rl_deploy
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()