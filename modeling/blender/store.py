"""Magaza ortami: 5 bolumlu showroom. public/models/magaza.glb
Blender koordinatlari: Z yukari, on taraf -Y. Bolum i merkezi X = i*10.
Arka duvar Y=+3.5 (three.js'te z=-3.5)."""
import bpy
import bmesh
import math
import os
import sys
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402  (malzeme/geometri yardimcilari)

SEC = 10.0
N = 5
DEPTH_BACK = 3.5
FRONT = -4.5
H = 3.4


def wall_art(name, seed, palette):
    """Soyut tuval dokusu uretir."""
    path = os.path.join(B.TEX_DIR, name + '.jpg')
    if not os.path.exists(path):
        n = 512
        y, x = np.mgrid[0:n, 0:n] / n
        img = np.ones((n, n, 3)) * np.array(palette[0])
        rng = np.random.default_rng(seed)
        for c in palette[1:]:
            cx, cy, r = rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.4)
            nse = B.textures.periodic_noise(n, 4, 3, seed=seed + int(r * 100))
            d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) + (nse - 0.5) * 0.15
            msk = np.clip((r - d) * 25, 0, 1)[..., None]
            img = img * (1 - msk) + np.array(c) * msk
        grain = B.textures.periodic_noise(n, 120, 1, seed=seed)
        img *= (0.94 + 0.06 * grain)[..., None]
        B.textures.save(name, img, B.TEX_DIR)
    B.TEX[name] = path
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    return m


def plane_uv(obj, scale):
    B.TEXTURED.setdefault('_tmp', None)
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = obj.matrix_world @ l.vert.co
            u, v = [(p.x, p.y), (p.x, p.z), (p.y, p.z)][[2, 1, 0].index(ax)]
            l[uvl].uv = (u / scale, v / scale)
    bm.to_mesh(me)
    bm.free()


def box(name, size, loc, mat, uv=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL')
        md.width = bevel
        md.segments = 2
        bpy.ops.object.modifier_apply(modifier='b')
    o.data.materials.append(mat)
    if uv == 'fit':
        me = o.data
        me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                me.uv_layers[0].data[li].uv = ((co.x - loc[0]) / size[0] + 0.5, (co.y - loc[1]) / size[1] + 0.5)
    elif uv:
        plane_uv(o, uv)
    return o


def plant(x, y, s=1.0, mats=None):
    pot = mats['saksi']
    leaf = mats['yaprak']
    prof = [(0.0, 0.0), (0.16, 0.0), (0.20, 0.42), (0.21, 0.45), (0.0, 0.45)]
    bm = bmesh.new()
    vs = []
    for r, z in prof:
        pass
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.16 * s, radius2=0.21 * s, depth=0.45 * s, location=(x, y, 0.225 * s))
    o = bpy.context.active_object
    o.data.materials.append(pot)
    md = o.modifiers.new('b', 'BEVEL'); md.width = 0.015; md.segments = 2
    bpy.ops.object.modifier_apply(modifier='b')
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.195 * s, depth=0.02, location=(x, y, 0.43 * s))
    bpy.context.active_object.data.materials.append(mats['toprak'])
    rng = np.random.default_rng(int(x * 7 + y * 13) % 1000)
    for i in range(14):
        ang = i * 2.39996 + rng.uniform(-0.2, 0.2)
        h = rng.uniform(0.6, 1.5) * s
        L = rng.uniform(0.35, 0.55) * s
        tilt = rng.uniform(35, 65)
        # sap
        top = Vector((x + math.cos(ang) * 0.25 * s * h, y + math.sin(ang) * 0.25 * s * h, 0.43 * s + h))
        base = Vector((x, y, 0.43 * s))
        d = top - base
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.008 * s, depth=d.length, location=(base + top) / 2)
        st = bpy.context.active_object
        st.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        st.data.materials.append(leaf)
        # yaprak: kivrik elips
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=4, size=1, location=(0, 0, 0))
        lf = bpy.context.active_object
        for v in lf.data.vertices:
            u = v.co.x + 0.5          # 0..1 boy
            w = v.co.y * 2            # -1..1 en
            width = math.sin(math.pi * min(max(u, 0), 1)) ** 0.8 * 0.5
            v.co.x = u * L
            v.co.y = w * width * L * 0.7
            v.co.z = -(u ** 2) * L * 0.35 + abs(w) * 0.03 * L
        lf.data.materials.append(leaf)
        lf.location = top
        lf.rotation_euler = (0, math.radians(-tilt) * 0.3, ang)
        md = lf.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.004
        bpy.ops.object.modifier_apply(modifier='sol')
        bpy.ops.object.shade_smooth()


