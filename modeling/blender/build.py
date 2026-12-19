"""Mobilya tanitim urun modelleri: Sculta govdelerini PBR malzemeyle bitirir,
yumusak mobilyalari (kanepe, koltuk, yatak...) Blender'da modeller ve
public/models/<id>.glb olarak disa aktarir.

Kullanim:
  blender -b --factory-startup --python build.py -- all
  blender -b --factory-startup --python build.py -- kanepe berjer
"""
import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import textures  # noqa: E402

MODELING = os.path.dirname(HERE)
SCULTA_OUT = os.path.join(MODELING, 'out')
TEX_DIR = os.path.join(MODELING, 'textures')
PUBLIC = os.path.join(os.path.dirname(MODELING), 'public', 'models')
os.makedirs(PUBLIC, exist_ok=True)

TEX = textures.gen_all(TEX_DIR)


# ---------------------------------------------------------------- sahne
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------- malzeme
# anahtar: (renk dokusu, normal dokusu, doku olcegi m, kaba, metal, sheen)
TEXTURED = {
    'kumas': ('kumas_col', 'kumas_nrm', 0.30, 0.92, 0.0, 0.6),
    'kadife': ('kadife_col', 'kadife_nrm', 0.45, 0.75, 0.0, 1.0),
    'ceviz': ('ceviz_col', 'ceviz_nrm', 1.4, 0.48, 0.0, 0.0),
    'mese': ('mese_col', 'mese_nrm', 1.4, 0.55, 0.0, 0.0),
    'mermer': ('mermer_col', None, 0.9, 0.12, 0.0, 0.0),
    'hali': ('hali_col', 'hali_nrm', 2.0, 0.98, 0.0, 0.4),
    # yalnizca normal haritasi (fircalanmis metal); kaba/metal degerleri korunur
    'inox': (None, 'inox_nrm', 0.35, None, None, 0.0),
}

# Sculta malzeme adi -> dokulu tur
SCULTA_TEX = {
    'ahsap_ceviz': 'ceviz',
    'ahsap_mese': 'mese',
    'mermer': 'mermer',
}


def _img(key):
    path = TEX[key]
    name = os.path.basename(path)
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(path)
    return img


