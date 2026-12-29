"""What the tutorial's figures share: colours, letters, waves drawn into Blender's stills by each pixel's own ray, and GIFs."""
import itertools
import os
import re
import subprocess

for _v in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "4")
import matplotlib                                       # noqa: E402
import matplotlib.axis                                  # noqa: E402

matplotlib.use("Agg")
import matplotlib.font_manager as fm                    # noqa: E402
import matplotlib.pyplot as plt                         # noqa: E402
import numba as nb                                      # noqa: E402
import numpy as np                                      # noqa: E402

import radar as R                                       # noqa: E402

OUT = os.path.join(os.path.dirname(R.HERE), "docs", "images", "sar")
os.makedirs(OUT, exist_ok=True)
K = int(os.environ.get("TUTORIAL_K", "2"))                # every picture is drawn K times the pixels it had on 2026-12-26: the stills are kept so, for a projector;
DPI = 100 * K                                           # an animation is halved again for the page's GIF, and kept whole as a film in docs/slides/
SLIDES = os.path.join(os.path.dirname(R.HERE), "docs", "slides")
os.makedirs(SLIDES, exist_ok=True)
INK, SOFT, LINE, PAGE = "#191919", "#666666", "#e7e7e7", "#ffffff"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"
SENT, ECHO = BLUE, ORANGE                               # through the whole tutorial: what goes out is blue, what comes back is orange
for f in ("Regular", "Medium", "SemiBold", "Italic"):
    p = "/usr/share/fonts/opentype/inter/Inter-%s.otf" % f
    if os.path.exists(p):
        fm.fontManager.addfont(p)
plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "font.size": 11, "text.color": INK, "axes.labelcolor": SOFT, "axes.edgecolor": "#bdbdbd", "xtick.color": SOFT, "ytick.color": SOFT,
    "axes.linewidth": 0.8, "axes.titlesize": 12, "axes.titleweight": "medium", "axes.titlelocation": "left", "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": LINE, "grid.linewidth": 0.8, "lines.linewidth": 2, "lines.solid_capstyle": "round", "figure.facecolor": PAGE, "axes.facecolor": PAGE, "savefig.facecolor": PAGE,
    "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False, "mathtext.fontset": "cm"})


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0


