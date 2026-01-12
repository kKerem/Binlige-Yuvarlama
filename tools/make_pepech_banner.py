#!/usr/bin/env python3
"""
Create a 2048x1080 banner using a portrait source image (products),
by generating a blurred background fill and placing a sharper foreground
crop on top.

Usage:
  python tools/make_pepech_banner.py --input input.png --output pepech_2048x1080.png

Optional:
  --size 2048x1080
  --crop 0.00,0.18,1.00,0.98   (relative crop for foreground: l,t,r,b in 0..1)
  --fg-scale 0.96             (foreground height relative to output height)
  --blur 36                   (background blur radius)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageEnhance, ImageFilter, ImageOps


@dataclass(frozen=True)
class BoxF:
    left: float
    top: float
    right: float
    bottom: float

    @staticmethod
    def parse(s: str) -> "BoxF":
        parts = [p.strip() for p in s.split(",")]
        if len(parts) != 4:
            raise ValueError("crop must be 'l,t,r,b' (4 comma-separated floats)")
        l, t, r, b = (float(p) for p in parts)
        for v in (l, t, r, b):
            if not (0.0 <= v <= 1.0):
                raise ValueError("crop values must be in range 0..1")
        if r <= l or b <= t:
            raise ValueError("invalid crop box: right/bottom must be greater than left/top")
        return BoxF(l, t, r, b)

    def to_pixels(self, w: int, h: int) -> Tuple[int, int, int, int]:
        return (
            int(round(self.left * w)),
            int(round(self.top * h)),
            int(round(self.right * w)),
            int(round(self.bottom * h)),
        )


def parse_size(s: str) -> Tuple[int, int]:
    if "x" not in s:
        raise ValueError("size must look like 2048x1080")
    w_s, h_s = s.lower().split("x", 1)
    w, h = int(w_s), int(h_s)
    if w <= 0 or h <= 0:
        raise ValueError("size must be positive")
    return w, h


def resize_cover(img: Image.Image, out_w: int, out_h: int) -> Image.Image:
    # PIL >= 9: ImageOps.fit uses centering
    return ImageOps.fit(img, (out_w, out_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def resize_contain(img: Image.Image, out_w: int, out_h: int) -> Image.Image:
    img = img.copy()
    img.thumbnail((out_w, out_h), resample=Image.Resampling.LANCZOS)
    return img


def soft_rect_mask(w: int, h: int, feather: int = 48, radius: int = 24) -> Image.Image:
    """
    Creates an alpha mask with rounded corners and feathered edges.
    """
    mask = Image.new("L", (w, h), 0)
    # Rounded rectangle (simple approach via ImageDraw is fine, but keep deps minimal)
    # We'll approximate by drawing a white rect and blurring.
    inner = Image.new("L", (w, h), 0)
    inner.paste(255, (radius, radius, w - radius, h - radius))
    inner = inner.filter(ImageFilter.GaussianBlur(radius=max(1, radius)))
    inner = ImageOps.autocontrast(inner)
    if feather > 0:
        inner = inner.filter(ImageFilter.GaussianBlur(radius=feather))
        inner = ImageOps.autocontrast(inner)
    mask.paste(inner)
    return mask


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="Path to the source image (portrait).")
    ap.add_argument("--output", required=True, help="Path to write the banner image.")
    ap.add_argument("--size", default="2048x1080", help="Output size, e.g. 2048x1080.")
    ap.add_argument(
        "--crop",
        default="0.00,0.18,1.00,0.98",
        help="Foreground crop box (relative): l,t,r,b in 0..1.",
    )
    ap.add_argument("--fg-scale", type=float, default=0.96, help="Foreground height as fraction of output height.")
    ap.add_argument("--blur", type=float, default=36.0, help="Background blur radius.")
    ap.add_argument("--bg-dim", type=float, default=0.92, help="Background brightness multiplier.")
    ap.add_argument("--bg-sat", type=float, default=0.95, help="Background saturation multiplier.")
    args = ap.parse_args()

    in_path = Path(args.input)
    out_path = Path(args.output)
    out_w, out_h = parse_size(args.size)
    crop = BoxF.parse(args.crop)

    src = Image.open(in_path).convert("RGB")

    # Background: cover + blur + slight dim/sat down.
    bg = resize_cover(src, out_w, out_h)
    if args.blur > 0:
        bg = bg.filter(ImageFilter.GaussianBlur(radius=args.blur))
    if args.bg_sat != 1.0:
        bg = ImageEnhance.Color(bg).enhance(args.bg_sat)
    if args.bg_dim != 1.0:
        bg = ImageEnhance.Brightness(bg).enhance(args.bg_dim)

    # Foreground: crop to emphasize products, then contain to target height.
    w, h = src.size
    crop_px = crop.to_pixels(w, h)
    fg = src.crop(crop_px)
    fg_target_h = int(round(out_h * max(0.1, min(1.0, args.fg_scale))))
    fg = resize_contain(fg, out_w, fg_target_h)

    # Composite.
    canvas = bg.convert("RGBA")

    # Drop shadow (simple blur of alpha mask).
    fg_rgba = fg.convert("RGBA")
    shadow = Image.new("RGBA", fg_rgba.size, (0, 0, 0, 0))
    shadow_alpha = soft_rect_mask(fg_rgba.size[0], fg_rgba.size[1], feather=36, radius=18)
    shadow.putalpha(shadow_alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=16))
    shadow = ImageEnhance.Brightness(shadow).enhance(0.35)

    x = (out_w - fg_rgba.size[0]) // 2
    y = (out_h - fg_rgba.size[1]) // 2
    canvas.alpha_composite(shadow, (x, y + 10))

    # Foreground with very light edge feather to avoid harsh rectangle.
    fg_alpha = soft_rect_mask(fg_rgba.size[0], fg_rgba.size[1], feather=18, radius=14)
    fg_rgba.putalpha(fg_alpha)
    canvas.alpha_composite(fg_rgba, (x, y))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, format="PNG", optimize=True)
    print(f"Wrote: {out_path} ({out_w}x{out_h})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

