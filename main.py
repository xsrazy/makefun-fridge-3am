"""One Image: The Fridge at 3 A.M. - make.fun entry program.

Writes a single 1024x1024 PNG to ``entry.png``: the inside of a fridge at
3 a.m., where the food is living its secret night life.

The scene, in one frame and one joke: the cake sits centre stage with a
whole slice missing, posing innocent under the fridge bulb, while a trail
of crumbs leads across the shelf to the milk carton, which is lying down
pretending to sleep, crumbs still on its cheek, with little "z"s floating
above it. The empty plate and fork beside the cake show where the slice
went. Up on the top shelf the pickles and a leftover box watch the
whole thing, and an egg sleeps through it. A small clock on the wall
reads 3:00.

The drawing is done with Pillow only. It is fully deterministic: no
network, no clock or date reads, no randomness, so every run produces
the exact same bytes. The output goes to ``$MAKEFUN_OUTPUT_DIR/entry.png``
when that variable is set, otherwise to ``/output/entry.png``.

Gate check, done here before writing: the image is a whole PNG,
1024x1024 pixels, and under 1 MiB.
"""

import os
import stat

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1024
HEIGHT = 1024
MAX_BYTES = 1048576

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def load_font(size, bold=True):
    """DejaVu when present, Pillow's built-in bitmap font otherwise."""
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)
    except Exception:
        return ImageFont.load_default()


def draw_base():
    """Dark room, fridge frame, lit interior, bulb glow, shelves, drawer."""
    img = Image.new("RGB", (WIDTH, HEIGHT), (8, 10, 22))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([28, 28, 996, 996], 26, fill=(52, 58, 74),
                        outline=(150, 160, 190), width=6)
    d.rounded_rectangle([58, 58, 966, 966], 18, fill=(196, 216, 232))
    for radius, alpha in [(420, 26), (330, 42), (240, 60), (150, 90)]:
        d.ellipse([512 - radius, 100 - radius, 512 + radius, 100 + radius],
                  fill=(255, 244, 190, alpha))
    d.ellipse([482, 62, 542, 122], fill=(255, 250, 210),
              outline=(220, 190, 90), width=4)
    d.rectangle([496, 118, 528, 140], fill=(120, 120, 120))
    for y in (330, 590, 830):
        d.rectangle([58, y, 966, y + 16], fill=(150, 168, 190))
        d.rectangle([58, y + 16, 966, y + 20], fill=(110, 125, 150))
    d.rounded_rectangle([90, 866, 934, 950], 12, fill=(168, 190, 208),
                        outline=(120, 135, 160), width=3)
    return img, d


def draw_clock(d, x, y, radius=34):
    """Small round wall clock reading 3:00."""
    d.ellipse([x - radius, y - radius, x + radius, y + radius],
              fill=(250, 250, 240), outline=(40, 40, 50), width=4)
    d.line([x, y, x + radius - 8, y], fill=(40, 40, 50), width=5)
    d.line([x, y, x, y - radius + 8], fill=(40, 40, 50), width=5)
    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(40, 40, 50))


