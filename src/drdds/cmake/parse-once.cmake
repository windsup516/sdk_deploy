# Provide the installed Jazzy generators with a common IDL intermediate.
# Preserve their entry points, command arguments and build dependencies.
# The standard description pass visits each IDL before the consuming targets.
set(_s10_parse_dir "${CMAKE_CURRENT_BINARY_DIR}/s10-idl")
file(MAKE_DIRECTORY "${_s10_parse_dir}")
option(S10_TEMPLATE_SCAN "Reuse EmPy 3.3.4 template tokens in each Jazzy generator" OFF)
if(S10_TEMPLATE_SCAN)
  set(_s10_templates "${_s10_parse_dir}/s10_templates.py")
  configure_file("${CMAKE_CURRENT_LIST_DIR}/s10_templates.py" "${_s10_templates}" COPYONLY)
endif()
foreach(_s10_gen IN ITEMS
    rosidl_generator_type_description rosidl_generator_c rosidl_generator_cpp
    rosidl_generator_py rosidl_typesupport_c rosidl_typesupport_cpp
    rosidl_typesupport_fastrtps_c rosidl_typesupport_fastrtps_cpp
    rosidl_typesupport_introspection_c rosidl_typesupport_introspection_cpp)
  set(_s10_program "${${_s10_gen}_BIN}")
  if(NOT EXISTS "${_s10_program}")
    message(STATUS "No local entry point for ${_s10_gen}, leaving it as installed")
    continue()
  endif()
  set(_s10_entry "${_s10_parse_dir}/s10_${_s10_gen}.py")
  configure_file("${CMAKE_CURRENT_LIST_DIR}/share_parse.py.in" "${_s10_entry}" @ONLY)
  list(APPEND ${_s10_gen}_GENERATOR_FILES "${_s10_program}")
  if(S10_TEMPLATE_SCAN)
    list(APPEND ${_s10_gen}_GENERATOR_FILES "${_s10_templates}")
  endif()
  set(${_s10_gen}_BIN "${_s10_entry}")
  message(STATUS "Sharing Jazzy IDL syntax trees with ${_s10_gen}")
endforeach()
