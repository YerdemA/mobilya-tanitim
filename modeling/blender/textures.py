"""Prosedurel, doseme (tileable) PBR dokulari numpy ile uretir ve JPEG olarak kaydeder.
Blender icinden calisir (bpy.data.images ile kaydedilir)."""
import os
import numpy as np
import bpy

RNG = np.random.default_rng(7)


def periodic_noise(n, scale, octaves=4, seed=0):
    """FFT ile periyodik (dikissiz) fraktal gurultu, 0..1"""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n))
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        f = scale * (2 ** o)
        white = rng.standard_normal((n, n))
        F = np.fft.fft2(white)
        ky = np.fft.fftfreq(n)[:, None] * n
        kx = np.fft.fftfreq(n)[None, :] * n
        k = np.sqrt(kx ** 2 + ky ** 2)
        filt = np.exp(-(k / f) ** 2)
        layer = np.real(np.fft.ifft2(F * filt))
        layer = (layer - layer.mean()) / (layer.std() + 1e-9)
        out += layer * amp
        tot += amp
        amp *= 0.5
    out /= tot
    out = (out - out.min()) / (out.max() - out.min())
    return out


def height_to_normal(h, strength=2.0):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    nz = np.ones_like(h)
    l = np.sqrt(dx ** 2 + dy ** 2 + nz ** 2)
    # OpenGL normal (glTF): +Y up in texture space; row 0 = bottom in Blender pixels
    return np.stack([(-dx / l) * 0.5 + 0.5, (-dy / l) * 0.5 + 0.5, (nz / l) * 0.5 + 0.5], axis=-1)


def save(name, rgb, folder):
    n = rgb.shape[0]
    path = os.path.join(folder, name + '.jpg')
    if os.path.exists(path):
        return path
    img = bpy.data.images.new(name, n, n, alpha=False)
    rgba = np.concatenate([np.clip(rgb, 0, 1), np.ones((n, n, 1))], axis=-1).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'JPEG'
    img.save(filepath=path, quality=88)
    bpy.data.images.remove(img)
    return path


def lerp(a, b, t):
    a = np.array(a)[None, None, :]
    b = np.array(b)[None, None, :]
    return a + (b - a) * t[..., None]


