# Hardware Reference

## Systemd Service

The app runs as a systemd service that starts on boot and restarts on failure.
The service file is at [docs/systemd/btc-screen.service](systemd/btc-screen.service).

To install on a fresh Pi:

```bash
sudo cp docs/systemd/btc-screen.service /etc/systemd/system/
# Edit WorkingDirectory and User to match your setup
sudo systemctl daemon-reload
sudo systemctl enable btc-screen.service
sudo systemctl start btc-screen.service
```

## Device

**Raspberry Pi Zero 2 W** Rev 1.0
OS: Debian 12 (Bookworm), 64-bit
Python: 3.11

## Display

**Waveshare 2.13" e-ink V3** (`epd2in13_V3`)
Resolution: 250×122px, 1-bit (black/white)
Interface: SPI (`/dev/spidev0.0`)

### GPIO Pin Assignments

| Signal | BCM GPIO | Notes |
|--------|----------|-------|
| RST    | 17       | Reset |
| DC     | 25       | Data/Command select |
| CS     | 8        | SPI chip select (managed by SPI driver) |
| BUSY   | 24       | Busy signal (input) |
| PWR    | 18       | Power |
| MOSI   | 10       | SPI data |
| SCLK   | 11       | SPI clock |

### Boot Config (`/boot/firmware/config.txt`)

SPI is enabled via:
```
dtparam=spi=on
```

## Python Dependencies (on Pi)

| Package        | Version  |
|----------------|----------|
| Pillow         | 9.4.0    |
| RPi.GPIO       | 0.7.1a4  |
| gpiozero       | 2.0.1    |
| spidev         | 3.5      |
| waveshare-epd  | 0.0.0    |
| requests       | 2.28.1   |
| numpy          | 1.24.2   |

Installed to: `~/.local/lib/python3.11/site-packages`

## Screen Driver Architecture

```
main.py
  └── Builder (config/builder.py)
        └── Epd2in13v3 (presentation/screens/epd2in13v3.py)
              └── Epd2in13v2 (presentation/screens/epd2in13v2.py)
                    └── waveshare_epd.epd2in13_V3  (installed package)
                          └── epdconfig.py  (GPIO/SPI low-level driver)
```

The display image is rendered as a 250×122 1-bit PIL `Image`, rotated 180°, then sent to the display buffer via `epd.display(epd.getbuffer(image))`.
