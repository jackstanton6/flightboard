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

<br clear="right" />

### HUB75E