import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
ids = sys.argv[sys.argv.index('--') + 1:]
pub = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'public', 'models')
outd = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out', 'preview')
os.makedirs(outd, exist_ok=True)
for pid in ids:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=os.path.join(pub, pid + '.glb'))
    obs = [o for o in sc.objects if o.type == 'MESH']
    for o in obs:
        for m in o.data.materials:
            if m and m.name.startswith('ANA'):
                nt = m.node_tree
                b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
                inp = b.inputs['Base Color']
                if inp.links:
                    src = inp.links[0].from_socket
                    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
                    mx.inputs['Factor'].default_value = 1; mx.inputs[7].default_value = (0.42, 0.38, 0.33, 1)
                    nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], inp)
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2; r = (mx - mn).length / 2
    bpy.ops.mesh.primitive_plane_add(size=50)
    fl = bpy.context.active_object; m = bpy.data.materials.new('f'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.6, 0.58, 0.55, 1); fl.data.materials.append(m)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.82, 0.85, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    bpy.ops.object.light_add(type='AREA', location=(c.x - 2*r, c.y - 3*r, c.z + 3*r)); L = bpy.context.active_object; L.data.energy = 400 * r * r; L.data.size = 3 * r
    L.rotation_euler = (Vector((c.x, c.y, c.z)) - L.location).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = c + Vector((1.3 * r, -2.6 * r, 1.1 * r)); cam.lens = 50
    co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
    import build as _b; _b.gpu_ayarla();
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'GPU'; sc.cycles.use_denoising = True
    sc.render.resolution_x = 960; sc.render.resolution_y = 720
    sc.render.filepath = os.path.join(outd, pid + '.png')
    bpy.ops.render.render(write_still=True)
