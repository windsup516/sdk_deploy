# Included after the original test target in a disposable workspace.
# Compile the same test with the candidate interface headers, then link
# the exact native executor object from the measured build.
set(_trial "/trial/src/S10_sdk_deploy")
set(_obj "/trial/build/drdds/s10-stage/CMakeFiles/s10_executor.dir/native_node.cpp.o")
if(NOT EXISTS "${_obj}")
  message(FATAL_ERROR "The timed build did not produce its native executor object.")
endif()
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/compact_fixture.cpp"
"#include <rclcpp/executors.hpp>\n#include \"${CMAKE_CURRENT_SOURCE_DIR}/fixture.cpp\"\n")
set_source_files_properties("${_obj}" PROPERTIES EXTERNAL_OBJECT TRUE)
add_executable(s10_compact_fixture "${CMAKE_CURRENT_BINARY_DIR}/compact_fixture.cpp" "${_obj}")
target_compile_definitions(s10_compact_fixture PRIVATE S10_COMPACT_ENDPOINTS=1 S10_PRECISION_GAIT=1)
ament_target_dependencies(s10_compact_fixture rclcpp std_msgs drdds)
target_include_directories(s10_compact_fixture BEFORE PRIVATE
  "${_trial}/interface/robot" "${_trial}/interface/user_command")
target_link_libraries(s10_compact_fixture interface onnxruntime -lpthread -lm -lrt -ldl -lstdc++)
