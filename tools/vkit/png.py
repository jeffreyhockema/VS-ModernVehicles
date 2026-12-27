"""Writes a baked sheet as a PNG with a palette of 256 colours made for that sheet.

Every texel of a sheet has its own random grain, and PNG cannot compress noise: in full colour the vehicles' sheets were
33 MB, too much for the ModDB's 40 MB per file. With one byte per texel they are about a third of that, and the colours stay
within a few levels of the bake.

    python -m vkit.png <files or folders>       # (in tools/) converts full-colour sheets in place
"""
import base64
import glob
import json
import os
import sys

import numpy as np
from numba import njit
from PIL import Image

WORST = 10      # levels (of 255) a visible texel may be off by before a sheet stays in full colour


@njit(cache=True, fastmath=True)
def _nearest(C, P, lab, err):
    for i in range(len(C)):
        best, bj = 1e18, 0
        for j in range(len(P)):
            d = 0.0
            for k in range(C.shape[1]):
                e = C[i, k] - P[j, k]
                d += e * e
            if d < best:
                best, bj = d, j
        lab[i], err[i] = bj, best


def palette(img, n=256, rare=48, rounds=24):
    """Colours (n,4 uint8) and index image for an RGBA image. Clear texels keep their colour as well (the game loads
    it, and it can show at the edge of glass and mesh when the texture is scaled down), only less exactly."""
    a = img.reshape(-1, 4).copy()
    key, inv, cnt = np.unique(a.view(np.uint32).ravel(), return_inverse=True, return_counts=True)
    cols = key.view(np.uint8).reshape(-1, 4)
    if len(cols) > n:
        C = cols.astype(np.float64)
        w = np.sqrt(cnt)                            # rare colours (lamps, badges) count for more than their area
        w[C[:, 3] == 0] *= 0.1
        # start: split the box with the largest weighted spread until there are n of them

        def spread(ix):
            m = np.average(C[ix], axis=0, weights=w[ix])
            v = (w[ix, None] * (C[ix] - m) ** 2).sum(0)
            return v.max(), int(v.argmax()), m
        live = [ix for ix in (np.nonzero(C[:, 3] == 0)[0], np.nonzero(C[:, 3] > 0)[0]) if len(ix)]
        info = [spread(ix) for ix in live]
        while len(live) < n - rare:
            k = max(range(len(live)), key=lambda q: info[q][0])
            ix, (_, ax, m) = live[k], info[k]
            lo = C[ix, ax] <= m[ax]
            live[k], info[k] = ix[lo], spread(ix[lo])
            live.append(ix[~lo])
            info.append(spread(ix[~lo]))
        P = np.array([i[2] for i in info])
        lab, err = np.empty(len(C), np.int64), np.empty(len(C))
        for _ in range(rounds):
            _nearest(C, P, lab, err)
            s = np.bincount(lab, w, len(P))
            for k in range(4):
                P[:, k] = np.where(s > 0, np.bincount(lab, w * C[:, k], len(P)) / np.maximum(s, 1e-9), P[:, k])
        # the rest goes to the colours that fit worst, or a small part in a colour of its own would turn grey
        P = P.round()
        _nearest(C, P, lab, err)
        err[C[:, 3] == 0] *= 0.1
        for _ in range(rare):
            i = err.argmax()
            P = np.vstack([P, C[i]])
            err = np.minimum(err, ((C - C[i]) ** 2).sum(1) * np.where(C[:, 3] == 0, 0.1, 1))
        _nearest(C, P, lab, err)
        cols, inv = P.astype(np.uint8), lab[inv]
    order = np.lexsort((cols[:, :3].astype(int).sum(1), cols[:, 3]))    # clear colours first: PNG stores alpha only up to the last one
    back = np.empty(len(order), int)
    back[order] = np.arange(len(order))
    return cols[order], back[np.asarray(inv).ravel()].reshape(img.shape[:2]).astype(np.uint8)


