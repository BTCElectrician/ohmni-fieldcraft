"""Drawing helpers. Plain SVG, no libraries, one look for every picture.

Navy for structure and text, one blue accent for the thing being shown, red
only for a failure or a hazard, green only for a pass. Every figure gets a
title, a one-line subtitle, and room for a short caption at the bottom.
"""
from __future__ import annotations

import math
from xml.sax.saxutils import escape, quoteattr

INK = "#16283c"
ACCENT = "#1570EF"
ACCENT_TINT = "#EFF4FF"
SECONDARY = "#5b6d7f"
MUTED = "#97a3b0"
BORDER = "#d9e0e7"
BG = "#f7f9fc"
WHITE = "#ffffff"
RISK = "#b42318"
RISK_TINT = "#fef3f2"
OK = "#067647"
OK_TINT = "#ecfdf3"
COPPER = "#b5651d"
STEEL = "#8a97a5"
PHASES = ["#1f2937", "#b42318", "#1570EF", "#97a3b0", "#067647"]  # A black, B red, C blue, N grey, G green
FONT = "'Avenir Next','Helvetica Neue',Helvetica,Arial,sans-serif"


class Canvas:
    """A drawing surface in pixels. (0,0) is top left."""

    def __init__(self, width=900, height=560, title="", subtitle=""):
        self.w, self.h = width, height
        self.items: list[str] = []
        self.title, self.subtitle = title, subtitle
        self.caption_text = ""
        self.top = 76 if title else 16      # first y available to the drawing
        self.bottom = height - 44           # last y available to the drawing

    # ---- primitives
    def add(self, raw: str):
        self.items.append(raw)

    def rect(self, x, y, w, h, fill=WHITE, stroke=INK, sw=1.5, rx=0, dash="", opacity=1.0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"{d}/>')

    def circle(self, cx, cy, r, fill=WHITE, stroke=INK, sw=1.5, opacity=1.0):
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="{sw}" opacity="{opacity}"/>')

    def line(self, x1, y1, x2, y2, stroke=INK, sw=1.5, dash="", cap="round"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" '
                 f'stroke-width="{sw}" stroke-linecap="{cap}"{d}/>')

    def polyline(self, pts, stroke=INK, sw=2, fill="none", dash="", join="round"):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<polyline points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                 f'stroke-linejoin="{join}" stroke-linecap="round"{d}/>')

    def polygon(self, pts, fill=ACCENT_TINT, stroke=INK, sw=1.5, opacity=1.0):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.add(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"/>')

    def path(self, d, stroke=INK, sw=2, fill="none"):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" '
                 f'stroke-linejoin="round"/>')

    def text(self, x, y, s, size=14, fill=INK, anchor="start", weight="400", rotate=None, italic=False):
        tr = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate is not None else ""
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}" font-weight="{weight}"{st}{tr}>{escape(str(s))}</text>')

    # ---- composed pieces
    def arrow(self, x1, y1, x2, y2, stroke=INK, sw=1.5, head=8):
        self.line(x1, y1, x2, y2, stroke, sw)
        a = math.atan2(y2 - y1, x2 - x1)
        for da in (2.6, -2.6):
            self.line(x2, y2, x2 + head * math.cos(a + da), y2 + head * math.sin(a + da), stroke, sw)

    def dim(self, x1, y1, x2, y2, label, offset=22, color=SECONDARY, size=13):
        """A dimension line between two points, drawn `offset` px to the side."""
        a = math.atan2(y2 - y1, x2 - x1)
        nx, ny = -math.sin(a), math.cos(a)
        ax, ay, bx, by = x1 + nx * offset, y1 + ny * offset, x2 + nx * offset, y2 + ny * offset
        self.line(x1, y1, ax + nx * 5, ay + ny * 5, color, 1)
        self.line(x2, y2, bx + nx * 5, by + ny * 5, color, 1)
        self.arrow((ax + bx) / 2, (ay + by) / 2, ax, ay, color, 1.2, 7)
        self.arrow((ax + bx) / 2, (ay + by) / 2, bx, by, color, 1.2, 7)
        mx, my = (ax + bx) / 2 + nx * 14, (ay + by) / 2 + ny * 14
        deg = math.degrees(a)
        if deg > 90 or deg < -90:
            deg += 180
        self.text(mx, my + 4, label, size, color, "middle", "600", rotate=round(deg, 1) if abs(deg) > 1 else None)

    def tag(self, x, y, label, fill=ACCENT_TINT, stroke=ACCENT, color=INK, size=13, pad=8, anchor="middle"):
        """A small rounded label. Returns its width."""
        w = len(str(label)) * size * 0.56 + pad * 2
        x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
        self.rect(x0, y - size - 2, w, size + 12, fill, stroke, 1, rx=5)
        self.text(x0 + w / 2, y + 3, label, size, color, "middle", "600")
        return w

    def bar(self, x, y, w, h, frac, fill=ACCENT, limit_frac=None, label=""):
        """A horizontal bar filled to `frac` (0..1+), with an optional limit mark."""
        self.rect(x, y, w, h, BG, BORDER, 1, rx=4)
        over = limit_frac is not None and frac > limit_frac + 1e-9
        self.rect(x, y, max(0.0, min(frac, 1.0)) * w, h, RISK if over else fill, "none", 0, rx=4)
        if limit_frac is not None:
            lx = x + min(limit_frac, 1.0) * w
            self.line(lx, y - 6, lx, y + h + 6, INK, 2)
        if label:
            self.text(x + w + 10, y + h / 2 + 5, label, 13, RISK if over else INK, "start", "600")

    def legend(self, x, y, entries, size=12, gap=20):
        """entries: list of (color, text)."""
        for i, (color, label) in enumerate(entries):
            self.rect(x, y + i * gap - 10, 12, 12, color, "none", 0, rx=2)
            self.text(x + 18, y + i * gap, label, size, SECONDARY)

    def verdict(self, x, y, passed: bool, text: str, size=14):
        self.tag(x, y, ("PASS  " if passed else "FAIL  ") + text, OK_TINT if passed else RISK_TINT,
                 OK if passed else RISK, OK if passed else RISK, size, anchor="start")

    def caption(self, s: str):
        self.caption_text = s

    # ---- output
    def render(self) -> str:
        head = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}" style="max-width:100%;height:auto" role="img" aria-label={quoteattr(self.title)}>',
                f'<title>{escape(self.title)}</title>',
                f'<desc>{escape(" ".join(filter(None, [self.subtitle, self.caption_text])))}</desc>',
                f'<rect width="{self.w}" height="{self.h}" fill="{WHITE}"/>']
        if self.title:
            head.append(f'<rect x="0" y="0" width="{self.w}" height="6" fill="{INK}"/>')
            head.append(f'<text x="28" y="38" font-family="{FONT}" font-size="21" font-weight="700" '
                        f'fill="{INK}">{escape(self.title)}</text>')
            if self.subtitle:
                head.append(f'<text x="28" y="60" font-family="{FONT}" font-size="13.5" fill="{SECONDARY}">'
                            f'{escape(self.subtitle)}</text>')
        tail = []
        if self.caption_text:
            tail.append(f'<line x1="28" y1="{self.h - 34}" x2="{self.w - 28}" y2="{self.h - 34}" stroke="{BORDER}" '
                        f'stroke-width="1"/>')
            tail.append(f'<text x="28" y="{self.h - 14}" font-family="{FONT}" font-size="12.5" fill="{SECONDARY}">'
                        f'{escape(self.caption_text)}</text>')
        tail.append(f'<text x="{self.w - 28}" y="30" font-family="{FONT}" font-size="11" fill="{SECONDARY}" '
                    f'text-anchor="end">Ohmni field study. Not a stamped design.</text>')
        return "\n".join(head + self.items + tail + ["</svg>"])


