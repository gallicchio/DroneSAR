"""Block diagrams in the tutorial's own style: boxes, arrows that turn corners, tags. Every length is in the picture's own units (a canvas of 160 by 90 is 16:9)."""
import os

import draw as D
from draw import INK, SOFT, plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

SWEEP, ECHO, TONE, BITS, CLOCK = D.BLUE, D.ORANGE, D.AQUA, "#5b6470", D.VIOLET   # what is sent, what comes back, their difference, numbers, the one clock
TINT = {SWEEP: "#e8f1fc", ECHO: "#fdeee6", TONE: "#e3f6f1", BITS: "#eef0f2", CLOCK: "#efecfb"}


def canvas(w=160.0, h=90.0, inches=12.8, face="white"):
    fig = plt.figure(figsize=(inches, inches * h / w), dpi=D.DPI)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, w), ylim=(0, h)), ax.axis("off")
    fig.patch.set_facecolor(face)
    return fig, ax


def region(ax, x0, y0, x1, y1, title, sub="", colour="#f4f6f8", edge="#d5dae0", dashed=False):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=2.2", fc=colour, ec=edge, lw=1.2, ls="--" if dashed else "-", zorder=0))
    ax.text(x0 + 2.2, y1 - 2.0, title, fontsize=12.5, weight="semibold", va="top", color=INK, zorder=5)
    if sub:
        ax.text(x0 + 2.2, y1 - 5.6, sub, fontsize=9.5, va="top", color=SOFT, zorder=5)


class Box:
    def __init__(self, ax, cx, cy, w, h, name, part="", note="", colour=BITS, clock=False, size=11.5):
        self.cx, self.cy, self.w, self.h = cx, cy, w, h
        self.l, self.r, self.b, self.t = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        ax.add_patch(FancyBboxPatch((self.l, self.b), w, h, boxstyle="round,pad=0,rounding_size=1.3", fc="white", ec=colour, lw=1.8, zorder=3))
        lines = [(name, dict(fontsize=size, weight="semibold", color=INK))]
        if part:
            lines.append((part, dict(fontsize=9.2, color=SOFT)))
        if note:
            lines.append((note, dict(fontsize=9.2, color=colour if colour != BITS else SOFT)))
        gaps = {1: [0], 2: [1.7, -2.0], 3: [3.0, -0.5, -3.5]}[len(lines)]
        for (s, kw), dy in zip(lines, gaps):
            fit(ax, ax.text(cx, cy + dy, s, ha="center", va="center", zorder=4, **kw), w - 1.6)
        if clock:
            tag(ax, self.r - 2.2, self.t - 0.2)

    def at(self, side, f=0.5):
        return {"l": (self.l, self.b + f * self.h), "r": (self.r, self.b + f * self.h), "t": (self.l + f * self.w, self.t), "b": (self.l + f * self.w, self.b)}[side]


def fit(ax, text, width):
    """Letters made smaller until they are no wider than `width`."""
    for _ in range(12):
        ax.figure.canvas.draw()
        bb = text.get_window_extent().transformed(ax.transData.inverted())
        if bb.width <= width:
            break
        text.set_fontsize(text.get_fontsize() * max(0.9, width / bb.width))
    return text


def tag(ax, x, y, s=1.5):
    """The mark of the one clock: a small square wave on a violet dot."""
    ax.add_patch(plt.Circle((x, y), s, fc=CLOCK, ec="white", lw=1.2, zorder=6))
    k = s * 0.55
    ax.plot([x - k, x - k, x, x, x + k, x + k], [y - k * 0.6, y + k * 0.6, y + k * 0.6, y - k * 0.6, y - k * 0.6, y + k * 0.6], color="white", lw=1.1, zorder=7, solid_capstyle="butt")


