"""Generates a branded LinkedIn image card from a headline + body, so every
post carries an on-brand graphic without any hand-picked artwork or paid
image API.

Two independent sources of variety, both randomized on every call so a long
daily series never looks like it's cycling through a fixed set:

  - Color: _random_theme() picks a fresh hue (continuous, not a list) and
    derives top/bottom/accent from it -- saturation/lightness stay fixed so
    every card is still a dark, muted, professional palette.
  - Layout: generate_post_image() picks one of several distinct visual
    concepts (glass card, abstract geometric, editorial typography, neon
    grid, code editor, dashboard) at random, avoiding whichever concept was
    used last time so back-to-back posts don't look identical.

Every concept still ends with the same "Follow Saad Ali" signature line, so
the series reads as one consistent personal brand regardless of color or
layout. Pillow only -- no 3D renderer / paid image API involved.
"""

import colorsys
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

CANVAS_SIZE = (1080, 1350)  # 4:5, matches modern LinkedIn image-post framing
MARGIN = 72
CARD_RADIUS = 40

FOLLOW_TEXT = "Follow Saad Ali"

CONCEPTS = [
    "glass_card",
    "abstract_geometric",
    "editorial_typography",
    "neon_grid",
    "code_editor",
    "dashboard",
]

FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]
FONT_REGULAR_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "C:/Windows/Fonts/arial.ttf",
]
FONT_MONO_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "C:/Windows/Fonts/consola.ttf",
]


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _lighten(rgb: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    """Blends rgb toward white by `amount` (0-1)."""
    return tuple(int(c + (255 - c) * amount) for c in rgb)


def _hsl_to_hex(hue: float, saturation: float, lightness: float) -> str:
    r, g, b = colorsys.hls_to_rgb((hue % 360) / 360, lightness, saturation)
    return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))


def _random_theme() -> dict[str, str]:
    """Picks a fresh random hue and derives top/bottom/accent from it, so
    the palette is different every time this runs instead of cycling
    through a fixed list -- but saturation/lightness stay fixed so every
    card is still a dark gradient with a bright accent, never neon or
    washed out."""
    hue = random.uniform(0, 360)
    accent_hue = hue + random.uniform(20, 45) * random.choice([1, -1])
    return {
        "top": _hsl_to_hex(hue, 0.45, 0.08),
        "bottom": _hsl_to_hex(hue, 0.55, 0.23),
        "accent": _hsl_to_hex(accent_hue, 0.65, 0.63),
    }


def _vertical_gradient(size: tuple[int, int], top_hex: str, bottom_hex: str) -> Image.Image:
    width, height = size
    top = _hex_to_rgb(top_hex)
    bottom = _hex_to_rgb(bottom_hex)
    column = Image.new("RGB", (1, height))
    for y in range(height):
        t = y / max(height - 1, 1)
        column.putpixel((0, y), tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3)))
    return column.resize((width, height))


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _background_with_blobs(theme: dict[str, str]) -> Image.Image:
    background = _vertical_gradient(CANVAS_SIZE, theme["top"], theme["bottom"]).convert("RGBA")
    decor = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    decor_draw = ImageDraw.Draw(decor)
    decor_draw.ellipse([-260, -300, 560, 520], fill=theme["accent"] + "40")
    decor_draw.ellipse(
        [CANVAS_SIZE[0] - 620, CANVAS_SIZE[1] - 760, CANVAS_SIZE[0] + 220, CANVAS_SIZE[1] + 160],
        fill="#FFFFFF18",
    )
    decor = decor.filter(ImageFilter.GaussianBlur(110))
    return Image.alpha_composite(background, decor)


