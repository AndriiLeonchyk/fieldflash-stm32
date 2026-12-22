**English** | [Українська](pinout.ua.md)

# Pinout

> Status: checked in STM32CubeMX 6.19 (project [`firmware/cubemx/FieldFlash.ioc`](../firmware/cubemx/FieldFlash.ioc)): CubeMX loaded and re-saved the project with every MCU function below on its pin and reported no pin conflicts. BOOT0, BOOT1 and the connector-only rows are resistors and wiring, so they are not part of the CubeMX project. The datasheet (DS8626, pin definitions table) confirms PC4 and PC5 are 5 V tolerant (FT) as long as they are not in analog mode.

## STM32F405RGT6 (LQFP64)

| Function | Pins | Note |
| --- | --- | --- |
| USB to PC (OTG FS) | PA11 (DM), PA12 (DP) | VBUS from the PC on PA9 through a 47 kΩ / 68 kΩ divider (≈3 V), read as a plain GPIO input; the OTG hardware VBUS sensing is off, because its threshold expects the full 5 V. The firmware does not flash a target while the PC is connected |
| USB to drone (OTG HS, embedded FS PHY) | PB14 (DM), PB15 (DP) | operates as host at Full Speed |
| 5 V switch on target VBUS | PC8 (EN), PC9 (VBUS sense) | SY6280AAC current-limited switch; pull-down on EN keeps it off while the MCU starts or is unpowered; PC9 reads the port voltage through a 47k/68k divider, so EN high with PC9 low means a fault |
| 5 V boost enable (MT3608 EN) | PC7 | GPIO; pull-down keeps the boost off; enabled before the VBUS switch |
| Charge status (TP4056 CHRG, STDBY) | PC4 (CHRG), PC5 (STDBY) | open-drain outputs; series resistors, because the charge LED pulls CHRG towards USB 5 V |
| SPI flash W25Q256 / W25Q512 (SPI1) | PA4 CS, PA5 SCK, PA6 MISO, PA7 MOSI | short routing |
| OLED (I2C1) | PB6 SCL, PB7 SDA | |
| Encoder (TIM2, encoder mode) | PA0, PA1 | |
| Encoder button | PC13 | input only: PC13–PC15 can sink only ~3 mA and must not drive a LED |
| Battery voltage (ADC) | PC1 | through a divider; ADC1 scans PC0 and PC1 with the longest sampling time (480 cycles), because the dividers have a high resistance |
| LED | PC2 | |
| 8 MHz crystal | PH0, PH1 | placed right next to the pins; PLL M=8, N=336, P=2, Q=7 gives 168 MHz for the core and exactly 48 MHz for both USB controllers |
| 32.768 kHz crystal (LSE, RTC) | PC14, PC15 | time for the log; crystal and load capacitors per ST AN2867 |
| VBAT | VBAT | from the always-on backup LDO, so the RTC runs while the device is off |
| Own SWD | PA13 SWDIO, PA14 SWCLK, NRST | 5-pin 2.54 mm header footprint (3.3 V, SWDIO, SWCLK, NRST, GND) for the first flashing |
| BOOT0 | BOOT0 | 10 kΩ to ground; a button to 3.3 V behind a small hole in the enclosure starts the built-in bootloader for recovery |
| BOOT1 | PB2 | 10 kΩ to ground: with BOOT0 = 1 the chip starts the built-in bootloader only when BOOT1 = 0 |

Free pins left for later: PC3, PB11, PB12, PB13, PA8, PA10, PA15, PC10, PC11, PC12, PD2, PB3, PB4, PB5, PB8, PB9.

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

Every signal line on the connector has a 33–100 Ω series resistor, with the TVS protection next to the connector and the resistor after it: the cable to the drone is the most likely source of ESD and wrong connections.
