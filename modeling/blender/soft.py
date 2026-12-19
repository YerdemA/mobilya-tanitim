"""Gercekci dosemeli mobilyalar: biyeli minderler, kirisik yuzeyler,
gercek kirlent formu ve kumas simulasyonu ile yorgan/sal."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

import build as B


# ---------------------------------------------------------------- yardimcilar
def _obj(name, me, mat):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    return o


def _wrinkle(o, strength, scale=0.07, seed=0):
    """Kumas kirisikligi: dogal, kusurlu yuzey."""
    tex = bpy.data.textures.new('kirisik%d' % seed, 'CLOUDS')
    tex.noise_scale = scale
    tex.noise_depth = 3
    tex.noise_basis = 'ORIGINAL_PERLIN'
    md = o.modifiers.new('kirisik', 'DISPLACE')
    md.texture = tex
    md.strength = strength
    md.mid_level = 0.5
    md.texture_coords = 'GLOBAL'
    # her parca farkli desen alsin
    o['wr_off'] = seed


def minder(name, size, loc, mat, crown=(0.0, 0.0, 0.015), edge=0.55, rot=(0, 0, 0),
           sag=0.0, wrinkle=0.0035, cuts=6, biye=None, seed=0, side_bulge=0.006):
    """Dikili minder: keskin-yumusak kenar (crease), kubbeli yuzler, opsiyonel biye."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    cx, cy, cz = crown
    for v in bm.verts:
        x, y, z = v.co
        d = Vector((0, 0, 0))
        if abs(z) > 0.999:
            d.z += math.copysign(cz, z) * (1 - x * x) * (1 - y * y)
            if sag and z > 0:
                d.z -= sag * math.exp(-((x / 0.55) ** 2 + (y / 0.55) ** 2))
        if abs(y) > 0.999:
            d.y += math.copysign(cy if cy else side_bulge, y) * (1 - x * x) * (1 - z * z)
        if abs(x) > 0.999:
            d.x += math.copysign(cx if cx else side_bulge, x) * (1 - y * y) * (1 - z * z)
        v.co = Vector((x * sx / 2 + d.x, y * sy / 2 + d.y, z * sz / 2 + d.z))
    cl = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        a, b = e.verts[0].co, e.verts[1].co
        on = 0
        for i, s in enumerate((sx, sy, sz)):
            if abs(abs(a[i]) - s / 2) < s * 0.02 + 0.02 and abs(abs(b[i]) - s / 2) < s * 0.02 + 0.02:
                on += 1
        if on >= 2:
            e[cl] = edge
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = _obj(name, me, mat)
    md = o.modifiers.new('sub', 'SUBSURF')
    md.levels = 1
    md.render_levels = 1
    if wrinkle:
        _wrinkle(o, wrinkle, seed=seed)
    for p in o.data.polygons:
        p.use_smooth = True
    o.rotation_euler = [math.radians(a) for a in rot]
    o.location = loc
    parts = [o]
    if biye:
        for zz in (sz / 2, -sz / 2):
            parts.append(_biye(name + '_biye', sx, sy, zz, biye, mat, o))
    return o


def _biye(name, sx, sy, z, r, mat, parent):
    """Minder kenarindaki biye (fitil) - yuvarlatilmis dikdortgen yol."""
    rad = min(sx, sy) * 0.12
    pts = []
    hx, hy = sx / 2 - rad, sy / 2 - rad
    for (cx, cy, a0) in ((hx, hy, 0), (-hx, hy, 90), (-hx, -hy, 180), (hx, -hy, 270)):
        for k in range(7):
            a = math.radians(a0 + k * 15)
            pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad, z))
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = True
    cu.bevel_depth = r
    cu.bevel_resolution = 1
    o = _obj(name, cu, mat)
    o.parent = parent
    return o


