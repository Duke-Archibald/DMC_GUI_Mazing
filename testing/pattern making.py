from PIL import Image, ImageDraw, ImageFont
import os

FONT_PATH = os.path.join("Resources", "Minecraftia.ttf")
PIXEL_SIZE = 48

def load_font(size=8):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()

def square_one_color(code, color, filename):
    """Single code, solid color, straight text centered."""
    img = Image.new("RGB", (PIXEL_SIZE, PIXEL_SIZE), color)
    draw = ImageDraw.Draw(img)
    font = load_font()

    # Measure text width/height
    bbox = draw.textbbox((0, 0), code, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    # Center text in the 32x32 square
    x = (PIXEL_SIZE - text_w) // 2
    y = (PIXEL_SIZE - text_h) // 2

    draw.text((x, y), code, fill=(255, 255, 255), font=font)
    img.save(filename)

def square_two_colors(code1, color1, code2, color2, filename):
    """
    Two DMC codes, diagonal split with each text centered in its triangle.

    Uses the good diagonal:
        left triangle  = color1 + code1
        right triangle = color2 + code2
    """
    img = Image.new("RGB", (PIXEL_SIZE, PIXEL_SIZE), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = load_font()

    # Left triangle (primary) and right triangle (secondary)
    draw.polygon([-1, 0, PIXEL_SIZE, PIXEL_SIZE, 0, PIXEL_SIZE], fill=color1)
    draw.polygon([0, 0, PIXEL_SIZE, PIXEL_SIZE, PIXEL_SIZE, 0], fill=color2)
    len(code1)*5
    # Primary text (code1) in LEFT triangle
    for i, ch in enumerate(code1):
        x = (len(code1)*4)/5 + i * 6      # 6 px step, starts left
        y = ((len(code1)*8)/5)+6 + i * 6     # inside left triangle
        # if 0 <= x < PIXEL_SIZE and 0 <= y < PIXEL_SIZE:
        draw.text((x, y), ch, fill=(255, 255, 255), font=font)

    # Secondary text (code2) in RIGHT triangle
    for i, ch in enumerate(code2):
        x = 18 + i * 6     # start toward right side
        y = 3 + i * 6      # inside right triangle
        # if 0 <= x < PIXEL_SIZE and 0 <= y < PIXEL_SIZE:
        draw.text((x, y), ch, fill=(255, 255, 255), font=font)

    img.save(filename)

def create_dmc_square(codes, colors, filename):
    """
    codes: list/tuple of 1 or 2 strings (e.g., ["RED"] or ["RED","BLUE"])
    colors: list/tuple of 1 or 2 RGB tuples
    """
    if len(codes) == 1:
        square_one_color(codes[0], colors[0], filename)
    elif len(codes) == 2:
        square_two_colors(codes[0], colors[0], codes[1], colors[1], filename)
    else:
        raise ValueError("codes must have length 1 or 2")

# --- Testing with RED and BLUE ---

# 1‑code, 1‑color
create_dmc_square(
    codes=["RED"],
    colors=[(255, 0, 0)],
    filename="dmc_RED_1color.png"
)

# 2‑code, 2‑color
create_dmc_square(
    codes=["RED3", "BLUE"],
    colors=[(255, 0, 0), (0, 0, 255)],
    filename="dmc_RED_BLUE_2color.png"
)
