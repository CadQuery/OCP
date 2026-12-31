cmake_minimum_required(VERSION 3.29)
project(OCP)

cmake_host_system_information(RESULT N_CORES QUERY NUMBER_OF_LOGICAL_CORES)

set(N_PROC
    ${N_CORES}
    CACHE STRING "Number of processes used for generating code")
set(DLL_EXT
    dll
    CACHE STRING "DLL suffix")
set(MSVC_VER
    16
    CACHE STRING "MSVC version to download for win generation")
set(OCCT_LIB_DIR CACHE PATH "Location of OCCT sos/dlls")

find_package(OpenGL REQUIRED)
find_package(LLVM REQUIRED)
find_package(
  VTK REQUIRED
  COMPONENTS CommonCore
             WrappingPythonCore
             RenderingCore
             RenderingOpenGL2
             CommonDataModel
             CommonExecutionModel
             freetype)

message(STATUS "VTK ${VTK_VERSION} found")

find_package(RapidJSON REQUIRED)
find_package(Clang REQUIRED)

set(Python_FIND_VIRTUALENV FIRST)
find_package(
  Python
  COMPONENTS Interpreter Development
  REQUIRED)

# find OCCT and dump symbols
if(EXISTS ${OCCT_LIB_DIR})
  file(
    GLOB occt_libs
    LIST_DIRECTORIES false
    ${OCCT_LIB_DIR}/*.${DLL_EXT})
  message(STATUS Found OCCT libs: ${occt_libs})
else()
  find_package(
    OpenCASCADE REQUIRED 
  )

  foreach(target ${OpenCASCADE_LIBRARIES})
    get_target_property(loc ${target} IMPORTED_LOCATION_RELEASE)
    list(APPEND occt_libs ${loc})
  endforeach()
endif()

execute_process(COMMAND ${Python_EXECUTABLE} ${CMAKE_SOURCE_DIR}/dump_symbols.py
                        "${occt_libs}" WORKING_DIRECTORY ${CMAKE_BINARY_DIR})

get_target_property(LIBCLANG_PATH libclang IMPORTED_LOCATION_RELEASE)
get_target_property(VTK_INCLUDE_DIR VTK::CommonCore
                    INTERFACE_INCLUDE_DIRECTORIES)

# for some reason I get multiple generator expressions
string(REPLACE ">" ">;" VTK_INCLUDE_DIR ${VTK_INCLUDE_DIR})
list(GET VTK_INCLUDE_DIR 0 VTK_INCLUDE_DIR)

message(STATUS "Include dirs: ${VTK_INCLUDE_DIR}")
message(STATUS "Include dirs: ${CMAKE_CXX_IMPLICIT_INCLUDE_DIRECTORIES}")

# OSX
if(PLATFORM STREQUAL "OSX" OR ${CMAKE_SYSTEM_NAME} STREQUAL "Darwin")
  list(APPEND CXX_INCLUDES -i /opt/usr/local/include/c++/v1/ -i
       /opt/usr/local/include/)

# Linux-like (including FreeBSD)
elseif(NOT PLATFORM STREQUAL "Windows")
  foreach(inc IN LISTS CMAKE_CXX_IMPLICIT_INCLUDE_DIRECTORIES)
    list(APPEND CXX_INCLUDES -i ${inc}/)
  endforeach()

# X-generation from Linux to Windows
else()
  # download part of msvc 16 and winsdk
  if(NOT EXISTS ${CMAKE_BINARY_DIR}/msvc)
    execute_process(
      COMMAND
        ${Python_EXECUTABLE} ${CMAKE_SOURCE_DIR}/extern/msvc-wine/vsdownload.py
        --major ${MSVC_VER} --accept-license --dest msvc Win10SDK_10.0.19041
        Microsoft.VisualCpp.CRT.Headers
      WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
  endif()

  list(APPEND CXX_INCLUDES -i
       ${CMAKE_BINARY_DIR}/msvc/VC/Tools/MSVC/14.29.30133/include)
  list(APPEND CXX_INCLUDES -i
       ${CMAKE_BINARY_DIR}/msvc/Windows\ Kits/10/Include/10.0.19041.0/ucrt/)
  list(APPEND CXX_INCLUDES -i ${CMAKE_SOURCE_DIR}/extern/include/)
endif()

if(PLATFORM)
  message(STATUS "Requested platform: ${PLATFORM}")
else()
  message(STATUS "Platform not specified.")

  if(${CMAKE_SYSTEM_NAME} STREQUAL "Windows")
      set(PLATFORM Windows)
  elseif(${CMAKE_SYSTEM_NAME} STREQUAL "Darwin")
      set(PLATFORM OSX)
  elseif(${CMAKE_SYSTEM_NAME} STREQUAL "FreeBSD")
      set(PLATFORM FreeBSD)
  else()
      set(PLATFORM Linux)
  endif()
endif()

set(ENV{PYTHONPATH} ${CMAKE_SOURCE_DIR}/pywrap)

# handle the possibility of multiple opengl include dirs
list(JOIN OPENGL_INCLUDE_DIRS " -i " OPENGL_INCLUDE_DIRS)

add_custom_command(
  OUTPUT ${CMAKE_BINARY_DIR}/tmp.pkl
  COMMAND
    ${CMAKE_COMMAND} -E env "PYTHONPATH=${CMAKE_SOURCE_DIR}/pywrap"
    ${Python_EXECUTABLE} -m bindgen -n ${N_PROC} -l ${LIBCLANG_PATH} -i
    ${VTK_INCLUDE_DIR}/
    -i ${OPENGL_INCLUDE_DIRS}
    -i ${RapidJSON_INCLUDE_DIRS} -i
    ${CLANG_INSTALL_PREFIX}/lib/clang/${LLVM_VERSION_MAJOR}/include/ -p
    ${CMAKE_SOURCE_DIR} ${CXX_INCLUDES} parse ${CMAKE_SOURCE_DIR}/ocp.toml
    tmp.pkl ${PLATFORM}
  WORKING_DIRECTORY ${CMAKE_BINARY_DIR}
  # DEPENDS ${CMAKE_SOURCE_DIR}/ocp.toml
  USES_TERMINAL
  COMMENT "Running pywrap - parse")

add_custom_target(pywrap_parse ALL DEPENDS ${CMAKE_BINARY_DIR}/tmp.pkl)

add_custom_command(
  OUTPUT ${CMAKE_BINARY_DIR}/tmp_filtered.pkl
  COMMAND
    ${CMAKE_COMMAND} -E env "PYTHONPATH=${CMAKE_SOURCE_DIR}/pywrap"
    ${Python_EXECUTABLE} -m bindgen -n ${N_PROC} -l ${LIBCLANG_PATH} -i
    ${VTK_INCLUDE_DIR}/
    -i ${OPENGL_INCLUDE_DIRS}
    -i ${RapidJSON_INCLUDE_DIRS} -i
    ${CLANG_INSTALL_PREFIX}/lib/clang/${LLVM_VERSION_MAJOR}/include/ -p
    ${CMAKE_SOURCE_DIR} ${CXX_INCLUDES} transform ${CMAKE_SOURCE_DIR}/ocp.toml
    ${PLATFORM} tmp.pkl tmp_filtered.pkl
  WORKING_DIRECTORY ${CMAKE_BINARY_DIR}
  DEPENDS ${CMAKE_BINARY_DIR}/tmp.pkl
  USES_TERMINAL
  COMMENT "Running pywrap - transform")

add_custom_target(pywrap_transform ALL
                  DEPENDS ${CMAKE_BINARY_DIR}/tmp_filtered.pkl)

add_custom_command(
  OUTPUT ${CMAKE_BINARY_DIR}/OCP/CMakeLists.txt
  COMMAND
    ${CMAKE_COMMAND} -E env "PYTHONPATH=${CMAKE_SOURCE_DIR}/pywrap"
    ${Python_EXECUTABLE} -m bindgen -n ${N_PROC} -l ${LIBCLANG_PATH} -i
    ${VTK_INCLUDE_DIR}/
    -i ${OPENGL_INCLUDE_DIRS}
    -i ${RapidJSON_INCLUDE_DIRS} -i
    ${CLANG_INSTALL_PREFIX}/lib/clang/${LLVM_VERSION_MAJOR}/include/ -p
    ${CMAKE_SOURCE_DIR} ${CXX_INCLUDES} generate ${CMAKE_SOURCE_DIR}/ocp.toml
    ${PLATFORM} tmp_filtered.pkl
  WORKING_DIRECTORY ${CMAKE_BINARY_DIR}
  DEPENDS ${CMAKE_BINARY_DIR}/tmp_filtered.pkl
  USES_TERMINAL
  COMMENT "Running pywrap - generate")

add_custom_target(pywrap_generate ALL
                  DEPENDS ${CMAKE_BINARY_DIR}/OCP/CMakeLists.txt)