def gen_all(folder):
    os.makedirs(folder, exist_ok=True)
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    out = {}

    # --- Kumas (dokuma): acik gri, runtime'da renklendirilir
    weave_f = 48
    wx = np.sin(2 * np.pi * x * weave_f) * 0.5 + 0.5
    wy = np.sin(2 * np.pi * y * weave_f) * 0.5 + 0.5
    checker = ((np.floor(x * weave_f * 2) + np.floor(y * weave_f * 2)) % 2)
    weave = np.where(checker > 0, wx, wy)
    fuzz = periodic_noise(n, 40, 3, seed=1)
    slub = periodic_noise(n, 6, 2, seed=2)
    h = weave * 0.6 + fuzz * 0.3 + slub * 0.1
    col = 0.74 + 0.16 * h[..., None] + 0.06 * (slub[..., None] - 0.5)
    out['kumas_col'] = save('kumas_col', np.repeat(col, 3, axis=-1), folder)
    out['kumas_nrm'] = save('kumas_nrm', height_to_normal(h, 3.0), folder)

    # --- Kadife: yumusak, hafif dalgali
    v = periodic_noise(n, 5, 4, seed=3)
    vf = periodic_noise(n, 60, 2, seed=4)
    hv = v * 0.7 + vf * 0.3
    colv = 0.78 + 0.18 * hv[..., None]
    out['kadife_col'] = save('kadife_col', np.repeat(colv, 3, axis=-1), folder)
    out['kadife_nrm'] = save('kadife_nrm', height_to_normal(vf * 0.5 + v * 0.5, 1.2), folder)

    # --- Ahsap: ceviz ve mese (lif yonu = U)
    def wood(c1, c2, seed, rings=30):
        warp = periodic_noise(n, 3, 3, seed=seed)
        fine = periodic_noise(n, 90, 2, seed=seed + 1)
        pores = periodic_noise(n, 140, 1, seed=seed + 3)
        g = np.sin(2 * np.pi * (y * rings + warp * 0.7 + pores * 0.08)) * 0.5 + 0.5
        g = g ** 3.0
        t = np.clip(g * 0.65 + fine * 0.35, 0, 1)
        streak = periodic_noise(n, 2, 2, seed=seed + 2)
        c = lerp(c1, c2, t) * (0.88 + 0.24 * streak[..., None])
        hh = g * 0.5 + fine * 0.5
        return c, height_to_normal(hh, 1.0)
    c, nm = wood((0.36, 0.22, 0.13), (0.20, 0.11, 0.06), 10)
    out['ceviz_col'] = save('ceviz_col', c, folder)
    out['ceviz_nrm'] = save('ceviz_nrm', nm, folder)
    c, nm = wood((0.78, 0.63, 0.45), (0.62, 0.47, 0.31), 20, rings=22)
    out['mese_col'] = save('mese_col', c, folder)
    out['mese_nrm'] = save('mese_nrm', nm, folder)

    # --- Mermer
    turb = periodic_noise(n, 4, 5, seed=30)
    veins = np.abs(np.sin(2 * np.pi * (x * 2 + y * 1 + turb * 2.5)))
    veins = 1 - np.clip(veins * 4, 0, 1) ** 0.6
    soft = periodic_noise(n, 8, 3, seed=31)
    base = 0.93 - 0.05 * soft
    m = base[..., None] - veins[..., None] * np.array([0.32, 0.30, 0.28])[None, None, :] * 0.8
    out['mermer_col'] = save('mermer_col', m, folder)

    # --- Zemin: 60x60 porselen karo (doku 4x4 karo = 2.4 m)
    tiles = 4
    tx = (x * tiles) % 1
    ty = (y * tiles) % 1
    grout = ((tx < 0.006) | (tx > 0.994) | (ty < 0.006) | (ty > 0.994)).astype(float)
    tturb = periodic_noise(n * 2 // 2, 3, 5, seed=40)
    tv = np.abs(np.sin(2 * np.pi * (x * 3 + tturb * 2.0)))
    tv = 1 - np.clip(tv * 6, 0, 1) ** 0.5
    tile_id = (np.floor(x * tiles) * 7 + np.floor(y * tiles) * 3) % 5
    tint = 0.90 + 0.015 * tile_id
    fc = tint[..., None] * np.array([0.92, 0.90, 0.87])[None, None, :] - tv[..., None] * 0.10
    fc = fc * (1 - grout[..., None]) + grout[..., None] * np.array([0.55, 0.54, 0.52])[None, None, :]
    out['zemin_col'] = save('zemin_col', fc, folder)
    out['zemin_nrm'] = save('zemin_nrm', height_to_normal(1 - grout, 0.8), folder)

    # --- Hali: kalin dokulu yun
    rn = periodic_noise(n, 70, 2, seed=50)
    rb = periodic_noise(n, 3, 3, seed=51)
    border = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    pat = (border < 0.06).astype(float) * (border > 0.04)
    rc = 0.62 + 0.25 * rn[..., None] + 0.05 * rb[..., None]
    rc = np.repeat(rc, 3, axis=-1) * np.array([0.95, 0.90, 0.82])[None, None, :]
    rc = rc * (1 - pat[..., None] * 0.35)
    out['hali_col'] = save('hali_col', rc, folder)
    out['hali_nrm'] = save('hali_nrm', height_to_normal(rn, 2.0), folder)

    # --- Fircalanmis inox
    br = periodic_noise(n, 2, 2, seed=60)
    lines = np.random.default_rng(61).standard_normal((n, 1)).repeat(n, axis=1)
    lines = (lines - lines.min()) / (lines.max() - lines.min())
    ic = 0.80 + 0.08 * lines + 0.04 * br
    out['inox_rgh'] = save('inox_rgh', np.stack([np.ones_like(ic), 0.25 + 0.2 * lines, np.zeros_like(ic)], -1), folder)

    # --- Duvar siva
    wn = periodic_noise(n, 12, 4, seed=70)
    wc = 0.92 + 0.06 * wn
    out['siva_col'] = save('siva_col', np.repeat(wc[..., None], 3, axis=-1), folder)
    out['siva_nrm'] = save('siva_nrm', height_to_normal(wn, 0.6), folder)

    # --- Yaprak (bitki)
    out['dummy'] = None
    return out