def save(img, path, n=256):
    """n: colours of the palette; the weathered sheets need fewer."""
    img = np.ascontiguousarray(img)
    pal, ix = palette(img, n)
    off = np.abs(pal[ix].astype(int) - img)[img[..., 3] > 0]
    if off.size and off.max() > WORST and n == 256:              # too colourful for one palette: full colour, without the noise in the last two bits
        rgb = np.minimum((img[..., :3].astype(int) + 2) // 4 * 4, 255).astype(np.uint8)
        Image.fromarray(np.dstack([rgb, img[..., 3]]), "RGBA").save(path, "PNG", optimize=True)
        return
    im = Image.fromarray(ix, "P")
    im.putpalette(pal[:, :3].tobytes(), "RGB")
    clear = int((pal[:, 3] < 255).sum())
    im.save(path, "PNG", optimize=True, **({"transparency": pal[:clear, 3].tobytes()} if clear else {}))


@njit(cache=True, fastmath=True)
def _means(X, w, lab, n):
    s, P = np.zeros(n), np.zeros((n, X.shape[1]))
    for i in range(len(X)):
        s[lab[i]] += w[i]
        for k in range(X.shape[1]):
            P[lab[i], k] += w[i] * X[i, k]
    for j in range(n):
        if s[j] > 0:
            P[j] /= s[j]
    return P, s


def together(imgs, n=256, rare=64, rounds=16, dims=8):
    """One index image for the same sheet in several paints: palettes (paints, n, 4) and the index image. Texels that look alike in
    every paint share an index, so the paints differ in nothing but their palette."""
    A = np.stack([i.reshape(-1, 4) for i in imgs], 1)                       # texels, paints, rgba
    alpha = A[:, 0, 3]
    X, inv, cnt = np.unique(np.concatenate([A[..., :3].reshape(len(A), -1), alpha[:, None]], 1), axis=0, return_inverse=True, return_counts=True)
    X, inv = X.astype(np.float64), np.asarray(inv).ravel()
    w = np.sqrt(cnt)
    clear = X[:, -1] == 0
    w[clear] *= 0.1
    # few directions tell the texels apart: how light it is and which slot of the paint
    M0 = np.average(X, axis=0, weights=w)
    Q = np.linalg.eigh(((X - M0) * w[:, None]).T @ (X - M0))[1][:, ::-1][:, :dims]
    Y = np.ascontiguousarray(np.concatenate([(X - M0) @ Q, X[:, -1:] * 4], 1))

    def spread(ix):
        m = np.average(Y[ix], axis=0, weights=w[ix])
        v = (w[ix, None] * (Y[ix] - m) ** 2).sum(0)
        return v.max(), int(v.argmax()), m
    live = [ix for ix in (np.nonzero(clear)[0], np.nonzero(~clear)[0]) if len(ix)]
    info = [spread(ix) for ix in live]
    while len(live) < n - rare and max(i[0] for i in info) > 0:
        k = max(range(len(live)), key=lambda q: info[q][0])
        ix, (_, ax, m) = live[k], info[k]
        lo = Y[ix, ax] <= m[ax]
        live[k], info[k] = ix[lo], spread(ix[lo])
        live.append(ix[~lo])
        info.append(spread(ix[~lo]))
    P = np.array([i[2] for i in info])
    lab, err = np.empty(len(Y), np.int64), np.empty(len(Y))
    for k in range(rounds):
        _nearest(Y, P, lab, err)
        P2, s = _means(Y, w, lab, len(P))
        P[s > 0] = P2[s > 0]
    _nearest(Y, P, lab, err)
    # what fits worst in any of the paints gets an index of its own
    for _ in range(4):
        C, s = _means(X, w, lab, len(P))
        off = np.abs(C[lab] - X)[:, :-1].max(1) * np.where(clear, 0.1, 1)
        more = []
        for i in np.argsort(-off)[:4000]:
            if len(more) < max(1, rare // 4) and len(P) + len(more) < n and all(((Y[i] - Y[j]) ** 2).sum() > 400 for j in more):
                more.append(i)
        if not more:
            break
        P = np.vstack([P, Y[more]])
        for _ in range(3):
            _nearest(Y, P, lab, err)
            P2, s = _means(Y, w, lab, len(P))
            P[s > 0] = P2[s > 0]
        _nearest(Y, P, lab, err)
    C, s = _means(X, w, lab, len(P))
    pal = np.zeros((len(imgs), len(P), 4), np.uint8)
    for k in range(len(imgs)):
        pal[k, :, :3] = C[:, 3 * k:3 * k + 3].round()
        pal[k, :, 3] = C[:, -1].round()
    order = np.lexsort((pal[0, :, :3].astype(int).sum(1), pal[0, :, 3]))
    back = np.empty(len(order), int)
    back[order] = np.arange(len(order))
    return pal[:, order], back[lab[inv]].reshape(imgs[0].shape[:2]).astype(np.uint8)


def save_paints(imgs, path, table):
    """The sheet in every plain paint (imgs: paint -> RGBA): `path` (with {} for the paint) as ordinary PNGs that differ in their
    palettes only, and `table`, a json with those palettes. The mod ships the first PNG and the table and makes the other files from
    them when the game starts (src/Paints.cs). Returns the levels the visible texels are off by, worst and mean."""
    names = list(imgs)
    pal, ix = together([imgs[k] for k in names])
    clear = int((pal[0, :, 3] < 255).sum())
    full = np.zeros((len(names), 256, 3), np.uint8)
    full[:, :pal.shape[1]] = pal[..., :3]
    worst, mean = 0, 0
    for k, c in enumerate(names):
        im = Image.fromarray(ix, "P")
        im.putpalette(full[k].tobytes(), "RGB")
        im.save(path.format(c), "PNG", optimize=False, compress_level=9, **({"transparency": pal[0, :clear, 3].tobytes()} if clear else {}))
        off = np.abs(pal[k][ix].astype(int) - imgs[c])[imgs[c][..., 3] > 0]
        worst, mean = max(worst, int(off.max())), max(mean, float(off.mean()))
    os.makedirs(os.path.dirname(table), exist_ok=True)
    with open(table, "w", encoding="utf8", newline="\n") as f:
        json.dump({"of": names[0], **{c: base64.b64encode(full[k].tobytes()).decode() for k, c in enumerate(names) if k}}, f, indent=0)
    return worst, round(mean, 2)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        for f in sorted(glob.glob(os.path.join(a, "*.png"))) if os.path.isdir(a) else [a]:
            im = Image.open(f)
            if im.mode != "P":
                save(np.array(im.convert("RGBA")), f)
