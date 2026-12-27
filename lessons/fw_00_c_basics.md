# Firmware lesson 0: C basics through car examples

Five sittings, 15 minutes or less each. Type every line yourself.

| Sitting | Topic |
| --- | --- |
| A | Types and bytes |
| B | Bit shifting: packing a signal |
| C | Structs: a CAN frame |
| D | Pointers |
| E | Arrays |

## Sitting A: Types and bytes

A CAN data byte holds 0 to 255. C has a type for exactly that: `uint8_t`
(**u**nsigned **int**eger, **8** bits). The others you will use are `uint16_t`
(0 to 65535), `uint32_t`, and the signed `int8_t` (-128 to 127).

Your DBC says `CoolantTemp` is one byte with offset -40, so:

```
temperature = raw byte - 40
```

Make a folder `lessons/c_basics` and a file `types.c` in it:

```c
#include <stdio.h>
#include <stdint.h>

int main(void)
{
    uint8_t raw = 130;            /* the byte on the CAN bus */
    int temperature = raw - 40;   /* what it means */

    printf("raw = %d (hex %02X), temperature = %d degC\n", raw, raw, temperature);
    return 0;
}
```

Build and run it:

```
cd lessons/c_basics
gcc -Wall -Wextra types.c -o types
.\types
```

Then try these. **Write down your guess before you run each one.**

1. Set `raw = 0`. What temperature is it?
2. You want to send 25 degC. What must `raw` be? Check it.
3. Add these lines before `return`. What prints?
   ```c
   uint8_t counter = 255;
   counter++;
   printf("counter = %d\n", counter);
   ```

**Done when** you can answer without looking:
- What is the highest temperature one byte can carry here?
- Why does the counter print what it does?
- Why use an offset of -40 instead of a signed byte?
