**English** | [Українська](pinout.ua.md)

# Pinout

> Status: preliminary. Every assignment is checked against the STM32F405 datasheet and STM32CubeMX before it goes into the Altium schematic.

## STM32F405RGT6 (LQFP64)

| Function | Pins | Note |
| --- | --- | --- |
| USB to PC (OTG FS) | PA11 (DM), PA12 (DP) | VBUS from the PC on PA9 through a 47 kΩ / 68 kΩ divider (≈3 V): the firmware does not flash a target while the PC is connected |
| USB to drone (OTG HS, embedded FS PHY) | PB14 (DM), PB15 (DP) | operates as host at Full Speed |
| 5 V switch on target VBUS | PC8 (EN), PC9 (FAULT) | current-limited switch; pull-down on EN keeps it off while the MCU starts or is unpowered |
| 5 V boost enable (MT3608 EN) | PC7 (proposed) | GPIO; pull-down keeps the boost off; enabled before the VBUS switch |
| Charge status (TP4056 CHRG, STDBY) | two 5 V-tolerant (FT) GPIOs, chosen in CubeMX | open-drain outputs; series resistors, because the charge LED pulls CHRG towards USB 5 V |
| SPI flash W25Q256 / W25Q512 (SPI1) | PA4 CS, PA5 SCK, PA6 MISO, PA7 MOSI | short routing |
| OLED (I2C1) | PB6 SCL, PB7 SDA | |
| Encoder (TIM2, encoder mode) | PA0, PA1 | |
| Encoder button | PC13 | input only |
| Battery voltage (ADC) | PC1 | through a divider |
| LED | PC2 | |
| 8 MHz crystal | PH0, PH1 | placed right next to the pins |
| 32.768 kHz crystal (LSE, RTC) | PC14, PC15 | time for the log; crystal and load capacitors per ST AN2867 |
| VBAT | VBAT | from the always-on backup LDO, so the RTC runs while the device is off |
| Own SWD | PA13 SWDIO, PA14 SWCLK, NRST | pads for the first flashing |
| BOOT0 | BOOT0 | 10 kΩ to ground; a button to 3.3 V behind a small hole in the enclosure starts the built-in bootloader for recovery |

Pins marked "proposed" or "chosen in CubeMX" are free GPIOs on the LQFP64 package; the final assignment is fixed after the CubeMX check.

The USB-C connector to the PC also needs one 5.1 kΩ resistor from CC1 to ground and another from CC2 to ground (not shared). These are connector pins, not MCU pins, but without them a USB-C charger or a C-to-C cable supplies no 5 V.

## Drone connector: JST-SH, 8 pins, 1.0 mm pitch

| Pin | Signal | STM32 pin | Note |
| --- | --- | --- | --- |
| 1 | GND | — | |
| 2 | VTref (target 3.3 V) | PC0 | through a divider; detects whether the target is powered |
| 3 | UART TX | PA2 (USART2) | ExpressLRS, MAVLink |
| 4 | UART RX | PA3 (USART2) | |
| 5 | SWDIO | PB1 | software SWD (GPIO) |
| 6 | SWCLK | PB0 | |
| 7 | Target NRST | PB10 | |
| 8 | ESC signal | PC6 (USART6) | half-duplex, Bluejay / AM32; fallback when passthrough through the flight controller is not available |

Every signal line on the connector has a 33–100 Ω series resistor and TVS protection next to the connector: the cable to the drone is the most likely source of ESD and wrong connections.