def texture_material(mat, kind, tint=(1, 1, 1)):
    col, nrm, _scale, rough, metal, sheen = TEXTURED[kind]
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    if col is None:
        t = None
    else:
        for l in list(bsdf.inputs['Base Color'].links):
            nt.links.remove(l)
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = _img(col)
    if t is None:
        pass
    elif tint != (1, 1, 1):
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(t.outputs['Color'], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    else:
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    if nrm:
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = _img(nrm)
        tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if rough is not None:
        bsdf.inputs['Roughness'].default_value = rough
    if metal is not None:
        bsdf.inputs['Metallic'].default_value = metal
    if sheen > 0:
        bsdf.inputs['Sheen Weight'].default_value = sheen
        bsdf.inputs['Sheen Roughness'].default_value = 0.5
        bsdf.inputs['Sheen Tint'].default_value = (1, 1, 1, 1)
    mat['tex_kind'] = kind
    return mat


def plain(name, color, rough=0.5, metal=0.0, alpha=1.0, emissive=None, estr=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    if emissive:
        b.inputs['Emission Color'].default_value = (*emissive, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m


def tex_mat(name, kind, tint=(1, 1, 1)):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return texture_material(m, kind, tint)


def srgb(c):
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


# ---------------------------------------------------------------- UV
def box_uv(obj):
    """Malzemenin doku olcegine gore dunya-uzayi kutu (triplanar) UV."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    mw = obj.matrix_world
    for f in bm.faces:
        mat = me.materials[f.material_index] if me.materials else None
        kind = mat.get('tex_kind') if mat else None
        scale = TEXTURED[kind][2] if kind else 1.0
        n = (mw.to_3x3() @ f.normal)
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = mw @ l.vert.co
            if ax == 2:      # ust/alt: U = X, V = Y
                u, v = p.x, p.y
            elif ax == 1:    # on/arka: U = X, V = Z
                u, v = p.x, p.z
            else:            # yanlar: U = Y, V = Z
                u, v = p.y, p.z
            l[uvl].uv = (u / scale, v / scale)
    bm.to_mesh(me)
    bm.free()


# ---------------------------------------------------------------- geometri yardimcilari
def cushion(name, size, loc, mat, puff=0.15, rot=(0, 0, 0), cuts=4, sub=2):
    """Yumusak minder: izgara kup + sisirme + subsurf."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co.x * 2, v.co.y * 2, v.co.z * 2   # -1..1
        d = Vector((0, 0, 0))
        bz = puff * 0.5 * min(sz, sx, sy)
        by = puff * 0.5 * min(sy, sx, sz)
        bx = puff * 0.5 * min(sx, sy, sz)
        if abs(z) > 0.999:
            d.z += math.copysign(bz * 2.0, z) * (1 - x * x) * (1 - y * y)
        if abs(y) > 0.999:
            d.y += math.copysign(by * 1.2, y) * (1 - x * x) * (1 - z * z)
        if abs(x) > 0.999:
            d.x += math.copysign(bx * 1.2, x) * (1 - y * y) * (1 - z * z)
        v.co = Vector((v.co.x * sx + d.x, v.co.y * sy + d.y, v.co.z * sz + d.z))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(mat)
    m = o.modifiers.new('sub', 'SUBSURF')
    m.levels = sub
    m.render_levels = sub
    o.rotation_euler = [math.radians(a) for a in rot]
    o.location = loc
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def leg(name, loc, h, r0, r1, mat, splay=(0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r1, radius2=r0, depth=h, location=(loc[0], loc[1], loc[2] + h / 2))
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (math.radians(splay[0]), math.radians(splay[1]), 0)
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def rbox(name, size, loc, mat, bevel=0.01, segs=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.rotation_euler = [math.radians(a) for a in rot]
    if bevel > 0:
        m = o.modifiers.new('bev', 'BEVEL')
        m.width = bevel
        m.segments = segs
        m.limit_method = 'ANGLE'
    o.data.materials.append(mat)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    return o


def cylinder(name, r, h, loc, mat, verts=48, bevel=0.0, axis='Z'):
    rot = {'Z': (0, 0, 0), 'X': (0, math.pi / 2, 0), 'Y': (math.pi / 2, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if bevel:
        m = o.modifiers.new('bev', 'BEVEL')
        m.width = bevel
        m.segments = 3
        m.limit_method = 'ANGLE'
    o.data.materials.append(mat)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    return o


# ---------------------------------------------------------------- ortak malzemeler
def M():
    return {
        'ANA_kumas': tex_mat('ANA', 'kumas'),
        'yastik': tex_mat('yastik', 'kadife', tint=srgb((0.78, 0.56, 0.36))),
        'beyaz': tex_mat('beyaz_kumas', 'kumas', tint=srgb((0.97, 0.96, 0.94))),
        'ceviz': tex_mat('ahsap_ceviz', 'ceviz'),
        'mese': tex_mat('ahsap_mese', 'mese'),
        'altin': plain('altin', srgb((0.85, 0.68, 0.38)), 0.25, 1.0),
        'siyah_metal': plain('metal_siyah', srgb((0.05, 0.05, 0.05)), 0.4, 0.8),
    }


def ana_kadife():
    m = bpy.data.materials.get('ANA')
    if m:
        bpy.data.materials.remove(m)
    return tex_mat('ANA', 'kadife')


# ---------------------------------------------------------------- yumusak mobilyalar
def sofa_section(m, width, depth=0.95, arms=(True, True), x0=0.0, y0=0.0, seats=3, back=True, prefix='k'):
    """Kanepe modulu. x0: merkez X. Oturak yuksekligi ~0.44."""
    arm_w = 0.20
    inner = width - arm_w * sum(arms)
    cx = x0 + (arm_w * (arms[0] - arms[1])) / 2
    cushion(prefix + '_taban', (width, depth, 0.28), (x0, y0, 0.12 + 0.14), m['ANA'], puff=0.03, cuts=4)
    if back:
        cushion(prefix + '_sirt', (width, 0.20, 0.72), (x0, y0 + depth / 2 - 0.10, 0.12 + 0.36), m['ANA'], puff=0.03, cuts=4)
    for i, on in enumerate(arms):
        if on:
            sx = x0 - width / 2 + arm_w / 2 if i == 0 else x0 + width / 2 - arm_w / 2
            cushion(prefix + '_kol%d' % i, (arm_w, depth, 0.60), (sx, y0, 0.12 + 0.30), m['ANA'], puff=0.35, cuts=4)
    sw = inner / seats
    sd = depth - (0.20 if back else 0.0) - 0.02
    for s in range(seats):
        x = cx - inner / 2 + sw * (s + 0.5)
        cushion(prefix + '_oturak%d' % s, (sw - 0.012, sd, 0.17), (x, y0 - (0.10 if back else 0) , 0.40 + 0.085), m['ANA'], puff=0.3)
        if back:
            cushion(prefix + '_arka%d' % s, (sw - 0.02, 0.20, 0.44), (x, y0 + depth / 2 - 0.27, 0.56 + 0.20), m['ANA'], puff=0.3, rot=(-10, 0, 0), cuts=4)
    return cx, inner


def legs4(m, xs, ys, h=0.12, mat=None, r=(0.022, 0.014)):
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            leg('ayak_%d_%d' % (i, j), (x, y, 0), h, r[1], r[0], mat or m['ceviz'])


def build_kanepe():
    m = M()
    m['ANA'] = m['ANA_kumas']
    sofa_section(m, 2.25, arms=(True, True))
    legs4(m, [-1.0, 1.0], [-0.38, 0.38])
    for sx, rz in [(-0.72, 12), (0.72, -12)]:
        cushion('kirlent%d' % sx, (0.46, 0.16, 0.46), (sx, 0.10, 0.78), m['yastik'], puff=0.5, rot=(-14, 0, rz), cuts=4)


def build_kose():
    m = M()
    m['ANA'] = m['ANA_kumas']
    # ana govde (sol kollu, sag tarafta sezlong)
    sofa_section(m, 2.20, arms=(True, False), x0=-0.55, seats=3, prefix='a')
    # sezlong: kolsuz modul + uzatma
    cushion('s_taban', (0.95, 1.75, 0.28), (1.025, -0.40, 0.26), m['ANA'], puff=0.03, cuts=4)
    cushion('s_sirt', (0.95, 0.20, 0.72), (1.025, 0.375, 0.48), m['ANA'], puff=0.03, cuts=4)
    cushion('s_kol', (0.20, 1.75, 0.60), (1.40, -0.40, 0.42), m['ANA'], puff=0.35, cuts=4)
    cushion('s_oturak', (0.73, 1.52, 0.17), (0.98, -0.50, 0.485), m['ANA'], puff=0.3)
    cushion('s_arka', (0.73, 0.20, 0.44), (0.98, 0.205, 0.76), m['ANA'], puff=0.3, rot=(-10, 0, 0), cuts=4)
    legs4(m, [-1.55, 0.4, 1.40], [-0.38, 0.38])
    legs4(m, [1.40, 0.62], [-1.18])
    for x, rz in [(-1.3, 10), (-0.9, 4), (0.95, -10)]:
        cushion('kirlent%.1f' % x, (0.46, 0.16, 0.46), (x, 0.12, 0.78), m['yastik'], puff=0.5, rot=(-14, 0, rz), cuts=4)


def build_berjer():
    m = M()
    m['ANA'] = ana_kadife()
    W, D = 0.82, 0.86
    cushion('taban', (W, D, 0.20), (0, 0, 0.26 + 0.10), m['ANA'], puff=0.04, cuts=4)
    cushion('oturak', (W - 0.30, D - 0.16, 0.14), (0, -0.07, 0.46 + 0.07), m['ANA'], puff=0.35)
    cushion('sirt', (W - 0.06, 0.18, 0.80), (0, D / 2 - 0.12, 0.46 + 0.38), m['ANA'], puff=0.06, rot=(-8, 0, 0))
    for s in (-1, 1):
        cushion('kol%d' % s, (0.15, D - 0.06, 0.26), (s * (W / 2 - 0.075), -0.01, 0.46 + 0.13), m['ANA'], puff=0.6, cuts=4)
        # kanat
        cushion('kanat%d' % s, (0.10, 0.34, 0.52), (s * (W / 2 - 0.05), D / 2 - 0.25, 0.46 + 0.50), m['ANA'], puff=0.5, rot=(-8, 0, s * 12), cuts=4)
    for x in (-0.33, 0.33):
        for y in (-0.33, 0.33):
            leg('ayak', (x, y, 0), 0.27, 0.012, 0.022, m['ceviz'], splay=(math.copysign(6, y), math.copysign(-6, x)))
    cushion('kirlent', (0.40, 0.12, 0.30), (0, 0.10, 0.74), m['yastik'], puff=0.5, rot=(-14, 0, 0), cuts=4)


def build_puf():
    m = M()
    m['ANA'] = ana_kadife()
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.30, depth=0.36, location=(0, 0, 0.06 + 0.18))
    o = bpy.context.active_object
    o.name = 'puf'
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.1], cuts=6)
    # ust yuzde dugme cukuru icin ic halka
    top = [f for f in bm.faces if f.normal.z > 0.9]
    r = bmesh.ops.inset_region(bm, faces=top, thickness=0.22, depth=0.0)
    r2 = bmesh.ops.inset_region(bm, faces=top, thickness=0.06, depth=-0.025)
    for v in bm.verts:
        if v.co.z > 0.1:
            rr = math.hypot(v.co.x, v.co.y)
            v.co.z += 0.03 * (1 - (rr / 0.30) ** 2)
    bm.to_mesh(o.data)
    bm.free()
    mod = o.modifiers.new('sub', 'SUBSURF')
    mod.levels = 2
    o.data.materials.append(m['ANA'])
    bpy.ops.object.shade_smooth()
    # yan dikis (piping)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.30, minor_radius=0.008, major_segments=64, minor_segments=8, location=(0, 0, 0.415))
    t = bpy.context.active_object
    t.data.materials.append(m['ANA'])
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.01, major_segments=64, minor_segments=10, location=(0, 0, 0.03))
    t = bpy.context.active_object
    t.data.materials.append(m['altin'])
    bpy.ops.object.shade_smooth()
    cylinder('taban', 0.27, 0.05, (0, 0, 0.045), m['altin'], 48)


def build_yatak():
    m = M()
    m['ANA'] = ana_kadife()
    W, L = 1.78, 2.12
    cushion('baza', (W, L, 0.30), (0, 0, 0.08 + 0.15), m['ANA'], puff=0.03, cuts=4)
    # kapitone dikey kanalli basucu
    n = 8
    cw = W / n
    for i in range(n):
        x = -W / 2 + cw * (i + 0.5)
        cushion('basucu%d' % i, (cw, 0.12, 1.05), (x, L / 2 - 0.03, 0.30 + 0.52), m['ANA'], puff=0.9, cuts=4)
    rbox('basucu_arka', (W, 0.06, 1.0), (0, L / 2 + 0.03, 0.80), m['ANA'], bevel=0.02)
    cushion('yatak', (1.60, 1.98, 0.24), (0, -0.04, 0.38 + 0.12), m['beyaz'], puff=0.06, cuts=5)
    # yorgan: hafif sarkan
    cushion('yorgan', (1.74, 1.40, 0.07), (0, -0.36, 0.62 + 0.02), m['beyaz'], puff=0.6, cuts=6)
    for s in (-1, 1):
        cushion('yorgan_kenar%d' % s, (0.04, 1.40, 0.22), (s * 0.85, -0.36, 0.52), m['beyaz'], puff=0.3, cuts=4)
    yv = plain('yorgan_ortu', srgb((0.62, 0.52, 0.40)), 0.9)
    yv = tex_mat('ortu', 'kumas', tint=srgb((0.70, 0.55, 0.40)))
    cushion('ortu', (1.78, 0.50, 0.075), (0, -0.82, 0.665), yv, puff=0.4, cuts=6)
    for s in (-1, 1):
        cushion('ortu_kenar%d' % s, (0.04, 0.50, 0.24), (s * 0.88, -0.82, 0.54), yv, puff=0.3, cuts=4)
    for x in (-0.40, 0.40):
        cushion('yastik_b%.1f' % x, (0.70, 0.30, 0.16), (x, 0.74, 0.74), m['beyaz'], puff=0.9, rot=(-35, 0, 0), cuts=4)
    for x in (-0.32, 0.32):
        cushion('kirlent%.1f' % x, (0.45, 0.12, 0.40), (x, 0.56, 0.80), m['yastik'], puff=0.5, rot=(-20, 0, 0), cuts=4)
    legs4(m, [-0.80, 0.80], [-0.98, 0.98], h=0.08, r=(0.03, 0.025))


sys.modules.setdefault('build', sys.modules[__name__])
import soft  # noqa: E402

SOFT = {
    'kanepe': soft.build_kanepe,
    'kose_koltuk': soft.build_kose,
    'berjer': soft.build_berjer,
    'puf': soft.build_puf,
    'yatak': soft.build_yatak,
}

# urun -> (sculta dosyasi, {sculta malzeme adi: dokulu tur})
SCULTA = {
    'buzdolabi': ('buzdolabi', {}),
    'derin_dondurucu': ('derin_dondurucu', {}),
    'camasir_makinesi': ('camasir_makinesi', {}),
    'bulasik_makinesi': ('bulasik_makinesi', {}),
    'ocakli_firin': ('ocakli_firin', {}),
    'televizyon': ('televizyon', {}),
    'klima': ('klima', {}),
    'soundbar': ('soundbar', {}),
    'robot_supurge': ('robot_supurge', {}),
    'tv_unitesi': ('tv_unitesi', {}),
    'orta_sehpa': ('orta_sehpa', {'ANA': 'ceviz'}),
    'gardirop': ('gardirop', {}),
    'komodin': ('komodin', {}),
    'sifonyer': ('sifonyer', {}),
    'vitrin': ('vitrin', {}),
    'konsol': ('konsol', {}),
    'yemek_takimi': ('yemek_takimi', {'ANA': 'kumas'}),
}


def import_sculta(fname, overrides):
    bpy.ops.import_scene.gltf(filepath=os.path.join(SCULTA_OUT, fname + '.glb'))
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        for mat in o.data.materials:
            if mat is None or mat.get('tex_kind'):
                continue
            kind = overrides.get(mat.name) or SCULTA_TEX.get(mat.name)
            if kind:
                texture_material(mat, kind)
            else:
                b = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if b and b.inputs['Metallic'].default_value > 0.5 and mat.name not in ('ayna', 'altin'):
                    texture_material(mat, 'inox')
            if mat.name == 'ekran':
                # Ekran: sitede dinamik goruntu verilecek; hafif yansitici siyah cam
                b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                b.inputs['Roughness'].default_value = 0.08


def gpu_ayarla():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == t
                sc.cycles.device = 'GPU'
                return t
        except Exception:
            pass
    return 'CPU'


def gltf_cikis_grubu():
    ng = bpy.data.node_groups.get('glTF Material Output')
    if ng:
        return ng
    ng = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    ng.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return ng


AO_DIR = os.path.join(MODELING, 'out', 'ao')


def golge_bake(obj, pid):
    """Urunun zemine dusen yumusak golgesini ayri bir doku olarak piser (sitede seffaf duzleme uygulanir)."""
    import json
    import numpy as np
    sc = bpy.context.scene
    dx, dy = obj.dimensions.x + 0.7, obj.dimensions.y + 0.7
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.0005))
    pl = bpy.context.active_object
    pl.scale = (dx, dy, 1)
    bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new('golge_tmp')
    m.use_nodes = True
    img = bpy.data.images.new(pid + '_golge', 256, 256, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    t = m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image = img
    m.node_tree.nodes.active = t
    pl.data.materials.append(m)
    sc.world.light_settings.distance = max(0.35, min(0.8, obj.dimensions.z * 0.5))
    bpy.ops.object.select_all(action='DESELECT')
    pl.select_set(True)
    bpy.context.view_layer.objects.active = pl
    bpy.ops.object.bake(type='AO', margin=2, use_clear=True)
    px = np.array(img.pixels[:]).reshape(256, 256, 4)
    g = np.clip(1.0 - px[..., 0], 0, 1) ** 1.2
    out = np.zeros_like(px)
    out[..., 0] = out[..., 1] = out[..., 2] = g
    out[..., 3] = 1
    img.pixels[:] = out.ravel()
    img.filepath_raw = os.path.join(PUBLIC, pid + '_golge.png')
    img.file_format = 'PNG'
    img.save()
    bpy.data.objects.remove(pl)
    sc.world.light_settings.distance = 0.4
    man = os.path.join(os.path.dirname(MODELING), 'src', 'three', 'golgeler.json')
    d = json.load(open(man)) if os.path.exists(man) else {}
    d[pid] = [round(dx, 3), round(dy, 3)]
    json.dump(d, open(man, 'w'), indent=1, sort_keys=True)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def ao_bake(obj, pid):
    """Urunun kendi golgelenmesini (ortam kapatma) ayri bir UV'ye piser, glTF occlusion olarak baglar."""
    os.makedirs(AO_DIR, exist_ok=True)
    sc = bpy.context.scene
    me = obj.data
    # mevcut doku dugumlerine acik UV ata (AO katmani eklenince karismasin)
    ilk_uv = me.uv_layers[0].name if me.uv_layers else None
    for mat in me.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        for n in list(nt.nodes):
            if n.type == 'TEX_IMAGE' and ilk_uv and not n.inputs['Vector'].links:
                u = nt.nodes.new('ShaderNodeUVMap')
                u.uv_map = ilk_uv
                nt.links.new(u.outputs['UV'], n.inputs['Vector'])
    uv = me.uv_layers.new(name='AO')
    me.uv_layers.active = uv
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    boyut = 1024 if max(obj.dimensions) > 1.3 else 512
    img = bpy.data.images.new(pid + '_ao', boyut, boyut, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    dugumler = []
    for mat in me.materials:
        if not mat:
            continue
        mat.use_nodes = True
        nt = mat.node_tree
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = img
        u = nt.nodes.new('ShaderNodeUVMap')
        u.uv_map = 'AO'
        nt.links.new(u.outputs['UV'], t.inputs['Vector'])
        nt.nodes.active = t
        dugumler.append((mat, t))
    # zemin: alt yuzlerin kararmasi icin
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.0005))
    zemin = bpy.context.active_object
    if not sc.world:
        sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = 0.4
    gpu_ayarla()
    sc.cycles.samples = 96
    sc.render.bake.margin = 6
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='AO', margin=6, use_clear=True)
    golge_bake(obj, pid)
    bpy.data.objects.remove(zemin)
    path = os.path.join(AO_DIR, pid + '_ao.png')
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    grup = gltf_cikis_grubu()
    for mat, t in dugumler:
        nt = mat.node_tree
        g = nt.nodes.new('ShaderNodeGroup')
        g.node_tree = grup
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Red'], g.inputs['Occlusion'])