def scale_to_fit(real_w: float, real_h: float, box_w: float, box_h: float) -> float:
    """Pixels per real unit so a real_w by real_h thing fits inside the box."""
    if real_w <= 0 or real_h <= 0:
        return 1.0
    return min(box_w / real_w, box_h / real_h)


def pack_circles(radii: list, container_r: float, tries: int = 4000, all_or_none: bool = False) -> list:
    """Place circles of the given radii inside a circle of radius container_r.

    Returns a list of (x, y, r) with (0,0) at the container center, or as many
    as it could place. Good enough for a picture of wires in a pipe. It is a
    drawing aid, not a proof that the wires fit. `all_or_none` stops at the first
    circle it cannot place, for a caller that only asks whether all of them went in.
    """
    placed: list = []
    order = sorted(range(len(radii)), key=lambda i: -radii[i])
    golden = math.pi * (3 - math.sqrt(5))
    for idx in order:
        r = radii[idx]
        best = None
        for k in range(tries):
            # walk a spiral from the bottom of the pipe upward, as wires lie
            rad = (container_r - r) * math.sqrt(k / tries)
            ang = k * golden
            x, y = rad * math.cos(ang), rad * math.sin(ang)
            if math.hypot(x, y) + r > container_r + 1e-6:
                continue
            if all(math.hypot(x - px, y - py) >= r + pr - 1e-6 for px, py, pr in placed):
                if best is None or y > best[1]:
                    best = (x, y, r)
                    if y > container_r * 0.5:
                        break
        if best:
            placed.append(best)
        elif all_or_none:
            break
    return placed
