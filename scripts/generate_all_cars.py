"""
Generate all 66 official 'art of rally' cars (Group 2, 3, 4, B, S, A + Bonus/Vans/Trucks)
with authentic in-game names, distinct era silhouettes, color-blocked liveries,
and physics-ready wheel pivots (Wheel_FL/FR/RL/RR, or 3/6 wheels for special vehicles).

Outputs:
  assets/custom/cars/<group>/<slug>.glb & .blend
  assets/custom/cars/cars_manifest.json
  renders/cars_roster_part1.png, cars_roster_part2.png, cars_roster_part3.png
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

BASE_DIR = "/Users/swastik/Documents/art of rally"
CARS_ROOT = os.path.join(BASE_DIR, "assets", "custom", "cars")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(CARS_ROOT, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.40, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def box_mesh(name, size_xyz, center, mat, rot=(0, 0, 0), bevel=0.018):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, sx * 0.22, sy * 0.22, sz * 0.22),
            segments=1,
            affect="EDGES",
        )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def loft_body(name, stations, mat, bevel=0.025):
    """stations: [(y, zb, zt, hwb, hwt), ...]"""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for y, zb, zt, hwb, hwt in stations:
        rings.append((
            bm.verts.new((-hwb, y, zb)),
            bm.verts.new((hwb, y, zb)),
            bm.verts.new((hwt, y, zt)),
            bm.verts.new((-hwt, y, zt)),
        ))
    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        bm.faces.new((a0, a1, b1, b0))
        bm.faces.new((a1, a2, b2, b1))
        bm.faces.new((a2, a3, b3, b2))
        bm.faces.new((a3, a0, b0, b3))
    f0, f1, f2, f3 = rings[0]
    bm.faces.new((f3, f2, f1, f0))
    l0, l1, l2, l3 = rings[-1]
    bm.faces.new((l0, l1, l2, l3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    return obj


def lamp_cyl(name, r, d, pos, mat):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=r, radius2=r * 0.9, depth=d)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 4, "X"))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = pos
    obj.data.materials.append(mat)
    return obj


def make_wheel(name, radius, width, m_tire, m_rim, m_hub, is_left=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=radius, radius2=radius, depth=width)
    rot_y = Matrix.Rotation(math.pi / 2, 4, "Y")
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot_y)
    for f in bm.faces:
        f.material_index = 0

    side = -1.0 if is_left else 1.0
    rim_r = radius * 0.60
    rv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=rim_r, radius2=rim_r, depth=width * 0.92)["verts"]
    bmesh.ops.rotate(bm, verts=rv, cent=(0, 0, 0), matrix=rot_y)
    bmesh.ops.translate(bm, verts=rv, vec=(side * width * 0.06, 0, 0))
    for v in rv:
        for f in v.link_faces:
            f.material_index = 1

    hv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=rim_r * 0.35, radius2=rim_r * 0.35, depth=width * 1.04)["verts"]
    bmesh.ops.rotate(bm, verts=hv, cent=(0, 0, 0), matrix=rot_y)
    for v in hv:
        for f in v.link_faces:
            f.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(m_tire)
    obj.data.materials.append(m_rim)
    obj.data.materials.append(m_hub)
    return obj


def link_child(obj, parent, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)
    obj.parent = parent


# Archetype dimension presets: (length_scale, width_scale, height_scale, wheel_r, wheelbase_f, wheelbase_r)
ARCHETYPES = {
    "compact_hatch": (0.86, 0.92, 0.98, 0.27, 1.02, -1.00),
    "classic_coupe": (1.00, 0.94, 0.96, 0.29, 1.18, -1.16),
    "rear_911":      (0.98, 0.95, 0.94, 0.30, 1.14, -1.12),
    "wedge_mid":     (0.96, 1.00, 0.86, 0.30, 1.08, -1.10),
    "box_sedan":     (1.06, 0.98, 1.00, 0.30, 1.24, -1.22),
    "hot_hatch_b":   (0.92, 1.02, 0.98, 0.31, 1.12, -1.08),
    "group_b_coupe": (1.00, 1.05, 0.98, 0.32, 1.16, -1.14),
    "group_s_proto": (1.02, 1.06, 0.88, 0.32, 1.18, -1.16),
    "group_a_wrc":   (1.04, 1.02, 0.98, 0.31, 1.24, -1.20),
    "kei_truck":     (0.86, 0.86, 1.10, 0.26, 0.96, -0.96),
    "rally_van":     (1.16, 1.08, 1.42, 0.34, 1.38, -1.32),
    "dakar_truck":   (1.48, 1.26, 1.95, 0.52, 1.85, -1.75),
    "log_truck":     (1.78, 1.24, 1.85, 0.46, 2.10, -1.20),
    "trike":         (0.76, 0.78, 1.05, 0.23, 0.92, -0.82),
}


# Complete 66 official cars from art of rally
CAR_ROSTER = [
    # --- Group 2 (8) ---
    {"name": "the esky v1",     "slug": "the_esky_v1",     "group": "group_2", "real": "1968 Ford Escort RS1600",       "arch": "classic_coupe", "c1": (0.94, 0.93, 0.89), "c2": (0.10, 0.32, 0.75), "c3": (0.86, 0.16, 0.14), "rim": "white",  "wing": "lip",  "pods": 2, "scoop": False},
    {"name": "the meanie",      "slug": "the_meanie",      "group": "group_2", "real": "1965 Austin Mini Cooper S",     "arch": "compact_hatch", "c1": (0.82, 0.14, 0.12), "c2": (0.95, 0.95, 0.92), "c3": (0.12, 0.12, 0.12), "rim": "silver", "wing": "none", "pods": 2, "scoop": False},
    {"name": "la montaine",     "slug": "la_montaine",     "group": "group_2", "real": "1969 Alpine A110",              "arch": "wedge_mid",     "c1": (0.08, 0.36, 0.78), "c2": (0.95, 0.95, 0.93), "c3": (0.88, 0.20, 0.16), "rim": "silver", "wing": "none", "pods": 4, "scoop": False},
    {"name": "das 220",         "slug": "das_220",         "group": "group_2", "real": "1971 BMW 2002 Ti",              "arch": "classic_coupe", "c1": (0.92, 0.42, 0.08), "c2": (0.10, 0.10, 0.12), "c3": (0.95, 0.95, 0.92), "rim": "silver", "wing": "lip",  "pods": 2, "scoop": False},
    {"name": "das 119i",        "slug": "das_119i",        "group": "group_2", "real": "1967 Porsche 911",              "arch": "rear_911",      "c1": (0.92, 0.78, 0.12), "c2": (0.12, 0.12, 0.14), "c3": (0.86, 0.16, 0.14), "rim": "silver", "wing": "none", "pods": 4, "scoop": False},
    {"name": "le gorde",        "slug": "le_gorde",        "group": "group_2", "real": "1967 Renault 8 Gordini",        "arch": "box_sedan",     "c1": (0.10, 0.40, 0.82), "c2": (0.96, 0.96, 0.94), "c3": (0.95, 0.76, 0.14), "rim": "white",  "wing": "none", "pods": 2, "scoop": False},
    {"name": "la regina",       "slug": "la_regina",       "group": "group_2", "real": "1969 Lancia Fulvia Coupe",      "arch": "classic_coupe", "c1": (0.76, 0.12, 0.14), "c2": (0.12, 0.12, 0.13), "c3": (0.94, 0.90, 0.80), "rim": "silver", "wing": "none", "pods": 2, "scoop": False},
    {"name": "the rotary kei",  "slug": "the_rotary_kei",  "group": "group_2", "real": "Honda Acty (Rotary Kei)",     "arch": "kei_truck",     "c1": (0.94, 0.94, 0.90), "c2": (0.86, 0.20, 0.14), "c3": (0.14, 0.34, 0.68), "rim": "white",  "wing": "none", "pods": 2, "scoop": False},

    # --- Group 3 (10) ---
    {"name": "the esky v2",     "slug": "the_esky_v2",     "group": "group_3", "real": "1977 Ford Escort RS1800",       "arch": "classic_coupe", "c1": (0.95, 0.94, 0.90), "c2": (0.08, 0.28, 0.72), "c3": (0.14, 0.64, 0.86), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "il nonno 313",    "slug": "il_nonno_313",    "group": "group_3", "real": "1976 Fiat 131 Abarth",          "arch": "box_sedan",     "c1": (0.94, 0.94, 0.92), "c2": (0.08, 0.48, 0.24), "c3": (0.88, 0.14, 0.12), "rim": "gold",   "wing": "lip",  "pods": 4, "scoop": True},
    {"name": "the rotary 3",    "slug": "the_rotary_3",    "group": "group_3", "real": "1975 Mazda RX-3",               "arch": "classic_coupe", "c1": (0.14, 0.56, 0.28), "c2": (0.95, 0.78, 0.12), "c3": (0.94, 0.94, 0.92), "rim": "gold",   "wing": "lip",  "pods": 2, "scoop": False},
    {"name": "la wedge",        "slug": "la_wedge",        "group": "group_3", "real": "1974 Lancia Stratos",           "arch": "wedge_mid",     "c1": (0.95, 0.95, 0.93), "c2": (0.06, 0.48, 0.24), "c3": (0.88, 0.14, 0.12), "rim": "gold",   "wing": "lip",  "pods": 4, "scoop": True},
    {"name": "il cavallo 803",  "slug": "il_cavallo_803",  "group": "group_3", "real": "1977 Ferrari 308 GTB",          "arch": "wedge_mid",     "c1": (0.86, 0.12, 0.10), "c2": (0.95, 0.95, 0.92), "c3": (0.10, 0.28, 0.68), "rim": "gold",   "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "das 119e",        "slug": "das_119e",        "group": "group_3", "real": "1978 Porsche 911 SC Safari",    "arch": "rear_911",      "c1": (0.94, 0.93, 0.88), "c2": (0.88, 0.14, 0.14), "c3": (0.10, 0.26, 0.58), "rim": "white",  "wing": "tall", "pods": 4, "scoop": False},
    {"name": "la hepta",        "slug": "la_hepta",        "group": "group_3", "real": "1973 Renault 17 TL",            "arch": "classic_coupe", "c1": (0.92, 0.72, 0.12), "c2": (0.14, 0.14, 0.16), "c3": (0.94, 0.94, 0.92), "rim": "silver", "wing": "lip",  "pods": 2, "scoop": False},
    {"name": "the pebble v1",   "slug": "the_pebble_v1",   "group": "group_3", "real": "1974 Skoda 200 RS",             "arch": "classic_coupe", "c1": (0.94, 0.94, 0.92), "c2": (0.84, 0.16, 0.14), "c3": (0.12, 0.36, 0.72), "rim": "white",  "wing": "lip",  "pods": 2, "scoop": False},
    {"name": "the pebble v2",   "slug": "the_pebble_v2",   "group": "group_3", "real": "1975 Skoda 130 RS",             "arch": "classic_coupe", "c1": (0.94, 0.94, 0.92), "c2": (0.14, 0.42, 0.76), "c3": (0.88, 0.18, 0.14), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "the zetto",       "slug": "the_zetto",       "group": "group_3", "real": "1971 Datsun 240Z",              "arch": "wedge_mid",     "c1": (0.86, 0.18, 0.12), "c2": (0.12, 0.12, 0.13), "c3": (0.94, 0.94, 0.90), "rim": "silver", "wing": "lip",  "pods": 4, "scoop": False},

    # --- Group 4 (10) ---
    {"name": "le cinq",         "slug": "le_cinq",         "group": "group_4", "real": "1980 Renault 5 Turbo",          "arch": "hot_hatch_b",   "c1": (0.94, 0.76, 0.10), "c2": (0.12, 0.12, 0.14), "c3": (0.94, 0.94, 0.92), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": True},
    {"name": "das whip",        "slug": "das_whip",        "group": "group_4", "real": "1987 BMW M3",                   "arch": "box_sedan",     "c1": (0.94, 0.94, 0.92), "c2": (0.12, 0.36, 0.76), "c3": (0.86, 0.16, 0.14), "rim": "white",  "wing": "tall", "pods": 2, "scoop": False},
    {"name": "turbo brick",     "slug": "turbo_brick",     "group": "group_4", "real": "1986 Volvo 240 Turbo",          "arch": "box_sedan",     "c1": (0.94, 0.93, 0.89), "c2": (0.10, 0.32, 0.66), "c3": (0.92, 0.74, 0.14), "rim": "silver", "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "das uberwhip",    "slug": "das_uberwhip",    "group": "group_4", "real": "1981 BMW M1",                   "arch": "wedge_mid",     "c1": (0.94, 0.94, 0.92), "c2": (0.12, 0.34, 0.74), "c3": (0.88, 0.16, 0.14), "rim": "gold",   "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the cozzie sr5",  "slug": "the_cozzie_sr5",  "group": "group_4", "real": "1987 Ford Sierra RS Cosworth",  "arch": "classic_coupe", "c1": (0.94, 0.94, 0.92), "c2": (0.14, 0.42, 0.78), "c3": (0.88, 0.16, 0.16), "rim": "white",  "wing": "tall", "pods": 4, "scoop": False},
    {"name": "the original",    "slug": "the_original",    "group": "group_4", "real": "1985 Toyota AE86 Trueno",       "arch": "classic_coupe", "c1": (0.95, 0.95, 0.93), "c2": (0.12, 0.12, 0.14), "c3": (0.86, 0.16, 0.14), "rim": "silver", "wing": "lip",  "pods": 2, "scoop": False},
    {"name": "la super montaine","slug":"la_super_montaine","group":"group_4", "real": "1977 Alpine A310",              "arch": "wedge_mid",     "c1": (0.10, 0.38, 0.78), "c2": (0.94, 0.94, 0.92), "c3": (0.88, 0.18, 0.16), "rim": "gold",   "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "la longana",      "slug": "la_longana",      "group": "group_4", "real": "1980 Alfa Romeo Alfetta",       "arch": "box_sedan",     "c1": (0.84, 0.14, 0.12), "c2": (0.94, 0.94, 0.92), "c3": (0.12, 0.46, 0.24), "rim": "gold",   "wing": "lip",  "pods": 2, "scoop": False},
    {"name": "the gazelle",     "slug": "the_gazelle",     "group": "group_4", "real": "1980 Datsun 160J",              "arch": "box_sedan",     "c1": (0.94, 0.93, 0.89), "c2": (0.14, 0.34, 0.70), "c3": (0.88, 0.16, 0.14), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "das scholar",     "slug": "das_scholar",     "group": "group_4", "real": "1981 Opel Ascona 400",          "arch": "box_sedan",     "c1": (0.94, 0.94, 0.92), "c2": (0.92, 0.74, 0.10), "c3": (0.28, 0.28, 0.30), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": False},

    # --- Group B (17) ---
    {"name": "the 4r6",         "slug": "the_4r6",         "group": "group_b", "real": "1986 MG Metro 6R4",             "arch": "hot_hatch_b",   "c1": (0.94, 0.94, 0.92), "c2": (0.08, 0.30, 0.68), "c3": (0.88, 0.14, 0.12), "rim": "white",  "wing": "box",  "pods": 4, "scoop": True},
    {"name": "le 502",          "slug": "le_502",          "group": "group_b", "real": "1985 Peugeot 205 T16",          "arch": "hot_hatch_b",   "c1": (0.95, 0.94, 0.92), "c2": (0.12, 0.36, 0.76), "c3": (0.88, 0.16, 0.14), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "das hammer v1",   "slug": "das_hammer_v1",   "group": "group_b", "real": "1981 Audi quattro",             "arch": "group_b_coupe", "c1": (0.94, 0.93, 0.89), "c2": (0.24, 0.24, 0.26), "c3": (0.86, 0.18, 0.14), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "das hammer v2",   "slug": "das_hammer_v2",   "group": "group_b", "real": "1985 Audi Sport quattro S1",    "arch": "group_b_coupe", "c1": (0.94, 0.93, 0.89), "c2": (0.95, 0.72, 0.08), "c3": (0.28, 0.29, 0.31), "rim": "white",  "wing": "box",  "pods": 4, "scoop": True},
    {"name": "il gorilla 4s",   "slug": "il_gorilla_4s",   "group": "group_b", "real": "1986 Lancia Delta S4",          "arch": "hot_hatch_b",   "c1": (0.94, 0.94, 0.92), "c2": (0.12, 0.34, 0.74), "c3": (0.88, 0.14, 0.12), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the cozzie sr2",  "slug": "the_cozzie_sr2",  "group": "group_b", "real": "1985 Ford RS200",               "arch": "wedge_mid",     "c1": (0.95, 0.95, 0.93), "c2": (0.10, 0.38, 0.82), "c3": (0.86, 0.16, 0.14), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the cozzie sr71", "slug": "the_cozzie_sr71", "group": "group_b", "real": "1982 Ford Escort RS1700T",      "arch": "classic_coupe", "c1": (0.94, 0.94, 0.92), "c2": (0.14, 0.44, 0.80), "c3": (0.12, 0.12, 0.14), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the rotary b7",   "slug": "the_rotary_b7",   "group": "group_b", "real": "1984 Mazda RX-7 Group B",       "arch": "wedge_mid",     "c1": (0.94, 0.94, 0.92), "c2": (0.14, 0.56, 0.28), "c3": (0.88, 0.16, 0.14), "rim": "gold",   "wing": "tall", "pods": 4, "scoop": False},
    {"name": "das hammer v3",   "slug": "das_hammer_v3",   "group": "group_b", "real": "1984 Audi Sport quattro RS001", "arch": "group_b_coupe", "c1": (0.94, 0.93, 0.89), "c2": (0.86, 0.16, 0.14), "c3": (0.16, 0.16, 0.18), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "il monster",      "slug": "il_monster",      "group": "group_b", "real": "1984 Lancia 037 Rally",         "arch": "wedge_mid",     "c1": (0.95, 0.95, 0.93), "c2": (0.12, 0.34, 0.76), "c3": (0.88, 0.14, 0.12), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "il cavallo 882",  "slug": "il_cavallo_882",  "group": "group_b", "real": "1986 Ferrari 288 GTO Evo",      "arch": "wedge_mid",     "c1": (0.88, 0.12, 0.10), "c2": (0.12, 0.12, 0.13), "c3": (0.95, 0.82, 0.16), "rim": "gold",   "wing": "tall", "pods": 4, "scoop": True},
    {"name": "le cinq b",       "slug": "le_cinq_b",       "group": "group_b", "real": "1985 Renault 5 Maxi Turbo",     "arch": "hot_hatch_b",   "c1": (0.94, 0.94, 0.92), "c2": (0.94, 0.72, 0.10), "c3": (0.10, 0.34, 0.76), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the king of africa","slug":"the_king_of_africa","group":"group_b","real":"1983 Toyota Celica Twin-Cam",  "arch": "group_b_coupe", "c1": (0.94, 0.94, 0.92), "c2": (0.86, 0.16, 0.14), "c3": (0.94, 0.72, 0.10), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": False},
    {"name": "das 559",         "slug": "das_559",         "group": "group_b", "real": "1985 Porsche 959 Rally Raid",   "arch": "rear_911",      "c1": (0.94, 0.94, 0.92), "c2": (0.10, 0.28, 0.64), "c3": (0.90, 0.68, 0.16), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the hyena",       "slug": "the_hyena",       "group": "group_b", "real": "1983 Nissan 240RS",             "arch": "group_b_coupe", "c1": (0.94, 0.94, 0.92), "c2": (0.12, 0.34, 0.72), "c3": (0.86, 0.16, 0.14), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": True},
    {"name": "das uberspeedvan","slug": "das_uberspeedvan","group": "group_b", "real": "1984 VW LT 35 Support Van",     "arch": "rally_van",     "c1": (0.94, 0.94, 0.92), "c2": (0.94, 0.70, 0.10), "c3": (0.24, 0.25, 0.28), "rim": "white",  "wing": "box",  "pods": 4, "scoop": True},
    {"name": "das maestro",     "slug": "das_maestro",     "group": "group_b", "real": "1984 Opel Manta 400",           "arch": "group_b_coupe", "c1": (0.94, 0.94, 0.92), "c2": (0.94, 0.76, 0.10), "c3": (0.22, 0.22, 0.24), "rim": "white",  "wing": "tall", "pods": 4, "scoop": False},

    # --- Group S (8) ---
    {"name": "das eibenhammer", "slug": "das_eibenhammer", "group": "group_s", "real": "1986 Audi quattro RS 002",      "arch": "group_s_proto", "c1": (0.95, 0.95, 0.93), "c2": (0.94, 0.74, 0.10), "c3": (0.84, 0.14, 0.12), "rim": "white",  "wing": "box",  "pods": 4, "scoop": True},
    {"name": "the rotary s7",   "slug": "the_rotary_s7",   "group": "group_s", "real": "1986 Mazda RX-7 Group S",       "arch": "group_s_proto", "c1": (0.94, 0.94, 0.92), "c2": (0.12, 0.42, 0.78), "c3": (0.88, 0.16, 0.14), "rim": "gold",   "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the umibozu",     "slug": "the_umibozu",     "group": "group_s", "real": "1985 Toyota 222D",              "arch": "group_s_proto", "c1": (0.12, 0.12, 0.14), "c2": (0.88, 0.16, 0.14), "c3": (0.95, 0.76, 0.12), "rim": "gold",   "wing": "tall", "pods": 4, "scoop": True},
    {"name": "il gorilla e1",   "slug": "il_gorilla_e1",   "group": "group_s", "real": "1986 Lancia ECV",               "arch": "group_s_proto", "c1": (0.95, 0.95, 0.93), "c2": (0.86, 0.14, 0.12), "c3": (0.12, 0.34, 0.76), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "le 504",          "slug": "le_504",          "group": "group_s", "real": "1987 Peugeot 405 Turbo 16",     "arch": "group_s_proto", "c1": (0.94, 0.76, 0.10), "c2": (0.12, 0.34, 0.76), "c3": (0.88, 0.16, 0.14), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "il gorilla e2",   "slug": "il_gorilla_e2",   "group": "group_s", "real": "1988 Lancia ECV 2",             "arch": "group_s_proto", "c1": (0.94, 0.94, 0.92), "c2": (0.88, 0.16, 0.14), "c3": (0.12, 0.42, 0.24), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "das superbaus",   "slug": "das_superbaus",   "group": "group_s", "real": "1986 Opel Kadett Rallye 4x4",   "arch": "hot_hatch_b",   "c1": (0.94, 0.94, 0.92), "c2": (0.94, 0.74, 0.10), "c3": (0.14, 0.14, 0.16), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the t22",         "slug": "the_t22",         "group": "group_s", "real": "1987 Lada Samara S-proto",      "arch": "group_s_proto", "c1": (0.86, 0.16, 0.14), "c2": (0.94, 0.94, 0.92), "c3": (0.94, 0.76, 0.12), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},

    # --- Group A (6) ---
    {"name": "il gorillona",    "slug": "il_gorillona",    "group": "group_a", "real": "1992 Lancia Delta Integrale",   "arch": "hot_hatch_b",   "c1": (0.95, 0.95, 0.93), "c2": (0.12, 0.34, 0.76), "c3": (0.88, 0.14, 0.12), "rim": "white",  "wing": "lip",  "pods": 4, "scoop": True},
    {"name": "the fujin",       "slug": "the_fujin",       "group": "group_a", "real": "1997 Subaru Impreza WRC",       "arch": "group_a_wrc",   "c1": (0.04, 0.22, 0.68), "c2": (0.96, 0.86, 0.08), "c3": (0.12, 0.12, 0.14), "rim": "gold",   "wing": "tall", "pods": 2, "scoop": True},
    {"name": "the liftback",    "slug": "the_liftback",    "group": "group_a", "real": "1993 Toyota Celica GT-Four",    "arch": "group_a_wrc",   "c1": (0.95, 0.95, 0.93), "c2": (0.88, 0.14, 0.12), "c3": (0.10, 0.50, 0.26), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the max attack",  "slug": "the_max_attack",  "group": "group_a", "real": "1999 Mitsubishi Lancer Evo VI", "arch": "group_a_wrc",   "c1": (0.86, 0.14, 0.12), "c2": (0.95, 0.95, 0.93), "c3": (0.12, 0.12, 0.14), "rim": "white",  "wing": "tall", "pods": 2, "scoop": True},
    {"name": "the cozzie 90",   "slug": "the_cozzie_90",   "group": "group_a", "real": "1993 Ford Escort RS Cosworth",  "arch": "group_a_wrc",   "c1": (0.94, 0.94, 0.92), "c2": (0.12, 0.42, 0.82), "c3": (0.88, 0.14, 0.14), "rim": "white",  "wing": "tall", "pods": 4, "scoop": True},
    {"name": "the kingpin",     "slug": "the_kingpin",     "group": "group_a", "real": "1999 Ford Focus WRC",           "arch": "hot_hatch_b",   "c1": (0.94, 0.94, 0.92), "c2": (0.10, 0.36, 0.78), "c3": (0.14, 0.56, 0.28), "rim": "white",  "wing": "tall", "pods": 2, "scoop": True},

    # --- Bonus / Vans / Trucks / Trike (7) ---
    {"name": "lil monkey",      "slug": "lil_monkey",      "group": "bonus",   "real": "Piaggio Ape Tricycle",          "arch": "trike",         "c1": (0.18, 0.52, 0.78), "c2": (0.94, 0.94, 0.90), "c3": (0.86, 0.20, 0.14), "rim": "silver", "wing": "none", "pods": 0, "scoop": False},
    {"name": "das speedvan",    "slug": "das_speedvan",    "group": "bonus",   "real": "Volkswagen LT Van",             "arch": "rally_van",     "c1": (0.94, 0.93, 0.89), "c2": (0.86, 0.20, 0.14), "c3": (0.16, 0.42, 0.76), "rim": "silver", "wing": "none", "pods": 0, "scoop": False},
    {"name": "das hi-speedvan", "slug": "das_hi_speedvan", "group": "bonus",   "real": "Volkswagen LT Sport Van",       "arch": "rally_van",     "c1": (0.14, 0.40, 0.78), "c2": (0.94, 0.76, 0.12), "c3": (0.95, 0.95, 0.92), "rim": "white",  "wing": "lip",  "pods": 2, "scoop": True},
    {"name": "das cube van",    "slug": "das_cube_van",    "group": "bonus",   "real": "Volkswagen LT Box Van",         "arch": "rally_van",     "c1": (0.94, 0.62, 0.14), "c2": (0.95, 0.95, 0.92), "c3": (0.20, 0.20, 0.22), "rim": "silver", "wing": "none", "pods": 0, "scoop": False},
    {"name": "funselektors van","slug": "funselektors_van","group": "bonus",   "real": "Ford Transit Camper Van",       "arch": "rally_van",     "c1": (0.94, 0.93, 0.88), "c2": (0.20, 0.52, 0.46), "c3": (0.90, 0.56, 0.16), "rim": "silver", "wing": "none", "pods": 2, "scoop": False},
    {"name": "dakar truck",     "slug": "dakar_truck",     "group": "bonus",   "real": "KamAZ 4911 Dakar Truck",        "arch": "dakar_truck",   "c1": (0.12, 0.34, 0.76), "c2": (0.94, 0.94, 0.92), "c3": (0.88, 0.18, 0.14), "rim": "white",  "wing": "none", "pods": 4, "scoop": True},
    {"name": "log transporter", "slug": "log_transporter", "group": "bonus",   "real": "Scania 113H Log Carrier",       "arch": "log_truck",     "c1": (0.76, 0.18, 0.14), "c2": (0.94, 0.78, 0.14), "c3": (0.42, 0.28, 0.16), "rim": "silver", "wing": "none", "pods": 2, "scoop": False},
]


def build_car(spec, coll):
    slug = spec["slug"]
    arch = spec["arch"]
    ls, ws, hs, wr, wbf, wbr = ARCHETYPES[arch]

    m_c1 = make_mat(f"{slug}_C1", spec["c1"], roughness=0.36, metallic=0.05)
    m_c2 = make_mat(f"{slug}_C2", spec["c2"], roughness=0.36)
    m_c3 = make_mat(f"{slug}_C3", spec["c3"], roughness=0.38)
    m_black = make_mat("Shared_Black", (0.08, 0.08, 0.09), roughness=0.68)
    m_glass = make_mat("Shared_Glass", (0.07, 0.11, 0.15), roughness=0.12, metallic=0.22)
    m_tire = make_mat("Shared_Tire", (0.09, 0.09, 0.10), roughness=0.88)
    rim_cols = {"white": (0.93, 0.93, 0.91), "gold": (0.88, 0.68, 0.15), "silver": (0.76, 0.78, 0.80)}
    m_rim = make_mat(f"Rim_{spec['rim']}", rim_cols[spec["rim"]], roughness=0.30, metallic=0.45)
    m_hub = make_mat("Shared_Hub", (0.18, 0.18, 0.20), roughness=0.45)
    m_head = make_mat("Shared_Headlight", (1.0, 0.96, 0.82), roughness=0.1, emission=(1.0, 0.95, 0.78), emission_strength=3.0)
    m_tail = make_mat("Shared_Taillight", (0.95, 0.12, 0.10), roughness=0.2, emission=(0.95, 0.1, 0.06), emission_strength=2.2)

    root = bpy.data.objects.new(slug, None)
    root.empty_display_type = "PLAIN_AXES"
    coll.objects.link(root)

    parts = []
    hw = 0.84 * ws

    if arch == "trike":
        # Piaggio Ape 3-wheeler with tiny cab + rear pickup bed
        cab = loft_body(f"{slug}_Cab", [
            (-0.10, 0.20, 1.38, 0.56, 0.48),
            (0.85,  0.20, 1.34, 0.56, 0.48),
            (1.22,  0.22, 0.78, 0.42, 0.36),
        ], m_c1, bevel=0.025)
        parts.append(cab)
        parts.append(box_mesh(f"{slug}_Windshield", (0.78, 0.08, 0.44), (0, 0.92, 1.05), m_glass, rot=(math.radians(-18), 0, 0)))
        parts.append(box_mesh(f"{slug}_Bed", (1.16, 1.15, 0.36), (0, -0.70, 0.42), m_c2))
        parts.append(lamp_cyl(f"{slug}_Lamp", 0.09, 0.08, (0, 1.24, 0.54), m_head))
        parts.append(box_mesh(f"{slug}_Tail", (0.92, 0.06, 0.10), (0, -1.28, 0.42), m_tail))
        wheel_specs = [("Wheel_F", (0, wbf, wr), True), ("Wheel_RL", (-0.60, wbr, wr), True), ("Wheel_RR", (0.60, wbr, wr), False)]

    elif arch == "kei_truck":
        parts.append(box_mesh(f"{slug}_Cab", (1.42, 1.25, 1.22), (0, 0.78, 0.84), m_c1, bevel=0.04))
        parts.append(box_mesh(f"{slug}_Glass", (1.30, 0.10, 0.48), (0, 1.38, 1.10), m_glass, rot=(math.radians(-10), 0, 0)))
        parts.append(box_mesh(f"{slug}_Stripe", (1.44, 1.20, 0.18), (0, 0.78, 0.56), m_c2))
        parts.append(box_mesh(f"{slug}_Bed", (1.44, 1.55, 0.44), (0, -0.68, 0.48), m_c1, bevel=0.02))
        parts.append(box_mesh(f"{slug}_BedStripe", (1.46, 1.48, 0.12), (0, -0.68, 0.58), m_c3))
        parts.append(box_mesh(f"{slug}_Bumper", (1.44, 0.16, 0.14), (0, 1.42, 0.28), m_black))
        parts.append(lamp_cyl(f"{slug}_HeadL", 0.08, 0.06, (-0.48, 1.42, 0.54), m_head))
        parts.append(lamp_cyl(f"{slug}_HeadR", 0.08, 0.06, (0.48, 1.42, 0.54), m_head))
        parts.append(box_mesh(f"{slug}_Tail", (1.24, 0.06, 0.10), (0, -1.46, 0.44), m_tail))
        wheel_specs = [("Wheel_FL", (-0.68, wbf, wr), True), ("Wheel_FR", (0.68, wbf, wr), False),
                       ("Wheel_RL", (-0.68, wbr, wr), True), ("Wheel_RR", (0.68, wbr, wr), False)]

    elif arch == "rally_van":
        van_prof = [
            (-2.05 * ls, 0.24, 1.88 * (hs / 1.42), hw, hw * 0.92),
            (1.30 * ls,  0.24, 1.88 * (hs / 1.42), hw, hw * 0.92),
            (1.98 * ls,  0.24, 1.10, hw * 0.96, hw * 0.88),
            (2.12 * ls,  0.25, 0.86, hw * 0.92, hw * 0.86),
        ]
        parts.append(loft_body(f"{slug}_VanBody", van_prof, m_c1, bevel=0.04))
        parts.append(box_mesh(f"{slug}_Windshield", (hw * 1.65, 0.12, 0.56), (0, 1.56 * ls, 1.44), m_glass, rot=(math.radians(-30), 0, 0)))
        parts.append(box_mesh(f"{slug}_Stripe", (hw * 2.02, 3.40 * ls, 0.24), (0, -0.10, 0.72), m_c2))
        parts.append(box_mesh(f"{slug}_Stripe2", (hw * 2.03, 2.20 * ls, 0.14), (0, -0.45, 0.96), m_c3))
        parts.append(box_mesh(f"{slug}_Bumper", (hw * 1.98, 0.20, 0.18), (0, 2.10 * ls, 0.32), m_black))
        parts.append(box_mesh(f"{slug}_HeadL", (0.28, 0.08, 0.14), (-hw * 0.68, 2.12 * ls, 0.62), m_head))
        parts.append(box_mesh(f"{slug}_HeadR", (0.28, 0.08, 0.14), (hw * 0.68, 2.12 * ls, 0.62), m_head))
        parts.append(box_mesh(f"{slug}_Tail", (hw * 1.68, 0.08, 0.14), (0, -2.06 * ls, 0.62), m_tail))
        wheel_specs = [("Wheel_FL", (-hw * 0.94, wbf, wr), True), ("Wheel_FR", (hw * 0.94, wbf, wr), False),
                       ("Wheel_RL", (-hw * 0.94, wbr, wr), True), ("Wheel_RR", (hw * 0.94, wbr, wr), False)]

    elif arch == "dakar_truck":
        parts.append(box_mesh(f"{slug}_Cab", (2.10, 1.65, 1.75), (0, 1.55, 1.55), m_c1, bevel=0.05))
        parts.append(box_mesh(f"{slug}_Windshield", (1.92, 0.12, 0.68), (0, 2.34, 1.92), m_glass, rot=(math.radians(-12), 0, 0)))
        parts.append(box_mesh(f"{slug}_CargoBox", (2.16, 3.35, 1.95), (0, -1.05, 1.68), m_c1, bevel=0.05))
        parts.append(box_mesh(f"{slug}_Stripe", (2.20, 3.20, 0.42), (0, -1.05, 1.60), m_c2))
        parts.append(box_mesh(f"{slug}_Stripe2", (2.21, 2.10, 0.25), (0, -1.25, 1.96), m_c3))
        parts.append(box_mesh(f"{slug}_Bumper", (2.12, 0.28, 0.34), (0, 2.40, 0.64), m_black))
        parts.append(box_mesh(f"{slug}_HeadL", (0.36, 0.08, 0.18), (-0.72, 2.42, 0.92), m_head))
        parts.append(box_mesh(f"{slug}_HeadR", (0.36, 0.08, 0.18), (0.72, 2.42, 0.92), m_head))
        parts.append(box_mesh(f"{slug}_Tail", (1.82, 0.08, 0.18), (0, -2.74, 0.88), m_tail))
        wheel_specs = [("Wheel_FL", (-1.04, wbf, wr), True), ("Wheel_FR", (1.04, wbf, wr), False),
                       ("Wheel_RL", (-1.04, wbr, wr), True), ("Wheel_RR", (1.04, wbr, wr), False)]

    elif arch == "log_truck":
        parts.append(box_mesh(f"{slug}_Cab", (2.06, 1.75, 1.85), (0, 1.95, 1.52), m_c1, bevel=0.05))
        parts.append(box_mesh(f"{slug}_Glass", (1.88, 0.12, 0.64), (0, 2.78, 1.92), m_glass))
        parts.append(box_mesh(f"{slug}_Chassis", (1.76, 4.40, 0.34), (0, -0.95, 0.68), m_black))
        parts.append(box_mesh(f"{slug}_CabStripe", (2.10, 1.68, 0.28), (0, 1.95, 1.15), m_c2))
        # Stacked timber logs in rear bunk
        for lx, lz in [(-0.52, 1.18), (0.0, 1.18), (0.52, 1.18), (-0.28, 1.62), (0.28, 1.62)]:
            log = lamp_cyl(f"{slug}_Log_{lx}_{lz}", 0.24, 3.85, (lx, -1.15, lz), m_c3)
            log.rotation_euler = (0, 0, math.pi / 2)
            # Rotate log cylinder along Y
            log.rotation_euler = (0, 0, 0)
            parts.append(log)
        parts.append(box_mesh(f"{slug}_HeadL", (0.34, 0.08, 0.18), (-0.72, 2.84, 0.84), m_head))
        parts.append(box_mesh(f"{slug}_HeadR", (0.34, 0.08, 0.18), (0.72, 2.84, 0.84), m_head))
        parts.append(box_mesh(f"{slug}_Tail", (1.68, 0.08, 0.16), (0, -3.16, 0.68), m_tail))
        wheel_specs = [
            ("Wheel_FL", (-1.00, wbf, wr), True), ("Wheel_FR", (1.00, wbf, wr), False),
            ("Wheel_ML", (-1.00, -0.72, wr), True), ("Wheel_MR", (1.00, -0.72, wr), False),
            ("Wheel_RL", (-1.00, -1.85, wr), True), ("Wheel_RR", (1.00, -1.85, wr), False),
        ]

    else:
        # Standard & Rally Car Archetypes
        y_rear = -1.82 * ls
        y_front = 1.86 * ls
        top_h = 0.84 * hs
        roof_h = 1.30 * hs

        if arch == "wedge_mid":
            body_prof = [
                (y_rear,       0.20, top_h * 0.94, hw * 0.98, hw * 0.94),
                (-0.45 * ls,   0.18, top_h * 0.96, hw * 1.00, hw * 0.96),
                (0.75 * ls,    0.18, top_h * 0.80, hw * 0.98, hw * 0.93),
                (y_front,      0.19, 0.44,         hw * 0.90, hw * 0.82),
            ]
            cab_prof = [
                (-0.85 * ls, top_h * 0.94, roof_h * 1.00, hw * 0.82, hw * 0.65),
                (0.10 * ls,  top_h * 0.92, roof_h * 1.00, hw * 0.83, hw * 0.66),
                (0.76 * ls,  top_h * 0.78, top_h * 0.84,  hw * 0.83, hw * 0.76),
            ]
            roof_y, roof_len = -0.36 * ls, 0.88 * ls
        elif arch == "rear_911":
            body_prof = [
                (y_rear,       0.21, top_h * 0.90, hw * 0.96, hw * 0.90),
                (-0.75 * ls,   0.19, top_h * 0.96, hw * 1.00, hw * 0.95),
                (0.70 * ls,    0.19, top_h * 0.94, hw * 0.98, hw * 0.94),
                (y_front,      0.20, 0.56,         hw * 0.90, hw * 0.84),
            ]
            cab_prof = [
                (-1.42 * ls, top_h * 0.88, top_h * 0.94, hw * 0.82, hw * 0.72),
                (-0.45 * ls, top_h * 0.94, roof_h * 1.00, hw * 0.84, hw * 0.68),
                (0.28 * ls,  top_h * 0.94, roof_h * 1.00, hw * 0.84, hw * 0.68),
                (0.80 * ls,  top_h * 0.88, top_h * 0.94, hw * 0.84, hw * 0.76),
            ]
            roof_y, roof_len = -0.10 * ls, 0.78 * ls
        elif arch in ("compact_hatch", "hot_hatch_b"):
            body_prof = [
                (y_rear,       0.21, top_h * 0.94, hw * 0.98, hw * 0.95),
                (-0.80 * ls,   0.19, top_h * 0.98, hw * 1.02, hw * 0.98),
                (0.75 * ls,    0.19, top_h * 0.96, hw * 1.00, hw * 0.96),
                (y_front,      0.20, 0.58,         hw * 0.94, hw * 0.88),
            ]
            cab_prof = [
                (-1.55 * ls, top_h * 0.94, roof_h * 0.98, hw * 0.88, hw * 0.74),
                (-0.50 * ls, top_h * 0.96, roof_h * 1.02, hw * 0.88, hw * 0.74),
                (0.30 * ls,  top_h * 0.96, roof_h * 1.02, hw * 0.88, hw * 0.74),
                (0.84 * ls,  top_h * 0.92, top_h * 0.98, hw * 0.86, hw * 0.78),
            ]
            roof_y, roof_len = -0.58 * ls, 1.48 * ls
        else:
            # classic_coupe / box_sedan / group_b_coupe / group_s_proto / group_a_wrc
            body_prof = [
                (y_rear,       0.21, top_h * 0.94, hw * 0.96, hw * 0.93),
                (-1.25 * ls,   0.19, top_h * 0.98, hw * 1.01, hw * 0.97),
                (0.68 * ls,    0.19, top_h * 0.96, hw * 1.00, hw * 0.96),
                (y_front,      0.20, 0.58,         hw * 0.93, hw * 0.87),
            ]
            cab_prof = [
                (-1.12 * ls, top_h * 0.94, top_h * 1.00, hw * 0.86, hw * 0.78),
                (-0.56 * ls, top_h * 0.96, roof_h * 1.00, hw * 0.86, hw * 0.72),
                (0.28 * ls,  top_h * 0.96, roof_h * 1.00, hw * 0.86, hw * 0.72),
                (0.78 * ls,  top_h * 0.92, top_h * 0.98, hw * 0.86, hw * 0.78),
            ]
            roof_y, roof_len = -0.18 * ls, 0.96 * ls

        parts.append(loft_body(f"{slug}_Body", body_prof, m_c1, bevel=0.025))
        parts.append(loft_body(f"{slug}_Cabin", cab_prof, m_glass, bevel=0.02))
        parts.append(box_mesh(f"{slug}_Roof", (hw * 1.40, roof_len, 0.07), (0, roof_y, roof_h), m_c1, bevel=0.015))

        # C-pillar painted trim for hatch/coupe/sedan
        if arch != "wedge_mid":
            for tag, sx in [("L", -hw * 0.72), ("R", hw * 0.72)]:
                cp = loft_body(f"{slug}_CPil_{tag}", [
                    (-1.12 * ls, top_h * 0.94, top_h * 1.02, 0.08, 0.07),
                    (-0.56 * ls, roof_h * 0.92, roof_h * 1.00, 0.08, 0.07),
                ], m_c1, bevel=0.01)
                cp.location = (sx, 0, 0)
                parts.append(cp)

        # Racing Livery stripes (side + hood/roof accent)
        parts.append(box_mesh(f"{slug}_SideStripe", (hw * 2.04, 1.70 * ls, 0.15), (0, -0.10, top_h * 0.64), m_c2))
        parts.append(box_mesh(f"{slug}_AccentStripe", (hw * 2.05, 0.85 * ls, 0.11), (0, -0.82 * ls, top_h * 0.54), m_c3))
        parts.append(box_mesh(f"{slug}_RoofPatch", (hw * 0.92, 0.44, 0.08), (0, roof_y, roof_h + 0.005), m_c2))

        # Widebody fender flares on Group B / S / A / Hot Hatch
        if arch in ("hot_hatch_b", "group_b_coupe", "group_s_proto", "group_a_wrc"):
            for tag, sx in [("L", -hw * 0.98), ("R", hw * 0.98)]:
                parts.append(box_mesh(f"{slug}_FlareF_{tag}", (0.15, 0.70, 0.36), (sx, wbf, 0.42), m_c1, bevel=0.025))
                parts.append(box_mesh(f"{slug}_FlareR_{tag}", (0.15, 0.72, 0.40), (sx, wbr, 0.44), m_c1, bevel=0.025))

        # Front splitter & grille
        parts.append(box_mesh(f"{slug}_Splitter", (hw * 1.98, 0.24, 0.10), (0, y_front + 0.02, 0.21), m_black))
        parts.append(box_mesh(f"{slug}_Grille", (hw * 1.02, 0.06, 0.14), (0, y_front + 0.01, 0.48), m_black))

        # Headlights & Taillights
        for tag, lx in [("L", -hw * 0.68), ("R", hw * 0.68)]:
            parts.append(box_mesh(f"{slug}_Head_{tag}", (0.28, 0.06, 0.11), (lx, y_front + 0.01, 0.48), m_head))
            parts.append(box_mesh(f"{slug}_Tail_{tag}", (0.38, 0.06, 0.11), (lx, y_rear - 0.01, 0.62), m_tail))

        # Roof / Hood Scoop
        if spec["scoop"]:
            parts.append(box_mesh(f"{slug}_RoofScoop", (0.26, 0.30, 0.07), (0, roof_y + 0.14, roof_h + 0.05), m_c1))
            parts.append(box_mesh(f"{slug}_HoodVent", (0.56, 0.34, 0.06), (0, 1.15 * ls, top_h * 0.88), m_black))

        # Rally light pod
        if spec["pods"] > 0:
            n_pods = spec["pods"]
            pod_w = 0.24 * n_pods
            pod_y = 1.48 * ls
            pod_z = 0.62 if arch == "wedge_mid" else top_h * 0.82
            parts.append(box_mesh(f"{slug}_PodBase", (pod_w, 0.18, 0.12), (0, pod_y, pod_z), m_black))
            for idx in range(n_pods):
                ox = (idx - (n_pods - 1) * 0.5) * 0.21
                parts.append(lamp_cyl(f"{slug}_Pod_{idx}", 0.075, 0.08, (ox, pod_y + 0.08, pod_z + 0.01), m_head))

        # Rear Wing
        wing = spec["wing"]
        if wing == "lip":
            parts.append(box_mesh(f"{slug}_Lip", (hw * 1.75, 0.20, 0.10), (0, y_rear + 0.08, top_h * 0.98), m_c2))
        elif wing == "tall":
            parts.append(box_mesh(f"{slug}_WingTop", (hw * 1.82, 0.32, 0.07), (0, y_rear + 0.05, roof_h * 0.94), m_c1))
            parts.append(box_mesh(f"{slug}_WingTrim", (hw * 1.80, 0.10, 0.08), (0, y_rear - 0.07, roof_h * 0.95), m_c2))
            for tag, sx in [("L", -hw * 0.86), ("R", hw * 0.86)]:
                parts.append(box_mesh(f"{slug}_WingStrut_{tag}", (0.06, 0.28, 0.38), (sx, y_rear + 0.05, top_h * 1.05), m_c1))
        elif wing == "box":
            parts.append(box_mesh(f"{slug}_WingBox", (hw * 1.92, 0.40, 0.08), (0, y_rear + 0.04, roof_h * 0.96), m_c1))
            parts.append(box_mesh(f"{slug}_WingFlap", (hw * 1.90, 0.14, 0.12), (0, y_rear - 0.12, roof_h * 1.01), m_c2))
            for tag, sx in [("L", -hw * 0.94), ("R", hw * 0.94)]:
                parts.append(box_mesh(f"{slug}_WingPlate_{tag}", (0.05, 0.48, 0.46), (sx, y_rear + 0.04, top_h * 1.08), m_c1))

        wheel_specs = [
            ("Wheel_FL", (-hw * 0.96, wbf, wr), True),
            ("Wheel_FR", (hw * 0.96, wbf, wr), False),
            ("Wheel_RL", (-hw * 0.96, wbr, wr), True),
            ("Wheel_RR", (hw * 0.96, wbr, wr), False),
        ]

    for p in parts:
        link_child(p, root, coll)

    for wname, wpos, is_l in wheel_specs:
        w = make_wheel(wname, wr, 0.24 * ws, m_tire, m_rim, m_hub, is_left=is_l)
        w.location = wpos
        link_child(w, root, coll)

    return root


def select_hierarchy(root):
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for ch in root.children:
        ch.select_set(True)
    bpy.context.view_layer.objects.active = root


def export_all_cars():
    manifest = []
    for spec in CAR_ROSTER:
        clear_scene()
        grp_dir = os.path.join(CARS_ROOT, spec["group"])
        os.makedirs(grp_dir, exist_ok=True)
        coll = bpy.data.collections.new(spec["slug"])
        bpy.context.scene.collection.children.link(coll)
        root = build_car(spec, coll)

        blend_path = os.path.join(grp_dir, f"{spec['slug']}.blend")
        glb_path = os.path.join(grp_dir, f"{spec['slug']}.glb")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        select_hierarchy(root)
        bpy.ops.export_scene.gltf(filepath=glb_path, use_selection=True, export_format="GLB")
        manifest.append({
            "name": spec["name"],
            "slug": spec["slug"],
            "group": spec["group"],
            "real_counterpart": spec["real"],
            "archetype": spec["arch"],
            "glb": os.path.relpath(glb_path, BASE_DIR),
            "blend": os.path.relpath(blend_path, BASE_DIR),
        })

    manifest_path = os.path.join(CARS_ROOT, "cars_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"Generated {len(manifest)} official cars -> {manifest_path}")


def render_roster_grid(cars_slice, out_name, cols=5):
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.2

    world = bpy.data.worlds.new("RosterWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.78, 0.83, 0.88, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    m_floor = make_mat("RosterFloor", (0.85, 0.82, 0.76), roughness=0.9)
    floor = box_mesh("Floor", (60.0, 50.0, 0.2), (0, 0, -0.1), m_floor, bevel=0.0)
    scene.collection.objects.link(floor)

    rows = math.ceil(len(cars_slice) / float(cols))
    sx, sy = 4.6, 5.8
    for idx, spec in enumerate(cars_slice):
        r = idx // cols
        c = idx % cols
        x = (c - (cols - 1) * 0.5) * sx
        y = ((rows - 1) * 0.5 - r) * sy
        coll = bpy.data.collections.new(spec["slug"])
        scene.collection.children.link(coll)
        root = build_car(spec, coll)
        root.location = (x, y, 0.0)
        root.rotation_euler = (0, 0, math.radians(-32))

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 3.5
    sun_d.color = (1.0, 0.94, 0.84)
    sun = bpy.data.objects.new("Sun", sun_d)
    sun.rotation_euler = (math.radians(52), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)

    fill_d = bpy.data.lights.new("Fill", type="AREA")
    fill_d.energy = 2400.0
    fill_d.size = 35.0
    fill_d.color = (0.80, 0.88, 1.0)
    fill = bpy.data.objects.new("Fill", fill_d)
    fill.location = (-10, 12, 20)
    scene.collection.objects.link(fill)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.0, -25.0, 22.0)
    direction = Vector((0.0, 0.0, 0.4)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = os.path.join(RENDERS_DIR, out_name)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    export_all_cars()
    # 3 contact sheets covering all 66 cars
    render_roster_grid(CAR_ROSTER[0:22], "cars_roster_part1_g2_g3_g4.png", cols=6)
    render_roster_grid(CAR_ROSTER[22:45], "cars_roster_part2_g4_gb.png", cols=6)
    render_roster_grid(CAR_ROSTER[45:66], "cars_roster_part3_gs_ga_bonus.png", cols=6)
