# zero-btc-screen

A Raspberry Pi Zero 2 project that displays Bitcoin price data on an e-ink screen. Fetches candle data from the Coinbase API and renders it on a Waveshare e-ink display.

## Pi Zero Connection

The Pi Zero is accessible via SSH. Add an entry to `~/.ssh/config`:

```
Host pizero
    HostName <pi-ip-address>
    User <username>
    IdentityFile ~/.ssh/id_rsa
```

Then connect with:

```
ssh pizero.local
```

Personal connection details (IP, user, key) are stored in `.env` (gitignored). Read it for specifics.

### Useful remote commands

```bash
# Deploy code from this repo to the Pi
rsync -av --exclude='.git' --exclude='__pycache__' --exclude='.env' ./ pizero.local:~/zero-btc-screen/

# Restart the app (managed by systemd)
ssh pizero.local 'sudo systemctl restart btc-screen.service'

# Tail live logs
ssh pizero.local 'journalctl -fu btc-screen.service'

# Check service status
ssh pizero.local 'systemctl status btc-screen.service'
```

## Skills

- `/deploy` — rsync local code to the Pi and optionally restart the app
- `/update-power-law` — fetch latest slope/y-intercept from porkopolis.io and update `main.py`

## Project Structure

- [main.py](main.py) — entry point; fetches prices, computes power law / halving data, drives the display
- [configuration.cfg](configuration.cfg) — runtime config (currency pair, refresh interval, active screens)
- [config/](config/) — config loading and screen builder
- [data/plot.py](data/plot.py) — candlestick/line chart rendering
- [presentation/screens/](presentation/screens/) — one module per supported e-ink screen driver
- [docs/hardware.md](docs/hardware.md) — hardware reference: GPIO pins, display specs, dependencies
- [docs/systemd/btc-screen.service](docs/systemd/btc-screen.service) — systemd service definition (edit `User` and `WorkingDirectory` for your setup)

## Active Screen

Currently configured to use `epd2in13v3` in `dashboard_v1` / `candle` mode (`configuration.cfg`).

## Data Sources

- **Price data:** Coinbase Exchange API (`BTC-USD`, 15-minute candles, last 24 hours)
- **Block height / halving:** blockchain.info
- **Power law price:** computed locally using `log10(daysSince(2009-01-03)) * 5.78 - 16.82`