class Still:
    """One of Blender's scenes with its rays: what is drawn into it is hidden by what stands in front."""

    def __init__(self, name, dim=1.0):
        from PIL import Image
        self.rgb = np.asarray(Image.open(os.path.join(R.BUILD, name + ".png")).convert("RGB")) / 255.0
        d = np.load(os.path.join(R.BUILD, name + ".npz"))
        self.h, self.w = self.rgb.shape[:2]
        self.depth = d["depth"].astype(float)
        self.eye, tl, tr, bl = d["eye"], d["tl"], d["tr"], d["bl"]
        self.tl, self.ex, self.ey = tl, tr - tl, bl - tl
        u, v = (np.arange(self.w) + 0.5) / self.w, (np.arange(self.h) + 0.5) / self.h
        p = tl + u[None, :, None] * self.ex + v[:, None, None] * self.ey
        if bool(d["ortho"]):
            self.o, self.d = p - d["fwd"], np.broadcast_to(d["fwd"], p.shape).copy()
        else:
            q = p - self.eye
            self.o, self.d = np.broadcast_to(self.eye, p.shape).copy(), q / np.linalg.norm(q, axis=2, keepdims=True)
        grey = self.rgb.mean(2, keepdims=True)
        self.dimmed = (0.45 * grey + 0.55 * self.rgb) * dim

    def at(self, pts):
        """Where points of the scene fall in the picture, in pixels."""
        n = np.cross(self.ex, self.ey)
        q = np.atleast_2d(pts) - self.eye
        q = q * ((self.tl - self.eye) @ n / (q @ n))[:, None] - (self.tl - self.eye)
        return np.stack([q @ self.ex / (self.ex @ self.ex) * self.w, q @ self.ey / (self.ey @ self.ey) * self.h], 1)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _shell(o, d, depth, c, r, w, up, gain, nth, nph, out):
    """How much of a thin shell of radius r round c each ray passes through, weighed by a gain table over direction (theta from +y', phi from +x) if there is one."""
    for j in nb.prange(o.shape[0]):
        for i in range(o.shape[1]):
            q0, q1, q2 = o[j, i, 0] - c[0], o[j, i, 1] - c[1], o[j, i, 2] - c[2]
            b = q0 * d[j, i, 0] + q1 * d[j, i, 1] + q2 * d[j, i, 2]
            m2 = q0 * q0 + q1 * q1 + q2 * q2 - b * b    # how near the ray passes, squared
            if m2 >= (r + 1.5 * w) ** 2:
                continue
            s = max(r * r - m2, 0.0) ** 0.5
            slope = max(s / r, (w / r) ** 0.5)          # near the rim the ray runs along in the shell
            rim = 1.0 if m2 < r * r else np.exp(-((m2 ** 0.5 - r) / w) ** 2)
            acc = 0.0
            for sg in (-1.0, 1.0):
                t = -b + sg * s
                if t <= 0 or t >= depth[j, i]:
                    continue
                x, y, z = q0 + t * d[j, i, 0], q1 + t * d[j, i, 1], q2 + t * d[j, i, 2]
                if up and z < -0.5:
                    continue
                g = 1.0
                if nth:
                    rr = (x * x + y * y + z * z) ** 0.5
                    ny, nz = y * 0.97815 - z * 0.20791, y * 0.20791 + z * 0.97815          # the panel leans 12 degrees down
                    th = np.arccos(min(1.0, max(-1.0, ny / rr)))
                    ph = np.arctan2(nz, x) % (2 * np.pi)
                    a, e = th / np.pi * (nth - 1), ph / (2 * np.pi) * nph
                    i0, k0 = min(int(a), nth - 2), int(e) % nph
                    u, v = a - i0, e - int(e)
                    k1 = (k0 + 1) % nph
                    g = (1 - u) * ((1 - v) * gain[i0, k0] + v * gain[i0, k1]) + u * ((1 - v) * gain[i0 + 1, k0] + v * gain[i0 + 1, k1])
                acc += rim * g * max(0.0, 1 / slope - 1.25)            # the shell's face is left out: only where it is seen edge on
            out[j, i] = acc
    return out


NONE = np.zeros((1, 1))


def shell(s, c, r, w, up=False, gain=None):
    out = np.zeros((s.h, s.w))
    if r > 0.5:
        g = NONE if gain is None else gain
        _shell(s.o, s.d, s.depth, np.asarray(c, float), float(r), float(w), up, g, 0 if gain is None else g.shape[0], g.shape[1], out)
    return out


def ring(s, c, r, w, gain=None):
    """Where a shell of radius r round c meets what stands on the ground: 1 on the line, for every pixel by the place it shows."""
    p = s.o + s.d * np.where(np.isfinite(s.depth), s.depth, 1e6)[..., None] - np.asarray(c, float)
    q = np.linalg.norm(p, axis=2)
    out = np.exp(-((q - r) / w) ** 2)
    if gain is not None:
        y, z = p[..., 1] * 0.97815 - p[..., 2] * 0.20791, p[..., 1] * 0.20791 + p[..., 2] * 0.97815
        th = np.degrees(np.arccos(np.clip(y / q, -1, 1))) / 180 * (gain.shape[0] - 1)
        ph = (np.degrees(np.arctan2(z, p[..., 0])) % 360) / 360 * gain.shape[1]
        out = out * gain[np.round(th).astype(int), np.round(ph).astype(int) % gain.shape[1]]
    return out


def glow(img, amount, colour):
    """Light of a colour added over a picture: amount 0 to 1 covers, more brightens to white."""
    a = np.clip(amount, 0, 1)[..., None]
    c = rgb(colour) if isinstance(colour, str) else colour
    hot = np.clip(amount - 1, 0, 1)[..., None]
    return img * (1 - a) + a * (c * (1 - 0.6 * hot) + 0.6 * hot)


