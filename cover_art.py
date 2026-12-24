"""Square podcast covers. Also copied to the public feed repo, so it must not import the rest of this package."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

COVER_SIZE = 3000
_FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in _FONT_PATHS:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default(size)


def square_crop(frame: Image.Image, x: float) -> Image.Image:
    side = min(frame.size)
    left = max(0, min(frame.width - side, round(frame.width * x - side / 2)))
    top = (frame.height - side) // 2
    return frame.crop((left, top, left + side, top + side)).resize((COVER_SIZE, COVER_SIZE), Image.Resampling.LANCZOS)


def fit_square(picture: Image.Image) -> Image.Image:
    """Whole picture across the square, over a blurred copy of itself, so thumbnail text is never cut."""
    back = square_crop(picture.resize((picture.width // 8, picture.height // 8)), 0.5).filter(ImageFilter.GaussianBlur(60))
    height = round(COVER_SIZE * picture.height / picture.width)
    back.paste(picture.resize((COVER_SIZE, height), Image.Resampling.LANCZOS), (0, (COVER_SIZE - height) // 2))
    return back


def crop_below_caption(scene: Image.Image) -> Image.Image:
    """Square from a 2AM Wealth scene picture, starting under the caption box in its top right corner."""
    top = round(scene.height * 0.18)
    return square_crop(scene.crop((0, top, scene.width, scene.height)), 0.42)


def add_show_mark(art: Image.Image, show_title: str, accent: str) -> Image.Image:
    """Small show name on a dark pill, bottom left."""
    layer = Image.new("RGBA", art.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    font = load_font(120)
    text = show_title.upper()
    pad_x, height, margin = 80, 220, 120
    top = COVER_SIZE - margin - height
    right = margin + round(draw.textlength(text, font=font)) + 2 * pad_x
    draw.rounded_rectangle([margin, top, right, top + height], radius=height // 2, fill=(12, 14, 24, 215))
    draw.text((margin + pad_x, top + height // 2), text, font=font, fill=accent, anchor="lm")
    return Image.alpha_composite(art.convert("RGBA"), layer).convert("RGB")
