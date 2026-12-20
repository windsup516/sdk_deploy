# The stock Python custom command depends on the aggregate drdds target.
# That target also waits on compiled libraries. This package has only .msg
# and .srv inputs, so its complete set of IDLs exists at configure time.
# Retain every IDL, template and generator file dependency. Depend on the
# type information generator instead of unrelated shared libraries. The
# compiled Python extensions retain all the upstream link dependencies.
find_package(rosidl_generator_py REQUIRED)
set(_s10_py_dir "${rosidl_generator_py_DIR}")
set(_s10_source "${_s10_py_dir}/custom_command.cmake")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${_s10_source}")
file(READ "${_s10_source}" _s10_original)
string(REPLACE
  [=[DEPENDS ${target_dependencies} ${rosidl_generate_interfaces_TARGET}]=]
  [=[DEPENDS ${target_dependencies} ${rosidl_generate_interfaces_TARGET}__rosidl_generator_type_description]=]
  _s10_adjusted "${_s10_original}")
if(_s10_original STREQUAL _s10_adjusted)
  message(STATUS "Unknown Python generator layout. Keeping upstream dependencies.")
else()
  # ament resolves its extension relative to this variable. Use a local
  # forwarding entry to leave the ROS installation completely untouched.
  set(rosidl_generator_py_DIR "${CMAKE_CURRENT_BINARY_DIR}/s10-python")
  file(MAKE_DIRECTORY "${rosidl_generator_py_DIR}")
  set(_s10_entry "rosidl_generator_py_generate_interfaces.cmake")
  file(WRITE "${rosidl_generator_py_DIR}/${_s10_entry}"
    "include([==[${_s10_py_dir}/${_s10_entry}]==])\n")
  file(WRITE "${rosidl_generator_py_DIR}/custom_command.cmake" "${_s10_adjusted}")
  message(STATUS "Scheduling Python conversion generation alongside native compilation")
endif()
