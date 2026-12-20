# flightboard

A Python app to show nearby flight information via a Raspberry Pi. Built for a Raspberry Pi 3 Model B, but could work with all Pi models up to 4. Currently supports i2c ssd1306 and HUB75E screens, both only 128x64 variants as I built this as a hobby for my own materials. It could work on smaller or larger screens if you tweak the positioning of the text/logos.

<img src="assets/IMG_3637.JPG" width=700/>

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
uv run flightboard -o hub75e --no-hardware-pulsing
```

See [Arguments](#arguments) for all display options and suggested performance profiles.

#### Disabling onboard audio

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

## Arguments

Run `uv run flightboard --help` to see every option with its default.

### General

| Short | Long | Default | Description |
|---|---|---|---|
| `-o` | `--output` | `terminal` | Where to display flight info: `terminal`, `ssd1306` or `hub75e` |
| `-f` | `--fps` | `10` | Frames per second to render at |
| | `--enable-response-logging` | off | Log all API responses to `flightboard.log`; can lower refresh rates |
| | `--enable-callsign-logging` | off | Log every callsign seen |
| | `--background` | off | Detach from the terminal and keep running after you log out; prints the PID to `kill` it with. Errors still go to `flightboard.log` |

### HUB75E

| Short | Long | Default | Description |
|---|---|---|---|
| `-b` | `--brightness` | `25` | Brightness as a percentage (1-100) |
| `-s` | `--show-refresh-rate` | off | Print the panel's measured refresh rate |
| `-r` | `--refresh-rate` | uncapped | Cap the refresh rate in Hz; helps with flicker or an uneven refresh rate |
| `-p` | `--pwm-bits` | `7` | PWM colour depth (1-11). Lower is faster but has fewer colours |
| `-l` | `--pwm-lsb-nanoseconds` | `100` | Length of the shortest PWM pulse. Lower is faster but can ghost or lose colour accuracy |
| | `--pwm-dither-bits` | `1` | Time-dither the lowest PWM bits (0-2). Higher is faster but less precise |
| | `--gpio-slowdown` | `2` | Slow GPIO writes (0-5). Raise this for faster Pis, long wires or glitchy pixels |
| | `--no-hardware-pulsing` | off | Run without sudo by not using the hardware pulse generator; expect more flicker |
| | `--hardware-mapping` | `regular` | GPIO wiring layout: `regular`, `regular-pi1`, `adafruit-hat`, `adafruit-hat-pwm`, `classic`, `classic-pi1` |
| | `--row-address-type` | `0` | Row addressing scheme (0-4); change it if rows are scrambled |
| | `--multiplexing` | `0` | Panel multiplexing type (0-18), for outdoor and other unusual panels |
| | `--scan-mode` | `0` | `0` progressive, `1` interlaced |
| | `--led-rgb-sequence` | `RGB` | LED colour order, e.g. `RBG` or `GRB`; fixes swapped colours |
| | `--panel-type` | none | Driver chip that needs initialising, e.g. `FM6126A` or `FM6127` |
| | `--inverse-colors` | off | Invert colours for panels with inverted logic |

### Performance profiles

Each of these is a starting point. Add `-s` while tuning to see the refresh rate each change gives you. Unless noted, run them with `sudo .venv/bin/flightboard -o hub75e` followed by the flags shown.

**Balanced (default).** 7 PWM bits, 100 ns LSB, slowdown 2, 25% brightness.

```bash
sudo .venv/bin/flightboard -o hub75e
```

**Raspberry Pi 3 Model B v1.2.** A tuned setup for the board flightboard was built on. Slowdown 2 is usually stable on the Pi 3's GPIO, a 130 ns LSB reduces ghosting, and the 120 Hz cap keeps the refresh rate even while the flight poller is running.

```bash
sudo .venv/bin/flightboard -o hub75e --gpio-slowdown 2 --pwm-bits 7 --pwm-lsb-nanoseconds 130 --pwm-dither-bits 1 --refresh-rate 120 --fps 10
```

Pi 3 tips:
- Disable onboard audio (see [above](#disabling-onboard-audio)).
- Optionally add `isolcpus=3` to the end of the line in `/boot/firmware/cmdline.txt` and reboot. This reserves one of the four cores for the matrix refresh thread.
- If the panel is stable, try `--gpio-slowdown 1` for a higher refresh rate.

**Max colour quality.** Smoother gradients on the map, but a lower refresh rate and possible flicker on a Pi 3.

```bash
sudo .venv/bin/flightboard -o hub75e --pwm-bits 11 --pwm-lsb-nanoseconds 130 --pwm-dither-bits 0 --refresh-rate 120
```

**High refresh / low flicker.** Good for filming the panel with a camera, at the cost of fewer colour levels.

```bash
sudo .venv/bin/flightboard -o hub75e --pwm-bits 5 --pwm-lsb-nanoseconds 50 --pwm-dither-bits 2 --gpio-slowdown 1
```

**Stable / glitch-free.** For long wires or random coloured pixels.

```bash
sudo .venv/bin/flightboard -o hub75e --gpio-slowdown 3 --refresh-rate 100 --fps 5
```

**Raspberry Pi 4.** The Pi 4's GPIO is too fast for most panels at lower slowdown values.

```bash
sudo .venv/bin/flightboard -o hub75e --gpio-slowdown 4
```

**No sudo.** Lower colour depth and a capped refresh rate make up for some of the extra flicker from software pulsing.

```bash
uv run flightboard -o hub75e --no-hardware-pulsing --pwm-bits 5 --refresh-rate 100
```

**Night / low power.**

```bash
sudo .venv/bin/flightboard -o hub75e --brightness 10 --fps 5
```


## Troubleshooting

| Issue | Possible solution |
|---|---|
| Flickering | Run with sudo (hardware pulsing), disable onboard audio, or cap with `--refresh-rate` |
| Random coloured pixels | Raise `--gpio-slowdown`, shorten GPIO wires or use a level shifter |
| Repeated rows | Check the E address connection |
| Scrambled image | Try other `--row-address-type` or `--multiplexing` values |
| Wrong colours (e.g. red shows as blue) | Set `--led-rgb-sequence`, e.g. `RBG` or `GRB` |
| Blank display | Check power and ribbon cable orientation; FM6126A/FM6127 panels need `--panel-type` |

For additional troubleshooting, see the
[rgbmatrix documentation](https://github.com/hzeller/rpi-rgb-led-matrix#troubleshooting).
