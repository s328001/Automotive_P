# ECU firmware, laptop build.
#
# From the project folder:
#   cmake -S firmware -B firmware/build -G Ninja     (once, to configure)
#   cmake --build firmware/build                     (every time you change code)
#   firmware\build\ecu.exe                           (run it)

cmake_minimum_required(VERSION 3.20)
project(ecu_firmware C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Debug)
endif()

# Application code: everything you write in src/.
file(GLOB APP_SOURCES CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/src/*.c)

# Platform driver: the only file that changes when moving to the ESP32.
set(HAL_SOURCES ${CMAKE_CURRENT_SOURCE_DIR}/hal/can_hal_pc.c)

add_executable(ecu ${APP_SOURCES} ${HAL_SOURCES})
target_include_directories(ecu PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_options(ecu PRIVATE -Wall -Wextra -Werror -Wpedantic)
target_link_libraries(ecu PRIVATE ws2_32)
