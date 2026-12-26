cmake_minimum_required(VERSION 3.16)
project(JPEGdropAVIF LANGUAGES C OBJC)

set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
add_compile_options(
    "-ffile-prefix-map=${AOM_SOURCE}=libaom"
    "-ffile-prefix-map=${AVIF_SOURCE}=libavif"
    "-ffile-prefix-map=${CMAKE_BINARY_DIR}=build"
    "-ffile-prefix-map=${CMAKE_CURRENT_SOURCE_DIR}=avif_bridge"
)

set(AOM_TARGET_CPU arm64 CACHE STRING "" FORCE)
set(CONFIG_AV1_HIGHBITDEPTH 1 CACHE STRING "" FORCE)
set(CONFIG_AV1_DECODER 0 CACHE STRING "" FORCE)
set(CONFIG_LIBYUV 0 CACHE STRING "" FORCE)
foreach(option ENABLE_APPS ENABLE_DOCS ENABLE_EXAMPLES ENABLE_TESTS ENABLE_TESTDATA ENABLE_TOOLS)
    set(${option} OFF CACHE BOOL "" FORCE)
endforeach()
add_subdirectory("${AOM_SOURCE}" aom EXCLUDE_FROM_ALL)
target_include_directories(aom INTERFACE "$<BUILD_INTERFACE:${AOM_SOURCE}>")
set_property(TARGET aom PROPERTY AVIF_LOCAL ON)

set(AVIF_CODEC_AOM SYSTEM CACHE STRING "" FORCE)
set(AVIF_CODEC_AOM_DECODE OFF CACHE BOOL "" FORCE)
set(AVIF_LIBYUV OFF CACHE STRING "" FORCE)
set(AVIF_ZLIBPNG OFF CACHE STRING "" FORCE)
set(AVIF_JPEG OFF CACHE STRING "" FORCE)
add_subdirectory("${AVIF_SOURCE}" avif EXCLUDE_FROM_ALL)

add_library(jpegdrop_avif SHARED encoder.c color.m)
set_source_files_properties(color.m PROPERTIES COMPILE_OPTIONS "-fobjc-arc")
target_link_libraries(jpegdrop_avif PRIVATE avif "-framework Foundation" "-framework CoreImage"
    "-framework CoreGraphics" "-framework Accelerate")
target_compile_options(jpegdrop_avif PRIVATE -Wall -Wextra -Werror)
target_link_options(jpegdrop_avif PRIVATE
    LINKER:-dead_strip
    LINKER:-exported_symbol,_jpegdrop_avif_abi_version
    LINKER:-exported_symbol,_jpegdrop_avif_encode
    LINKER:-exported_symbol,_jpegdrop_avif_color
    LINKER:-exported_symbol,_jpegdrop_avif_scale
    LINKER:-exported_symbol,_jpegdrop_avif_free
)
set_target_properties(jpegdrop_avif PROPERTIES
    BUILD_WITH_INSTALL_NAME_DIR ON
    INSTALL_NAME_DIR "@rpath"
    SKIP_BUILD_RPATH ON
)