def _draw_text_block(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    max_width: int,
    headline: str,
    body: str,
    headline_font: ImageFont.FreeTypeFont,
    body_font: ImageFont.FreeTypeFont,
    headline_color: tuple[int, int, int],
    body_color: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    max_body_lines: int = 6,
) -> int:
    """Draws a wrapped headline, an accent bar, then wrapped body text below
    it, starting at (x, y). Returns the y position just past the last line."""
    lines = _wrap_text(draw, headline, headline_font, max_width)
    line_h = headline_font.getbbox("Ag")[3] + 16
    for i, line in enumerate(lines):
        draw.text((x, y + i * line_h), line, font=headline_font, fill=headline_color)
    y += len(lines) * line_h + 22

    bar_w = 76
    draw.rounded_rectangle((x, y, x + bar_w, y + 6), radius=3, fill=accent_rgb)
    y += 34

    body_lines = _wrap_text(draw, body, body_font, max_width)[:max_body_lines]
    body_line_h = body_font.getbbox("Ag")[3] + 14
    for i, line in enumerate(body_lines):
        draw.text((x, y + i * body_line_h), line, font=body_font, fill=body_color)
    return y + len(body_lines) * body_line_h


def _signature(draw: ImageDraw.ImageDraw, color: tuple[int, int, int]) -> None:
    font = _load_font(FONT_BOLD_CANDIDATES, 36)
    draw.text((MARGIN, CANVAS_SIZE[1] - 88), FOLLOW_TEXT, font=font, fill=color)


def _concept_glass_card(headline: str, body: str, theme: dict[str, str]) -> Image.Image:
    accent_rgb = _hex_to_rgb(theme["accent"])
    bottom_rgb = _hex_to_rgb(theme["bottom"])
    text_color = _lighten(bottom_rgb, 0.94)
    body_color = _lighten(bottom_rgb, 0.78)
    follow_color = _lighten(bottom_rgb, 0.5)

    background = _background_with_blobs(theme)

    card_box = (MARGIN, 300, CANVAS_SIZE[0] - MARGIN, CANVAS_SIZE[1] - 190)

    shadow = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (card_box[0], card_box[1] + 24, card_box[2], card_box[3] + 24),
        radius=CARD_RADIUS,
        fill=(0, 0, 0, 120),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(30))
    background = Image.alpha_composite(background, shadow)

    # Frosted-glass effect: blur the background behind the card, then lay a
    # translucent white panel + subtle border on top of that blurred region.
    region = background.crop(card_box).filter(ImageFilter.GaussianBlur(22))
    background.paste(region, card_box[:2])
    glass = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(glass).rounded_rectangle(card_box, radius=CARD_RADIUS, fill=(255, 255, 255, 26))
    background = Image.alpha_composite(background, glass)
    ImageDraw.Draw(background).rounded_rectangle(
        card_box, radius=CARD_RADIUS, outline=(255, 255, 255, 70), width=2
    )

    image = background.convert("RGB")
    draw = ImageDraw.Draw(image)

    quote_font = _load_font(FONT_BOLD_CANDIDATES, 150)
    draw.text((card_box[0] + 30, card_box[1] - 40), "\u201c", font=quote_font, fill=accent_rgb)

    inner = 70
    headline_font = _load_font(FONT_BOLD_CANDIDATES, 56)
    body_font = _load_font(FONT_REGULAR_CANDIDATES, 34)
    _draw_text_block(
        draw,
        card_box[0] + inner,
        card_box[1] + 90,
        (card_box[2] - card_box[0]) - 2 * inner,
        headline,
        body,
        headline_font,
        body_font,
        text_color,
        body_color,
        accent_rgb,
    )

    _signature(draw, follow_color)
    return image