def panel_gain(pol="H"):
    """The solved panel's gain over direction (linear, 5787.5 MHz): theta from its axis, phi from the track's direction towards its top edge."""
    d = np.load(os.path.join(os.path.dirname(R.HERE), "antenna", "sim", "results", "p_q2_%s_far.npz" % pol))
    g = np.abs(d["et2"]) ** 2 + np.abs(d["ep2"]) ** 2
    return g.astype(float)


def paste(img, sprite, dx, dy):
    """A transparent picture of the same size laid over, moved by a whole number of pixels."""
    h, w = img.shape[:2]
    dx, dy = int(round(dx)), int(round(dy))
    out = img.copy()
    y0, y1, x0, x1 = max(0, dy), min(h, h + dy), max(0, dx), min(w, w + dx)
    q = sprite[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    a = q[..., 3:]
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - a) + q[..., :3] * a
    return out


def sprite(name):
    from PIL import Image
    return np.asarray(Image.open(os.path.join(R.BUILD, name + ".png")).convert("RGBA")) / 255.0


# The first tutorial's pictures are drawn without a headline of their own; a picture on a slide has lost its page, so a strip with one is laid on top when it is saved.
HEADLINES = {
    "hero": ("Fly past, record the echoes, add them with their phases: the picture sharpens", "40 m of flight past a farm 300 m away. The picture is the sum of the echoes recorded so far."),
    "patch": ("A patch antenna is a resonator that leaks: its wave comes off two edges", "One period at 5.8 GHz. Red and blue: the field pointing one way and the other."),
    "leaving": ("The wave leaves as a broad beam: the antenna alone cannot tell one direction from another", "Red and blue: crests and troughs. A quarter of the wave is cut away to show the inside."),
    "bounce": ("Smooth ground sends the wave onward; rough ground sends a little of it home", "And a wall standing on the ground sends much. Solved from Maxwell's equations, in a slice."),
    "echo": ("The echoes come home in the order of their distances: 2 \u00b5s for 300 m", "Only the farm's own ground is simulated, 267 to 338 m away: before its echo there is only noise."),
    "sweep": ("A delay becomes a tone, and the pitch of the tone is the distance", "The echo is multiplied by what is being sent at that moment. A Fourier transform then sorts the tones."),
    "phase": ("Fly past one thing: the size of its echo hardly changes, its phase turns four times", "From above the picture is squeezed: 300 m of distance against 16 m of flight."),
    "matrix": ("What the recorder holds: stripes by distance, and in their phase the place along the track", "3636 sweeps side by side, each sorted by distance."),
    "walk": ("Undo the phase for the right place, and every echo points the same way", "Each echo of the flight is an arrow, laid head to tail with the others."),
    "rings": ("Each echo paints rings on the ground, and the rings agree at one spot only", "Red and blue: crests and troughs. 3 m along the track but 20 cm across it: the slants are exaggerated."),
    "compare": ("The same samples three times: the picture is in the phase, and the phase needs the track", "To be wrong by 1 cm about where the drone was, a fifth of a wavelength, spoils it."),
    "pol_turns": ("H and V are sent by turns, and both receivers always listen: four images from one flight", "The first letter is what was received, the second what was sent."),
    "pol_kinds": ("What a thing does to H and to V tells what kind of thing it is", "Three plates send both back alike, two turn one over, the same two at 45\u00b0 exchange them, a twig answers along itself."),
    "pol_images": ("The farm in three polarizations, and all three together as colours", "One flight, one set of samples. The wire fence answers H only; trees and turned plates send H back as V."),
    "layover": ("One pass sorts by distance: a high thing lands in front of its own foot", "The barn's eave is nearer to the drone than the bottom of the wall under it."),
    "fringes": ("Fly the line again a little higher, and the phase between the two images draws height", "One turn of colour is 3.2 m of height. Grey: too little echo to say."),
    "voxels": ("Sixteen passes, one above the other: the same sum once more, upward", "The passes are 0.6 m apart in height: together an antenna 9 m tall. Now every echo has a height too."),
}


