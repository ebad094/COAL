"""Crisp supersampled vector-style icons rendered via Pillow for CustomTkinter."""
from __future__ import annotations

from functools import lru_cache
import customtkinter as ctk
from PIL import Image, ImageDraw


def _new_canvas(size: int, scale: int = 3) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
    px = size * scale
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), px


def _finalize(img: Image.Image, size: int) -> ctk.CTkImage:
    resized = img.resize((size, size), Image.Resampling.LANCZOS)
    return ctk.CTkImage(light_image=resized, dark_image=resized, size=(size, size))


@lru_cache(maxsize=64)
def get_brand_logo(size: int = 44) -> ctk.CTkImage:
    """Render a sleek fintech shield/vault emblem."""
    img, d, px = _new_canvas(size, scale=3)
    pad = int(px * 0.06)
    # Rounded square badge with electric blue & cyan accent
    d.rounded_rectangle(
        [pad, pad, px - pad, px - pad],
        radius=int(px * 0.24),
        fill="#2563EB",
    )
    # Inner subtle cyan accent bar & bank pillars
    m = px // 2
    s = int(px * 0.22)
    # Roof triangle
    d.polygon(
        [(m, int(px * 0.20)), (int(px * 0.22), int(px * 0.36)), (int(px * 0.78), int(px * 0.36))],
        fill="#F8FAFC",
    )
    # Pillars
    pillar_w = max(3, int(px * 0.07))
    for x_ratio in (0.30, 0.465, 0.63):
        x0 = int(px * x_ratio)
        d.rounded_rectangle(
            [x0, int(px * 0.41), x0 + pillar_w, int(px * 0.69)],
            radius=2,
            fill="#F8FAFC",
        )
    # Base bar in cyan
    d.rounded_rectangle(
        [int(px * 0.22), int(px * 0.73), int(px * 0.78), int(px * 0.81)],
        radius=int(px * 0.03),
        fill="#06B6D4",
    )
    return _finalize(img, size)


