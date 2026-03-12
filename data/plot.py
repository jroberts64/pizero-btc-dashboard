import math
from datetime import datetime, timezone
from config.config import config

class Plot:
    @staticmethod
    def rounded_rect(draw, xy, radius=12, fill=None, outline=None):
        """Draw a rounded rectangle. xy=(x0, y0, x1, y1)."""
        # Pillow has rounded_rectangle; fall back to plain rectangle if missing
        if hasattr(draw, 'rounded_rectangle'):
            draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline)
        else:
            draw.rectangle(xy, fill=fill, outline=outline)

    @staticmethod
    def _center_text(draw, rect, text, font):
        """Return (x,y) to center `text` within rect=(x0,y0,x1,y1)."""
        x0, y0, x1, y1 = rect
        # Prefer textbbox for accuracy, fall back to textsize
        if hasattr(draw, 'textbbox'):
            l, t, r, b = draw.textbbox((0, 0), text, font=font)
            w, h = (r - l), (b - t)
        else:
            w, h = draw.textsize(text, font=font)
        return (x0 + (x1 - x0 - w) / 2, y0 + (y1 - y0 - h) / 2)

    @staticmethod
    def header_bar(draw, text_left, text_right, y, width, height, font, fill_rect=None, fill_text=None, radius=10, padding=10):
        """Draw a full-width header bar with left and right text at row y.
        width/height describe the bar size.
        """
        rect = (0, y, width, y + height)
        Plot.rounded_rect(draw, rect, radius=radius, fill=fill_rect)
        # Left text
        if text_left:
            if hasattr(draw, 'textbbox'):
                lbox = draw.textbbox((0, 0), text_left, font=font)
                lh = lbox[3] - lbox[1]
            else:
                _, lh = draw.textsize(text_left, font=font)
            draw.text((padding, y + (height - lh) / 2), text_left, font=font, fill=fill_text)
        # Right text
        if text_right:
            if hasattr(draw, 'textlength'):
                tw = draw.textlength(text_right, font)
            else:
                tw, _ = draw.textsize(text_right, font)
            draw.text((width - padding - tw, y + (height - (font.size if hasattr(font, 'size') else 12)) / 2), text_right, font=font, fill=fill_text)

    @staticmethod
    def stat_card(draw, rect, title="", value="", title_font=None, value_font=None, fill_rect=None, title_fill=None, value_fill=None, radius=14, title_y_offset=8, value_y_offset=-8):
        """Generic card: rounded background + centered title and value."""
        Plot.rounded_rect(draw, rect, radius=radius, fill=fill_rect)
        x0, y0, x1, y1 = rect
        # Title near top center
        if title:
            if hasattr(draw, 'textlength'):
                tw = draw.textlength(title, title_font)
            else:
                tw, _ = draw.textsize(title, title_font)
            draw.text((x0 + (x1 - x0 - tw) / 2, y0 + title_y_offset), title, font=title_font, fill=title_fill)
        # Value centered lower
        if value:
            # Reserve some space at bottom; center vertically toward lower half
            mid_rect = (x0 + 8, y0 + (y1 - y0) / 2 + value_y_offset, x1 - 8, y1 - 8)
            pos = Plot._center_text(draw, mid_rect, value, value_font)
            draw.text(pos, value, font=value_font, fill=value_fill)

    @staticmethod
    def countdown_text(target_dt, now=None):
        """Return a human string like '2 yrs 209 days 13 hrs 40 mins' until target_dt.
        Expects timezone-aware datetimes or naive in local time equally for both params.
        """
        now = now or datetime.now(tz=target_dt.tzinfo) if hasattr(target_dt, 'tzinfo') else datetime.now()
        delta = target_dt - now
        # If past, show 0s
        total_seconds = max(int(delta.total_seconds()), 0)
        minutes, _ = divmod(total_seconds, 60)
        hours, minutes = divmod(minutes, 60)
        days, hours = divmod(hours, 24)
        years, days = divmod(days, 365)
        parts = []
        if years:
            parts.append(f"{years} yrs")
        parts.append(f"{days} days")
        parts.append(f"{hours} hrs")
        parts.append(f"{minutes} mins")
        return " ".join(parts)
    @staticmethod
    def line(prices, size=(100, 100), position=(0, 0), draw=None, fill=None):
        assert draw
        max_price = max(prices)
        min_price = min(prices)
        normalised_prices = [(price - min_price) / (max_price - min_price) for price in prices]
        plot_data = []
        for i, element in enumerate(normalised_prices):
            x = i * (size[0] / len(normalised_prices)) + position[0]
            y = size[1] - (element * size[1]) + position[1]
            plot_data.append((x, y))
        draw.line(plot_data, fill=fill)

    @staticmethod
    def y_axis_labels(prices, font, position_first=(0, 0), position_last=(0, 0), draw=None, fill=None, labels_number=3):
        def center_x(price):
            area_width = position_last[0] - position_first[0]
            text_width = draw.textlength(price, font)
            if area_width >= text_width:
                return position_first[0] + (area_width - text_width) / 2
            else:
                return position_first[0]

        max_price = max(prices)
        min_price = min(prices)
        price_step = (max_price - min_price) / (labels_number - 1)
        y_step = (position_last[1] - position_first[1]) / (labels_number - 1)
        for i in range(0, labels_number):
            human_price = Plot.human_format(min_price + i * price_step, 5)
            draw.text((center_x(human_price), position_last[1] - i * y_step), human_price, font=font, fill=fill)

    @staticmethod
    def percentage(prices, x_middle, y, font, draw, fill=None):
        open = prices[0][0]
        close = prices[len(prices) - 1][3]
        percentage = ((1 - (close / open)) * -1) * 100

        price_text = Plot.human_format(percentage, 4, 0)
        price_text = price_text + "%"
        if percentage > 0:
            price_text = "+" + price_text
        text_width, _ = draw.textsize(price_text, font)
        price_position = ((x_middle - (text_width / 2)), y)
        draw.text(price_position, price_text, font=font, fill=fill)
        return text_width

    @staticmethod
    def caption(price, y, screen_width, font, draw, fill=None, currency_offset=-1, price_offset=60):
        draw.text((currency_offset, y), config.currency[:3], font=font, fill=fill)
        price_text = Plot.human_format(price, 4, 0, format="usd")
        text_width = draw.textlength(price_text, font)
        price_position = (((screen_width - text_width - price_offset) / 2) + price_offset, y)
        draw.text(price_position, price_text, font=font, fill=fill)

    @staticmethod
    def candle(data, size=(100, 100), position=(0, 0), draw=None, fill_neg="#000000", fill_pos=None):
        # data[open, high, low, close]
        width = size[0]
        height = size[1]

        candle_width = 9
        space = 1

        num_of_candles = width // (candle_width + space)
        leftover_space = width % (candle_width + space)
        windows_per_candle = len(data) // num_of_candles
        data_offset = len(data) % num_of_candles
        candle_data = []
        for i in range(data_offset, len(data), windows_per_candle):
            window = data[i:i + windows_per_candle]
            open = window[0][0]
            close = window[len(window) - 1][3]
            high = max([i[1] for i in window])
            low = min([i[2] for i in window])
            candle_data.append((open, high, low, close))

        all_values = [item for sublist in candle_data for item in sublist]
        max_price = max(all_values)
        min_price = min(all_values)

        normalised_data = []
        for line in candle_data:
            normalised_line = []
            normalised_data.append(normalised_line)
            for i in range(len(line)):
                price = line[i]
                normalised_line.append((price - min_price) / (max_price - min_price))

        def y_flip(y):
            return height - (y * height) + position[1]

        for i, element in enumerate(normalised_data):
            open = element[0]
            close = element[3]
            high = element[1]
            low = element[2]
            x = candle_width * i + space * i + leftover_space / 2 + position[0]
            # high price
            wick_x = x + (candle_width // 2)
            draw.line([wick_x, y_flip(high), wick_x, y_flip(max(open, close))], fill=fill_pos)
            # low price
            draw.line([wick_x, y_flip(low), wick_x, y_flip(min(open, close))], fill=fill_pos)

            open_y = math.floor(y_flip(open))
            close_y = math.floor(y_flip(close))
            if open_y == close_y:
                draw.line([x, open_y, x + candle_width - 1, close_y], fill=fill_pos)
            else:
                if open < close:
                    # draw.rectangle([x, open_y, x + candle_width - 1, close_y], fill=fill_pos)
                    draw.rectangle([x, close_y, x + candle_width - 1, open_y], fill=fill_pos)
                else:
                    draw.rectangle([x, open_y, x + candle_width - 1, close_y], fill=fill_neg)

    # TODO: Adapt for big numbers 1k, 1m, etc
    @staticmethod
    def human_format(number, length, fractional_minimal=0, format=None):
        if format in ("percent", "%"):
            return f"{number:.{fractional_minimal}f}%"
        elif format in ("usd", "$"):
            return f"${number:,.{fractional_minimal}f}"
        magnitude = 0
        num = number
        while abs(num) >= 10:
            magnitude += 1
            num /= 10.0
        format_string = f'%.{fractional_minimal}f'
        if length >= magnitude + fractional_minimal + 2:
            fractional_length = length - magnitude - 2
            format_string = f'%.{fractional_length}f'
        return format_string % number
