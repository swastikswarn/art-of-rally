"""
Build 3 custom stylized 'art of rally'-inspired rally cars in Blender 5.3.1:
  1. das_hammer_s1  (Group B - Audi Sport quattro S1 E2 inspired)
  2. la_wedge       (Group 3/4 - Lancia Stratos HF inspired)
  3. the_fujin      (Group A - 1997 Subaru Impreza WRC inspired)

Each car is structured with physics-ready wheel origins (Wheel_FL, Wheel_FR,
Wheel_RL, Wheel_RR) parented under a root Empty, exported to individual
.blend and .glb files, and rendered in a studio showcase lineup.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

BASE_DIR = "/Users/swastik/Documents/art of rally"
CARS_DIR = os.path.join(BASE_DIR, "assets", "custom", "cars")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(CARS_DIR, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.45, metallic=0.0, emission=None, emission_strength=0.0):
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


def create_box_mesh(name, size_xyz, center=(0, 0, 0), mat=None, bevel=0.02):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, sx * 0.25, sy * 0.25, sz * 0.25),
            segments=2,
            affect="EDGES",
        )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_profile_body(name, profile_yz_width, mat, bevel=0.03):
    """
    Create a symmetric car body extruded along X from a list of longitudinal
    stations: [(y, z_bottom, z_top, half_width_bottom, half_width_top), ...]
    Y = forward (+Y is front, -Y is rear), Z = up, X = left/right.
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    rings = []
    for y, zb, zt, hwb, hwt in profile_yz_width:
        v0 = bm.verts.new((-hwb, y, zb))
        v1 = bm.verts.new((hwb, y, zb))
        v2 = bm.verts.new((hwt, y, zt))
        v3 = bm.verts.new((-hwt, y, zt))
        rings.append((v0, v1, v2, v3))

    # Connect rings
    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        bm.faces.new((a0, a1, b1, b0))  # bottom
        bm.faces.new((a1, a2, b2, b1))  # right
        bm.faces.new((a2, a3, b3, b2))  # top
        bm.faces.new((a3, a0, b0, b3))  # left

    # Cap ends
    f0, f1, f2, f3 = rings[0]
    bm.faces.new((f3, f2, f1, f0))
    l0, l1, l2, l3 = rings[-1]
    bm.faces.new((l0, l1, l2, l3))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")

    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_wheel(name, radius, width, tire_mat, rim_mat, brake_mat, is_left=True):
    """
    Create a detailed low-poly rally wheel centered at local origin (0, 0, 0),
    rolling around local X axis.
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    # Tire cylinder along X axis (created along Z then rotated)
    res_tire = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=20,
        radius1=radius,
        radius2=radius,
        depth=width,
    )
    rot_y = Matrix.Rotation(math.pi / 2, 4, "Y")
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot_y)

    # Slightly bevel tire shoulders
    tire_edges = list(bm.edges)
    bmesh.ops.bevel(bm, geom=tire_edges, offset=width * 0.12, segments=1, affect="EDGES")
    for f in bm.faces:
        f.material_index = 0

    # Rim hub (protruding slightly outward)
    side_sign = -1.0 if is_left else 1.0
    rim_r = radius * 0.62
    rim_w = width * 0.92
    rim_verts = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=14,
        radius1=rim_r,
        radius2=rim_r,
        depth=rim_w,
    )["verts"]
    bmesh.ops.rotate(bm, verts=rim_verts, cent=(0, 0, 0), matrix=rot_y)
    bmesh.ops.translate(bm, verts=rim_verts, vec=(side_sign * width * 0.06, 0, 0))
    for v in rim_verts:
        for f in v.link_faces:
            f.material_index = 1

    # Center cap / spokes detail (5-spoke star bars)
    for k in range(5):
        ang = k * (2 * math.pi / 5)
        spoke = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        bmesh.ops.scale(bm, vec=(width * 0.14, radius * 0.16, rim_r * 1.65), verts=spoke)
        rot_x = Matrix.Rotation(ang, 4, "X")
        bmesh.ops.rotate(bm, verts=spoke, cent=(0, 0, 0), matrix=rot_x)
        bmesh.ops.translate(bm, verts=spoke, vec=(side_sign * (width * 0.48), 0, 0))
        for v in spoke:
            for f in v.link_faces:
                f.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(tire_mat)
    obj.data.materials.append(rim_mat)
    obj.data.materials.append(brake_mat)
    return obj


def link_to_collection(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)


def parent_keep_local(child, parent):
    child.parent = parent


def add_cylinder_lamp(name, radius, depth, pos, rot_euler, mat):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=14,
        radius1=radius,
        radius2=radius * 0.9,
        depth=depth,
    )
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 4, "X"))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = pos
    obj.rotation_euler = rot_euler
    obj.data.materials.append(mat)
    return obj


def build_das_hammer_s1(coll):
    """
    Group B Legend: Audi Sport quattro S1 E2 inspired ('das hammer v2')
    - Short boxy widebody silhouette
    - Huge front snowplow splitter + rear diffuser
    - White body with iconic yellow/grey/black rally stripes
    - Quad hood fog lights + giant dual-plane rear wing
    """
    m_white = make_mat("DH_White", (0.94, 0.93, 0.89), roughness=0.38)
    m_yellow = make_mat("DH_Yellow", (0.95, 0.72, 0.08), roughness=0.35)
    m_grey = make_mat("DH_Grey", (0.28, 0.29, 0.31), roughness=0.5)
    m_black = make_mat("DH_Black", (0.08, 0.08, 0.09), roughness=0.65)
    m_glass = make_mat("DH_Glass", (0.07, 0.11, 0.15), roughness=0.12, metallic=0.2)
    m_tire = make_mat("DH_Tire", (0.09, 0.09, 0.10), roughness=0.88)
    m_rim = make_mat("DH_RimWhite", (0.92, 0.92, 0.90), roughness=0.32, metallic=0.15)
    m_hub = make_mat("DH_HubGold", (0.85, 0.62, 0.15), roughness=0.35, metallic=0.5)
    m_head = make_mat("DH_Headlight", (1.0, 0.96, 0.82), roughness=0.1, emission=(1.0, 0.95, 0.78), emission_strength=3.5)
    m_tail = make_mat("DH_Taillight", (0.95, 0.12, 0.08), roughness=0.2, emission=(0.95, 0.1, 0.05), emission_strength=2.5)
    m_mud = make_mat("DH_Mudflap", (0.85, 0.16, 0.12), roughness=0.75)

    root = bpy.data.objects.new("das_hammer_s1", None)
    root.empty_display_type = "PLAIN_AXES"
    link_to_collection(root, coll)

    parts = []
    # Main lower chassis (shortened Sport quattro proportions)
    lower_profile = [
        (-1.82, 0.22, 0.78, 0.86, 0.85),   # rear bumper
        (-1.60, 0.20, 0.84, 0.90, 0.88),   # rear quarter
        (-0.85, 0.20, 0.86, 0.88, 0.86),   # c-pillar base
        (0.65,  0.20, 0.85, 0.88, 0.86),   # a-pillar base
        (1.55,  0.20, 0.74, 0.88, 0.84),   # front fender
        (1.86,  0.21, 0.62, 0.83, 0.78),   # sloped nose
    ]
    parts.append(create_profile_body("DH_LowerBody", lower_profile, m_white, bevel=0.03))

    # Cabin greenhouse + painted A/C pillars
    cabin_profile = [
        (-1.22, 0.82, 1.24, 0.74, 0.60),   # rear window slope
        (-0.55, 0.83, 1.31, 0.76, 0.64),   # roof rear
        (0.28,  0.83, 1.31, 0.76, 0.64),   # roof front
        (0.76,  0.82, 0.86, 0.76, 0.71),   # windshield base
    ]
    parts.append(create_profile_body("DH_Cabin", cabin_profile, m_glass, bevel=0.02))

    # Painted C-pillars framing the rear window + Roof cap (lofted to match cabin slope cleanly)
    for tag, x_center in [("L", -0.66), ("R", 0.66)]:
        cp_prof = [
            (-1.22, 0.82, 0.90, 0.08, 0.07),
            (-0.55, 1.20, 1.31, 0.08, 0.07),
        ]
        cp = create_profile_body(f"DH_CPillar_{tag}", cp_prof, m_white, bevel=0.015)
        cp.location = (x_center, 0, 0)
        parts.append(cp)
    parts.append(create_box_mesh("DH_RoofCap", (1.30, 0.96, 0.08), (0, -0.15, 1.31), m_white, bevel=0.02))
    # Roof scoop
    parts.append(create_box_mesh("DH_RoofScoop", (0.28, 0.34, 0.08), (0, 0.06, 1.37), m_white, bevel=0.015))
    # Yellow roof & side racing livery blocks
    parts.append(create_box_mesh("DH_Livery_RoofStripe", (1.28, 0.20, 0.085), (0, -0.44, 1.315), m_yellow, bevel=0.01))
    parts.append(create_box_mesh("DH_Livery_SideStripe", (1.79, 1.48, 0.16), (0, -0.15, 0.56), m_yellow, bevel=0.01))
    parts.append(create_box_mesh("DH_Livery_GreyAccent", (1.80, 0.62, 0.18), (0, -1.05, 0.54), m_grey, bevel=0.01))

    # Boxy Group B widebody fender flares (4 corners)
    for tag, sx in [("L", -0.89), ("R", 0.89)]:
        for ax, sy in [("F", 1.15), ("R", -1.12)]:
            parts.append(create_box_mesh(f"DH_Flare_{ax}{tag}", (0.18, 0.76, 0.44), (sx, sy, 0.48), m_white, bevel=0.03))
            # Mudflaps behind each wheel
            parts.append(create_box_mesh(f"DH_Mudflap_{ax}{tag}", (0.22, 0.03, 0.22), (sx * 0.94, sy - 0.34, 0.20), m_mud, bevel=0.005))

    # Massive Group B front snowplow splitter + intake grille
    parts.append(create_box_mesh("DH_FrontSplitter", (1.86, 0.36, 0.13), (0, 1.88, 0.20), m_black, bevel=0.02))
    parts.append(create_box_mesh("DH_FrontAirDam", (1.72, 0.18, 0.24), (0, 1.84, 0.34), m_yellow, bevel=0.02))
    parts.append(create_box_mesh("DH_Grille", (1.05, 0.06, 0.16), (0, 1.87, 0.52), m_black, bevel=0.01))

    # Hood louvers
    parts.append(create_box_mesh("DH_HoodVent", (0.72, 0.36, 0.05), (0, 1.12, 0.78), m_black, bevel=0.01))

    # Iconic giant box rear wing + endplates
    parts.append(create_box_mesh("DH_WingMain", (1.78, 0.42, 0.07), (0, -1.78, 1.24), m_white, bevel=0.015))
    parts.append(create_box_mesh("DH_WingUpperFlap", (1.76, 0.14, 0.12), (0, -1.94, 1.30), m_yellow, bevel=0.01))
    for tag, sx in [("L", -0.89), ("R", 0.89)]:
        parts.append(create_box_mesh(f"DH_WingEndplate_{tag}", (0.05, 0.50, 0.48), (sx, -1.78, 1.06), m_white, bevel=0.01))
    parts.append(create_box_mesh("DH_WingDeck", (1.42, 0.30, 0.20), (0, -1.66, 0.90), m_black, bevel=0.01))

    # Quad rally fog light pod + main headlights + rear light bar
    parts.append(create_box_mesh("DH_LightPodBase", (0.98, 0.20, 0.16), (0, 1.54, 0.74), m_black, bevel=0.02))
    for i, lx in enumerate([-0.33, -0.11, 0.11, 0.33]):
        parts.append(add_cylinder_lamp(f"DH_PodLamp_{i}", 0.085, 0.09, (lx, 1.63, 0.75), (0.04, 0, 0), m_head))
    for tag, lx in [("L", -0.64), ("R", 0.64)]:
        parts.append(create_box_mesh(f"DH_Headlight_{tag}", (0.28, 0.06, 0.12), (lx, 1.87, 0.53), m_head, bevel=0.01))
    parts.append(create_box_mesh("DH_TaillightBar", (1.58, 0.06, 0.12), (0, -1.83, 0.62), m_tail, bevel=0.01))

    # Side mirrors
    for tag, sx in [("L", -0.86), ("R", 0.86)]:
        parts.append(create_box_mesh(f"DH_Mirror_{tag}", (0.14, 0.14, 0.08), (sx, 0.62, 0.88), m_black, bevel=0.01))

    for p in parts:
        link_to_collection(p, coll)
        parent_keep_local(p, root)

    # 4 Physics-ready wheels
    wheel_specs = [
        ("Wheel_FL", (-0.86, 1.15, 0.32), True),
        ("Wheel_FR", (0.86, 1.15, 0.32), False),
        ("Wheel_RL", (-0.86, -1.12, 0.32), True),
        ("Wheel_RR", (0.86, -1.12, 0.32), False),
    ]
    for wname, pos, is_left in wheel_specs:
        w = create_wheel(wname, 0.32, 0.26, m_tire, m_rim, m_hub, is_left=is_left)
        w.location = pos
        link_to_collection(w, coll)
        parent_keep_local(w, root)

    return root


def build_la_wedge(coll):
    """
    Group 3/4 Legend: Lancia Stratos HF inspired ('la wedge')
    - Dramatic short-wheelbase wedge silhouette
    - Wrap-around canopy visor windshield
    - Iconic white + red + Alitalia-style forest green geometric livery
    - Rear ducktail + roof spoiler + engine deck louvers
    """
    m_white = make_mat("LW_White", (0.95, 0.95, 0.93), roughness=0.35)
    m_green = make_mat("LW_Green", (0.05, 0.46, 0.25), roughness=0.38)
    m_red = make_mat("LW_Red", (0.88, 0.14, 0.12), roughness=0.35)
    m_black = make_mat("LW_Black", (0.08, 0.08, 0.09), roughness=0.65)
    m_glass = make_mat("LW_Glass", (0.06, 0.10, 0.14), roughness=0.10, metallic=0.25)
    m_tire = make_mat("LW_Tire", (0.09, 0.09, 0.10), roughness=0.88)
    m_rim = make_mat("LW_RimGold", (0.88, 0.68, 0.16), roughness=0.30, metallic=0.65)
    m_hub = make_mat("LW_HubBlack", (0.12, 0.12, 0.12), roughness=0.45)
    m_head = make_mat("LW_Headlight", (1.0, 0.95, 0.80), roughness=0.1, emission=(1.0, 0.95, 0.78), emission_strength=3.5)
    m_tail = make_mat("LW_Taillight", (0.95, 0.10, 0.08), roughness=0.2, emission=(0.95, 0.1, 0.05), emission_strength=2.5)

    root = bpy.data.objects.new("la_wedge", None)
    root.empty_display_type = "PLAIN_AXES"
    link_to_collection(root, coll)

    parts = []
    # Sharp wedge body profile
    wedge_profile = [
        (-1.72, 0.20, 0.76, 0.88, 0.85),   # rear tail
        (-1.10, 0.18, 0.82, 0.92, 0.88),   # rear haunches
        (-0.20, 0.18, 0.78, 0.86, 0.84),   # mid waist
        (0.85,  0.18, 0.66, 0.86, 0.82),   # front fender arch
        (1.75,  0.19, 0.42, 0.80, 0.72),   # low sharp wedge nose
    ]
    parts.append(create_profile_body("LW_Body", wedge_profile, m_white, bevel=0.03))

    # Wrap-around visor canopy
    canopy_profile = [
        (-0.78, 0.78, 1.15, 0.74, 0.56),
        (-0.05, 0.78, 1.17, 0.75, 0.60),
        (0.68,  0.65, 0.72, 0.75, 0.68),
    ]
    parts.append(create_profile_body("LW_Canopy", canopy_profile, m_glass, bevel=0.03))
    parts.append(create_box_mesh("LW_Roof", (1.16, 0.74, 0.06), (0, -0.34, 1.15), m_white, bevel=0.02))

    # Geometric tri-color rally wedge stripes (tilted to match sloped nose & flush on sides)
    hood_g = create_box_mesh("LW_GreenHood", (0.96, 1.06, 0.05), (0, 1.15, 0.59), m_green, bevel=0.01)
    hood_g.rotation_euler = (math.radians(-15.5), 0, 0)
    parts.append(hood_g)
    hood_r = create_box_mesh("LW_RedCenter", (0.42, 1.12, 0.06), (0, 1.14, 0.595), m_red, bevel=0.01)
    hood_r.rotation_euler = (math.radians(-15.5), 0, 0)
    parts.append(hood_r)
    parts.append(create_box_mesh("LW_GreenSide", (1.76, 1.28, 0.16), (0, -0.82, 0.48), m_green, bevel=0.01))
    parts.append(create_box_mesh("LW_RedSide", (1.77, 1.02, 0.07), (0, -0.92, 0.60), m_red, bevel=0.01))

    # Mid-engine louvers + ducktail spoiler + roof lip spoiler
    parts.append(create_box_mesh("LW_EngineLouvers", (1.10, 0.72, 0.08), (0, -1.16, 0.81), m_black, bevel=0.01))
    parts.append(create_box_mesh("LW_Ducktail", (1.62, 0.24, 0.12), (0, -1.68, 0.84), m_green, bevel=0.02))
    parts.append(create_box_mesh("LW_RoofSpoiler", (1.20, 0.18, 0.08), (0, -0.78, 1.19), m_red, bevel=0.01))

    # Front chin spoiler & quad rally lamp cluster
    parts.append(create_box_mesh("LW_FrontLip", (1.64, 0.22, 0.08), (0, 1.76, 0.21), m_black, bevel=0.015))
    parts.append(create_box_mesh("LW_LampPod", (0.88, 0.18, 0.13), (0, 1.50, 0.50), m_black, bevel=0.02))
    for i, lx in enumerate([-0.30, -0.10, 0.10, 0.30]):
        parts.append(add_cylinder_lamp(f"LW_Lamp_{i}", 0.072, 0.09, (lx, 1.59, 0.51), (0.06, 0, 0), m_head))

    # Round dual taillights
    for tag, lx in [("L", -0.60), ("R", 0.60)]:
        parts.append(add_cylinder_lamp(f"LW_Tail_{tag}", 0.09, 0.06, (lx, -1.73, 0.60), (0, 0, 0), m_tail))

    # Fender flares (lower profile in front to match wedge nose)
    for tag, sx in [("L", -0.90), ("R", 0.90)]:
        parts.append(create_box_mesh(f"LW_Flare_F{tag}", (0.14, 0.68, 0.28), (sx, 1.06, 0.34), m_white, bevel=0.03))
        parts.append(create_box_mesh(f"LW_Flare_R{tag}", (0.14, 0.72, 0.38), (sx, -1.08, 0.44), m_white, bevel=0.03))

    for p in parts:
        link_to_collection(p, coll)
        parent_keep_local(p, root)

    wheel_specs = [
        ("Wheel_FL", (-0.86, 1.06, 0.30), True),
        ("Wheel_FR", (0.86, 1.06, 0.30), False),
        ("Wheel_RL", (-0.88, -1.08, 0.31), True),
        ("Wheel_RR", (0.88, -1.08, 0.31), False),
    ]
    for wname, pos, is_left in wheel_specs:
        r = 0.30 if "F" in wname else 0.31
        w = create_wheel(wname, r, 0.26, m_tire, m_rim, m_hub, is_left=is_left)
        w.location = pos
        link_to_collection(w, coll)
        parent_keep_local(w, root)

    return root


def build_the_fujin(coll):
    """
    Group A Legend: 1997 Subaru Impreza WRC inspired ('the fujin')
    - Classic 90s 3-box rally sedan with widebody arches
    - Deep Rally Blue body + iconic gold rims + bright neon-yellow swoosh accents
    - Hood scoop, twin bumper fog lights, signature tall WRC rear wing
    """
    m_blue = make_mat("FJ_Blue", (0.04, 0.22, 0.68), roughness=0.34, metallic=0.12)
    m_neon = make_mat("FJ_NeonYellow", (0.96, 0.86, 0.08), roughness=0.32)
    m_black = make_mat("FJ_Black", (0.08, 0.08, 0.09), roughness=0.62)
    m_glass = make_mat("FJ_Glass", (0.07, 0.11, 0.15), roughness=0.10, metallic=0.22)
    m_tire = make_mat("FJ_Tire", (0.09, 0.09, 0.10), roughness=0.88)
    m_rim = make_mat("FJ_GoldRim", (0.90, 0.70, 0.14), roughness=0.28, metallic=0.72)
    m_hub = make_mat("FJ_HubDark", (0.14, 0.14, 0.15), roughness=0.4)
    m_head = make_mat("FJ_Headlight", (1.0, 0.96, 0.86), roughness=0.1, emission=(1.0, 0.96, 0.82), emission_strength=3.2)
    m_tail = make_mat("FJ_Taillight", (0.95, 0.12, 0.10), roughness=0.2, emission=(0.95, 0.1, 0.06), emission_strength=2.4)

    root = bpy.data.objects.new("the_fujin", None)
    root.empty_display_type = "PLAIN_AXES"
    link_to_collection(root, coll)

    parts = []
    # 3-box rally sedan lower hull
    sedan_profile = [
        (-1.94, 0.21, 0.82, 0.84, 0.81),   # rear bumper / trunk tail
        (-1.42, 0.19, 0.86, 0.88, 0.84),   # trunk deck
        (-0.85, 0.19, 0.88, 0.88, 0.85),   # c-pillar base
        (0.65,  0.19, 0.85, 0.88, 0.85),   # a-pillar base
        (1.62,  0.19, 0.74, 0.87, 0.82),   # front fender
        (1.94,  0.20, 0.58, 0.82, 0.77),   # front bumper
    ]
    parts.append(create_profile_body("FJ_LowerBody", sedan_profile, m_blue, bevel=0.03))

    # Sedan cabin
    cabin_profile = [
        (-1.12, 0.84, 0.92, 0.76, 0.70),   # rear window base
        (-0.68, 0.85, 1.32, 0.77, 0.64),   # rear roof edge
        (0.24,  0.85, 1.32, 0.77, 0.64),   # front roof edge
        (0.76,  0.83, 0.88, 0.77, 0.72),   # windshield base
    ]
    parts.append(create_profile_body("FJ_Cabin", cabin_profile, m_glass, bevel=0.025))
    parts.append(create_box_mesh("FJ_RoofCap", (1.24, 0.92, 0.06), (0, -0.22, 1.31), m_blue, bevel=0.02))
    parts.append(create_box_mesh("FJ_RoofVent", (0.24, 0.28, 0.06), (0, 0.04, 1.36), m_blue, bevel=0.015))

    # Iconic intercooler hood scoop + side vents
    parts.append(create_box_mesh("FJ_HoodScoop", (0.56, 0.42, 0.10), (0, 1.15, 0.81), m_blue, bevel=0.02))
    parts.append(create_box_mesh("FJ_HoodScoopMouth", (0.48, 0.05, 0.06), (0, 1.36, 0.81), m_black, bevel=0.005))

    # Side livery swooshes (classic 555-inspired yellow graphic blocks)
    parts.append(create_box_mesh("FJ_SideStripe", (1.80, 1.70, 0.14), (0, -0.15, 0.56), m_neon, bevel=0.01))
    parts.append(create_box_mesh("FJ_RoofNumberPlate", (0.68, 0.46, 0.07), (0, -0.32, 1.315), m_neon, bevel=0.01))

    # Widebody arches
    for tag, sx in [("L", -0.88), ("R", 0.88)]:
        for ax, sy in [("F", 1.24), ("R", -1.20)]:
            parts.append(create_box_mesh(f"FJ_Flare_{ax}{tag}", (0.14, 0.74, 0.38), (sx, sy, 0.44), m_blue, bevel=0.03))

    # Signature tall WRC rear wing on trunk
    parts.append(create_box_mesh("FJ_WingTop", (1.58, 0.30, 0.06), (0, -1.78, 1.22), m_blue, bevel=0.015))
    for tag, sx in [("L", -0.76), ("R", 0.76)]:
        parts.append(create_box_mesh(f"FJ_WingPillar_{tag}", (0.06, 0.28, 0.40), (sx, -1.78, 1.04), m_blue, bevel=0.01))
    parts.append(create_box_mesh("FJ_WingYellowAccent", (1.52, 0.10, 0.07), (0, -1.89, 1.22), m_neon, bevel=0.008))

    # Front grille + bumper fog lights + headlights + taillights
    parts.append(create_box_mesh("FJ_Grille", (0.76, 0.06, 0.14), (0, 1.94, 0.52), m_black, bevel=0.01))
    parts.append(create_box_mesh("FJ_FrontLip", (1.68, 0.18, 0.08), (0, 1.90, 0.20), m_black, bevel=0.015))
    for tag, lx in [("L", -0.58), ("R", 0.58)]:
        parts.append(create_box_mesh(f"FJ_Headlight_{tag}", (0.32, 0.06, 0.13), (lx, 1.94, 0.54), m_head, bevel=0.01))
        parts.append(add_cylinder_lamp(f"FJ_BumperFog_{tag}", 0.10, 0.08, (lx * 0.96, 1.94, 0.34), (0, 0, 0), m_head))
        parts.append(create_box_mesh(f"FJ_Taillight_{tag}", (0.42, 0.06, 0.13), (lx * 0.95, -1.94, 0.68), m_tail, bevel=0.01))
        parts.append(create_box_mesh(f"FJ_Mirror_{tag}", (0.14, 0.12, 0.08), (sx_val := (-0.85 if tag == "L" else 0.85), 0.62, 0.88), m_blue, bevel=0.01))

    for p in parts:
        link_to_collection(p, coll)
        parent_keep_local(p, root)

    wheel_specs = [
        ("Wheel_FL", (-0.84, 1.24, 0.31), True),
        ("Wheel_FR", (0.84, 1.24, 0.31), False),
        ("Wheel_RL", (-0.84, -1.20, 0.31), True),
        ("Wheel_RR", (0.84, -1.20, 0.31), False),
    ]
    for wname, pos, is_left in wheel_specs:
        w = create_wheel(wname, 0.31, 0.25, m_tire, m_rim, m_hub, is_left=is_left)
        w.location = pos
        link_to_collection(w, coll)
        parent_keep_local(w, root)

    return root


def select_hierarchy(root):
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for ch in root.children:
        ch.select_set(True)
    bpy.context.view_layer.objects.active = root


def export_individual_car(car_name, build_fn):
    clear_scene()
    coll = bpy.data.collections.new(car_name)
    bpy.context.scene.collection.children.link(coll)
    root = build_fn(coll)

    blend_path = os.path.join(CARS_DIR, f"{car_name}.blend")
    glb_path = os.path.join(CARS_DIR, f"{car_name}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    select_hierarchy(root)
    bpy.ops.export_scene.gltf(filepath=glb_path, use_selection=True, export_format="GLB")
    print(f"Exported {car_name}: {blend_path} and {glb_path}")


def render_cars_showcase():
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.15

    # Soft studio world with warm gradient
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.76, 0.82, 0.88, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Studio pedestal floor
    floor_mat = make_mat("StudioFloor", (0.86, 0.82, 0.74), roughness=0.85)
    floor = create_box_mesh("StudioFloor", (28.0, 18.0, 0.2), (0, 0, -0.10), floor_mat, bevel=0.0)
    scene.collection.objects.link(floor)

    # Build all 3 cars side-by-side on angled pedestals
    cars = [
        ("la_wedge", build_la_wedge, (-3.6, 0.2, 0.0), 0.35),
        ("das_hammer_s1", build_das_hammer_s1, (0.0, -0.2, 0.0), 0.28),
        ("the_fujin", build_the_fujin, (3.6, 0.2, 0.0), 0.22),
    ]
    for cname, bfn, loc, rot_z in cars:
        coll = bpy.data.collections.new(cname)
        scene.collection.children.link(coll)
        root = bfn(coll)
        root.location = loc
        root.rotation_euler = (0, 0, rot_z)

    # Key golden sun light + soft fill
    sun_data = bpy.data.lights.new("KeySun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.93, 0.82)
    sun_data.angle = math.radians(4.0)
    sun = bpy.data.objects.new("KeySun", sun_data)
    sun.rotation_euler = (math.radians(52), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)

    fill_data = bpy.data.lights.new("FillArea", type="AREA")
    fill_data.energy = 120.0
    fill_data.size = 10.0
    fill_data.color = (0.75, 0.87, 1.0)
    fill = bpy.data.objects.new("FillArea", fill_data)
    fill.location = (-6.0, 6.0, 5.5)
    fill.rotation_euler = (math.radians(55), 0, math.radians(-135))
    scene.collection.objects.link(fill)

    # Camera 1: Hero 3/4 showcase angle (wide enough for all 3 cars)
    cam_data = bpy.data.cameras.new("ShowcaseCam")
    cam_data.lens = 42.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 13.5
    cam_data.dof.aperture_fstop = 5.6
    cam = bpy.data.objects.new("ShowcaseCam", cam_data)
    cam.location = (0.0, 13.4, 3.8)
    direction = Vector((0.0, 0.0, 0.60)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.filepath = os.path.join(RENDERS_DIR, "cars_showcase.png")
    bpy.ops.render.render(write_still=True)

    # Camera 2: Art of Rally signature elevated isometric view
    cam.location = (8.8, 10.2, 10.4)
    direction = Vector((0.0, 0.0, 0.4)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_data.dof.focus_distance = 16.8
    scene.render.filepath = os.path.join(RENDERS_DIR, "cars_isometric.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered cars_showcase.png and cars_isometric.png")


if __name__ == "__main__":
    export_individual_car("das_hammer_s1", build_das_hammer_s1)
    export_individual_car("la_wedge", build_la_wedge)
    export_individual_car("the_fujin", build_the_fujin)
    render_cars_showcase()