@lru_cache(maxsize=256)
def get_icon(name: str, color: str = "#F8FAFC", size: int = 18) -> ctk.CTkImage:
    """Render crisp geometric banking icons by name."""
    img, d, px = _new_canvas(size, scale=3)
    w = max(2, int(px * 0.10))

    if name == "dashboard":
        g = int(px * 0.14)
        mid = px // 2
        gap = max(3, int(px * 0.06))
        d.rounded_rectangle([g, g, mid - gap, mid - gap], radius=4, outline=color, width=w)
        d.rounded_rectangle([mid + gap, g, px - g, mid - gap], radius=4, outline=color, width=w)
        d.rounded_rectangle([g, mid + gap, mid - gap, px - g], radius=4, outline=color, width=w)
        d.rounded_rectangle([mid + gap, mid + gap, px - g, px - g], radius=4, fill=color)

    elif name == "users":
        # Head
        r = int(px * 0.15)
        cx = int(px * 0.42)
        cy = int(px * 0.33)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=w)
        # Shoulders
        d.arc(
            [int(px * 0.15), int(px * 0.54), int(px * 0.69), int(px * 0.96)],
            start=180,
            end=360,
            fill=color,
            width=w,
        )
        # Second silhouette
        r2 = int(px * 0.11)
        cx2 = int(px * 0.72)
        cy2 = int(px * 0.37)
        d.ellipse([cx2 - r2, cy2 - r2, cx2 + r2, cy2 + r2], outline=color, width=w)
        d.arc(
            [int(px * 0.56), int(px * 0.57), int(px * 0.90), int(px * 0.92)],
            start=210,
            end=355,
            fill=color,
            width=w,
        )

    elif name == "user_plus":
        r = int(px * 0.15)
        cx = int(px * 0.40)
        cy = int(px * 0.33)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=w)
        d.arc(
            [int(px * 0.14), int(px * 0.54), int(px * 0.66), int(px * 0.96)],
            start=180,
            end=360,
            fill=color,
            width=w,
        )
        # Plus sign
        px_c, py_c = int(px * 0.77), int(px * 0.46)
        arm = int(px * 0.13)
        d.line([px_c - arm, py_c, px_c + arm, py_c], fill=color, width=w)
        d.line([px_c, py_c - arm, px_c, py_c + arm], fill=color, width=w)

    elif name == "withdraw":
        # Circle + up-right arrow
        g = int(px * 0.14)
        d.rounded_rectangle([g, g, px - g, px - g], radius=int(px * 0.22), outline=color, width=w)
        d.line([int(px * 0.34), int(px * 0.66), int(px * 0.66), int(px * 0.34)], fill=color, width=w)
        d.line([int(px * 0.42), int(px * 0.34), int(px * 0.66), int(px * 0.34)], fill=color, width=w)
        d.line([int(px * 0.66), int(px * 0.34), int(px * 0.66), int(px * 0.58)], fill=color, width=w)

    elif name == "deposit":
        g = int(px * 0.14)
        d.rounded_rectangle([g, g, px - g, px - g], radius=int(px * 0.22), outline=color, width=w)
        d.line([int(px * 0.66), int(px * 0.34), int(px * 0.34), int(px * 0.66)], fill=color, width=w)
        d.line([int(px * 0.34), int(px * 0.42), int(px * 0.34), int(px * 0.66)], fill=color, width=w)
        d.line([int(px * 0.34), int(px * 0.66), int(px * 0.58), int(px * 0.66)], fill=color, width=w)

    elif name == "wallet":
        d.rounded_rectangle(
            [int(px * 0.12), int(px * 0.24), int(px * 0.88), int(px * 0.78)],
            radius=int(px * 0.12),
            outline=color,
            width=w,
        )
        d.line([int(px * 0.12), int(px * 0.42), int(px * 0.88), int(px * 0.42)], fill=color, width=w)
        d.rounded_rectangle(
            [int(px * 0.62), int(px * 0.52), int(px * 0.88), int(px * 0.66)],
            radius=4,
            fill=color,
        )

    elif name == "vault":
        g = int(px * 0.14)
        d.rounded_rectangle([g, g, px - g, px - g], radius=int(px * 0.14), outline=color, width=w)
        m = px // 2
        r = int(px * 0.17)
        d.ellipse([m - r, m - r, m + r, m + r], outline=color, width=w)
        d.ellipse([m - 4, m - 4, m + 4, m + 4], fill=color)

    elif name == "lock":
        d.rounded_rectangle(
            [int(px * 0.22), int(px * 0.44), int(px * 0.78), int(px * 0.86)],
            radius=int(px * 0.10),
            outline=color,
            width=w,
        )
        d.arc(
            [int(px * 0.31), int(px * 0.16), int(px * 0.69), int(px * 0.56)],
            start=180,
            end=360,
            fill=color,
            width=w,
        )
        d.ellipse([int(px * 0.45), int(px * 0.59), int(px * 0.55), int(px * 0.69)], fill=color)

    elif name == "history":
        g = int(px * 0.15)
        d.ellipse([g, g, px - g, px - g], outline=color, width=w)
        m = px // 2
        d.line([m, int(px * 0.30), m, m, int(px * 0.67), int(px * 0.62)], fill=color, width=w)

    elif name == "eye":
        d.arc([int(px * 0.10), int(px * 0.24), int(px * 0.90), int(px * 0.76)], start=190, end=350, fill=color, width=w)
        d.arc([int(px * 0.10), int(px * 0.24), int(px * 0.90), int(px * 0.76)], start=10, end=170, fill=color, width=w)
        r = int(px * 0.11)
        m = px // 2
        d.ellipse([m - r, m - r, m + r, m + r], fill=color)

    elif name == "eye_off":
        d.arc([int(px * 0.10), int(px * 0.24), int(px * 0.90), int(px * 0.76)], start=190, end=350, fill=color, width=w)
        d.arc([int(px * 0.10), int(px * 0.24), int(px * 0.90), int(px * 0.76)], start=10, end=170, fill=color, width=w)
        d.line([int(px * 0.20), int(px * 0.80), int(px * 0.80), int(px * 0.20)], fill=color, width=w)

    elif name == "logout":
        d.line([int(px * 0.46), int(px * 0.20), int(px * 0.20), int(px * 0.20), int(px * 0.20), int(px * 0.80), int(px * 0.46), int(px * 0.80)], fill=color, width=w)
        d.line([int(px * 0.42), int(px * 0.50), int(px * 0.82), int(px * 0.50)], fill=color, width=w)
        d.line([int(px * 0.66), int(px * 0.34), int(px * 0.82), int(px * 0.50), int(px * 0.66), int(px * 0.66)], fill=color, width=w)

    elif name == "check":
        g = int(px * 0.12)
        d.ellipse([g, g, px - g, px - g], outline=color, width=w)
        d.line([int(px * 0.30), int(px * 0.52), int(px * 0.45), int(px * 0.67), int(px * 0.72), int(px * 0.36)], fill=color, width=w)

    elif name == "alert":
        g = int(px * 0.12)
        d.ellipse([g, g, px - g, px - g], outline=color, width=w)
        m = px // 2
        d.line([m, int(px * 0.30), m, int(px * 0.55)], fill=color, width=w)
        d.ellipse([m - 3, int(px * 0.65), m + 3, int(px * 0.71)], fill=color)

    elif name == "refresh":
        g = int(px * 0.18)
        d.arc([g, g, px - g, px - g], start=40, end=320, fill=color, width=w)
        d.polygon([(int(px * 0.74), int(px * 0.22)), (int(px * 0.86), int(px * 0.38)), (int(px * 0.64), int(px * 0.38))], fill=color)

    elif name == "search":
        r = int(px * 0.24)
        cx, cy = int(px * 0.44), int(px * 0.44)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=w)
        d.line([int(px * 0.62), int(px * 0.62), int(px * 0.84), int(px * 0.84)], fill=color, width=w)

    else:
        g = int(px * 0.20)
        d.ellipse([g, g, px - g, px - g], outline=color, width=w)

    return _finalize(img, size)