def strip(name, w):
    """The headline for a picture of the first tutorial, w pixels wide, in letters as large against the width as the other tutorials'."""
    title, sub = HEADLINES[name]
    s = w / DPI / 12.8
    fig = plt.figure(figsize=(w / DPI, 0.92 * s), dpi=DPI)
    a = fig.text(0.02, 0.68, title, fontsize=15 * s, weight="semibold", va="center")
    b = fig.text(0.02, 0.26, sub, fontsize=11 * s, color=SOFT, va="center")
    c = fig.text(0.985, 0.26, "simulated", fontsize=8.5 * s, color="#9a9a9a", ha="right", va="center")
    fig.canvas.draw()
    if a.get_window_extent().x1 > 0.985 * w or b.get_window_extent().x1 > c.get_window_extent().x0 - 8:
        raise SystemExit("the headline of %s does not fit" % name)
    f = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    plt.close(fig)
    return f[:f.shape[0] // 2 * 2, :w]


SAID = {}                                               # id of a frame -> the caption that stood in it


def scale(ax, metres=20, size=10.5, at=(0.025, 0.05), way="flight"):
    """A bar of so many metres and the way the drone flew, in white, in a corner of a farm seen from above whose axes are metres (the drone flies along the bottom, to the right)."""
    from matplotlib import patheffects
    halo = [patheffects.withStroke(linewidth=2.6, foreground="black", alpha=0.75)]
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    x, y = x0 + at[0] * (x1 - x0), y0 + at[1] * (y1 - y0)
    ax.plot([x, x + metres], [y, y], color="white", lw=2.6, solid_capstyle="butt", zorder=8, path_effects=[patheffects.withStroke(linewidth=4.6, foreground="black", alpha=0.75)])
    ax.text(x + metres / 2, y + 0.018 * (y1 - y0), "%d m" % metres, color="white", fontsize=size, ha="center", va="bottom", zorder=8, path_effects=halo)
    if way:
        ax.text(x + metres + 0.035 * (x1 - x0), y, way + " \u2192", color="white", fontsize=size, ha="left", va="center", zorder=8, path_effects=halo)
    ax.set_xlim(x0, x1), ax.set_ylim(y0, y1)


def outside(fig):
    """Every text that is cut off by the picture's edge, in a figure that has just been drawn."""
    w, h = fig.canvas.get_width_height()
    out = []
    skip = {t for a in fig.axes if not a.get_visible() for t in a.findobj(plt.Text)}
    for a in fig.findobj(matplotlib.axis.Axis):           # matplotlib keeps some numbers of an axis that it never draws
        skip |= set(a.get_ticklabels(which="both"))
    for t in fig.findobj(plt.Text):
        if t not in skip and t.get_visible() and t.get_text().strip() and t.get_alpha() != 0:
            b = t.get_window_extent()
            on = t.axes is None or not t.get_clip_on() or t.axes.bbox.overlaps(b)
            if on and b.width and (b.x0 < -1 or b.y0 < -1 or b.x1 > w + 1 or b.y1 > h + 1):
                out.append(t.get_text())
    return out


def shot(fig):
    fig.canvas.draw()
    cut = outside(fig)
    if cut:
        raise SystemExit("text runs off the picture: %s" % cut)
    f = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    said = next((a for a in fig.texts if 0.83 < a.get_position()[1] < 0.865 and a.get_position()[0] < 0.05), None)
    SAID[id(f)] = said.get_text() if said else ""
    if said and said.get_window_extent().x1 > 0.985 * f.shape[1]:
        raise SystemExit("this caption runs off the picture: " + said.get_text())
    return f


def reading(words, fps=12):
    """Frames that a caption must stand to be read: three and a half words a second, and half a second to find it."""
    return int(np.ceil(fps * (len(re.findall(r"[^\W_][\w.,'\u2019-]*", words)) / 3.5 + 0.5)))


def same(words):
    """A caption without its numbers and their units: while only those run, it is one caption."""
    return re.sub(r"\s+", " ", re.sub(r"\b([kMG]?Hz|k?m|MB/s|[mnp\u00b5\u03bc]?W)\b", "", re.sub(r"[\d.,\u2212-]+", "", words)))


def paced(frames, fps, tail=0, name=""):
    """The frames with the last of each caption's repeated until the caption has stood long enough. Where a wave runs, give the scene more frames instead: this one stops it."""
    out, i, held = [], 0, []
    while i < len(frames):
        said, j = SAID.get(id(frames[i]), ""), i
        while j < len(frames) and same(SAID.get(id(frames[j]), "")) == same(said):
            j += 1
        more = max(0, reading(said, fps) - (j - i) - (tail if j == len(frames) else 0)) if said else 0
        out += frames[i:j] + [frames[j - 1]] * more
        held += [more]
        i = j
    if any(held):
        print("%-26s held so that each caption can be read: %s frames" % (name, held), flush=True)
    return out


def gif(name, frames, fps=12, colours=200, dither="bayer:bayer_scale=4", hold=0, folder=None, film_too=True):
    """Frames (h, w, 3), bytes or 0..1, to docs/images/sar/<name>.gif (or to folder) with one palette for all of it."""
    frames = paced(list(frames), fps, hold, name)
    frames = [f if f.dtype == np.uint8 else (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8) for f in frames]
    if name in HEADLINES and folder is None:
        top = strip(name, frames[0].shape[1])
        frames = [np.vstack([top, f[..., :3]]) for f in frames]
    frames += [frames[-1]] * hold
    if K > 1 and film_too:
        film(name, frames, fps)
        frames = [f.reshape(f.shape[0] // K, K, f.shape[1] // K, K, 3).mean((1, 3)).round().astype(np.uint8) for f in (g[:g.shape[0] // K * K, :g.shape[1] // K * K] for g in frames)]
    h, w = frames[0].shape[:2]
    out = os.path.join(folder or OUT, name + ".gif")
    p = subprocess.Popen(["nice", "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-", "-filter_complex",
                          "[0]split[a][b];[a]palettegen=max_colors=%d:stats_mode=full[p];[b][p]paletteuse=dither=%s:diff_mode=rectangle" % (colours, dither), "-loop", "0", out], stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed on " + name)
    print("%-26s %4d x %d, %3d frames, %.2f MB" % (name + ".gif", w, h, len(frames), os.path.getsize(out) / 1e6), flush=True)


def film(name, frames, fps, folder=None):
    """The same frames whole, as docs/slides/<name>.mp4: H.264, which every program for slides plays. The last frame stands for two seconds, so that a film that is not looped ends on its picture."""
    frames = iter(frames)                               # a list, or frames made one at a time: a long film at this size does not fit in memory
    first = next(frames)
    h, w = first.shape[:2]
    n = 0
    out = os.path.join(folder or SLIDES, name + ".mp4")
    p = subprocess.Popen(["nice", "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-", "-vf",
                          "pad=ceil(iw/2)*2:ceil(ih/2)*2:color=white,tpad=stop_mode=clone:stop_duration=2", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in itertools.chain([first], frames):
        p.stdin.write(f.tobytes())
        n += 1
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed on " + name)
    print("%-26s %4d x %d, %3d frames, %.2f MB" % (name + ".mp4", w, h, n, os.path.getsize(out) / 1e6), flush=True)


def png(name, fig=None, img=None, colours=None):
    from PIL import Image
    out = os.path.join(OUT, name + ".png")
    f = shot(fig) if img is None else (img if img.dtype == np.uint8 else (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
    im = Image.fromarray(np.vstack([strip(name, f.shape[1]), f[..., :3]]) if name in HEADLINES else f)
    if colours:
        im = im.quantize(colours, dither=Image.Dither.NONE)
    im.save(out, optimize=True)
    print("%-26s %4d x %d, %.2f MB" % (name + ".png", im.width, im.height, os.path.getsize(out) / 1e6), flush=True)
