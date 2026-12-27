/*
 * can_hal.h - CAN hardware abstraction layer (HAL).
 *
 * The ECU application only talks to CAN through these functions.
 * Each platform provides one driver file that implements them:
 *
 *   hal/can_hal_pc.c     laptop: CAN frames carried over UDP on localhost
 *   hal/can_hal_esp32.c  later: the ESP32's built-in CAN controller (TWAI)
 *
 * Swapping the platform means swapping that one file. The application
 * code (src/) does not change.
 */
#ifndef CAN_HAL_H
#define CAN_HAL_H

#include <stdbool.h>
#include <stdint.h>

#define CAN_MAX_DLC 8u

typedef struct {
    uint32_t id;                 /* 11-bit standard (max 0x7FF) or 29-bit extended ID */
    bool extended;               /* true for a 29-bit ID */
    uint8_t dlc;                 /* number of data bytes used, 0..8 */
    uint8_t data[CAN_MAX_DLC];
} can_frame_t;

typedef enum {
    CAN_OK = 0,
    CAN_TIMEOUT = 1,             /* can_hal_receive: nothing arrived in time */
    CAN_ERR_INIT = -1,
    CAN_ERR_SEND = -2,
    CAN_ERR_RECEIVE = -3,
    CAN_ERR_INVALID = -4,        /* bad argument, for example dlc > 8 or ID too big */
} can_status_t;

/* Start the CAN driver. Call once before anything else. */
can_status_t can_hal_init(void);

/* Send one frame. */
can_status_t can_hal_send(const can_frame_t *frame);

/* Wait up to timeout_ms for one frame. 0 means "check once, do not wait".
 * Returns CAN_OK and fills *frame, or CAN_TIMEOUT if nothing arrived. */
can_status_t can_hal_receive(can_frame_t *frame, uint32_t timeout_ms);

/* Stop the driver and release its resources. */
void can_hal_deinit(void);

/* Milliseconds since an arbitrary start point. Wraps after about 49 days. */
uint32_t hal_millis(void);

/* Block for about ms milliseconds. */
void hal_sleep_ms(uint32_t ms);

#endif /* CAN_HAL_H */
