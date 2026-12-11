"""One Image: The Fridge at 3 A.M. - make.fun entry program.

Pure standard library Python only. Writes a single 1024x1024 PNG to
entry.png: the inside of a fridge at 3 a.m., where the food is living
its secret night life.

The scene, in one frame and one joke: the cake sits centre stage with a
whole slice missing, posing innocent under the fridge bulb, while a trail
of crumbs leads across the shelf to the milk carton, which is lying down
pretending to sleep, crumbs still on its cheek, with little "z"s floating
above it. The empty plate and fork beside the cake show where the slice
went. Up on the top shelf the pickles and a leftover box watch the
whole thing, and an egg sleeps through it. A small clock on the wall
reads 3:00.

The drawing uses a hand built pixel buffer and rasterizer plus a hand
built PNG encoder. It is fully deterministic: no network, no clock or
date reads, no randomness, so every run produces the exact same bytes.
The output goes to $MAKEFUN_OUTPUT_DIR/entry.png when that variable is
set, otherwise to /output/entry.png.

Gate check, done here before writing: the image is a whole PNG,
1024x1024 pixels, and under 1 MiB.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
MAX_BYTES = 1048576

# Pixel buffer: one bytearray, RGB, row major.
BUF = bytearray(WIDTH * HEIGHT * 3)


def _row_bytes(color, width):
    return bytes(color) * width


def fill_background(color):
    row = _row_bytes(color, WIDTH)
    for y in range(HEIGHT):
        start = y * WIDTH * 3
        BUF[start:start + WIDTH * 3] = row


def set_px(x, y, color, alpha=255):
    if x < 0 or x >= WIDTH or y < 0 or y >= HEIGHT:
        return
    idx = (y * WIDTH + x) * 3
    if alpha >= 255:
        BUF[idx] = color[0]
        BUF[idx + 1] = color[1]
        BUF[idx + 2] = color[2]
    elif alpha > 0:
        inv = 255 - alpha
        BUF[idx] = (color[0] * alpha + BUF[idx] * inv) // 255
        BUF[idx + 1] = (color[1] * alpha + BUF[idx + 1] * inv) // 255
        BUF[idx + 2] = (color[2] * alpha + BUF[idx + 2] * inv) // 255


def fill_rect(x0, y0, x1, y1, color, alpha=255):
    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(WIDTH - 1, int(x1))
    y1 = min(HEIGHT - 1, int(y1))
    if x1 < x0 or y1 < y0:
        return
    width = x1 - x0 + 1
    if alpha >= 255:
        row = _row_bytes(color, width)
        for y in range(y0, y1 + 1):
            start = (y * WIDTH + x0) * 3
            BUF[start:start + width * 3] = row
    else:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                set_px(x, y, color, alpha)


def fill_span(y, x0, x1, color, alpha=255):
    if y < 0 or y >= HEIGHT:
        return
    x0 = max(0, int(x0))
    x1 = min(WIDTH - 1, int(x1))
    if x1 < x0:
        return
    width = x1 - x0 + 1
    if alpha >= 255:
        start = (y * WIDTH + x0) * 3
        BUF[start:start + width * 3] = _row_bytes(color, width)
    else:
        for x in range(x0, x1 + 1):
            set_px(x, y, color, alpha)


def fill_ellipse(x0, y0, x1, y1, color, alpha=255):
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = (x1 - x0) / 2.0
    ry = (y1 - y0) / 2.0
    if rx <= 0 or ry <= 0:
        return
    for y in range(max(0, int(y0)), min(HEIGHT - 1, int(y1)) + 1):
        dy = (y - cy) / ry
        if dy < -1.0 or dy > 1.0:
            continue
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        fill_span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)),
                  color, alpha)


def ellipse_outline(x0, y0, x1, y1, color, width=3):
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = (x1 - x0) / 2.0
    ry = (y1 - y0) / 2.0
    if rx <= 0 or ry <= 0:
        return
    irx = max(0.0, rx - width)
    iry = max(0.0, ry - width)
    for y in range(max(0, int(y0)), min(HEIGHT - 1, int(y1)) + 1):
        dy = (y - cy) / ry
        if dy < -1.0 or dy > 1.0:
            continue
        outer = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        if irx > 0 and iry > 0:
            idy = (y - cy) / iry
            if -1.0 <= idy <= 1.0:
                inner = int(irx * math.sqrt(max(0.0, 1.0 - idy * idy)))
            else:
                inner = -1
        else:
            inner = -1
        if inner < 0:
            fill_span(y, int(math.ceil(cx - outer)),
                      int(math.floor(cx + outer)), color)
        else:
            fill_span(y, int(math.ceil(cx - outer)),
                      int(math.floor(cx - inner - 1)), color)
            fill_span(y, int(math.ceil(cx + inner + 1)),
                      int(math.floor(cx + outer)), color)


def fill_rounded_rect(x0, y0, x1, y1, radius, color, alpha=255):
    radius = max(0, min(int(radius), (int(x1) - int(x0)) // 2,
                        (int(y1) - int(y0)) // 2))
    for y in range(max(0, int(y0)), min(HEIGHT - 1, int(y1)) + 1):
        left = int(x0)
        right = int(x1)
        if radius > 0:
            if y < int(y0) + radius:
                cy = int(y0) + radius
                dy = y - cy
                dx = int(math.sqrt(max(0, radius * radius - dy * dy)))
                left = int(x0) + radius - dx
                right = int(x1) - radius + dx
            elif y > int(y1) - radius:
                cy = int(y1) - radius
                dy = y - cy
                dx = int(math.sqrt(max(0, radius * radius - dy * dy)))
                left = int(x0) + radius - dx
                right = int(x1) - radius + dx
        fill_span(y, left, right, color, alpha)


def rounded_rect_outline(x0, y0, x1, y1, radius, fill, outline, width=3):
    fill_rounded_rect(x0, y0, x1, y1, radius, outline)
    fill_rounded_rect(x0 + width, y0 + width, x1 - width, y1 - width,
                      max(0, radius - width), fill)


def rect_outline(x0, y0, x1, y1, fill, outline, width=3):
    fill_rect(x0, y0, x1, y1, outline)
    fill_rect(x0 + width, y0 + width, x1 - width, y1 - width, fill)


def fill_polygon(points, color, alpha=255):
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y_min = max(0, int(min(ys)))
    y_max = min(HEIGHT - 1, int(max(ys)))
    n = len(points)
    for y in range(y_min, y_max + 1):
        xs = []
        for i in range(n):
            x_a, y_a = points[i]
            x_b, y_b = points[(i + 1) % n]
            if (y_a <= y < y_b) or (y_b <= y < y_a):
                t = (y - y_a) / float(y_b - y_a)
                xs.append(x_a + t * (x_b - x_a))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])),
                      color, alpha)


def polygon_outline(points, color, width=3):
    n = len(points)
    for i in range(n):
        x_a, y_a = points[i]
        x_b, y_b = points[(i + 1) % n]
        draw_line(x_a, y_a, x_b, y_b, width, color)


def draw_disc(cx, cy, radius, color):
    fill_ellipse(int(cx - radius), int(cy - radius),
                 int(cx + radius), int(cy + radius), color)


def draw_line(x0, y0, x1, y1, width, color):
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy)) * 2) + 1
    radius = max(1, width // 2)
    for i in range(steps + 1):
        t = i / float(steps)
        draw_disc(x0 + dx * t, y0 + dy * t, radius, color)


def draw_arc(cx, cy, rx, ry, start_deg, end_deg, color, width=3):
    prev = None
    steps = max(8, int((end_deg - start_deg) / 3.0))
    for i in range(steps + 1):
        deg = start_deg + (end_deg - start_deg) * i / float(steps)
        rad = math.radians(deg)
        px = cx + rx * math.cos(rad)
        py = cy + ry * math.sin(rad)
        if prev is not None:
            draw_line(prev[0], prev[1], px, py, width, color)
        prev = (px, py)


# 5x7 bitmap font, only the characters this scene uses.
FONT = {
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "z": ["00000", "00000", "11111", "00010", "00100", "01000", "11111"],
}


def draw_text(text, x, y, size, color, anchor="la"):
    scale = max(1, int(round(size / 7.0)))
    char_w = 5 * scale
    gap = scale
    total_w = len(text) * char_w + (len(text) - 1) * gap
    total_h = 7 * scale
    if anchor == "mm":
        x = int(x - total_w / 2)
        y = int(y - total_h / 2)
    for ci, ch in enumerate(text):
        glyph = FONT.get(ch)
        if glyph is None:
            continue
        ox = int(x) + ci * (char_w + gap)
        oy = int(y)
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    fill_rect(ox + col_i * scale, oy + row_i * scale,
                              ox + col_i * scale + scale - 1,
                              oy + row_i * scale + scale - 1, color)


def draw_base():
    fill_background((8, 10, 22))
    rounded_rect_outline(28, 28, 996, 996, 26, (52, 58, 74),
                         (150, 160, 190), 6)
    fill_rounded_rect(58, 58, 966, 966, 18, (196, 216, 232))
    for radius, alpha in [(420, 26), (330, 42), (240, 60), (150, 90)]:
        fill_ellipse(512 - radius, 100 - radius, 512 + radius, 100 + radius,
                     (255, 244, 190), alpha)
    fill_ellipse(482, 62, 542, 122, (255, 250, 210))
    ellipse_outline(482, 62, 542, 122, (220, 190, 90), 4)
    fill_rect(496, 118, 528, 140, (120, 120, 120))
    for y in (330, 590, 830):
        fill_rect(58, y, 966, y + 16, (150, 168, 190))
        fill_rect(58, y + 16, 966, y + 20, (110, 125, 150))
    rounded_rect_outline(90, 866, 934, 950, 12, (168, 190, 208),
                         (120, 135, 160), 3)


def draw_clock(x, y, radius=34):
    fill_ellipse(x - radius, y - radius, x + radius, y + radius,
                 (250, 250, 240))
    ellipse_outline(x - radius, y - radius, x + radius, y + radius,
                    (40, 40, 50), 4)
    draw_line(x, y, x + radius - 8, y, 5, (40, 40, 50))
    draw_line(x, y, x, y - radius + 8, 5, (40, 40, 50))
    fill_ellipse(x - 4, y - 4, x + 4, y + 4, (40, 40, 50))


def draw_eyes(x, y, size=9, gap=26, look=(0, 0)):
    for dx in (-gap // 2, gap // 2):
        fill_ellipse(x + dx - size, y - size, x + dx + size, y + size,
                     (255, 255, 255))
        ellipse_outline(x + dx - size, y - size, x + dx + size, y + size,
                        (30, 30, 30), 2)
        fill_ellipse(x + dx - 4 + look[0], y - 4 + look[1],
                     x + dx + 4 + look[0], y + 4 + look[1], (20, 20, 20))


def draw_smile(x, y, width=26):
    draw_arc(x, y + 3, width // 2, 11, 15, 165, (30, 30, 30), 3)


def draw_closed_eyes(x, y, gap=26):
    for dx in (-gap // 2, gap // 2):
        draw_arc(x + dx, y, 9, 6, 180, 360, (30, 30, 30), 3)


def draw_leftover_box(x, y, scale=1.0, color=(120, 200, 120),
                      face=True, look=(0, 0)):
    w, h = int(130 * scale), int(90 * scale)
    x0, y0 = x - w // 2, y - h
    rounded_rect_outline(x0, y0 + int(18 * scale), x0 + w, y0 + h, 10,
                         color, (60, 60, 60), 3)
    rounded_rect_outline(x0 - 6, y0, x0 + w + 6, y0 + int(26 * scale), 8,
                         (240, 240, 240), (60, 60, 60), 3)
    if face:
        draw_eyes(x, y0 + int(58 * scale), size=int(8 * scale),
                  gap=int(32 * scale), look=look)
        draw_smile(x, y0 + int(70 * scale), width=int(22 * scale))


def draw_pickle_jar(x, y, scale=1.0):
    w, h = int(110 * scale), int(150 * scale)
    x0, y0 = x - w // 2, y - h
    # glass body: outline shell first, then the translucent green
    # fill inset by the outline width so the frame stays visible
    fill_rounded_rect(x0, y0 + int(18 * scale), x0 + w, y0 + h, 14,
                      (90, 110, 80))
    fill_rounded_rect(x0 + 3, y0 + int(18 * scale) + 3, x0 + w - 3,
                      y0 + h - 3, 11, (190, 230, 170), 200)
    rect_outline(x0 - 4, y0, x0 + w + 4, y0 + int(22 * scale),
                 (200, 160, 60), (90, 70, 30), 3)
    for i, dx in enumerate((-30, 0, 30)):
        fill_ellipse(x + int(dx * scale) - 16,
                     y0 + int(60 * scale) + i * 6,
                     x + int(dx * scale) + 16,
                     y0 + int(120 * scale) + i * 6, (90, 160, 70))
        ellipse_outline(x + int(dx * scale) - 16,
                        y0 + int(60 * scale) + i * 6,
                        x + int(dx * scale) + 16,
                        y0 + int(120 * scale) + i * 6, (50, 110, 40), 2)
    draw_eyes(x, y0 + int(52 * scale), size=int(8 * scale),
              gap=int(32 * scale))
    draw_smile(x, y0 + int(64 * scale), width=int(22 * scale))


def draw_egg(x, y, scale=1.0):
    w, h = int(70 * scale), int(90 * scale)
    x0, y0 = x - w // 2, y - h
    fill_ellipse(x0, y0, x0 + w, y0 + h, (252, 244, 225))
    ellipse_outline(x0, y0, x0 + w, y0 + h, (180, 160, 130), 3)
    draw_closed_eyes(x, y0 + int(44 * scale), gap=int(26 * scale))
    draw_text("z", x + 26, y0 + int(20 * scale), int(26 * scale),
              (90, 90, 120))
    draw_text("z", x + 38, y0 + int(2 * scale), int(20 * scale),
              (90, 90, 120))


def draw_cake(x, y, scale=1.0):
    w, h = int(190 * scale), int(110 * scale)
    x0, y0 = x - w // 2, y - h
    fill_ellipse(x - int(125 * scale), y - int(8 * scale),
                 x + int(125 * scale), y + int(14 * scale),
                 (240, 240, 240))
    ellipse_outline(x - int(125 * scale), y - int(8 * scale),
                    x + int(125 * scale), y + int(14 * scale),
                    (140, 140, 150), 3)
    rounded_rect_outline(x0, y0 + int(18 * scale), x0 + w, y0 + h, 10,
                         (250, 225, 200), (150, 110, 80), 3)
    rounded_rect_outline(x0, y0, x0 + w, y0 + int(34 * scale), 10,
                         (255, 150, 190), (180, 90, 130), 3)
    for dx in (-70, -30, 10, 50, 80):
        fill_ellipse(x + int(dx * scale) - 8, y0 + int(26 * scale),
                     x + int(dx * scale) + 8, y0 + int(48 * scale),
                     (255, 150, 190))
    fill_ellipse(x - int(12 * scale), y0 - int(12 * scale),
                 x + int(12 * scale), y0 + int(10 * scale), (220, 30, 40))
    cut_x = x + int(24 * scale)
    fill_polygon([(cut_x, y0 + int(18 * scale)),
                  (x0 + w, y0 + int(18 * scale)),
                  (x0 + w, y0 + h), (cut_x, y0 + h)],
                 (232, 205, 175))
    polygon_outline([(cut_x, y0 + int(18 * scale)),
                     (x0 + w, y0 + int(18 * scale)),
                     (x0 + w, y0 + h), (cut_x, y0 + h)],
                    (150, 110, 80), 3)
    draw_line(cut_x, y0 + int(18 * scale), cut_x, y0 + h, 3, (150, 110, 80))
    for cx, cy, cr in [(cut_x + 6, y0 + h - 6, 4),
                       (cut_x + 16, y0 + h - 2, 3)]:
        fill_ellipse(cx - cr, cy - cr, cx + cr, cy + cr, (150, 100, 60))
    draw_eyes(x - int(24 * scale), y0 + int(68 * scale),
              size=int(8 * scale), gap=int(30 * scale), look=(5, 0))
    draw_smile(x - int(24 * scale), y0 + int(80 * scale),
               width=int(22 * scale))


def draw_sleeping_milk(x, y, scale=1.0):
    w, h = int(130 * scale), int(85 * scale)
    rounded_rect_outline(x, y - h, x + w, y, 12, (250, 250, 248),
                         (90, 90, 100), 3)
    fill_polygon([(x, y - h), (x + w // 2, y - h - int(30 * scale)),
                  (x + w, y - h)], (230, 60, 60))
    polygon_outline([(x, y - h), (x + w // 2, y - h - int(30 * scale)),
                     (x + w, y - h)], (90, 30, 30), 3)
    fill_rect(x + 6, y - int(45 * scale), x + w - 6, y - int(19 * scale),
              (70, 140, 230))
    draw_text("MILK", x + w // 2, y - int(32 * scale), int(20 * scale),
              (255, 255, 255), anchor="mm")
    draw_closed_eyes(x + int(48 * scale), y - int(62 * scale),
                     gap=int(44 * scale))
    for cx, cy, cr in [(x + 42, y - 48, 4), (x + 86, y - 46, 3)]:
        fill_ellipse(cx - cr, cy - cr, cx + cr, cy + cr, (150, 100, 60))
    draw_text("z", x + w + 8, y - h - int(12 * scale), int(26 * scale),
              (90, 90, 120))
    draw_text("z", x + w + 24, y - h - int(34 * scale), int(20 * scale),
              (90, 90, 120))


def draw_fork_and_empty_plate(x, y, scale=1.0):
    fill_ellipse(x - int(60 * scale), y - int(20 * scale),
                 x + int(60 * scale), y + int(20 * scale),
                 (240, 240, 240))
    ellipse_outline(x - int(60 * scale), y - int(20 * scale),
                    x + int(60 * scale), y + int(20 * scale),
                    (140, 140, 150), 3)
    draw_line(x - int(30 * scale), y - int(8 * scale),
              x + int(28 * scale), y - int(52 * scale), 5, (120, 120, 120))
    for t in (-8, 0, 8):
        draw_line(x + int(28 * scale) + t, y - int(52 * scale),
                  x + int(44 * scale) + t, y - int(70 * scale), 4,
                  (120, 120, 120))


def draw_crumb_trail(points):
    for i, (cx, cy) in enumerate(points):
        radius = 7 - i
        fill_ellipse(cx - radius, cy - radius, cx + radius, cy + radius,
                     (150, 100, 60))


def render():
    draw_base()
    draw_clock(880, 130)
    draw_pickle_jar(220, 325, scale=0.95)
    draw_leftover_box(480, 325, scale=0.95, color=(120, 200, 120),
                      look=(12, 0))
    draw_egg(700, 325, scale=0.9)
    draw_cake(470, 585, scale=1.35)
    draw_fork_and_empty_plate(700, 575, scale=1.0)
    draw_crumb_trail([(556, 592), (616, 594), (676, 596),
                      (736, 598), (792, 600)])
    draw_sleeping_milk(800, 585, scale=1.0)
    draw_leftover_box(350, 825, scale=0.9, color=(240, 190, 90),
                      face=False)
    draw_leftover_box(680, 825, scale=0.9, color=(160, 220, 190),
                      face=False)


def png_bytes():
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)
        start = y * WIDTH * 3
        raw += BUF[start:start + WIDTH * 3]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, "entry.png")


def main():
    render()
    data = png_bytes()
    path = output_path()
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise SystemExit("gate failed: PNG is over 1 MiB")
    print("wrote %s (%dx%d, %d bytes)" % (path, WIDTH, HEIGHT, size))


if __name__ == "__main__":
    main()