def _concept_abstract_geometric(headline: str, body: str, theme: dict[str, str]) -> Image.Image:
    accent_rgb = _hex_to_rgb(theme["accent"])
    bottom_rgb = _hex_to_rgb(theme["bottom"])
    text_color = _lighten(bottom_rgb, 0.95)
    body_color = _lighten(bottom_rgb, 0.8)
    follow_color = _lighten(bottom_rgb, 0.5)

    background = _vertical_gradient(CANVAS_SIZE, theme["top"], theme["bottom"]).convert("RGBA")

    # Crisp overlapping shapes scattered across the canvas, no blur, so this
    # concept reads as sharp/geometric rather than soft like the glass card.
    shapes = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    shape_draw = ImageDraw.Draw(shapes)
    palette = [theme["accent"] + "55", theme["accent"] + "30", "#FFFFFF22", "#FFFFFF12"]
    for _ in range(8):
        kind = random.choice(["ellipse", "polygon"])
        cx = random.uniform(0, CANVAS_SIZE[0])
        cy = random.uniform(0, CANVAS_SIZE[1] * 0.62)
        r = random.uniform(70, 260)
        fill = random.choice(palette)
        if kind == "ellipse":
            shape_draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
        else:
            sides = random.choice([3, 4, 6])
            rotation = random.uniform(0, 360)
            shape_draw.regular_polygon((cx, cy, r), n_sides=sides, rotation=rotation, fill=fill)
    background = Image.alpha_composite(background, shapes)

    # Dark translucent strip for text legibility over the scattered shapes.
    strip_top = CANVAS_SIZE[1] - 520
    strip = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(strip).rectangle([0, strip_top, CANVAS_SIZE[0], CANVAS_SIZE[1]], fill=(0, 0, 0, 130))
    background = Image.alpha_composite(background, strip)

    image = background.convert("RGB")
    draw = ImageDraw.Draw(image)

    headline_font = _load_font(FONT_BOLD_CANDIDATES, 56)
    body_font = _load_font(FONT_REGULAR_CANDIDATES, 34)
    _draw_text_block(
        draw,
        MARGIN,
        strip_top + 60,
        CANVAS_SIZE[0] - 2 * MARGIN,
        headline,
        body,
        headline_font,
        body_font,
        text_color,
        body_color,
        accent_rgb,
        max_body_lines=4,
    )

    _signature(draw, follow_color)
    return image


def _concept_editorial_typography(headline: str, body: str, theme: dict[str, str]) -> Image.Image:
    accent_rgb = _hex_to_rgb(theme["accent"])
    bottom_rgb = _hex_to_rgb(theme["bottom"])
    text_color = _lighten(bottom_rgb, 0.95)
    body_color = _lighten(bottom_rgb, 0.75)
    follow_color = _lighten(bottom_rgb, 0.5)

    background = _vertical_gradient(CANVAS_SIZE, theme["top"], theme["bottom"]).convert("RGBA")
    image = background.convert("RGB")
    draw = ImageDraw.Draw(image)

    # Minimal: a thin rule line, then a very large headline with generous
    # margins and no card -- the clean, typography-first look.
    rule_y = 220
    draw.rounded_rectangle((MARGIN, rule_y, MARGIN + 110, rule_y + 8), radius=4, fill=accent_rgb)

    headline_font = _load_font(FONT_BOLD_CANDIDATES, 72)
    body_font = _load_font(FONT_REGULAR_CANDIDATES, 36)
    _draw_text_block(
        draw,
        MARGIN,
        rule_y + 60,
        CANVAS_SIZE[0] - 2 * MARGIN,
        headline,
        body,
        headline_font,
        body_font,
        text_color,
        body_color,
        accent_rgb,
        max_body_lines=5,
    )

    _signature(draw, follow_color)
    return image


