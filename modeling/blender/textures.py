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


def periodic_noise_rect(h, w, fy, fx, seed=0):
    """Dikdortgen, periyodik, anizotropik gurultu (fy: dikey frekans, fx: yatay)."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((h, w))
    F = np.fft.fft2(white)
    ky = np.fft.fftfreq(h)[:, None] * h
    kx = np.fft.fftfreq(w)[None, :] * w
    filt = np.exp(-((ky / fy) ** 2 + (kx / fx) ** 2))
    layer = np.real(np.fft.ifft2(F * filt))
    layer = (layer - layer.min()) / (layer.max() - layer.min() + 1e-9)
    return layer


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

    N = 1024
    Y, X = np.mgrid[0:N, 0:N] / N

    # --- Kumas: 2x2 sepet orgu dosemelik kumas (doku = 0.30 m)
    T = 110
    u, v = X * T, Y * T
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu, v - iv
    over = ((iu // 2 + iv // 2) % 2) == 0
    prof_warp = np.sin(np.pi * fu) ** 0.7
    prof_weft = np.sin(np.pi * fv) ** 0.7
    hw = prof_warp * (0.75 + 0.25 * np.sin(np.pi * fv))
    hf = prof_weft * (0.75 + 0.25 * np.sin(np.pi * fu))
    h = np.where(over, hw, hf)
    rng = np.random.default_rng(5)
    yarn_c = rng.normal(0, 1, T)[iu.astype(int) % T] * 0.5 + rng.normal(0, 1, T)[iv.astype(int) % T] * 0.5
    lif_v = periodic_noise_rect(N, N, 300, 18, seed=6)
    lif_h = periodic_noise_rect(N, N, 18, 300, seed=7)
    lif = np.where(over, lif_v, lif_h)
    slub = periodic_noise(N, 5, 3, seed=2)
    hh = h * 0.75 + lif * 0.25
    col = 0.74 + 0.12 * hh + 0.02 * yarn_c + 0.05 * (slub - 0.5)
    out['kumas_col'] = save('kumas_col', np.repeat(col[..., None], 3, axis=-1), folder)
    out['kumas_nrm'] = save('kumas_nrm', height_to_normal(hh, 2.2), folder)

    # --- Kadife: ezik kadife desenleri + ince hav
    crush = periodic_noise(N, 7, 4, seed=3)
    crush2 = periodic_noise_rect(N, N, 10, 4, seed=8)
    hav = periodic_noise(N, 260, 1, seed=4)
    hv = np.clip(crush * 0.6 + crush2 * 0.4, 0, 1)
    colv = 0.70 + 0.22 * hv + 0.05 * (hav - 0.5)
    out['kadife_col'] = save('kadife_col', np.repeat(colv[..., None], 3, axis=-1), folder)
    out['kadife_nrm'] = save('kadife_nrm', height_to_normal(hav * 0.35 + hv * 0.65, 0.8), folder)

    # --- Ahsap: lif yonu = U (yatay). Yillik halka figuru + lif cizgileri + gozenekler
    def wood(c1, c2, seed, rings=9):
        warp = periodic_noise_rect(N, N, 3, 1.5, seed=seed)
        figur = np.sin(2 * np.pi * (Y * rings + warp * 1.4)) * 0.5 + 0.5
        figur = figur ** 2.5
        lifler = periodic_noise_rect(N, N, 220, 2.5, seed=seed + 1)
        gozenek = periodic_noise_rect(N, N, 380, 22, seed=seed + 2)
        gozenek = np.clip((gozenek - 0.62) * 6, 0, 1)
        renk_var = periodic_noise(N, 2, 2, seed=seed + 3)
        t = np.clip(figur * 0.55 + lifler * 0.45, 0, 1)
        c = lerp(c1, c2, t) * (0.9 + 0.2 * renk_var[..., None])
        c = c * (1 - 0.35 * gozenek[..., None])
        hh = lifler * 0.6 - gozenek * 0.6 + figur * 0.2
        return c, height_to_normal(hh, 1.4)
    c, nm = wood((0.40, 0.25, 0.15), (0.18, 0.10, 0.055), 10)
    out['ceviz_col'] = save('ceviz_col', c, folder)
    out['ceviz_nrm'] = save('ceviz_nrm', nm, folder)
    c, nm = wood((0.80, 0.66, 0.48), (0.58, 0.43, 0.28), 20, rings=7)
    out['mese_col'] = save('mese_col', c, folder)
    out['mese_nrm'] = save('mese_nrm', nm, folder)

    # --- Fircalanmis celik: yatay ince cizgiler
    br = periodic_noise_rect(N, N, 400, 1.2, seed=60)
    br2 = periodic_noise_rect(N, N, 120, 3, seed=61)
    out['inox_nrm'] = save('inox_nrm', height_to_normal(br * 0.7 + br2 * 0.3, 1.0), folder)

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

    # --- Duvar siva
    wn = periodic_noise(n, 12, 4, seed=70)
    wc = 0.92 + 0.06 * wn
    out['siva_col'] = save('siva_col', np.repeat(wc[..., None], 3, axis=-1), folder)
    out['siva_nrm'] = save('siva_nrm', height_to_normal(wn, 0.6), folder)

    # --- Yaprak (bitki)
    out['dummy'] = None
    return out
