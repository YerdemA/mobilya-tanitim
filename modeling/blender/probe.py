import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for o in bpy.context.scene.objects:
    print(o.name, o.type, o.parent.name if o.parent else None, [m.name for m in getattr(o.data,'materials',[])] if o.type=='MESH' else '', o.dimensions[:] , len(o.data.uv_layers) if o.type=='MESH' else '')
