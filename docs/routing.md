**English** | [Українська](routing.ua.md)

# Placement finish and routing plan

The board is placed and has no tracks yet. Work in KiCad, in the order below. After each step: press **B** (refill zones), run **Inspect → Design Rules Checker**, then save.

## Before you start

- Commit the current board, so that any step can be undone.
- Board coordinates below are the ones KiCad shows: the top-left corner of the board is at (100, 100) mm.
- Track widths come from the net classes. Check them in **File → Board Setup → Net Classes**.

| Net class | Width | Via (size / drill) |
| --- | --- | --- |
| Default (signals) | 0.2 mm | 0.6 / 0.3 |
| Power (VBUS, 3.3 V, VDDA) | 0.5 mm | 0.6 / 0.3 |
| Power_heavy (battery, VSYS, boost, 5 V) | 0.8 mm or wider | 0.8 / 0.4 |
| USB | 0.3 mm | no vias |

## Step 1. The boost and port switch block (done)

The block is already placed on the board. Look at it before routing (not to scale).

```text
   C26                    C7                R6
                                     U4     R5
   R23   U7             L1                     C8
   R22   C25                             D3
          ^                               |
          +--------- 5 V, y 119.5 ---------+
```

It was checked in a copy of the board: the connections of steps 2 and 3 were routed by script and passed DRC. The project board itself has no tracks. Ground vias were not part of that test.

## Step 2. Route the boost (short and wide)

1. **Input:** C7 pin 1 to U4 pin 5 on top: down and right to y = 111.35, east, then down into the pin. Use 0.6 mm here, because the gap between U9 and the unused U4 pin 6 does not take 0.8 mm. Then C7 pin 1 to L1 pin 1, 0.8 mm or wider.
2. **Switch node:** U4 pin 1 to the D3 anode and to L1 pin 2, 1.0 mm, top only.
3. **Output loop:** D3 cathode to C8 pin 1 (1.0 mm), then C8 pin 2 to U4 pin 2 on top (0.8 mm), passing below the FB pin.
4. **Ground:** 2 or 3 vias beside the ground pads of C7, C8 and U4.
5. **Feedback:** U4 pin 3 to R5 pin 2 and R6 pin 1 (0.2 mm). Take 5 V for R5 pin 1 from C8 pin 1 with a 0.3 mm track.
6. **5 V and port:** from C8 pin 1 along y = 119.5 west to U7 pin 5 and C25, 0.8 mm. Then U7 pin 1 to C26 and on to the USB-A VBUS pin, 0.8 mm.

BOOST_EN (U4 pin 4) goes to the MCU later through a via; that path was not tested.

## Step 3. Route the drone signals

Route the JST-SH lines (VTREF, UART TX and RX, SWDIO, SWCLK, NRST, ESC) right after the boost, in 0.2 mm, from the protection arrays to their resistors. They fit: in the test, UART, SWDIO, NRST and ESC needed short sections on the bottom (1 or 2 vias each). Do not run them on top under the metal shell of the USB-A receptacle.

## Step 4. The rest, in this order

1. **8 MHz crystal** (Y1, C20, C21 to PH0 and PH1): short, no vias, no other signals next to it.
2. **USB pairs:** PC side (J2, U5, PA11, PA12) and drone side (J4, U8, PB14, PB15). Two tracks side by side, about the same length, no vias, unbroken ground under them. USB-C has two D+ and two D- pads: join each pair at the connector.
3. **MCU power:** the supply enters the capacitor pad first, then the pin. A ground via next to every capacitor. VCAP1 and VCAP2 as short as possible. At the LQFP pads narrow the 3.3 V and VDDA tracks to 0.3 mm or less.
4. **32 kHz crystal** (Y2, C22, C23): same care as the 8 MHz one.
5. **SPI to the flash:** short, over unbroken ground.
6. **Power buses:** battery plug, R8, Q1, VSYS to the boost and the LDOs, VBUS from USB-C.
7. **Remaining signals:** OLED, encoder, LED, buttons, SWD, sense dividers.
8. **Top ground pour** on the free area and stitching vias, especially along the board edge and near the crystals.

## Checks before calling it done

- DRC: no errors and no unconnected items.
- The bottom ground is not cut under USB, SPI or the crystals.
- Every ground pad on top has a via nearby.
- The 3D view shows nothing colliding.
