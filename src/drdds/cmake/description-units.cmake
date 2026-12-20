# Do not copy or modify generated source files. Compile the originals through
# a build-local wrapper that scopes their otherwise colliding static data.
set(_s10_c "${PROJECT_NAME}__rosidl_generator_c")
get_target_property(_s10_sources "${_s10_c}" SOURCES)
list(FILTER _s10_sources INCLUDE REGEX "__description[.]c$")
if(_s10_sources)
  set(_s10_wrap "${CMAKE_CURRENT_SOURCE_DIR}/cmake/description_units.py")
  set(_s10_all "${CMAKE_CURRENT_BINARY_DIR}/s10_descriptions.c")
  add_custom_command(OUTPUT "${_s10_all}"
    COMMAND Python3::Interpreter "${_s10_wrap}" "${_s10_all}" ${_s10_sources}
    DEPENDS "${_s10_wrap}" ${_s10_sources}
    COMMENT "Grouping generated type descriptions with distinct file-local names"
    VERBATIM)
  set_source_files_properties(${_s10_sources} PROPERTIES HEADER_FILE_ONLY ON)
  target_sources("${_s10_c}" PRIVATE "${_s10_all}")
endif()
