# Pinout

> Status: preliminary. Every assignment is checked against the STM32F405 datasheet and STM32CubeMX before it goes into the Altium schematic.

## STM32F405RGT6 (LQFP64)

| Function | Pins | Note |
| --- | --- | --- |
| USB to PC (OTG FS) | PA11 (DM), PA12 (DP) | VBUS sensing disabled, or PA9 through a divider |
| USB to drone (OTG HS, embedded FS PHY) | PB14 (DM), PB15 (DP) | operates as host at Full Speed |
| 5 V switch on target VBUS | PC8 (EN), PC9 (FAULT) | current-limited switch |
| SPI flash W25Q256 / W25Q512 (SPI1) | PA4 CS, PA5 SCK, PA6 MISO, PA7 MOSI | short routing |
| OLED (I2C1) | PB6 SCL, PB7 SDA | |
| Encoder (TIM2, encoder mode) | PA0, PA1 | |
| Encoder button | PC13 | input only |
| Battery voltage (ADC) | PC1 | through a divider |
| LED | PC2 | |
| 8 MHz crystal | PH0, PH1 | placed right next to the pins |
| Own SWD | PA13 SWDIO, PA14 SWCLK, NRST | pads for the first flashing |
| BOOT0 | BOOT0 | 10 kΩ to ground |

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
| 8 | ESC signal | PC6 (USART6) | half-duplex, BLHeli / AM32 |

Every signal line on the connector has a 33–100 Ω series resistor and TVS protection next to the connector: the cable to the drone is the most likely source of ESD and wrong connections.
