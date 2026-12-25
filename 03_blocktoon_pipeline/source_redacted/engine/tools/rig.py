# rig.py — базовые детали сцены: скруглённые бруски, пустышки-суставы, родитель без сдвига, sRGB.
import bpy, math, random

from mathutils import Vector, Quaternion, Matrix

def srgb(r, g, b):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)

def rbox(name, size, loc, material, r=0.2, parent=None, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    # ВНИМАНИЕ: у transform_apply location/rotation по умолчанию True — без явного False
    # позиция уходит в меш, и деталь вращается вокруг центра мира
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot: o.rotation_euler = rot
    if r:
        bv = o.modifiers.new("bevel", "BEVEL"); bv.width = min(r, min(size) / 2 - 0.005); bv.segments = 8
        bv.limit_method = "NONE"
        for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(material)
    if parent: keep_parent(o, parent)
    return o

def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    o.location = loc; o.empty_display_size = 0.3; o.rotation_mode = "QUATERNION"
    if parent: keep_parent(o, parent)
    return o

def keep_parent(child, parent):
    # родитель без сдвига: ребёнок остаётся на своём месте в мире
    bpy.context.view_layer.update()
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = mw

def all_fcurves(o):
    if not (o.animation_data and o.animation_data.action): return []
    act = o.animation_data.action
    try:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out
    except AttributeError:
        return list(act.fcurves)
