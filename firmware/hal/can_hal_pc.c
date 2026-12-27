/*
 * can_hal_pc.c - CAN driver for the laptop.
 *
 * There is no CAN controller on a laptop, so each CAN frame travels as one
 * UDP packet on localhost (127.0.0.1). The Python test bench (bench/udpcan.py)
 * is the other end of this "wire".
 *
 * Packet layout, 16 bytes, multi-byte values little-endian:
 *   bytes 0..3   CAN ID; bit 31 set means extended (29-bit) ID
 *   byte  4      DLC (0..8)
 *   bytes 5..7   reserved, always 0
 *   bytes 8..15  data, unused bytes 0
 *
 * Ports: this ECU listens on ECU_PORT and sends to BENCH_PORT.
 * They can be changed with the environment variables ECU_PORT / BENCH_PORT,
 * which lets the test bench run several ECUs side by side.
 */
#include "can_hal.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <winsock2.h>
#include <windows.h>

#define DEFAULT_ECU_PORT 47001
#define DEFAULT_BENCH_PORT 47002
#define PACKET_SIZE 16
#define EXTENDED_FLAG 0x80000000u

static SOCKET s_sock = INVALID_SOCKET;
static struct sockaddr_in s_bench_addr;
static ULONGLONG s_start_ms;

static unsigned short port_from_env(const char *name, unsigned short fallback)
{
    const char *value = getenv(name);
    if (value == NULL || value[0] == '\0') {
        return fallback;
    }
    long port = strtol(value, NULL, 10);
    return (port > 0 && port <= 65535) ? (unsigned short)port : fallback;
}

can_status_t can_hal_init(void)
{
    WSADATA wsa;
    if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
        return CAN_ERR_INIT;
    }

    s_sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (s_sock == INVALID_SOCKET) {
        WSACleanup();
        return CAN_ERR_INIT;
    }

    struct sockaddr_in local;
    memset(&local, 0, sizeof local);
    local.sin_family = AF_INET;
    local.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    local.sin_port = htons(port_from_env("ECU_PORT", DEFAULT_ECU_PORT));
    if (bind(s_sock, (struct sockaddr *)&local, sizeof local) == SOCKET_ERROR) {
        fprintf(stderr, "can_hal: cannot bind port %u (already in use?)\n",
                (unsigned)ntohs(local.sin_port));
        closesocket(s_sock);
        s_sock = INVALID_SOCKET;
        WSACleanup();
        return CAN_ERR_INIT;
    }

    memset(&s_bench_addr, 0, sizeof s_bench_addr);
    s_bench_addr.sin_family = AF_INET;
    s_bench_addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    s_bench_addr.sin_port = htons(port_from_env("BENCH_PORT", DEFAULT_BENCH_PORT));

    s_start_ms = GetTickCount64();
    return CAN_OK;
}

can_status_t can_hal_send(const can_frame_t *frame)
{
    if (frame == NULL || frame->dlc > CAN_MAX_DLC) {
        return CAN_ERR_INVALID;
    }
    if (frame->id > (frame->extended ? 0x1FFFFFFFu : 0x7FFu)) {
        return CAN_ERR_INVALID;
    }

    uint32_t id = frame->id | (frame->extended ? EXTENDED_FLAG : 0u);
    uint8_t packet[PACKET_SIZE] = {0};
    packet[0] = (uint8_t)(id);
    packet[1] = (uint8_t)(id >> 8);
    packet[2] = (uint8_t)(id >> 16);
    packet[3] = (uint8_t)(id >> 24);
    packet[4] = frame->dlc;
    memcpy(&packet[8], frame->data, frame->dlc);

    int sent = sendto(s_sock, (const char *)packet, PACKET_SIZE, 0,
                      (struct sockaddr *)&s_bench_addr, sizeof s_bench_addr);
    return sent == PACKET_SIZE ? CAN_OK : CAN_ERR_SEND;
}

can_status_t can_hal_receive(can_frame_t *frame, uint32_t timeout_ms)
{
    if (frame == NULL) {
        return CAN_ERR_INVALID;
    }

    for (;;) {
        fd_set readable;
        FD_ZERO(&readable);
        FD_SET(s_sock, &readable);
        struct timeval tv;
        tv.tv_sec = (long)(timeout_ms / 1000u);
        tv.tv_usec = (long)((timeout_ms % 1000u) * 1000u);

        int ready = select(0, &readable, NULL, NULL, &tv);
        if (ready == 0) {
            return CAN_TIMEOUT;
        }
        if (ready == SOCKET_ERROR) {
            return CAN_ERR_RECEIVE;
        }

        uint8_t packet[PACKET_SIZE];
        int got = recv(s_sock, (char *)packet, PACKET_SIZE, 0);
        if (got != PACKET_SIZE || packet[4] > CAN_MAX_DLC) {
            continue; /* not a valid frame: drop it, like a CAN controller drops a bad frame */
        }

        uint32_t id = (uint32_t)packet[0] | ((uint32_t)packet[1] << 8) |
                      ((uint32_t)packet[2] << 16) | ((uint32_t)packet[3] << 24);
        frame->extended = (id & EXTENDED_FLAG) != 0u;
        frame->id = id & ~EXTENDED_FLAG;
        frame->dlc = packet[4];
        memset(frame->data, 0, sizeof frame->data);
        memcpy(frame->data, &packet[8], frame->dlc);
        return CAN_OK;
    }
}

void can_hal_deinit(void)
{
    if (s_sock != INVALID_SOCKET) {
        closesocket(s_sock);
        s_sock = INVALID_SOCKET;
        WSACleanup();
    }
}

uint32_t hal_millis(void)
{
    return (uint32_t)(GetTickCount64() - s_start_ms);
}

void hal_sleep_ms(uint32_t ms)
{
    Sleep(ms);
}
