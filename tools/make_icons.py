#!/usr/bin/env python3
"""Draw the Task Monitor icon as GFX1 files for FdeFa.

The icon is FdeFa's Aero monitor (from Anokos's tools/fdefa_art.py, so it
matches the Computer icon) with a Windows 7 Task Manager screen: black,
a green grid and a green CPU graph. It writes

    icons/TaskMonitor<Size>.GFX    for sizes 16, 24, 32, 48, 64 and 96

File format: "GFX1", int32 LE width and height, then 0xAARRGGBB pixels
(straight alpha), row by row. The output is deterministic.

Usage:

    python tools/make_icons.py --anokos E:/Anokos            # write icons/
    python tools/make_icons.py --anokos ../Anokos --preview  # also icons/preview.png

Requires Python 3, numpy and Pillow, and an Anokos checkout (for
tools/fdefa_art.py).
"""

import argparse
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "icons")
SIZES = (16, 24, 32, 48, 64, 96)


def load_art(anokos):
    path = os.path.join(anokos, "tools", "fdefa_art.py")
    if not os.path.isfile(path):
        raise SystemExit(f"{path} not found: give --anokos the Anokos checkout")
    spec = importlib.util.spec_from_file_location("fdefa_art", path)
    art = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(art)
    return art


def make_icon(art):
    C, sd_rect, sd_poly, shape, vgrad, hgrad = (art.C, art.sd_rect, art.sd_poly, art.shape,
                                                 art.vgrad, art.hgrad)

    def graph_screen(c, sx0, sy0, sx1, sy1):
        """Black screen, green grid, a green CPU graph with a soft fill."""
        sw, sh = sx1 - sx0, sy1 - sy0
        scr = sd_rect(c, sx0, sy0, sx1, sy1, 0)
        c.fill(scr, vgrad(c, sy0, sy1, [(0, C('#0B1A0E')), (1, C('#000000'))]))
        if c.n >= 24:
            cells = 4 if c.n < 48 else 6
            gw = max(0.6, c.n / 64.0)
            for i in range(1, cells):
                x = sx0 + sw * i / cells
                y = sy0 + sh * i / cells
                c.fill(art.sd_seg(c, x, sy0, x, sy1, gw), C('#00A050', 0.55), clip=scr)
                c.fill(art.sd_seg(c, sx0, y, sx1, y, gw), C('#00A050', 0.55), clip=scr)
        ys = (0.70, 0.55, 0.62, 0.25, 0.45, 0.35, 0.58, 0.15, 0.40)
        pts = [(sx0 + sw * i / (len(ys) - 1), sy0 + sh * v) for i, v in enumerate(ys)]
        area = sd_poly(c, pts + [(sx1, sy1 + 1), (sx0, sy1 + 1)])
        c.fill(area, vgrad(c, sy0, sy1, [(0, C('#00FF40', 0.45)), (1, C('#00FF40', 0.08))]),
               clip=scr)
        lw = max(1.0, c.n / 20.0)
        c.fill(art.sd_lines(c, pts, lw), C('#6CFF6C'), clip=scr)

    def ic_taskmon(c):
        if c.n == 16:
            x0, y0, x1, y1 = 1.0, 1.0, 15.0, 15.0
        else:
            x0, y0, x1, y1 = c.q(0.0), c.q(0.04), c.q(1.0), c.q(0.98)
        w, h = x1 - x0, y1 - y0
        lw = c.lw
        cx = (x0 + x1) / 2.0
        sh = y0 + round(h * 0.76)
        br = max(1.0, round(w * 0.05))
        nk = max(1.0, round(w * 0.09))
        by0 = y1 - max(2, round(h * 0.12))
        neck = sd_poly(c, [(cx - nk, sh - 1), (cx + nk, sh - 1), (cx + nk * 1.4, by0 + 0.5),
                           (cx - nk * 1.4, by0 + 0.5)])
        metal = vgrad(c, sh, y1, [(0, C('#E9EDF1')), (0.5, C('#B7BFC8')), (1, C('#8C96A2'))])
        shape(c, neck, hgrad(c, cx - nk * 1.4, cx + nk * 1.4,
                             [(0, C('#9AA3AD')), (0.4, C('#E4E8EC')), (1, C('#8A939E'))]),
              line=C('#5E6772'))
        bw = max(nk * 2.6, round(w * 0.30))
        base = sd_rect(c, cx - bw, by0, cx + bw, y1, min(2.5, (y1 - by0) / 2.0))
        shape(c, base, metal, line=C('#5E6772'), hi=C('#FFFFFF', 0.7) if c.n >= 48 else None)
        bez = sd_rect(c, x0, y0, x1, sh, br)
        if c.n >= 32:
            art.shadow(c, bez, 0, lw, lw, 0.25)
        shape(c, bez, vgrad(c, y0, sh, [(0, C('#5C646E')), (0.5, C('#30363E')), (1, C('#1A1E23'))]),
              line=C('#0E1114'), hi=art.topfade(c, y0, sh, 0.55, 0.12, '#C8D0DA'))
        b = max(0, round(w * 0.07)) if c.n > 16 else 1
        sx0, sy0, sx1, sy1 = x0 + lw + b, y0 + lw + b, x1 - lw - b, sh - lw - b
        graph_screen(c, sx0, sy0, sx1, sy1)
        scr = sd_rect(c, sx0, sy0, sx1, sy1, 0)
        sw, sh2 = sx1 - sx0, sy1 - sy0
        hp = art.sd_halfplane(c, sx0 + sw * 0.62, sy0, sh2, sw * 0.62)
        c.fill(art.I(scr, hp), art.lin(c, sx0, sy0, sx0 + sw * 0.4, sy1,
                                       [(0, C('#FFFFFF', 0.22)), (1, C('#FFFFFF', 0.02))]))

    return ic_taskmon


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--anokos", default=os.path.join(os.path.dirname(HERE), "Anokos"),
                    help="the Anokos checkout (default: ../Anokos)")
    ap.add_argument("--out", default=OUT, help="where the .GFX files go (default: icons/)")
    ap.add_argument("--preview", action="store_true", help="also write preview.png there")
    a = ap.parse_args(argv)
    art = load_art(a.anokos)
    fn = make_icon(art)
    os.makedirs(a.out, exist_ok=True)
    imgs = []
    for n in SIZES:
        rgba = art.render_icon(fn, n)
        art.write_gfx(os.path.join(a.out, f"TaskMonitor{n}.GFX"), art.to_pixels(rgba))
        imgs.append(rgba)
    print(f"wrote {len(SIZES)} icons to {a.out}")
    if a.preview:
        import numpy as np
        from PIL import Image
        zoom = 3
        W = sum(i.shape[1] * zoom for i in imgs) + 10 * (len(imgs) + 1)
        H = max(i.shape[0] * zoom for i in imgs) + 20
        sheet = Image.new("RGBA", (W, H), (236, 240, 245, 255))
        x = 10
        for rgba in imgs:
            im = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype("uint8"), "RGBA")
            im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
            sheet.alpha_composite(im, (x, 10))
            x += im.width + 10
        path = os.path.join(a.out, "preview.png")
        sheet.save(path)
        print(f"preview: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