def draw_eyes(d, x, y, size=9, gap=26, look=(0, 0)):
    for dx in (-gap // 2, gap // 2):
        d.ellipse([x + dx - size, y - size, x + dx + size, y + size],
                  fill=(255, 255, 255), outline=(30, 30, 30), width=2)
        d.ellipse([x + dx - 4 + look[0], y - 4 + look[1],
                   x + dx + 4 + look[0], y + 4 + look[1]], fill=(20, 20, 20))


def draw_smile(d, x, y, width=26):
    d.arc([x - width // 2, y - 8, x + width // 2, y + 14], 15, 165,
          fill=(30, 30, 30), width=3)


def draw_closed_eyes(d, x, y, gap=26):
    for dx in (-gap // 2, gap // 2):
        d.arc([x + dx - 9, y - 6, x + dx + 9, y + 6], 180, 360,
              fill=(30, 30, 30), width=3)


def draw_leftover_box(d, x, y, scale=1.0, color=(120, 200, 120),
                      face=True, look=(0, 0)):
    """Rectangular leftover container, bottom centre (x, y)."""
    w, h = int(130 * scale), int(90 * scale)
    x0, y0 = x - w // 2, y - h
    d.rounded_rectangle([x0, y0 + int(18 * scale), x0 + w, y0 + h], 10,
                        fill=color, outline=(60, 60, 60), width=3)
    d.rounded_rectangle([x0 - 6, y0, x0 + w + 6, y0 + int(26 * scale)], 8,
                        fill=(240, 240, 240), outline=(60, 60, 60), width=3)
    if face:
        draw_eyes(d, x, y0 + int(58 * scale), size=int(8 * scale),
                  gap=int(32 * scale), look=look)
        draw_smile(d, x, y0 + int(70 * scale), width=int(22 * scale))


def draw_pickle_jar(d, x, y, scale=1.0):
    """Glass jar of pickles, bottom centre (x, y)."""
    w, h = int(110 * scale), int(150 * scale)
    x0, y0 = x - w // 2, y - h
    d.rounded_rectangle([x0, y0 + int(18 * scale), x0 + w, y0 + h], 14,
                        fill=(190, 230, 170, 200), outline=(90, 110, 80), width=3)
    d.rectangle([x0 - 4, y0, x0 + w + 4, y0 + int(22 * scale)],
                fill=(200, 160, 60), outline=(90, 70, 30), width=3)
    for i, dx in enumerate((-30, 0, 30)):
        d.ellipse([x + int(dx * scale) - 16, y0 + int(60 * scale) + i * 6,
                   x + int(dx * scale) + 16, y0 + int(120 * scale) + i * 6],
                  fill=(90, 160, 70), outline=(50, 110, 40), width=2)
    draw_eyes(d, x, y0 + int(52 * scale), size=int(8 * scale),
              gap=int(32 * scale))
    draw_smile(d, x, y0 + int(64 * scale), width=int(22 * scale))


def draw_egg(d, x, y, scale=1.0):
    """One sleeping egg, bottom centre (x, y)."""
    w, h = int(70 * scale), int(90 * scale)
    x0, y0 = x - w // 2, y - h
    d.ellipse([x0, y0, x0 + w, y0 + h], fill=(252, 244, 225),
              outline=(180, 160, 130), width=3)
    draw_closed_eyes(d, x, y0 + int(44 * scale), gap=int(26 * scale))
    d.text((x + 26, y0 + int(20 * scale)), "z",
           font=load_font(int(26 * scale)), fill=(90, 90, 120))
    d.text((x + 38, y0 + int(2 * scale)), "z",
           font=load_font(int(20 * scale)), fill=(90, 90, 120))


def draw_cake(d, x, y, scale=1.0):
    """The cake, centre stage, one slice missing on its right side.

    Bottom centre (x, y). The missing wedge is the joke: the cake poses
    innocent, eyes glancing sideways toward the milk.
    """
    w, h = int(190 * scale), int(110 * scale)
    x0, y0 = x - w // 2, y - h
    d.ellipse([x - int(125 * scale), y - int(8 * scale),
               x + int(125 * scale), y + int(14 * scale)],
              fill=(240, 240, 240), outline=(140, 140, 150), width=3)
    d.rounded_rectangle([x0, y0 + int(18 * scale), x0 + w, y0 + h], 10,
                        fill=(250, 225, 200), outline=(150, 110, 80), width=3)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + int(34 * scale)], 10,
                        fill=(255, 150, 190), outline=(180, 90, 130), width=3)
    for dx in (-70, -30, 10, 50, 80):
        d.ellipse([x + int(dx * scale) - 8, y0 + int(26 * scale),
                   x + int(dx * scale) + 8, y0 + int(48 * scale)],
                  fill=(255, 150, 190))
    d.ellipse([x - int(12 * scale), y0 - int(12 * scale),
               x + int(12 * scale), y0 + int(10 * scale)], fill=(220, 30, 40))
    # the missing slice: a wedge cut out of the right side, showing the
    # pale crumb interior against the plate, with crumbs at the cut edge
    cut_x = x + int(24 * scale)
    d.polygon([(cut_x, y0 + int(18 * scale)), (x0 + w, y0 + int(18 * scale)),
               (x0 + w, y0 + h), (cut_x, y0 + h)],
              fill=(232, 205, 175), outline=(150, 110, 80))
    d.line([cut_x, y0 + int(18 * scale), cut_x, y0 + h],
           fill=(150, 110, 80), width=3)
    for cx, cy, cr in [(cut_x + 6, y0 + h - 6, 4), (cut_x + 16, y0 + h - 2, 3)]:
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(150, 100, 60))
    # innocent face, eyes glancing sideways toward the milk
    draw_eyes(d, x - int(24 * scale), y0 + int(68 * scale),
              size=int(8 * scale), gap=int(30 * scale), look=(5, 0))
    draw_smile(d, x - int(24 * scale), y0 + int(80 * scale),
               width=int(22 * scale))