def _concept_neon_grid(headline: str, body: str, theme: dict[str, str]) -> Image.Image:
    accent_rgb = _hex_to_rgb(theme["accent"])
    bottom_rgb = _hex_to_rgb(theme["bottom"])
    top_rgb = _hex_to_rgb(theme["top"])
    text_color = _lighten(bottom_rgb, 0.95)
    body_color = _lighten(bottom_rgb, 0.78)
    follow_color = _lighten(bottom_rgb, 0.5)

    background = _vertical_gradient(CANVAS_SIZE, theme["top"], theme["bottom"]).convert("RGBA")

    # Faint grid lines across the lower portion of the canvas.
    grid = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    grid_draw = ImageDraw.Draw(grid)
    grid_top = CANVAS_SIZE[1] - 620
    for gx in range(0, CANVAS_SIZE[0] + 1, 60):
        grid_draw.line([(gx, grid_top), (gx, CANVAS_SIZE[1])], fill=theme["accent"] + "30", width=1)
    for gy in range(grid_top, CANVAS_SIZE[1] + 1, 60):
        grid_draw.line([(0, gy), (CANVAS_SIZE[0], gy)], fill=theme["accent"] + "30", width=1)
    background = Image.alpha_composite(background, grid)

    # Glow behind the headline area: a blurred accent-tinted ellipse.
    glow = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        [MARGIN - 80, 340, CANVAS_SIZE[0] - MARGIN + 80, 760], fill=theme["accent"] + "35"
    )
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    background = Image.alpha_composite(background, glow)

    image = background.convert("RGB")
    draw = ImageDraw.Draw(image)

    headline_font = _load_font(FONT_BOLD_CANDIDATES, 60)
    body_font = _load_font(FONT_REGULAR_CANDIDATES, 34)
    _draw_text_block(
        draw,
        MARGIN,
        420,
        CANVAS_SIZE[0] - 2 * MARGIN,
        headline,
        body,
        headline_font,
        body_font,
        text_color,
        body_color,
        accent_rgb,
        max_body_lines=5,
    )

    _signature(draw, follow_color)
    return image


