# flightboard

A Python app to show nearby flight information via a Raspberry Pi. Built for a Raspberry Pi 3 Model B, but could work with all Pi models up to 4. Currently supports i2c ssd1306 and HUB75E screens, both only 128x64 variants as I built this as a hobby for my own materials. It could work on smaller or larger screens if you tweak the positioning of the text/logos.

## Installing

To use flightboard, you'll need to install relevant system libraries for the display libraries. This tutorial assumes you use a Debian based Pi OS with apt (Raspberry Pi OS uses this), so if that doesn't apply to you, double check your package manager has the relevant libraries. flightboard also uses uv for Python library management so ensure you have uv installed on your sysem.

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Ensure I2C is enabled on your Pi if you intend to use an ssd1306
sudo raspi-config # Interface Options -> I2C -> Yes (Enable)
sudo reboot # reboot once done

# Use apt to install needed packages
sudo apt update
sudo apt install -y python3-dev python3-pip python3-venv cython3 libfreetype6-dev libjpeg-dev build-essential i2c-tools

# Download the repo and install Python libraries.
git clone https://github.com/jackstanton6/flightboard && cd flightboard
uv sync
```

## Running

### ssd1306

<img src="https://www.pi4j.com/1.2/images/j8header-3b-large.png" align="right" width="350" />

To use an ssd1306, you must wire up the ssd1306 to pins on your Pi's GPIO.

* GND -> Pin 6 (or any other ground)
* VCC -> Pin 1 (3.3V Power)
* SCL -> Pin 5 / GPIO 9
* SDA -> Pin 3 / GPIO 8

Once wired up, from the project root, run the following command

```bash
uv run flightboard -o ssd1306
```

The screen should start displaying flight information.

### HUB75E

To use a HUB75E, you must wire up the matrix's input pins to your Pi's GPIO.

* R1, G1, B1 → Pins 23, 13, 26
* R2, G2, B2 → Pins 24, 21, 19
* A, B, C, D, E → Pins 15, 16, 18, 22, 10
* CLK, LAT, OE → Pins 11, 7, 12
* GND → Pins 6 and 14

<img src="assets/hub75e.svg" alt="HUB75E Pinout" width="320" />

> [!IMPORTANT]
> This diagram assumes HUB75E pin 4 is GND and pin 8 is E.
> Some panels swap these connections.
> **Do not power the matrix directly from the Raspberry Pi.**
> Use a separate regulated 5V power supply rated for your panel's
> current requirements. Ensure the Pi and matrix share a common ground.

- Connect the ribbon cable to the matrix's **INPUT** connector.
- Check whether your panel uses pin 4 or pin 8 for the E address line.
- HUB75E does not require I2C or SPI to be enabled.

There are two ways to run flightboard on the HUB75E.

#### With sudo

Running with sudo allows you to make full use of the hardware timing registers, without you may experience flickering, instability or ghosting.

```bash
sudo .venv/bin/flightboard -o hub75e
```

#### Without sudo

This command doesn't require sudo but may lead to degraded performance.

```bash
uv run flightboard -o hub75e --hardware_pulsing
```

#### Options

`--no-hardware-pulsing` for running without sudo, disables the use of hardware timing registers.

`--enable-response-logging` for enabling logging all responses, can slow down refresh rates

`--show_refresh_rate` shows the refresh rate for the HUB75E

`--refresh_rate [hz]` caps the refresh rate for the HUB75E, useful if you encounter flickering or uneven refresh rates.

For improved refresh rates, colour accuracy and reduced flickering,
disable the Raspberry Pi's onboard audio, which conflicts with the
hardware pulse generator.

```bash
sudo nano /boot/firmware/config.txt
```

Find `dtparam=audio=on` and change it to:

```ini
dtparam=audio=off
```

Save and reboot.

```bash
sudo reboot
```

On older Raspberry Pi OS versions, the configuration file may be
located at `/boot/config.txt`.

<br clear="right" />


## Troubleshooting

| Issue | Possible solution |
|---|---|
| Flickering | Enable hardware acceleration |
| Random coloured pixels | Shorten GPIO wires or use a level shifter |
| Repeated rows | Check the E address connection |
| Scrambled image | Check the panel's row addressing configuration |
| Blank display | Check power and ribbon cable orientation |

For additional troubleshooting, see the
[rgbmatrix documentation](https://github.com/hzeller/rpi-rgb-led-matrix#troubleshooting).