def draw_sleeping_milk(d, x, y, scale=1.0):
    """The milk carton lying down, pretending to sleep.

    Left edge x, bottom y. Crumbs on its cheek give it away.
    """
    w, h = int(130 * scale), int(85 * scale)
    d.rounded_rectangle([x, y - h, x + w, y], 12,
                        fill=(250, 250, 248), outline=(90, 90, 100), width=3)
    d.polygon([(x, y - h), (x + w // 2, y - h - int(30 * scale)),
               (x + w, y - h)], fill=(230, 60, 60), outline=(90, 30, 30))
    d.rectangle([x + 6, y - int(45 * scale), x + w - 6, y - int(19 * scale)],
                fill=(70, 140, 230))
    d.text((x + w // 2, y - int(32 * scale)), "MILK",
           font=load_font(int(20 * scale)), fill=(255, 255, 255), anchor="mm")
    draw_closed_eyes(d, x + int(48 * scale), y - int(62 * scale),
                     gap=int(44 * scale))
    # crumbs stuck to its cheek
    for cx, cy, cr in [(x + 42, y - 48, 4), (x + 86, y - 46, 3)]:
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(150, 100, 60))
    d.text((x + w + 8, y - h - int(12 * scale)), "z",
           font=load_font(int(26 * scale)), fill=(90, 90, 120))
    d.text((x + w + 24, y - h - int(34 * scale)), "z",
           font=load_font(int(20 * scale)), fill=(90, 90, 120))


def draw_fork_and_empty_plate(d, x, y, scale=1.0):
    """The empty plate where the cake slice was, fork laid beside it."""
    d.ellipse([x - int(60 * scale), y - int(20 * scale),
               x + int(60 * scale), y + int(20 * scale)],
              fill=(240, 240, 240), outline=(140, 140, 150), width=3)
    # fork: handle plus three tines
    d.line([x - int(30 * scale), y - int(8 * scale),
            x + int(28 * scale), y - int(52 * scale)],
           fill=(120, 120, 120), width=5)
    for t in (-8, 0, 8):
        d.line([x + int(28 * scale) + t, y - int(52 * scale),
                x + int(44 * scale) + t, y - int(70 * scale)],
               fill=(120, 120, 120), width=4)


def draw_crumb_trail(d, points):
    """Crumbs leading from the cake across the shelf to the milk."""
    for i, (cx, cy) in enumerate(points):
        radius = 7 - i
        d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                  fill=(150, 100, 60))


def render():
    img, d = draw_base()
    draw_clock(d, 880, 130)

    # top shelf: the witnesses. Pickles and a leftover box watch the cake,
    # an egg sleeps through the whole thing.
    draw_pickle_jar(d, 220, 325, scale=0.95)
    draw_leftover_box(d, 480, 325, scale=0.95, color=(120, 200, 120),
                      look=(12, 0))
    draw_egg(d, 700, 325, scale=0.9)

    # middle shelf: the crime scene. Cake centre, empty plate and fork
    # where the slice went, crumb trail to the milk lying down at right.
    draw_cake(d, 470, 585, scale=1.35)
    draw_fork_and_empty_plate(d, 700, 575, scale=1.0)
    # crumbs sit on the shelf surface, leading from the cake to the milk
    draw_crumb_trail(d, [(556, 592), (616, 594), (676, 596),
                         (736, 598), (792, 600)])
    draw_sleeping_milk(d, 800, 585, scale=1.0)

    # bottom shelf: quiet containers, none of them involved.
    draw_leftover_box(d, 350, 825, scale=0.9, color=(240, 190, 90),
                      face=False)
    draw_leftover_box(d, 680, 825, scale=0.9, color=(160, 220, 190),
                      face=False)
    return img


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, "entry.png")


def main():
    img = render()
    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, format="PNG")
    os.chmod(path, 0o644)
    size = os.path.getsize(path)
    if img.size != (WIDTH, HEIGHT):
        raise SystemExit("gate failed: image is not 1024x1024")
    if size > MAX_BYTES:
        raise SystemExit("gate failed: PNG is over 1 MiB")
    print("wrote %s (%dx%d, %d bytes)" % (path, WIDTH, HEIGHT, size))


if __name__ == "__main__":
    main()