def _concept_code_editor(headline: str, body: str, theme: dict[str, str]) -> Image.Image:
    accent_rgb = _hex_to_rgb(theme["accent"])
    bottom_rgb = _hex_to_rgb(theme["bottom"])
    follow_color = _lighten(bottom_rgb, 0.5)
    window_color = _lighten(bottom_rgb, 0.1)
    line_no_color = _lighten(bottom_rgb, 0.4)
    comment_color = _lighten(bottom_rgb, 0.65)
    code_color = _lighten(bottom_rgb, 0.9)

    background = _background_with_blobs(theme)

    window_box = (MARGIN, 260, CANVAS_SIZE[0] - MARGIN, CANVAS_SIZE[1] - 190)
    shadow = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (window_box[0], window_box[1] + 22, window_box[2], window_box[3] + 22),
        radius=CARD_RADIUS,
        fill=(0, 0, 0, 130),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(28))
    background = Image.alpha_composite(background, shadow)

    window = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(window).rounded_rectangle(window_box, radius=CARD_RADIUS, fill=window_color)
    background = Image.alpha_composite(background, window)

    image = background.convert("RGB")
    draw = ImageDraw.Draw(image)

    # Title bar with traffic-light dots.
    title_bar_h = 64
    for i, dot_color in enumerate(["#FF5F56", "#FFBD2E", "#27C93F"]):
        cx = window_box[0] + 40 + i * 34
        cy = window_box[1] + title_bar_h // 2
        draw.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=dot_color)
    mono_small = _load_font(FONT_MONO_CANDIDATES, 24)
    draw.text(
        (window_box[0] + 150, window_box[1] + title_bar_h // 2 - 12),
        "insight.ts",
        font=mono_small,
        fill=line_no_color,
    )
    draw.line(
        [(window_box[0], window_box[1] + title_bar_h), (window_box[2], window_box[1] + title_bar_h)],
        fill=line_no_color,
        width=1,
    )

    mono = _load_font(FONT_MONO_CANDIDATES, 30)
    inner_x = window_box[0] + 90
    line_no_x = window_box[0] + 36
    y = window_box[1] + title_bar_h + 50
    line_h = 46
    max_width = window_box[2] - inner_x - 50

    headline_lines = _wrap_text(draw, f"// {headline}", mono, max_width)
    code_lines = ["export function insight() {", "  return ("]
    body_lines = [f'    "{line}"' for line in _wrap_text(draw, body, mono, max_width - 40)[:4]]
    footer_lines = ["  );", "}"]

    all_lines = headline_lines + code_lines + body_lines + footer_lines
    for i, line in enumerate(all_lines):
        draw.text((line_no_x, y + i * line_h), str(i + 1).rjust(2), font=mono, fill=line_no_color)
        color = accent_rgb if line in headline_lines else (
            code_color if line in body_lines else comment_color
        )
        draw.text((inner_x, y + i * line_h), line, font=mono, fill=color)

    _signature(draw, follow_color)
    return image


def _concept_dashboard(headline: str, body: str, theme: dict[str, str]) -> Image.Image:
    accent_rgb = _hex_to_rgb(theme["accent"])
    bottom_rgb = _hex_to_rgb(theme["bottom"])
    text_color = _lighten(bottom_rgb, 0.94)
    body_color = _lighten(bottom_rgb, 0.78)
    follow_color = _lighten(bottom_rgb, 0.5)
    card_color = _lighten(bottom_rgb, 0.14)

    background = _background_with_blobs(theme)
    image = background.convert("RGB")
    draw = ImageDraw.Draw(image)

    # Row of small stat cards with mini bar charts, dashboard-style.
    stat_y = 210
    stat_h = 170
    gap = 24
    stat_w = (CANVAS_SIZE[0] - 2 * MARGIN - 2 * gap) // 3
    stat_font = _load_font(FONT_BOLD_CANDIDATES, 40)
    for i in range(3):
        x0 = MARGIN + i * (stat_w + gap)
        box = (x0, stat_y, x0 + stat_w, stat_y + stat_h)
        draw.rounded_rectangle(box, radius=22, fill=card_color)
        bar_base = box[3] - 24
        bar_w = 14
        heights = [random.randint(30, 110) for _ in range(5)]
        bars_total_w = len(heights) * (bar_w + 8)
        bx = x0 + (stat_w - bars_total_w) // 2
        for h in heights:
            shade = accent_rgb if h == max(heights) else _lighten(bottom_rgb, 0.45)
            draw.rounded_rectangle([bx, bar_base - h, bx + bar_w, bar_base], radius=4, fill=shade)
            bx += bar_w + 8
        draw.text((x0 + 18, box[1] + 14), f"{random.randint(1, 99)}%", font=stat_font, fill=text_color)

    card_box = (MARGIN, stat_y + stat_h + gap, CANVAS_SIZE[0] - MARGIN, CANVAS_SIZE[1] - 190)
    draw.rounded_rectangle(card_box, radius=CARD_RADIUS, fill=card_color)

    inner = 60
    headline_font = _load_font(FONT_BOLD_CANDIDATES, 52)
    body_font = _load_font(FONT_REGULAR_CANDIDATES, 32)
    _draw_text_block(
        draw,
        card_box[0] + inner,
        card_box[1] + 56,
        (card_box[2] - card_box[0]) - 2 * inner,
        headline,
        body,
        headline_font,
        body_font,
        text_color,
        body_color,
        accent_rgb,
        max_body_lines=5,
    )

    _signature(draw, follow_color)
    return image


_CONCEPT_BUILDERS = {
    "glass_card": _concept_glass_card,
    "abstract_geometric": _concept_abstract_geometric,
    "editorial_typography": _concept_editorial_typography,
    "neon_grid": _concept_neon_grid,
    "code_editor": _concept_code_editor,
    "dashboard": _concept_dashboard,
}


def generate_post_image(
    headline: str, body: str, output_path: str, avoid_concept: str | None = None
) -> str:
    """Renders a headline + body onto a randomly chosen visual concept with a
    randomly chosen color palette, and saves it to output_path. Returns the
    concept name that was used, so the caller can avoid repeating it next
    time (see state/design_history.json in post_to_linkedin.py)."""
    choices = [c for c in CONCEPTS if c != avoid_concept] or CONCEPTS
    concept = random.choice(choices)
    theme = _random_theme()
    image = _CONCEPT_BUILDERS[concept](headline, body, theme)
    image.save(output_path, "PNG")
    return concept


if __name__ == "__main__":
    for name in CONCEPTS:
        img = _CONCEPT_BUILDERS[name](
            "Stop Debugging By Guessing. Read The Error First.",
            "The highest-leverage debugging skill isn't knowing every DevTools shortcut -- it's reading the error message fully before touching a single line of code.",
            _random_theme(),
        )
        img.save(f"preview_{name}.png", "PNG")