def wire(ax, pts, colour=BITS, lw=2.4, head=True, dashed=False, z=2, double=False):
    """A line through the points, round at its corners, with an arrow's head at its end. double: two thin lines side by side (I and Q)."""
    for off in ((-0.55, 0.55) if double else (0.0,)):
        q = []
        for i, (x, y) in enumerate(pts):
            # a doubled line is moved across its own direction
            j = min(i, len(pts) - 2)
            dx, dy = pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]
            n = (dx * dx + dy * dy) ** 0.5 or 1.0
            q.append((x - off * dy / n, y + off * dx / n))
        body = q if not head else q[:-1] + [(q[-1][0] - 1.5 * (q[-1][0] - q[-2][0]) / max(1e-9, ((q[-1][0] - q[-2][0]) ** 2 + (q[-1][1] - q[-2][1]) ** 2) ** 0.5),
                                              q[-1][1] - 1.5 * (q[-1][1] - q[-2][1]) / max(1e-9, ((q[-1][0] - q[-2][0]) ** 2 + (q[-1][1] - q[-2][1]) ** 2) ** 0.5))]
        ax.plot([p[0] for p in body], [p[1] for p in body], color=colour, lw=lw * (0.62 if double else 1), ls=(0, (3, 2)) if dashed else "-", solid_joinstyle="round", solid_capstyle="butt", zorder=z)
    if head:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        n = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        L, Wd = 2.2, 1.05 if not double else 1.35
        ax.add_patch(Polygon([(x1, y1), (x1 - L * ux - Wd * uy, y1 - L * uy + Wd * ux), (x1 - L * ux + Wd * uy, y1 - L * uy - Wd * ux)], closed=True, fc=colour, ec="none", zorder=z + 0.1))


def dot(ax, x, y, colour, r=0.9):
    ax.add_patch(plt.Circle((x, y), r, fc=colour, ec="none", zorder=4))


def note(ax, x, y, s, colour=SOFT, size=9.3, ha="center", va="center", weight="regular", back=None):
    ax.text(x, y, s, fontsize=size, color=colour, ha=ha, va=va, weight=weight, zorder=6, linespacing=1.25,
            bbox=None if back is None else dict(fc=back, ec="none", pad=1.2))


def key(ax, x, y, items, gap=3.0):
    """A row of line samples with what they stand for; returns where it ends."""
    for colour, text, double in items:
        if colour == "clock":
            tag(ax, x + 1.6, y)
            x += 4.6
        else:
            wire(ax, [(x, y), (x + 5.0, y)], colour, head=False, double=double)
            x += 6.4
        t = ax.text(x, y, text, fontsize=9.6, color=INK, va="center", zorder=5)
        ax.figure.canvas.draw()
        bb = t.get_window_extent().transformed(ax.transData.inverted())
        x = bb.x1 + gap
    return x


def head(fig, title, sub="", x=0.075, foot="DroneSAR \u00b7 computed, not measured"):
    """A figure's own headline and the line under it, and a small word at the foot that says what kind of number this is: a picture on a slide has lost its page."""
    fig.text(x, 0.955, title, fontsize=15, weight="semibold", va="center")
    if sub:
        fig.text(x, 0.905, sub, fontsize=11, color=SOFT, va="center")
    if foot:
        fig.text(0.985, 0.018, foot, fontsize=8.5, color="#9a9a9a", ha="right", va="bottom")


def save(fig, name, folder, vector=True):
    """PNG for the page; the same as SVG (letters as outlines, so that it looks the same on any computer) in docs/slides for a projector."""
    os.makedirs(folder, exist_ok=True)
    fig.canvas.draw()
    cut = D.outside(fig)
    if cut:
        raise SystemExit("%s: text runs off the picture: %s" % (name, cut))
    fig.savefig(os.path.join(folder, name + ".png"), dpi=D.DPI)
    if vector:
        plt.rcParams["svg.fonttype"] = "path"
        plt.rcParams["svg.hashsalt"] = "dronesar"        # the same names inside the file every time, and no date: a picture that has not changed is the same file
        fig.savefig(os.path.join(D.SLIDES, name + ".svg"), metadata={"Date": None})
    print("%-26s %d x %d" % (name + ".png", fig.get_figwidth() * D.DPI, fig.get_figheight() * D.DPI), flush=True)
    plt.close(fig)
