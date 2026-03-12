import json
import time
import requests
import urllib.parse
import math
from datetime import datetime, timezone, timedelta
from urllib.error import HTTPError, URLError

from config.builder import Builder
from config.config import config
from logs import logger
from presentation.observer import Observable

DATA_SLICE_DAYS = 1
DATETIME_FORMAT = "%Y-%m-%dT%H:%M"
DATE_FORMAT = "%m/%d/%y"
SLOPE = 5.78
YINTERCEPT = -16.8239087409

def get_dummy_data():
    # TODO: Implement functionality to provide dummy data for testing purposes.
    return []


def fetch_prices():
    logger.info('Fetching prices')
    timeslot_end = datetime.now(timezone.utc)
    end_date = timeslot_end.strftime(DATETIME_FORMAT)
    start_data = (timeslot_end - timedelta(days=DATA_SLICE_DAYS)).strftime(DATETIME_FORMAT)
    url = (f'https://api.exchange.coinbase.com/products/{config.currency}/candles?'
           f'granularity=900&start={urllib.parse.quote_plus(start_data)}&end={urllib.parse.quote_plus(end_date)}')
    headers = {"Accept": "application/json"}
    response = requests.request("GET", url, headers=headers)
    external_data = json.loads(response.text)
    prices = [entry[1:5] for entry in external_data[::-1]]
    return prices


def get_power_law_price(date=None, m=SLOPE, y=YINTERCEPT):
    """Compute the power law price for a given date (default: now).
    Mirrors the JS function:
        pow(10, log10(daysSince(2009-01-03)) * m + y)
    Returns 0.0 if date is before or on the reference date.
    """
    from datetime import datetime

    date = date or datetime.now()
    reference_date = datetime(2009, 1, 3)
    days_diff = (date - reference_date).days
    if days_diff <= 0:
        return 0.0
    log_value = math.log10(days_diff)
    return math.pow(10.0, log_value * m + y)


def get_blocks_to_halving():
    """Fetch current block height from blockchain.info and return blocks remaining until next halving."""
    try:
        url = "https://blockchain.info/q/getblockcount"
        response = requests.get(url, headers={"Cache-Control": "no-cache"}, timeout=5)
        response.raise_for_status()
        current_height = int(response.text)
        return 210000 - (current_height % 210000)
    except Exception as e:
        logger.error(f"Failed to fetch block height: {e}")
        # Return a safe fallback value rather than crashing
        return 0


def get_percent_of_power_law(price, pl_price):
    return int(round((price - pl_price) / pl_price * 100))


def get_price_usd(prices):
    """Return the most recent USD price from a list of candles.
    Expects `prices` as a list where each item is [low, high, open, close] (chronological).
    Falls back to dict shapes or scalars gracefully. Returns 0.0 on failure.
    """
    try:
        if not prices:
            return 0.0
        last = prices[-1]
        # Standard Coinbase candle shape: [low, high, open, close]
        if isinstance(last, (list, tuple)):
            if len(last) >= 4:
                return float(last[3])
            # If a single-value series sneaks in, just coerce it
            if len(last) == 1:
                return float(last[0])
        # Dict-based fallback
        if isinstance(last, dict):
            for key in ("close", "c", "price", "p"):
                if key in last:
                    return float(last[key])
        # Scalar fallback
        return float(last)
    except Exception as e:
        logger.error(f"Failed to derive price from prices: {e}")
        return 0.0


def get_next_halving_dt(blocks_to_halving):
    """Estimate the datetime of the next halving given remaining blocks."""
    try:
        minutes_remaining = blocks_to_halving * 10  # average 10 minutes per block
        return (datetime.now(timezone.utc) + timedelta(minutes=minutes_remaining)).strftime(DATE_FORMAT)
    except Exception as e:
        logger.error(f"Failed to compute next halving date: {e}")
        return None


def main():
    logger.info('Initialize')

    data_sink = Observable()
    builder = Builder(config)
    builder.bind(data_sink)

    try:
        while True:
            try:
                prices = [entry[1:] for entry in get_dummy_data()] if config.dummy_data else fetch_prices()
                if not prices:
                    logger.warning("Failed to fetch prices, retrying after refresh interval.")
                    time.sleep(config.refresh_interval)
                    continue
                pl_price = get_power_law_price()
                price = get_price_usd(prices)
                if price == 0.0:
                    logger.warning("Failed to get valid price, retrying after refresh interval.")
                    time.sleep(config.refresh_interval)
                    continue
                pct_pl_price = get_percent_of_power_law(price, pl_price)
                bth = get_blocks_to_halving()
                data = {
                    "blocks_to_halving": bth,
                    "power_law_price": pl_price,
                    "percent_of_power_law": pct_pl_price,
                    "price_usd": price,
                    "next_halving_dt": get_next_halving_dt(bth)
                }
                if True:
                    data_sink.update_observers(data)
                else:
                    data_sink.update_observers(prices)
                time.sleep(config.refresh_interval)
            except (HTTPError, URLError) as e:
                logger.error(str(e))
                time.sleep(config.refresh_interval)
            except requests.exceptions.RequestException as e:
                logger.error(str(e))
                time.sleep(config.refresh_interval)
    except IOError as e:
        logger.error(str(e))
    except KeyboardInterrupt:
        logger.info('Exit')
        data_sink.close()
        exit()


if __name__ == "__main__":
    main()
