# The ament implementation splits each absolute dependency path into a
# list and visits each element twice. On a native Unix build, normalize
# ordinary absolute filenames lexically in CMake itself. Keep the existing
# routine for relative paths and unusual separators.
if(COMMAND normalize_path AND NOT COMMAND _normalize_path)
  function(normalize_path var path)
    if(path MATCHES "^/[^/:;]" AND NOT path MATCHES "[:;\\\\]"
        AND NOT path MATCHES "/([.][.]?)?$")
      cmake_path(NORMAL_PATH path OUTPUT_VARIABLE normalized)
    else()
      _normalize_path(normalized "${path}")
    endif()
    set(${var} "${normalized}" PARENT_SCOPE)
  endfunction()
endif()
