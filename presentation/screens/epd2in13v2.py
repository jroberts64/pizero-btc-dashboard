import os

from PIL import Image, ImageDraw, ImageFont
try:
    from waveshare_epd import epd2in13_V2
except ImportError:
    pass
from data.plot import Plot
from presentation.observer import Observer

SCREEN_HEIGHT = 122
SCREEN_WIDTH = 250

FONT_SMALL = ImageFont.truetype(
    os.path.join(os.path.dirname(__file__), os.pardir, 'Roses.ttf'), 10)
FONT_MEDIUM = ImageFont.truetype(
    os.path.join(os.path.dirname(__file__), os.pardir, 'PixelSplitter-Bold.ttf'), 18)
FONT_LARGE = ImageFont.truetype(
    os.path.join(os.path.dirname(__file__), os.pardir, 'PixelSplitter-Bold.ttf'), 22)

# Try multiple fonts for the Bitcoin symbol (₿). Fall back to rendering 'BTC'.
BTC_TEXT = "₿"  # will switch to 'BTC' if we can't load a font with glyph support
FONT_SYMBOL = None
for path in (
    '/usr/share/fonts/truetype/noto/NotoSansSymbols2-Regular.ttf',
    '/usr/share/fonts/truetype/noto/NotoSansSymbols-Regular.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
):
    try:
        FONT_SYMBOL = ImageFont.truetype(path, 14)
        break
    except Exception:
        continue
if FONT_SYMBOL is None:
    # Fallback: render 'B' with a combining DOUBLE VERTICAL STROKE OVERLAY (U+20E6)
    # This approximates the Bitcoin symbol on fonts that lack U+20BF.
    BTC_TEXT = "B\u20E6"
    FONT_SYMBOL = FONT_MEDIUM

class Epd2in13v2(Observer):

    def __init__(self, observable, mode, layout="classic", next_halving_dt=None, blocks_to_halving=None, power_law_fn=None, **kwargs):
        super().__init__(observable=observable, **kwargs)
        self.layout = layout
        self.epd = self._init_display()
        self.screen_image = Image.new('1', (SCREEN_WIDTH, SCREEN_HEIGHT), 255)
        self.screen_draw = ImageDraw.Draw(self.screen_image)
        self.mode = mode
        # Optional metrics for dashboard layout (all optional; safe defaults)
        self.next_halving_dt = next_halving_dt
        self.blocks_to_halving = blocks_to_halving
        self.power_law_fn = power_law_fn  # callable(prices) -> float (estimated power-law price)

    @staticmethod
    def _init_display():
        epd = epd2in13_V2.EPD()
        epd.init(epd.FULL_UPDATE)
        epd.Clear(0xFF)
        epd.init(epd.PART_UPDATE)
        return epd

    def form_image(self, prices, screen_draw):
        screen_draw.rectangle((0, 0, SCREEN_WIDTH, SCREEN_HEIGHT), fill="#ffffff")
        screen_draw = self.screen_draw
        if self.mode == "candle":
            Plot.candle(prices, size=(SCREEN_WIDTH - 45, 93), position=(41, 0), draw=screen_draw)
        else:
            last_prices = [x[3] for x in prices]
            Plot.line(last_prices, size=(SCREEN_WIDTH - 42, 93), position=(42, 0), draw=screen_draw)

        flatten_prices = [item for sublist in prices for item in sublist]
        Plot.y_axis_labels(flatten_prices, FONT_SMALL, (0, 0), (38, 89), draw=screen_draw)
        screen_draw.line([(10, 98), (240, 98)])
        screen_draw.line([(39, 4), (39, 94)])
        screen_draw.line([(60, 102), (60, 119)])
        Plot.caption(flatten_prices[-1], 95, SCREEN_WIDTH, FONT_LARGE, screen_draw)

    def render_dashboard_v1(self, data):
        self.screen_draw.rectangle((0, 0, SCREEN_WIDTH, SCREEN_HEIGHT), fill="#ffffff")
        margin = 4
        gutter = 4
        card_w = (SCREEN_WIDTH - margin * 2 - gutter) / 2
        card_h = (SCREEN_HEIGHT - margin * 2 - gutter - 18) / 2  # 18px header bar

        # Header bar: left = Last Updated, right = Next Halving countdown
        from datetime import datetime
        next_halving_dt = data.get("next_halving_dt", datetime.now())
        Plot.header_bar(
            self.screen_draw,
            text_left=f"{datetime.now().strftime('%m/%d/%y %I-%M %p')}",
            text_right=BTC_TEXT,
            y=margin,
            width=SCREEN_WIDTH,
            height=14,
            font=FONT_SMALL,
            fill_rect=200,
            fill_text=0,
        )

        # Stat cards
        cards = [
            ("PL Price", Plot.human_format(data.get("power_law_price", 0), 4, 0, format="usd"), FONT_LARGE),
            ("Actual vs PL", Plot.human_format(data.get("percent_of_power_law", 0), 4, 0, format="percent"), FONT_LARGE),
            ("BTC Price USD", Plot.human_format(data.get("price_usd", 0), 4, 0, format="usd"), FONT_MEDIUM),
            ("Next Halving", f"{data.get('next_halving_dt', '')}", FONT_MEDIUM),
        ]

        for idx, (title, value, font) in enumerate(cards):
            row = idx // 2
            col = idx % 2
            x0 = margin + col * (card_w + gutter)
            y0 = margin + 16 + row * (card_h + gutter)
            x1 = x0 + card_w
            y1 = y0 + card_h
            Plot.stat_card(
                self.screen_draw,
                rect=(x0, y0, x1, y1),
                title=title,
                value=value,
                title_font=FONT_SMALL,
                value_font=font,
                fill_rect=255,
                title_fill=0,
                value_fill=0,
            )

    def update(self, data):
        """Render based on current layout.
        - If layout == 'dashboard_v1', `data` must be a dict for the dashboard renderer.
        - Otherwise, `data` must be the classic `prices` list of candles.
        """
        if getattr(self, "layout", "classic") == "dashboard_v1":
            # Expect a pre-built dict with keys used by render_dashboard_v1
            self.render_dashboard_v1(data)
        else:
            # Expect the classic prices list
            self.form_image(data, self.screen_draw)

        screen_image_rotated = self.screen_image.rotate(180)
        # TODO: add a way to switch between partial and full update
        self.epd.display(self.epd.getbuffer(screen_image_rotated))

    def close(self):
        epd2in13_V2.epdconfig.module_exit()