def frame_art(x, y, z, w, h, art, mats):
    box('cerceve', (w + 0.06, 0.04, h + 0.06), (x, y, z), mats['siyah'])
    box('tuval', (w, 0.012, h), (x, y - 0.022, z), art, uv=None)
    o = bpy.context.active_object
    me = o.data
    me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            me.uv_layers[0].data[li].uv = ((co.x - (x - w / 2)) / w, (co.z - (z - h / 2)) / h)


LM_SIZE = int(os.environ.get('LM_SIZE', 4096))
LM_SAMPLES = int(os.environ.get('LM_SAMPLES', 400))


def isiklar():
    """Sitedeki tavan LED'leri ve ray spotlarina karsilik gelen fiziksel isiklar."""
    def L(tip, loc, enerji, renk=(1.0, 0.93, 0.84), rot=(0, 0, 0), **kw):
        bpy.ops.object.light_add(type=tip, location=loc, rotation=rot)
        o = bpy.context.active_object
        o.data.energy = enerji
        o.data.color = renk
        for k, v in kw.items():
            setattr(o.data, k, v)
        return o
    for i in range(N):
        c = i * SEC
        for yy in (-1.5, 0.5, 2.5):
            L('AREA', (c, yy, H - 0.04), 420, shape='RECTANGLE', size=SEC * 0.7, size_y=0.25)
        for k in range(6):
            sx = c - SEC * 0.35 + k * SEC * 0.14
            L('SPOT', (sx, 1.5, H - 0.2), 110, rot=(math.radians(-28), 0, 0), spot_size=math.radians(55),
              spot_blend=0.8, shadow_soft_size=0.05)
    # yatak odasi aplikleri, yemek sarkitlari, beyaz esya bandi
    for s in (-1, 1):
        L('POINT', (SEC + s * 1.35, DEPTH_BACK - 0.28, 1.45), 18, renk=(1.0, 0.82, 0.6), shadow_soft_size=0.09)
    for k in (-0.5, 0.0, 0.5):
        L('POINT', (2 * SEC + k, 1.0, H - 1.86), 30, renk=(1.0, 0.82, 0.6), shadow_soft_size=0.06)
    L('AREA', (3 * SEC, DEPTH_BACK - 0.2, 2.5), 250, shape='RECTANGLE', size=8.4, size_y=0.1,
      rot=(math.radians(-70), 0, 0))
    # acik on taraf: magaza vitrininden gelen gun isigi hissi
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.92, 0.95, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.6