def kirlent(name, w, h, t, loc, rot, mat, seed=0):
    """Gercek kirlent formu: kose sikismasi, kenar dikisi, kirisiklik."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=8, use_grid_fill=True)
    rnd = random.Random(seed)
    for v in bm.verts:
        x, y, z = v.co
        f = max(0.0, 1 - abs(x) ** 3.2) ** 0.55 * max(0.0, 1 - abs(z) ** 3.2) ** 0.55
        ny = y * (0.012 + t / 2 * f ** 0.8)
        nx = x * w / 2 * (1 - 0.085 * z * z) * (1 + 0.02 * f)
        nz = z * h / 2 * (1 - 0.085 * x * x) * (1 + 0.02 * f)
        v.co = Vector((nx, ny, nz))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = _obj(name, me, mat)
    md = o.modifiers.new('sub', 'SUBSURF')
    md.levels = 1
    _wrinkle(o, 0.006, scale=0.06, seed=seed)
    for p in o.data.polygons:
        p.use_smooth = True
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def ayak(name, loc, h, r_top, r_bot, mat, splay=(0, 0), metal_uc=None):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r_bot, radius2=r_top, depth=h,
                                    location=(loc[0], loc[1], loc[2] + h / 2))
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (math.radians(splay[0]), math.radians(splay[1]), 0)
    md = o.modifiers.new('b', 'BEVEL')
    md.width = 0.003
    md.segments = 2
    o.data.materials.append(mat)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(45))
    if metal_uc:
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r_bot * 1.03, depth=0.012,
                                            location=(loc[0], loc[1], loc[2] + 0.006))
        u = bpy.context.active_object
        u.rotation_euler = o.rotation_euler
        u.data.materials.append(metal_uc)
        bpy.ops.object.shade_smooth()
    return o


# ---------------------------------------------------------------- kumas simulasyonu
def _carpisma(objs):
    for o in objs:
        if o.type == 'MESH' and 'Collision' not in [m.type for m in o.modifiers]:
            c = o.modifiers.new('Collision', 'COLLISION')
            o.collision.thickness_outer = 0.004
            o.collision.cloth_friction = 8


def kumas_dusur(name, w, d, loc, mat, carpanlar, kare=55, kalinlik=0.02, sertlik=4.0,
                cozunurluk=0.03, rot=(0, 0, 0), agirlik=0.4, kabarik=0.0):
    """Duz bir kumasi carpisma nesnelerinin uzerine dusurup sekillendirir."""
    nx = max(8, int(w / cozunurluk))
    ny = max(8, int(d / cozunurluk))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (w, d, 1)
    bpy.ops.object.transform_apply(scale=True)
    o.rotation_euler = [math.radians(a) for a in rot]
    bpy.ops.object.transform_apply(rotation=True)
    o.data.materials.append(mat)
    _carpisma(carpanlar)
    cl = o.modifiers.new('Cloth', 'CLOTH')
    st = cl.settings
    st.quality = 8
    st.mass = agirlik
    st.tension_stiffness = 30
    st.compression_stiffness = 30
    st.shear_stiffness = 10
    st.bending_stiffness = sertlik
    st.air_damping = 2
    if kabarik:
        st.use_pressure = False
    cc = cl.collision_settings
    cc.distance_min = 0.006
    cc.use_self_collision = True
    cc.self_distance_min = 0.006
    cl.point_cache.frame_start = 1
    cl.point_cache.frame_end = kare
    sc = bpy.context.scene
    for f in range(1, kare + 1):
        sc.frame_set(f)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=cl.name)
    sc.frame_set(1)
    so = o.modifiers.new('kalinlik', 'SOLIDIFY')
    so.thickness = kalinlik
    so.offset = 1.0
    bpy.ops.object.shade_smooth()
    return o


def _temizle_carpisma():
    for o in bpy.context.scene.objects:
        for m in list(o.modifiers):
            if m.type == 'COLLISION':
                o.modifiers.remove(m)


# ---------------------------------------------------------------- malzemeler
def malzemeler(kumas='kumas'):
    m = B.M()
    if kumas == 'kadife':
        m['ANA'] = B.ana_kadife()
    else:
        m['ANA'] = m['ANA_kumas']
    m['yastik'] = bpy.data.materials['yastik']
    m['sal'] = B.tex_mat('sal', 'kumas', tint=B.srgb((0.78, 0.70, 0.60)))
    m['pirinc'] = B.plain('pirinc', B.srgb((0.78, 0.62, 0.38)), 0.3, 1.0)
    return m


# ---------------------------------------------------------------- kanepe modulu
def kanepe_govde(m, W, D=0.96, kollar=(True, True), x0=0.0, y0=0.0, oturak=3, pre='k', seed=0,
                 sezlong=0.0):
    """Modern ray kollu kanepe. sezlong>0 ise sag tarafa uzanan sezlong ekler (derinlik)."""
    kol = 0.17
    taban_h = 0.20
    zt = 0.10                       # ayak yuksekligi
    ic = W - kol * sum(kollar)
    cx = x0 + kol * (kollar[0] - kollar[1]) / 2
    minder(pre + '_taban', (W, D, taban_h), (x0, y0, zt + taban_h / 2), m['ANA'], crown=(0, 0, 0.004),
           edge=0.85, wrinkle=0.002, seed=seed + 1)
    minder(pre + '_sirt', (W, 0.17, 0.48), (x0, y0 + D / 2 - 0.085, zt + taban_h + 0.24), m['ANA'],
           crown=(0, 0.01, 0.01), edge=0.7, wrinkle=0.002, seed=seed + 2)
    for i, on in enumerate(kollar):
        if on:
            sx = x0 - W / 2 + kol / 2 if i == 0 else x0 + W / 2 - kol / 2
            minder(pre + '_kol%d' % i, (kol, D, 0.36), (sx, y0, zt + taban_h + 0.18), m['ANA'],
                   crown=(0.008, 0.008, 0.012), edge=0.6, wrinkle=0.0025, seed=seed + 3 + i)
    sw = ic / oturak
    sd = D - 0.17 - 0.02
    for s in range(oturak):
        x = cx - ic / 2 + sw * (s + 0.5)
        minder(pre + '_oturak%d' % s, (sw - 0.008, sd, 0.15), (x, y0 - 0.085 + 0.01, zt + taban_h + 0.075 + 0.005),
               m['ANA'], crown=(0, 0.01, 0.014), edge=0.5, sag=0.007, wrinkle=0.0035, biye=0.0045,
               seed=seed + 10 + s)
        minder(pre + '_arka%d' % s, (sw - 0.012, 0.19, 0.44), (x, y0 + D / 2 - 0.27, zt + taban_h + 0.15 + 0.23),
               m['ANA'], crown=(0, 0.035, 0.01), edge=0.45, wrinkle=0.0045, biye=0.0045, rot=(-11, 0, 0),
               seed=seed + 20 + s)


def build_kanepe():
    m = malzemeler()
    W = 2.25
    kanepe_govde(m, W)
    for x in (-W / 2 + 0.07, W / 2 - 0.07):
        for y in (-0.40, 0.40):
            ayak('ayak', (x, y, 0), 0.10, 0.017, 0.012, m['ceviz'])
    kirlent('kirlent_a', 0.46, 0.46, 0.15, (-0.74, 0.10, 0.62), (-16, 0, 9), m['yastik'], seed=1)
    kirlent('kirlent_b', 0.46, 0.46, 0.15, (0.72, 0.10, 0.62), (-16, 0, -12), m['yastik'], seed=2)
    carp = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('ayak')]
    kumas_dusur('sal', 0.55, 1.25, (0.95, -0.10, 1.05), m['sal'], carp, rot=(0, 0, 12), kalinlik=0.008,
                sertlik=0.6, agirlik=0.25)
    _temizle_carpisma()


def build_kose():
    m = malzemeler()
    # sol: 3 oturumlu, sol kollu govde
    kanepe_govde(m, 2.20, kollar=(True, False), x0=-0.55, pre='a', seed=0)
    # sag: sezlong (kolsuz arka + sag kol)
    zt, th = 0.10, 0.20
    L = 1.75
    minder('s_taban', (0.95, L, th), (1.025, -0.395, zt + th / 2), m['ANA'], crown=(0, 0, 0.004), edge=0.85,
           wrinkle=0.002, seed=40)
    minder('s_sirt', (0.95, 0.17, 0.48), (1.025, 0.395, zt + th + 0.24), m['ANA'], crown=(0, 0.01, 0.01),
           edge=0.7, wrinkle=0.002, seed=41)
    minder('s_kol', (0.17, L, 0.36), (1.415, -0.395, zt + th + 0.18), m['ANA'], crown=(0.008, 0.008, 0.012),
           edge=0.6, wrinkle=0.0025, seed=42)
    minder('s_oturak', (0.76, L - 0.19, 0.15), (0.94, -0.49, zt + th + 0.08), m['ANA'], crown=(0, 0.01, 0.014),
           edge=0.5, sag=0.006, wrinkle=0.0035, biye=0.0045, seed=43)
    minder('s_arka', (0.75, 0.19, 0.44), (0.94, 0.215, zt + th + 0.38), m['ANA'], crown=(0, 0.035, 0.01),
           edge=0.45, wrinkle=0.0045, biye=0.0045, rot=(-11, 0, 0), seed=44)
    for (x, y) in ((-1.58, -0.40), (-1.58, 0.40), (0.45, 0.40), (1.43, 0.40), (1.43, -1.20), (0.62, -1.20)):
        ayak('ayak', (x, y, 0), 0.10, 0.017, 0.012, m['ceviz'])
    for i, (x, rz) in enumerate(((-1.30, 10), (-0.88, 3), (0.96, -10))):
        kirlent('kirlent%d' % i, 0.46, 0.46, 0.15, (x, 0.11, 0.62), (-16, 0, rz), m['yastik'], seed=10 + i)
    carp = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('ayak')]
    kumas_dusur('sal', 0.60, 1.20, (1.28, -0.55, 0.95), m['sal'], carp, rot=(0, 0, 8), kalinlik=0.008,
                sertlik=0.6, agirlik=0.25)
    _temizle_carpisma()


def build_berjer():
    m = malzemeler('kadife')
    W, D = 0.80, 0.84
    zt = 0.25
    minder('taban', (W, D, 0.19), (0, 0, zt + 0.095), m['ANA'], crown=(0, 0.01, 0.004), edge=0.75, wrinkle=0.002,
           seed=1)
    minder('oturak', (W - 0.30, D - 0.18, 0.13), (0, -0.07, zt + 0.19 + 0.065), m['ANA'], crown=(0, 0.01, 0.016),
           edge=0.45, sag=0.006, wrinkle=0.0035, biye=0.004, seed=2)
    minder('sirt', (W - 0.04, 0.16, 0.74), (0, D / 2 - 0.10, zt + 0.19 + 0.37), m['ANA'], crown=(0, 0.02, 0.01),
           edge=0.55, rot=(-9, 0, 0), wrinkle=0.003, seed=3)
    for s in (-1, 1):
        minder('kol%d' % s, (0.15, D - 0.10, 0.22), (s * (W / 2 - 0.075), -0.03, zt + 0.19 + 0.11), m['ANA'],
               crown=(0.012, 0.01, 0.02), edge=0.4, wrinkle=0.003, biye=0.004, seed=4 + s)
        minder('kanat%d' % s, (0.10, 0.30, 0.46), (s * (W / 2 - 0.05), D / 2 - 0.22, zt + 0.19 + 0.47), m['ANA'],
               crown=(0.015, 0.01, 0.015), edge=0.45, rot=(-9, 0, s * 10), wrinkle=0.003, seed=7 + s)
    for x in (-0.32, 0.32):
        for y in (-0.32, 0.32):
            ayak('ayak', (x, y, 0), 0.26, 0.014, 0.010, m['ceviz'],
                 splay=(math.copysign(7, y), math.copysign(-7, x)), metal_uc=m['pirinc'])
    kirlent('kirlent', 0.40, 0.30, 0.13, (0, 0.13, 0.66), (-18, 0, 0), m['yastik'], seed=3)


def build_puf():
    m = malzemeler('kadife')
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.30, depth=0.34, location=(0, 0, 0.07 + 0.17))
    o = bpy.context.active_object
    o.name = 'puf'
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.1],
                              cuts=6)
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.inset_region(bm, faces=top, thickness=0.20, depth=0.0)
    bmesh.ops.inset_region(bm, faces=top, thickness=0.07, depth=0.0)
    for v in bm.verts:
        rr = math.hypot(v.co.x, v.co.y)
        if v.co.z > 0.1:
            v.co.z += 0.025 * (1 - (rr / 0.30) ** 2) - (0.018 if rr < 0.03 else 0)
        elif abs(rr - 0.30) < 0.001:
            v.co.x *= 1 + 0.03 * math.cos(v.co.z / 0.17 * math.pi / 2)
            v.co.y *= 1 + 0.03 * math.cos(v.co.z / 0.17 * math.pi / 2)
    cl = bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        if all(abs(math.hypot(v.co.x, v.co.y) - 0.30) < 0.02 and abs(abs(v.co.z) - 0.17) < 0.01 for v in e.verts):
            e[cl] = 0.6
    bm.to_mesh(o.data)
    bm.free()
    md = o.modifiers.new('sub', 'SUBSURF')
    md.levels = 2
    _wrinkle(o, 0.003, seed=5)
    o.data.materials.append(m['ANA'])
    bpy.ops.object.shade_smooth()
    for z in (0.07 + 0.34, 0.07):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.303, minor_radius=0.0055, major_segments=96,
                                         minor_segments=8, location=(0, 0, z))
        t = bpy.context.active_object
        t.data.materials.append(m['ANA'])
        bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.25, depth=0.06, location=(0, 0, 0.035))
    t = bpy.context.active_object
    md = t.modifiers.new('b', 'BEVEL')
    md.width = 0.006
    md.segments = 3
    t.data.materials.append(m['pirinc'])
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))


def build_yatak():
    m = malzemeler('kadife')
    W, L = 1.80, 2.12
    zt = 0.08
    minder('baza', (W, L, 0.30), (0, 0, zt + 0.15), m['ANA'], crown=(0.006, 0.006, 0.0), edge=0.8,
           wrinkle=0.0015, biye=0.005, seed=1)
    n = 9
    cw = W / n
    for i in range(n):
        x = -W / 2 + cw * (i + 0.5)
        minder('basucu%d' % i, (cw, 0.12, 1.02), (x, L / 2 + 0.02, 0.30 + 0.51), m['ANA'], crown=(0, 0.03, 0.015),
               edge=0.35, wrinkle=0.002, seed=10 + i)
    minder('basucu_arka', (W, 0.05, 0.98), (0, L / 2 + 0.095, 0.79), m['ANA'], crown=(0, 0, 0), edge=0.9,
           wrinkle=0)
    beyaz = m['beyaz']
    yatak = minder('yatak', (1.62, 2.0, 0.25), (0, -0.04, 0.38 + 0.125), beyaz, crown=(0.006, 0.006, 0.01),
                   edge=0.55, wrinkle=0.0015, biye=0.005, seed=2)
    yastiklar = []
    for i, x in enumerate((-0.40, 0.40)):
        yastiklar.append(kirlent('yastik%d' % i, 0.72, 0.48, 0.17, (x, 0.80, 0.70), (-62, 0, 0), beyaz, seed=20 + i))
    for i, x in enumerate((-0.34, 0.34)):
        kirlent('kirlent%d' % i, 0.46, 0.46, 0.14, (x, 0.62, 0.84), (-22, 0, (1 - 2 * i) * 6), m['yastik'],
                seed=30 + i)
    carp = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.startswith(('yatak', 'baza'))]
    carp += yastiklar
    # yorgan: kalin, yumusak kivrimlar
    yorgan = kumas_dusur('yorgan', 1.95, 1.55, (0, -0.42, 0.85), beyaz, carp, kalinlik=0.035, sertlik=8.0,
                         agirlik=0.8)
    yorgan.modifiers['kalinlik'].offset = 0.0
    # ayak ucu ortusu
    carp2 = carp + [yorgan]
    kumas_dusur('ortu', 2.1, 0.55, (0, -0.78, 0.95), m['sal'], carp2, kalinlik=0.008, sertlik=0.8, agirlik=0.3)
    _temizle_carpisma()
    for (x, y) in ((-0.82, -0.98), (0.82, -0.98), (-0.82, 0.98), (0.82, 0.98)):
        ayak('ayak', (x, y, 0), 0.08, 0.022, 0.018, m['ceviz'])
