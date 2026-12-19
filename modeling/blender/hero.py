"""Hero gorseli: oturma odasi bolumunu Cycles ile render eder -> public/img/hero.jpg"""
import bpy
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PUB = os.path.join(ROOT, 'public')
data = json.load(open(os.path.join(PUB, 'data', 'magaza.json'), encoding='utf8'))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def hex_lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c]


def tint(objs, color):
    for o in objs:
        if o.type != 'MESH':
            continue
        for i, m in enumerate(o.data.materials):
            if not m or not m.name.startswith('ANA'):
                continue
            m = m.copy()
            o.data.materials[i] = m
            nt = m.node_tree
            b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            inp = b.inputs['Base Color']
            if inp.links:
                src = inp.links[0].from_socket
                mix = nt.nodes.new('ShaderNodeMix')
                mix.data_type = 'RGBA'
                mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = 1
                nt.links.new(src, mix.inputs[6])
                mix.inputs[7].default_value = (*color, 1)
                nt.links.new(mix.outputs[2], inp)
            else:
                inp.default_value = (*color, 1)


bpy.ops.import_scene.gltf(filepath=os.path.join(PUB, 'models', 'magaza.glb'))
for u in data['urunler']:
    if u['bolum'] not in ('oturma',):
        continue
    for k in u['konumlar']:
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(PUB, 'models', u['id'] + '.glb'))
        new = [o for o in sc.objects if o not in before]
        root = [o for o in new if o.parent is None]
        for r in root:
            r.location = (k[0], -k[1], k[3] if len(k) > 3 else 0)
            r.rotation_mode = 'XYZ'
            r.rotation_euler = (0, 0, math.radians(k[2]))
        tint(new, hex_lin(u['secenekler'][0]['renk']))

# isiklar: tavan alan isiklari + pencere hissi
for x in (-3, 0, 3):
    for y in (-1.5, 1.0):
        bpy.ops.object.light_add(type='AREA', location=(x, y, 3.3))
        l = bpy.context.active_object
        l.data.energy = 180
        l.data.size = 1.2
        l.data.color = (1.0, 0.92, 0.82)
bpy.ops.object.light_add(type='AREA', location=(4.5, -4.0, 2.2))
l = bpy.context.active_object
l.data.energy = 900
l.data.size = 4
l.data.color = (1.0, 0.95, 0.88)
l.rotation_euler = (math.radians(70), 0, math.radians(50))
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.85, 0.82, 0.78, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.4

cam = bpy.data.cameras.new('cam')
cam.lens = 28
co = bpy.data.objects.new('cam', cam)
sc.collection.objects.link(co)
sc.camera = co
co.location = (2.6, -4.4, 1.45)
from mathutils import Vector  # noqa: E402
tgt = Vector((0.2, 1.2, 0.75))
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()

sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
dev = 'NONE'
for t in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = t
        prefs.get_devices()
        if any(d.type == t for d in prefs.devices):
            dev = t
            break
    except Exception:
        pass
if dev != 'NONE':
    for d in prefs.devices:
        d.use = d.type == dev
    sc.cycles.device = 'GPU'
print('CIHAZ', dev)
sc.cycles.samples = 160
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -0.9
sc.render.resolution_x = 1920
sc.render.resolution_y = 1080
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 82
os.makedirs(os.path.join(PUB, 'img'), exist_ok=True)
sc.render.filepath = os.path.join(PUB, 'img', 'hero.jpg')
bpy.ops.render.render(write_still=True)