def lightmap_bake(o):
    """Tum magazanin dolayli+dogrudan isigini (irradiance) ikinci UV'ye piser.
    Sitede MeshStandardMaterial.lightMap olarak kullanilir; gercek zamanli golge gerekmez."""
    import numpy as np
    me = o.data
    lm = me.uv_layers.new(name='LM')
    me.uv_layers.active = lm
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0015, area_weight=0.0)
    bpy.ops.uv.pack_islands(margin=0.0015, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    print('UV katmanlari', [u.name for u in me.uv_layers])
    me.uv_layers.active = me.uv_layers[0]
    lm.active_render = False
    me.uv_layers[0].active_render = True
    img = bpy.data.images.new('magaza_lm', LM_SIZE, LM_SIZE, alpha=False, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    eklenen = []
    for mat in me.materials:
        nt = mat.node_tree
        # mevcut doku dugumlerini ilk UV'ye sabitle
        for n in list(nt.nodes):
            if n.type == 'TEX_IMAGE' and not n.inputs['Vector'].links:
                u = nt.nodes.new('ShaderNodeUVMap')
                u.uv_map = me.uv_layers[0].name
                nt.links.new(u.outputs['UV'], n.inputs['Vector'])
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = img
        u = nt.nodes.new('ShaderNodeUVMap')
        u.uv_map = 'LM'
        nt.links.new(u.outputs['UV'], t.inputs['Vector'])
        nt.nodes.active = t
        eklenen.append((nt, t, u))
    isiklar()
    sc = bpy.context.scene
    B.gpu_ayarla()
    sc.cycles.samples = LM_SAMPLES
    sc.cycles.use_denoising = False
    sc.render.bake.use_pass_direct = True
    sc.render.bake.use_pass_indirect = True
    sc.render.bake.use_pass_color = False
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    print('LIGHTMAP bake basliyor', LM_SIZE, LM_SAMPLES)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=8, use_clear=True)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(LM_SIZE, LM_SIZE, 4)
    # irradiance -> [0,1]: /4 olcek, sonra gama 1/2.2 (karanlik bolgelerde hassasiyet). Sitede tersi uygulanir.
    rgb = np.clip(px[..., :3] / 4.0, 0, 1) ** (1 / 2.2)
    np.save(os.path.join(B.MODELING, 'out', 'magaza_lm.npy'), px[..., :3].astype(np.float16))
    out = bpy.data.images.new('magaza_lm_out', LM_SIZE, LM_SIZE, alpha=False)
    out.colorspace_settings.name = 'Non-Color'
    rgba = np.ones((LM_SIZE, LM_SIZE, 4), dtype=np.float32)
    rgba[..., :3] = rgb
    out.pixels.foreach_set(rgba.ravel())
    out.filepath_raw = os.path.join(B.MODELING, 'out', 'magaza_lm.png')
    out.file_format = 'PNG'
    out.save()
    for nt, t, u in eklenen:
        nt.nodes.remove(t)
        nt.nodes.remove(u)
    for l in [x for x in sc.objects if x.type == 'LIGHT']:
        bpy.data.objects.remove(l)
    print('LIGHTMAP tamam')


def build_store():
    B.reset()
    srgb = B.srgb
    mats = {
        'zemin': B.tex_mat('zemin', 'mermer'),
        'siva': B.plain('duvar', srgb((0.93, 0.92, 0.89)), 0.9),
        'tavan': B.plain('tavan', srgb((0.96, 0.96, 0.95)), 0.95),
        'led': B.plain('led_tavan', (1, 1, 1), 0.5, emissive=srgb((1.0, 0.93, 0.82)), estr=4.0),
        'siyah': B.plain('metal_siyah', srgb((0.05, 0.05, 0.05)), 0.4, 0.8),
        'ceviz': B.tex_mat('ahsap_ceviz', 'ceviz'),
        'mese': B.tex_mat('ahsap_mese', 'mese'),
        'saksi': B.plain('saksi', srgb((0.85, 0.83, 0.78)), 0.6),
        'toprak': B.plain('toprak', srgb((0.15, 0.10, 0.07)), 1.0),
        'yaprak': B.plain('yaprak', srgb((0.16, 0.36, 0.17)), 0.55),
        'beyaz_lake': B.plain('beyaz_lake', srgb((0.95, 0.95, 0.94)), 0.3),
        'hali1': B.tex_mat('hali_bej', 'hali', tint=srgb((0.92, 0.85, 0.74))),
        'hali2': B.tex_mat('hali_gri', 'hali', tint=srgb((0.70, 0.71, 0.73))),
        'yesil_duvar': B.plain('duvar_yesil', srgb((0.47, 0.55, 0.47)), 0.9),
        'mavi_duvar': B.plain('duvar_lacivert', srgb((0.20, 0.27, 0.36)), 0.9),
        'terra_duvar': B.plain('duvar_terra', srgb((0.72, 0.52, 0.42)), 0.9),
        'gri_duvar': B.plain('duvar_gri', srgb((0.80, 0.81, 0.82)), 0.9),
        'antrasit': B.plain('duvar_antrasit', srgb((0.22, 0.23, 0.25)), 0.85),
    }
    # zemin dokusu: zemin_col karo
    zm = bpy.data.materials['zemin']
    nt = zm.node_tree
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE':
            if 'mermer' in n.image.name:
                n.image = bpy.data.images.load(B.TEX['zemin_col'])
    zm['tex_kind'] = 'mermer'
    bsdf = nt.nodes['Principled BSDF']
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = bpy.data.images.load(B.TEX['zemin_nrm'])
    tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.18

    x0 = -SEC / 2
    x1 = SEC * (N - 1) + SEC / 2
    L = x1 - x0
    cx = (x0 + x1) / 2
    # zemin (2.4 m karo tekrari)
    box('zemin', (L, DEPTH_BACK - FRONT, 0.1), (cx, (DEPTH_BACK + FRONT) / 2, -0.05), mats['zemin'], uv=2.4)
    # tavan
    box('tavan', (L, DEPTH_BACK - FRONT, 0.1), (cx, (DEPTH_BACK + FRONT) / 2, H + 0.05), mats['tavan'])
    # yan duvarlar (uclar)
    for xx in (x0 - 0.06, x1 + 0.06):
        box('uc_duvar', (0.12, DEPTH_BACK - FRONT, H), (xx, (DEPTH_BACK + FRONT) / 2, H / 2), mats['siva'], uv=1.5)

    accents = ['yesil_duvar', 'mavi_duvar', 'terra_duvar', 'gri_duvar', 'antrasit']
    for i in range(N):
        c = i * SEC
        # arka duvar (bolum rengi)
        box('arka%d' % i, (SEC, 0.12, H), (c, DEPTH_BACK + 0.06, H / 2), mats[accents[i]])
        # supurgelik
        box('supurgelik%d' % i, (SEC, 0.02, 0.08), (c, DEPTH_BACK - 0.01, 0.04), mats['beyaz_lake'])
        # bolme duvarlar (kismi derinlik)
        if i < N - 1:
            box('bolme%d' % i, (0.14, 3.4, H), (c + SEC / 2, DEPTH_BACK - 1.7, H / 2), mats['siva'], uv=1.5)
            box('bolme_kapak%d' % i, (0.16, 0.04, H), (c + SEC / 2, DEPTH_BACK - 3.4, H / 2), mats['ceviz'], uv=1.4)
        # tavan LED cizgileri
        for yy in (-1.5, 0.5, 2.5):
            box('led%d' % i, (SEC * 0.7, 0.06, 0.02), (c, yy, H - 0.01), mats['led'])
        # ray spotlar
        box('ray%d' % i, (SEC * 0.8, 0.04, 0.04), (c, 1.5, H - 0.02), mats['siyah'])
        for k in range(6):
            sx = c - SEC * 0.35 + k * SEC * 0.14
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.04, depth=0.14, location=(sx, 1.5, H - 0.12), rotation=(math.radians(25), 0, 0))
            bpy.context.active_object.data.materials.append(mats['siyah'])

    # 0: oturma odasi - ahsap cita panel arka duvar, hali, bitki, tablo
    for k in range(40):
        box('cita', (0.05, 0.03, H - 0.3), (-2.0 + k * 0.1, DEPTH_BACK - 0.015, (H - 0.3) / 2 + 0.15), mats['ceviz'], uv=1.4)
    box('hali', (3.8, 2.8, 0.012), (-0.6, 1.2, 0.006), mats['hali1'], uv='fit')
    plant(-4.2, 3.0, 1.1, mats)
    plant(4.3, 2.9, 0.9, mats)
    frame_art(3.0, DEPTH_BACK - 0.02, 1.75, 1.0, 1.3, wall_art('tablo1', 3, [(0.92, 0.88, 0.80), (0.75, 0.45, 0.30), (0.25, 0.35, 0.30), (0.85, 0.70, 0.45)]), mats)

    # 1: yatak odasi
    c = SEC
    box('hali_y', (3.0, 2.4, 0.012), (c, 1.4, 0.006), mats['hali2'], uv='fit')
    frame_art(c - 2.6, DEPTH_BACK - 0.02, 1.8, 0.8, 1.0, wall_art('tablo2', 11, [(0.85, 0.87, 0.90), (0.40, 0.50, 0.65), (0.90, 0.80, 0.70)]), mats)
    frame_art(c + 2.6, DEPTH_BACK - 0.02, 1.8, 0.8, 1.0, wall_art('tablo3', 17, [(0.88, 0.86, 0.84), (0.70, 0.62, 0.55), (0.30, 0.36, 0.48)]), mats)
    plant(c + 4.3, 3.0, 0.8, mats)
    # duvar aplikleri
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.09, location=(c + s * 1.35, DEPTH_BACK - 0.15, 1.45))
        bpy.context.active_object.data.materials.append(B.plain('aplik', (1, 1, 1), 0.3, emissive=srgb((1.0, 0.85, 0.65)), estr=6.0))

    # 2: yemek odasi - sarkit lamba, hali
    c = 2 * SEC
    box('hali_ye', (3.0, 2.8, 0.012), (c, 1.0, 0.006), mats['hali1'], uv='fit')
    for k in (-0.5, 0.0, 0.5):
        box('kablo', (0.006, 0.006, 1.6), (c + k, 1.0, H - 0.8), mats['siyah'])
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.2, radius2=0.04, depth=0.22, location=(c + k, 1.0, H - 1.68))
        bpy.context.active_object.data.materials.append(B.plain('sarkit', srgb((0.85, 0.68, 0.38)), 0.25, 1.0))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.06, location=(c + k, 1.0, H - 1.79))
        bpy.context.active_object.data.materials.append(bpy.data.materials['aplik'])
    plant(c - 4.2, 3.0, 1.0, mats)
    frame_art(c, DEPTH_BACK - 0.02, 2.05, 1.6, 0.9, wall_art('tablo4', 23, [(0.93, 0.90, 0.85), (0.55, 0.62, 0.50), (0.80, 0.55, 0.40), (0.20, 0.25, 0.22)]), mats)

    # 3: beyaz esya - beyaz sergi platformu + isikli ust bant
    c = 3 * SEC
    box('platform_be', (8.4, 1.3, 0.10), (c, DEPTH_BACK - 0.75, 0.05), mats['beyaz_lake'], bevel=0.01)
    box('isik_bandi', (8.4, 0.05, 0.06), (c, DEPTH_BACK - 0.05, 2.55), mats['led'])
    plant(c + 4.4, 1.0, 0.8, mats)

    # 4: elektronik - koyu duvar, TV konsolu, klima duvari
    c = 4 * SEC
    box('tv_konsol', (3.4, 0.5, 0.5), (c - 1.4, DEPTH_BACK - 0.45, 0.25), mats['beyaz_lake'], bevel=0.01)
    box('konsol_led', (3.3, 0.02, 0.01), (c - 1.4, DEPTH_BACK - 0.71, 0.01), mats['led'])
    box('klima_panel', (2.0, 0.04, 1.6), (c + 2.4, DEPTH_BACK - 0.02, 1.9), mats['gri_duvar'])
    box('podyum', (1.1, 1.1, 0.08), (c + 1.6, 1.0, 0.04), mats['beyaz_lake'], bevel=0.01)
    plant(c - 4.3, 3.0, 0.9, mats)

    # disa aktar
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in meshes:
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)
    for o in meshes:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
        while len(o.data.uv_layers) > 1:
            o.data.uv_layers.remove(o.data.uv_layers[-1])
        o.data.uv_layers[0].name = 'UVMap'
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = 'magaza'
    lightmap_bake(o)
    path = os.path.join(B.PUBLIC, 'magaza.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_image_format='AUTO')
    print('EXPORT magaza', os.path.getsize(path) // 1024, 'KB')


if __name__ == '__main__':
    build_store()
