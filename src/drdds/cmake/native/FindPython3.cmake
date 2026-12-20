# The Jazzy generator extensions ask for the same native interpreter many
# times. Reuse an already resolved target for that one unversioned lookup.
# Keep the real finder for NumPy, development files, versions and all other
# component sets. The interpreter is never selected or hardcoded here.
if(NOT Python3_FIND_VERSION AND "${Python3_FIND_COMPONENTS}" STREQUAL "Interpreter"
    AND Python3_Interpreter_FOUND AND TARGET Python3::Interpreter
    AND EXISTS "${Python3_EXECUTABLE}")
  get_target_property(_s10_active_python Python3::Interpreter IMPORTED_LOCATION)
  if(_s10_active_python STREQUAL Python3_EXECUTABLE)
    unset(_s10_active_python)
    set(Python3_FOUND TRUE)
    return()
  endif()
  unset(_s10_active_python)
endif()
include("${CMAKE_ROOT}/Modules/FindPython3.cmake")
