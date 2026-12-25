import bpy, sys
sc = bpy.context.scene
a = sys.argv[sys.argv.index("--") + 1:]
fr = [int(x) for x in a[0].split(",")]; names = a[1:]
roots = {o.name: o for o in bpy.data.objects if o.type == "EMPTY" and o.name.split(".")[0] == "Char" and o.parent is None}
for f in fr:
    sc.frame_set(f)
    for n in names:
        o = bpy.data.objects.get(n)
        if o: print("PROBE", f, n, tuple(round(v, 2) for v in o.matrix_world.translation), tuple(round(v, 2) for v in o.matrix_world.to_scale()), o.hide_render)
    if "ROOTS" in names:
        for rn, r in roots.items(): print("PROBE", f, rn, tuple(round(v, 1) for v in r.matrix_world.translation), round(r.matrix_world.to_scale().z, 2))