def finalize(pid):
    scene = bpy.context.scene
    for o in [o for o in scene.objects if o.type == 'CURVE']:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.convert(target='MESH')
    meshes = [o for o in scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    # parent'lari coz, modifierlari uygula
    for o in meshes:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    for o in meshes:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in meshes:
        if any(m and m.get('tex_kind') for m in o.data.materials):
            box_uv(o)
    # bos nesneleri sil
    for o in [o for o in scene.objects if o.type != 'MESH']:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = pid
    obj.data.name = pid
    # UV katmani olmayan parcalar icin varsayilan UV (join sonrasi tutarlilik)
    # orijin: taban merkezi
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    off = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    obj.data.transform(Matrix.Translation(-off))
    obj.location = (0, 0, 0)
    size = mx - mn
    ao_bake(obj, pid)
    path = os.path.join(PUBLIC, pid + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False,
                              export_apply=True, export_yup=True, export_image_format='AUTO',
                              export_texcoords=True, export_normals=True, export_tangents=False)
    print('EXPORT', pid, 'boyut(m) G=%.2f D=%.2f Y=%.2f' % (size.x, size.y, size.z), os.path.getsize(path) // 1024, 'KB')


def build(pid):
    reset()
    if pid in SOFT:
        SOFT[pid]()
    else:
        f, ov = SCULTA[pid]
        import_sculta(f, ov)
    finalize(pid)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    ids = list(SOFT) + list(SCULTA) if args == ['all'] else args
    for pid in ids:
        build(pid)
