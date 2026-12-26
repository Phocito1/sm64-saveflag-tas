cmake_minimum_required(VERSION 3.28)
project(n64headless_cmo C CXX)

set(ARES "${CMAKE_CURRENT_SOURCE_DIR}/../../external/cmo_src")
set(CMAKE_C_STANDARD 17)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_SCAN_FOR_MODULES OFF)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# ares embeds icons through a generated resource file. The headless build needs none of them.
set(GEN "${CMAKE_BINARY_DIR}/gen")
file(WRITE "${GEN}/ares/resource/resource.hpp" "#pragma once\n")
file(WRITE "${GEN}/ares/resource/resource.cpp" "")
set(ARES_NAME ares)
set(ARES_VERSION v148)
set(ARES_LEGAL_COPYRIGHT_SHORT "ares team, Near et al.")
set(ARES_WEBSITE "ares-emu.net")
configure_file("${ARES}/ares/ares/ares.cpp.in" "${GEN}/ares.cpp" @ONLY)

# Same host as scripts/ares_headless, with the GPU renderer switched on.
set(HEADLESS "${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/ares_headless")
file(READ "${HEADLESS}/host.cpp" HOST)
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/../cm_ares/api.inc" API)
string(APPEND HOST "${API}")
string(REPLACE "\"Enable GPU acceleration\", \"false\"" "\"Enable GPU acceleration\", \"true\"" HOST "${HOST}")
file(WRITE "${GEN}/host.cpp" "${HOST}")
set(PRDP "${ARES}/ares/n64/vulkan/parallel-rdp")
file(GLOB PRDP_SRC "${PRDP}/parallel-rdp/*.cpp" "${PRDP}/vulkan/*.cpp" "${PRDP}/vulkan/texture/texture_format.cpp" "${PRDP}/util/*.cpp" "${PRDP}/volk/volk.c")

list(FILTER PRDP_SRC EXCLUDE REGEX "device_fossilize|wsi|renderdoc")

add_library(n64 SHARED
  "${ARES}/ares/n64/vulkan/vulkan.cpp"
  ${PRDP_SRC}
  "${CMAKE_BINARY_DIR}/gen/host.cpp"
  "${GEN}/ares.cpp"
  "${ARES}/ares/ares/memory/fixed-allocator.cpp"
  "${ARES}/ares/n64/n64.cpp"
  "${ARES}/ares/component/processor/sm5k/sm5k.cpp"
  "${ARES}/nall/nall/nall.cpp"
  "${ARES}/nall/nall/sljitAllocator.cpp"
  "${ARES}/libco/libco.c"
  "${ARES}/thirdparty/sljit/sljit_src/sljitLir.c"
)
target_include_directories(n64 PRIVATE
  "${CMAKE_CURRENT_SOURCE_DIR}/../cm_ares" "${GEN}" "${PRDP}/parallel-rdp" "${PRDP}/volk" "${PRDP}/vulkan" "${PRDP}/vulkan-headers/include" "${PRDP}/util" "${ARES}" "${ARES}/ares" "${ARES}/nall" "${ARES}/libco" "${ARES}/thirdparty")
target_compile_definitions(n64 PRIVATE
  SLJIT_HAVE_CONFIG_PRE=1 SLJIT_HAVE_CONFIG_POST=1 PROFILE_PERFORMANCE BUILD_RELEASE BUILD_LOCAL
  VULKAN VK_USE_PLATFORM_WIN32_KHR _WIN32_WINNT=0x0A00 UNICODE _UNICODE)
target_compile_options(n64 PRIVATE -march=native -fno-strict-aliasing -w)
target_compile_options(n64 PRIVATE $<$<COMPILE_LANGUAGE:CXX>:-fwrapv>)
target_link_options(n64 PRIVATE -static)
target_link_libraries(n64 PRIVATE uuid kernel32 user32 gdi32 comctl32 comdlg32 shell32 ole32 ws2_32 winmm shlwapi)

