"""What the tutorial's figures share: colours, letters, waves drawn into Blender's stills by each pixel's own ray, and GIFs."""
import itertools
import os
import subprocess

for _v in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "4")
import matplotlib                                       # noqa: E402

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


def shot(fig):
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()


def gif(name, frames, fps=12, colours=200, dither="bayer:bayer_scale=4", hold=0, folder=None, film_too=True):
    """Frames (h, w, 3), bytes or 0..1, to docs/images/sar/<name>.gif (or to folder) with one palette for all of it."""
    frames = [f if f.dtype == np.uint8 else (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8) for f in frames]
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
    im = Image.fromarray(shot(fig) if img is None else (img if img.dtype == np.uint8 else (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)))
    if colours:
        im = im.quantize(colours, dither=Image.Dither.NONE)
    im.save(out, optimize=True)
    print("%-26s %4d x %d, %.2f MB" % (name + ".png", im.width, im.height, os.path.getsize(out) / 1e6), flush=True)
