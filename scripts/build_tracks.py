"""
Build 2 custom stylized 'art of rally'-inspired diorama rally stages in Blender 5.3.1:
  1. finland_forest_stage  (Sweeping gravel S-bend, jump crest, pine/birch forest, cabin, start arch)
  2. japan_touge_stage     (Misty mountain pass hairpins, tarmac curbs, Armco guardrails, sakura & Torii gate)

Exports .blend and .glb files into assets/custom/tracks/ and renders
elevated isometric gameplay views + wide diorama overviews into renders/.
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

BASE_DIR = "/Users/swastik/Documents/art of rally"
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
TRACKS_DIR = os.path.join(BASE_DIR, "assets", "custom", "tracks")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(TRACKS_DIR, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import build_cars as cars_mod


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.75, metallic=0.0, emission=None, emission_strength=0.0):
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
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def link_obj(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)


def catmull_rom(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def sample_spline(control_pts, samples_per_seg=28):
    pts = [Vector(p) for p in control_pts]
    # Duplicate endpoints for open Catmull-Rom
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(1, len(ext) - 2):
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            out.append(catmull_rom(ext[i - 1], ext[i], ext[i + 1], ext[i + 2], t))
    out.append(pts[-1].copy())
    return out


def compute_spline_frames(spline_pts):
    frames = []
    n = len(spline_pts)
    for i, p in enumerate(spline_pts):
        if i == 0:
            tan = (spline_pts[1] - spline_pts[0]).normalized()
        elif i == n - 1:
            tan = (spline_pts[-1] - spline_pts[-2]).normalized()
        else:
            tan = (spline_pts[i + 1] - spline_pts[i - 1]).normalized()
        # Horizontal right vector
        horiz_tan = Vector((tan.x, tan.y, 0.0))
        if horiz_tan.length < 1e-5:
            horiz_tan = Vector((1.0, 0.0, 0.0))
        horiz_tan.normalize()
        right = Vector((horiz_tan.y, -horiz_tan.x, 0.0)).normalized()
        up = right.cross(tan).normalized()
        frames.append((p, tan, right, up))
    return frames


def closest_spline_info(x, y, spline_pts):
    best_d2 = 1e18
    best_z = 0.0
    best_idx = 0
    for idx, p in enumerate(spline_pts):
        dx = x - p.x
        dy = y - p.y
        d2 = dx * dx + dy * dy
        if d2 < best_d2:
            best_d2 = d2
            best_z = p.z
            best_idx = idx
    return math.sqrt(best_d2), best_z, best_idx


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def build_sculpted_terrain(
    name,
    size_xy,
    grid_n,
    spline_pts,
    road_half_w,
    shoulder_w,
    base_height_fn,
    mat_low,
    mat_mid,
    mat_high,
    mat_skirt,
    coll,
    skirt_z=-12.0,
):
    """
    Create a smooth tabletop diorama terrain mesh whose height conforms seamlessly
    around the road spline and features clean biome color-band materials + diorama skirt.
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    sx, sy = size_xy
    verts_grid = [[None] * (grid_n + 1) for _ in range(grid_n + 1)]
    for iy in range(grid_n + 1):
        vy = -sy * 0.5 + (iy / float(grid_n)) * sy
        for ix in range(grid_n + 1):
            vx = -sx * 0.5 + (ix / float(grid_n)) * sx
            dist, road_z, _ = closest_spline_info(vx, vy, spline_pts)
            nat_z = base_height_fn(vx, vy)
            # Blend smoothly from road elevation to natural hillside
            blend_inner = road_half_w + 0.4
            blend_outer = road_half_w + shoulder_w + 7.5
            w = smoothstep(blend_inner, blend_outer, dist)
            vz = road_z * (1.0 - w) + nat_z * w
            # Keep terrain slightly recessed directly under the road ribbon to prevent z-fighting
            if dist < road_half_w + 0.55:
                vz -= 0.14
            verts_grid[iy][ix] = bm.verts.new((vx, vy, vz))

    for iy in range(grid_n):
        for ix in range(grid_n):
            v00 = verts_grid[iy][ix]
            v10 = verts_grid[iy][ix + 1]
            v11 = verts_grid[iy + 1][ix + 1]
            v01 = verts_grid[iy + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            avg_z = (v00.co.z + v10.co.z + v11.co.z + v01.co.z) * 0.25
            # Subtle height/slope color-blocking like art of rally
            if avg_z > 8.0:
                f.material_index = 2
            elif avg_z > 1.8:
                f.material_index = 1
            else:
                f.material_index = 0
            f.smooth = True

    # Add clean tabletop diorama base skirt around the 4 outer edges
    edge_loops = [
        [verts_grid[0][ix] for ix in range(grid_n + 1)],
        [verts_grid[iy][grid_n] for iy in range(grid_n + 1)],
        [verts_grid[grid_n][ix] for ix in range(grid_n, -1, -1)],
        [verts_grid[iy][0] for iy in range(grid_n, -1, -1)],
    ]
    for loop in edge_loops:
        bot_verts = [bm.verts.new((v.co.x, v.co.y, skirt_z)) for v in loop]
        for k in range(len(loop) - 1):
            f = bm.faces.new((loop[k], bot_verts[k], bot_verts[k + 1], loop[k + 1]))
            f.material_index = 3

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_low)
    obj.data.materials.append(mat_mid)
    obj.data.materials.append(mat_high)
    obj.data.materials.append(mat_skirt)
    link_obj(obj, coll)
    return obj


def build_spline_road(
    name,
    frames,
    half_w,
    shoulder_w,
    mat_road,
    mat_rut,
    mat_line,
    mat_shoulder,
    coll,
    is_tarmac=False,
    add_guardrail=False,
    mat_rail=None,
):
    """
    Loft a clean multi-band road ribbon along spline frames:
    - Outer shoulders (left & right, sloping gently down into terrain)
    - Road deck + subtle darker tire tracks (gravel) or crisp white edge lines (tarmac)
    - Optional Armco guardrail along outer cliff edges
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    # Cross-section offsets (lateral distance u, vertical dz)
    # 9 profile vertices per station -> 8 quad strips per segment
    if is_tarmac:
        offsets = [
            (-half_w - shoulder_w, -0.22),
            (-half_w, 0.02),
            (-half_w + 0.22, 0.025),
            (-0.12, 0.025),
            (0.12, 0.025),
            (half_w - 0.22, 0.025),
            (half_w, 0.02),
            (half_w + shoulder_w, -0.22),
        ]
        strip_mats = [3, 2, 0, 2, 0, 2, 3]  # shoulder, white line, tarmac, center line, tarmac, white line, shoulder
    else:
        offsets = [
            (-half_w - shoulder_w, -0.24),
            (-half_w, 0.02),
            (-half_w * 0.56, 0.022),
            (-half_w * 0.24, 0.018),
            (half_w * 0.24, 0.018),
            (half_w * 0.56, 0.022),
            (half_w, 0.02),
            (half_w + shoulder_w, -0.24),
        ]
        strip_mats = [3, 0, 1, 0, 1, 0, 3]  # shoulder, gravel, dark rut, gravel center, dark rut, gravel, shoulder

    rings = []
    for pos, tan, right, up in frames:
        ring = []
        for u, dz in offsets:
            pt = pos + right * u + Vector((0, 0, dz))
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s_idx, m_idx in enumerate(strip_mats):
            # Make dashed center line on tarmac every 3 segments
            actual_m = m_idx
            if is_tarmac and s_idx == 3 and (i % 4 >= 2):
                actual_m = 0
            f = bm.faces.new((r0[s_idx], r0[s_idx + 1], r1[s_idx + 1], r1[s_idx]))
            f.material_index = actual_m
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_road)
    obj.data.materials.append(mat_rut)
    obj.data.materials.append(mat_line)
    obj.data.materials.append(mat_shoulder)
    link_obj(obj, coll)

    if add_guardrail and mat_rail is not None:
        # Build continuous roadside Armco rail along one/both sides on outer turns
        rail_mesh = bpy.data.meshes.new(name + "_Guardrail")
        rbm = bmesh.new()
        for side_sign in (-1.0, 1.0):
            rail_off = side_sign * (half_w + 0.45)
            prev_top = None
            prev_bot = None
            for i in range(0, len(frames), 2):
                pos, tan, right, up = frames[i]
                base_p = pos + right * rail_off
                v_bot = rbm.verts.new(base_p + Vector((0, 0, 0.34)))
                v_top = rbm.verts.new(base_p + Vector((0, 0, 0.56)))
                if prev_top is not None:
                    rbm.faces.new((prev_bot, prev_top, v_top, v_bot))
                prev_bot, prev_top = v_bot, v_top
                # Support post every 8 samples
                if i % 8 == 0:
                    post = bmesh.ops.create_cube(rbm, size=1.0)["verts"]
                    bmesh.ops.scale(rbm, vec=(0.08, 0.08, 0.62), verts=post)
                    bmesh.ops.translate(rbm, verts=post, vec=base_p + Vector((0, 0, 0.28)))
        bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
        rbm.to_mesh(rail_mesh)
        rbm.free()
        rail_obj = bpy.data.objects.new(name + "_Guardrail", rail_mesh)
        rail_obj.data.materials.append(mat_rail)
        link_obj(rail_obj, coll)

    return obj


def create_pine_tree_mesh(name, mat_trunk, mat_foliage):
    """Stylized rounded multi-tier conifer matching art of rally's soft pine aesthetic."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    # Trunk
    tv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.22, radius2=0.14, depth=2.0)["verts"]
    bmesh.ops.translate(bm, verts=tv, vec=(0, 0, 1.0))
    for v in tv:
        for f in v.link_faces:
            f.material_index = 0

    # 3 soft rounded cone-dome tiers
    tiers = [(1.85, 1.55, 2.2), (3.15, 1.25, 2.0), (4.35, 0.88, 1.7)]
    for zc, rad, h in tiers:
        cv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=9, radius1=rad, radius2=rad * 0.24, depth=h)["verts"]
        bmesh.ops.translate(bm, verts=cv, vec=(0, 0, zc))
        for v in cv:
            for f in v.link_faces:
                f.material_index = 1
                f.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_foliage)
    return mesh


def create_bushy_tree_mesh(name, mat_trunk, mat_canopy):
    """The Witness / art of rally style rounded cluster tree (for birch, autumn, or sakura)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    tv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.24, radius2=0.14, depth=2.3)["verts"]
    bmesh.ops.translate(bm, verts=tv, vec=(0, 0, 1.15))
    for v in tv:
        for f in v.link_faces:
            f.material_index = 0

    blobs = [
        ((0.0, 0.0, 3.1), 1.45),
        ((0.75, 0.45, 2.75), 1.05),
        ((-0.70, -0.35, 2.85), 1.02),
        ((0.15, -0.65, 3.35), 0.95),
    ]
    for pos, r in blobs:
        iv = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)["verts"]
        bmesh.ops.scale(bm, vec=(1.05, 1.05, 0.84), verts=iv)
        bmesh.ops.translate(bm, verts=iv, vec=pos)
        for v in iv:
            for f in v.link_faces:
                f.material_index = 1
                f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_canopy)
    return mesh


def create_boulder_mesh(name, mat_rock):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    rng = random.Random(42)
    for v in bm.verts:
        v.co.x *= rng.uniform(0.85, 1.25)
        v.co.y *= rng.uniform(0.85, 1.25)
        v.co.z *= rng.uniform(0.65, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_rock)
    return mesh


def create_nordic_cabin(name, loc, rot_z, coll):
    m_red = make_mat("CabinRed", (0.68, 0.16, 0.13), roughness=0.78)
    m_white = make_mat("CabinTrim", (0.94, 0.93, 0.90), roughness=0.65)
    m_roof = make_mat("CabinRoof", (0.18, 0.19, 0.22), roughness=0.80)
    m_win = make_mat("CabinWin", (0.98, 0.85, 0.50), roughness=0.2, emission=(0.98, 0.82, 0.45), emission_strength=1.4)

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    link_obj(root, coll)

    body = cars_mod.create_box_mesh(name + "_Body", (4.6, 3.6, 2.4), (0, 0, 1.2), m_red, bevel=0.04)
    roof = cars_mod.create_box_mesh(name + "_Roof", (5.1, 4.1, 0.24), (0, 0, 2.55), m_roof, bevel=0.03)
    # Pitched roof block
    r_prof = [
        (-2.05, 2.40, 2.50, 2.55, 2.55),
        (0.0,   2.40, 3.65, 2.55, 0.12),
        (2.05,  2.40, 2.50, 2.55, 2.55),
    ]
    pitched = cars_mod.create_profile_body(name + "_PitchedRoof", r_prof, m_roof, bevel=0.02)
    door = cars_mod.create_box_mesh(name + "_Door", (0.95, 0.12, 1.85), (0.0, 1.80, 0.95), m_white, bevel=0.02)
    win1 = cars_mod.create_box_mesh(name + "_Win1", (0.85, 0.12, 0.85), (-1.25, 1.80, 1.35), m_win, bevel=0.01)
    win2 = cars_mod.create_box_mesh(name + "_Win2", (0.85, 0.12, 0.85), (1.25, 1.80, 1.35), m_win, bevel=0.01)

    for p in (body, roof, pitched, door, win1, win2):
        link_obj(p, coll)
        p.parent = root
    return root


def create_start_arch(name, pos, tan, right, coll):
    m_post = make_mat("ArchPost", (0.94, 0.94, 0.92), roughness=0.45)
    m_banner = make_mat("ArchRed", (0.86, 0.16, 0.14), roughness=0.4)
    m_accent = make_mat("ArchYellow", (0.95, 0.78, 0.12), roughness=0.4)

    root = bpy.data.objects.new(name, None)
    root.location = pos
    ang = math.atan2(tan.y, tan.x) - math.pi * 0.5
    root.rotation_euler = (0, 0, ang)
    link_obj(root, coll)

    p_l = cars_mod.create_box_mesh(name + "_PostL", (0.35, 0.35, 4.4), (-4.4, 0, 2.2), m_post, bevel=0.02)
    p_r = cars_mod.create_box_mesh(name + "_PostR", (0.35, 0.35, 4.4), (4.4, 0, 2.2), m_post, bevel=0.02)
    beam = cars_mod.create_box_mesh(name + "_Banner", (9.2, 0.55, 1.05), (0, 0, 4.15), m_banner, bevel=0.03)
    trim = cars_mod.create_box_mesh(name + "_Trim", (9.25, 0.58, 0.22), (0, 0, 4.58), m_accent, bevel=0.02)
    for p in (p_l, p_r, beam, trim):
        link_obj(p, coll)
        p.parent = root
    return root


def create_torii_gate(name, loc, rot_z, coll):
    m_vermilion = make_mat("ToriiRed", (0.82, 0.13, 0.10), roughness=0.50)
    m_dark = make_mat("ToriiDark", (0.12, 0.11, 0.12), roughness=0.60)

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    link_obj(root, coll)

    parts = [
        cars_mod.create_box_mesh(name + "_PillarL", (0.42, 0.42, 4.6), (-1.75, 0, 2.3), m_vermilion, bevel=0.03),
        cars_mod.create_box_mesh(name + "_PillarR", (0.42, 0.42, 4.6), (1.75, 0, 2.3), m_vermilion, bevel=0.03),
        cars_mod.create_box_mesh(name + "_BaseL", (0.58, 0.58, 0.45), (-1.75, 0, 0.22), m_dark, bevel=0.03),
        cars_mod.create_box_mesh(name + "_BaseR", (0.58, 0.58, 0.45), (1.75, 0, 0.22), m_dark, bevel=0.03),
        cars_mod.create_box_mesh(name + "_Nuki", (4.4, 0.26, 0.30), (0, 0, 3.65), m_vermilion, bevel=0.02),
        cars_mod.create_box_mesh(name + "_Kasagi", (5.4, 0.46, 0.36), (0, 0, 4.65), m_vermilion, bevel=0.03),
        cars_mod.create_box_mesh(name + "_Cap", (5.6, 0.52, 0.16), (0, 0, 4.86), m_dark, bevel=0.02),
    ]
    for p in parts:
        link_obj(p, coll)
        p.parent = root
    return root


def add_chevron_sign(name, pos, look_dir, coll):
    m_post = make_mat("SignPost", (0.28, 0.28, 0.30), roughness=0.6)
    m_red = make_mat("SignRed", (0.88, 0.14, 0.12), roughness=0.4)
    m_white = make_mat("SignWhite", (0.95, 0.95, 0.93), roughness=0.4)
    root = bpy.data.objects.new(name, None)
    root.location = pos
    root.rotation_euler = (0, 0, math.atan2(look_dir.y, look_dir.x) - math.pi * 0.5)
    link_obj(root, coll)
    p1 = cars_mod.create_box_mesh(name + "_Post", (0.12, 0.12, 1.4), (0, 0, 0.7), m_post, bevel=0.01)
    p2 = cars_mod.create_box_mesh(name + "_Board", (0.95, 0.08, 0.55), (0, 0, 1.35), m_red, bevel=0.01)
    p3 = cars_mod.create_box_mesh(name + "_Stripe", (0.35, 0.10, 0.45), (0, 0, 1.35), m_white, bevel=0.01)
    for p in (p1, p2, p3):
        link_obj(p, coll)
        p.parent = root


def add_dust_trail(name, car_pos, car_yaw, color, coll, count=14):
    """Stylized low-poly puff clouds behind drifting car wheels."""
    m_dust = make_mat(name + "_Mat", color, roughness=0.95)
    rng = random.Random(101)
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    back_dir = Vector((math.sin(car_yaw), -math.cos(car_yaw), 0.0))
    for i in range(count):
        t = i / float(count)
        spread = 0.7 + t * 2.2
        p = (
            car_pos
            + back_dir * (1.8 + t * 7.5)
            + Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), 0.25 + t * 1.15))
        )
        r = rng.uniform(0.32, 0.68) * (0.7 + t * 0.75)
        iv = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)["verts"]
        bmesh.ops.translate(bm, verts=iv, vec=p)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(m_dust)
    link_obj(obj, coll)
    return obj


def add_spectator_group(name, center_pos, look_dir, coll, count=6):
    rng = random.Random(hash(name) & 0xFFFF)
    jacket_colors = [
        (0.88, 0.22, 0.18),
        (0.18, 0.52, 0.85),
        (0.94, 0.75, 0.14),
        (0.22, 0.68, 0.36),
        (0.92, 0.92, 0.90),
    ]
    m_head = make_mat("SpecHead", (0.90, 0.74, 0.62), roughness=0.7)
    right = Vector((-look_dir.y, look_dir.x, 0.0)).normalized()
    for i in range(count):
        off = right * ((i - count * 0.5) * 0.85 + rng.uniform(-0.15, 0.15)) + look_dir * rng.uniform(-0.4, 0.4)
        p = center_pos + off
        m_j = make_mat(f"SpecJacket_{i % len(jacket_colors)}", jacket_colors[i % len(jacket_colors)], roughness=0.75)
        body = cars_mod.create_box_mesh(f"{name}_B{i}", (0.36, 0.26, 0.82), (p.x, p.y, p.z + 0.41), m_j, bevel=0.05)
        head = cars_mod.create_box_mesh(f"{name}_H{i}", (0.24, 0.24, 0.24), (p.x, p.y, p.z + 0.96), m_head, bevel=0.06)
        link_obj(body, coll)
        link_obj(head, coll)


def setup_world_and_lighting(sky_color, sun_color, sun_energy, sun_rot_deg, mist_color=None):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.15

    world = bpy.data.worlds.new("StageWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*(mist_color or sky_color), 1.0)
        bg.inputs["Strength"].default_value = 1.05

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = sun_energy
    sun_d.color = sun_color
    sun_d.angle = math.radians(4.0)
    sun = bpy.data.objects.new("Sun", sun_d)
    sun.rotation_euler = tuple(math.radians(a) for a in sun_rot_deg)
    scene.collection.objects.link(sun)

    # Soft sky fill light for rich diorama shadow contrast
    fill_d = bpy.data.lights.new("SkyFill", type="AREA")
    fill_d.energy = 6500.0
    fill_d.size = 140.0
    fill_d.color = sky_color
    fill = bpy.data.objects.new("SkyFill", fill_d)
    fill.location = (-20.0, 20.0, 95.0)
    scene.collection.objects.link(fill)


def render_camera(name, loc, target, lens, fstop, out_path):
    scene = bpy.context.scene
    cam_d = bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_d.clip_end = 500.0
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = (Vector(target) - Vector(loc)).length
    cam_d.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cam_d)
    cam.location = loc
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)


def build_finland_forest_stage():
    """
    Finland Forest Stage ('1000 Lakes / Korkatti' vibe):
    - Sweeping gravel rally stage with fast S-bend, jump crest, and hairpin
    - Lush teal-green pines + autumn golden-ochre birches
    - Red Nordic cabin, start/finish rally arch, chevron signs, spectators
    - Group B 'das_hammer_s1' mid-drift throwing stylized ochre dust plumes!
    """
    clear_scene()
    scene = bpy.context.scene
    env_coll = bpy.data.collections.new("Finland_Environment")
    props_coll = bpy.data.collections.new("Finland_Props")
    cars_coll = bpy.data.collections.new("Finland_Cars")
    scene.collection.children.link(env_coll)
    scene.collection.children.link(props_coll)
    scene.collection.children.link(cars_coll)

    # Sweeping S-bend + jump crest + hairpin inside 170x170 diorama
    ctrl_pts = [
        (-74, -66, 1.0),
        (-54, -44, 2.2),
        (-38, -14, 5.4),   # fast jump crest!
        (-16, 18,  2.8),
        (16,  34,  1.6),
        (46,  24,  2.4),
        (54,  -4,  2.8),   # sweeping hairpin apex
        (30,  -28, 3.4),
        (24,  -56, 2.0),
        (58,  -72, 1.2),
    ]
    spline_pts = sample_spline(ctrl_pts, samples_per_seg=28)
    frames = compute_spline_frames(spline_pts)

    def finland_height(x, y):
        return (
            2.2
            + 2.8 * math.sin(x * 0.038 + 0.5) * math.cos(y * 0.035)
            + 1.6 * math.sin((x + y) * 0.048)
            + (4.2 if x < -10 and y > 25 else 0.0) * smoothstep(20, 65, y)
        )

    m_grass_low = make_mat("Fin_GrassLow", (0.24, 0.42, 0.21), roughness=0.92)
    m_grass_mid = make_mat("Fin_GrassMid", (0.26, 0.44, 0.22), roughness=0.92)
    m_grass_high = make_mat("Fin_HillTop", (0.34, 0.45, 0.22), roughness=0.92)
    m_skirt = make_mat("Fin_DioramaSkirt", (0.22, 0.19, 0.16), roughness=0.95)

    build_sculpted_terrain(
        "Finland_Terrain",
        (165.0, 165.0),
        125,
        spline_pts,
        road_half_w=3.8,
        shoulder_w=1.8,
        base_height_fn=finland_height,
        mat_low=m_grass_low,
        mat_mid=m_grass_mid,
        mat_high=m_grass_high,
        mat_skirt=m_skirt,
        coll=env_coll,
        skirt_z=-9.0,
    )

    m_gravel = make_mat("Fin_Gravel", (0.74, 0.58, 0.39), roughness=0.95)
    m_rut = make_mat("Fin_GravelRut", (0.58, 0.43, 0.28), roughness=0.96)
    m_edge = make_mat("Fin_GravelEdge", (0.78, 0.65, 0.46), roughness=0.95)
    m_shoulder = make_mat("Fin_Shoulder", (0.52, 0.44, 0.27), roughness=0.95)

    build_spline_road(
        "Finland_GravelRoad",
        frames,
        half_w=3.8,
        shoulder_w=1.8,
        mat_road=m_gravel,
        mat_rut=m_rut,
        mat_line=m_edge,
        mat_shoulder=m_shoulder,
        coll=env_coll,
        is_tarmac=False,
    )

    # Stylized trees (pines + golden birches + green birches)
    m_trunk = make_mat("Fin_Trunk", (0.34, 0.24, 0.18), roughness=0.9)
    m_pine_a = make_mat("Fin_PineTeal", (0.14, 0.34, 0.24), roughness=0.88)
    m_pine_b = make_mat("Fin_PineDeep", (0.11, 0.27, 0.20), roughness=0.88)
    m_birch_gold = make_mat("Fin_BirchGold", (0.85, 0.56, 0.16), roughness=0.85)
    m_birch_green = make_mat("Fin_BirchGreen", (0.32, 0.52, 0.22), roughness=0.86)
    m_rock = make_mat("Fin_Rock", (0.48, 0.48, 0.46), roughness=0.88)

    pine_a_mesh = create_pine_tree_mesh("PineMeshA", m_trunk, m_pine_a)
    pine_b_mesh = create_pine_tree_mesh("PineMeshB", m_trunk, m_pine_b)
    birch_g_mesh = create_bushy_tree_mesh("BirchGoldMesh", m_trunk, m_birch_gold)
    birch_gr_mesh = create_bushy_tree_mesh("BirchGreenMesh", m_trunk, m_birch_green)
    rock_mesh = create_boulder_mesh("FinlandBoulderMesh", m_rock)

    rng = random.Random(2026)
    tree_meshes = [pine_a_mesh, pine_b_mesh, pine_a_mesh, birch_g_mesh, birch_gr_mesh]
    placed = 0
    attempts = 0
    while placed < 150 and attempts < 900:
        attempts += 1
        tx = rng.uniform(-76.0, 76.0)
        ty = rng.uniform(-76.0, 76.0)
        dist, road_z, _ = closest_spline_info(tx, ty, spline_pts)
        if dist < 7.8:
            continue
        w = smoothstep(4.2, 13.1, dist)
        tz = road_z * (1.0 - w) + finland_height(tx, ty) * w - 0.15
        tm = rng.choice(tree_meshes)
        t_obj = bpy.data.objects.new(f"Tree_{placed}", tm)
        s = rng.uniform(0.85, 1.55)
        t_obj.location = (tx, ty, tz)
        t_obj.scale = (s, s, s * rng.uniform(0.9, 1.2))
        t_obj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
        link_obj(t_obj, props_coll)
        placed += 1

    # Boulders
    for i in range(28):
        rx = rng.uniform(-72.0, 72.0)
        ry = rng.uniform(-72.0, 72.0)
        dist, road_z, _ = closest_spline_info(rx, ry, spline_pts)
        if dist < 6.4 or dist > 26.0:
            continue
        w = smoothstep(4.2, 13.1, dist)
        rz = road_z * (1.0 - w) + finland_height(rx, ry) * w - 0.1
        b_obj = bpy.data.objects.new(f"Boulder_{i}", rock_mesh)
        sc = rng.uniform(0.65, 1.65)
        b_obj.location = (rx, ry, rz)
        b_obj.scale = (sc, sc * rng.uniform(0.8, 1.2), sc * 0.7)
        b_obj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
        link_obj(b_obj, props_coll)

    # Start / Finish rally arch near early stage
    p0, t0, r0, _ = frames[28]
    create_start_arch("Finland_StartArch", p0, t0, r0, props_coll)

    # Red Nordic cabin overlooking the sweeping S-bend
    cabin_x, cabin_y = -6.0, -8.0
    _, _, _ = closest_spline_info(cabin_x, cabin_y, spline_pts)
    create_nordic_cabin("Finland_Cabin", (cabin_x, cabin_y, finland_height(cabin_x, cabin_y) - 0.2), math.radians(-25), props_coll)

    # Chevron corner signs & spectators around the hairpin apex (frames ~155..178)
    for idx in (148, 158, 168, 178):
        fp, ft, fr, _ = frames[idx]
        add_chevron_sign(f"Fin_Chevron_{idx}", fp + fr * 5.1, -ft, props_coll)

    sp_p, sp_t, sp_r, _ = frames[164]
    add_spectator_group("Finland_Spectators", sp_p - sp_r * 6.4, sp_r, props_coll, count=7)

    # Place Hero Cars in Action!
    # 1) das_hammer_s1 drifting hard through the gravel hairpin
    car1 = cars_mod.build_das_hammer_s1(cars_coll)
    hp, ht, hr, _ = frames[162]
    car1.location = hp + Vector((0, 0, 0.04))
    travel_yaw = math.atan2(ht.y, ht.x) - math.pi * 0.5
    drift_yaw = travel_yaw + math.radians(28.0)  # Scandinavian flick slide!
    car1.rotation_euler = (0, 0, drift_yaw)
    add_dust_trail("Finland_Dust_Hammer", hp, drift_yaw, (0.82, 0.72, 0.54), props_coll, count=18)

    # 2) la_wedge accelerating up the crest further back
    car2 = cars_mod.build_la_wedge(cars_coll)
    wp, wt, wr, _ = frames[76]
    car2.location = wp + Vector((0, 0, 0.04))
    w_yaw = math.atan2(wt.y, wt.x) - math.pi * 0.5
    car2.rotation_euler = (0, math.radians(-5.0), w_yaw + math.radians(-10.0))
    add_dust_trail("Finland_Dust_Wedge", wp, w_yaw, (0.82, 0.72, 0.54), props_coll, count=10)

    # Golden hour sunset lighting + misty depth
    setup_world_and_lighting(
        sky_color=(0.74, 0.83, 0.91),
        sun_color=(1.0, 0.82, 0.56),
        sun_energy=4.6,
        sun_rot_deg=(64.0, 12.0, -48.0),
        mist_color=(0.92, 0.86, 0.76),
    )

    # Save .blend and .glb
    blend_path = os.path.join(TRACKS_DIR, "finland_forest_stage.blend")
    glb_path = os.path.join(TRACKS_DIR, "finland_forest_stage.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB")
    print(f"Saved {blend_path} and {glb_path}")

    # Render 1: Art of Rally signature isometric chase view on drifting Das Hammer S1
    render_camera(
        "Finland_IsoCam",
        loc=(hp.x + 22.0, hp.y - 26.0, hp.z + 24.0),
        target=(hp.x - 2.0, hp.y + 3.0, hp.z + 0.5),
        lens=44.0,
        fstop=2.8,
        out_path=os.path.join(RENDERS_DIR, "finland_isometric.png"),
    )

    # Render 2: Wide tabletop diorama overview
    render_camera(
        "Finland_WideCam",
        loc=(-72.0, -102.0, 68.0),
        target=(0.0, -8.0, 2.0),
        lens=36.0,
        fstop=5.6,
        out_path=os.path.join(RENDERS_DIR, "finland_diorama_wide.png"),
    )


def build_japan_touge_stage():
    """
    Japan Mountain Pass Stage ('Kanto Mountains / Irohazaka' vibe):
    - Steep sculpted mountain ridge with switchback tarmac hairpins
    - White edge lines, red/white apex curbs, continuous Armco guardrails
    - Pastel pink sakura trees + dark cedar trees + bright red Torii gate
    - Group A 'the_fujin' drifting around the upper hairpin with tire smoke!
    """
    clear_scene()
    scene = bpy.context.scene
    env_coll = bpy.data.collections.new("Japan_Environment")
    props_coll = bpy.data.collections.new("Japan_Props")
    cars_coll = bpy.data.collections.new("Japan_Cars")
    scene.collection.children.link(env_coll)
    scene.collection.children.link(props_coll)
    scene.collection.children.link(cars_coll)

    # Switchback touge climb!
    ctrl_pts = [
        (-70, -64, 1.5),
        (-36, -54, 3.2),
        (18,  -56, 4.8),
        (56,  -38, 6.2),   # Lower Hairpin
        (26,  -12, 7.6),
        (-28, -4,  9.0),
        (-56, 18,  10.4),  # Upper Hairpin
        (-24, 44,  11.8),
        (28,  54,  13.2),
        (68,  66,  14.4),
    ]
    spline_pts = sample_spline(ctrl_pts, samples_per_seg=28)
    frames = compute_spline_frames(spline_pts)

    def japan_height(x, y):
        # Mountain slope rising toward +Y and +X
        slope = 7.5 + (y + 60.0) * 0.085 + (x + 20.0) * 0.03
        undulation = 2.6 * math.sin(x * 0.045) * math.cos(y * 0.042)
        return max(0.2, slope + undulation)

    m_moss_low = make_mat("Jpn_ValleyMoss", (0.18, 0.32, 0.22), roughness=0.92)
    m_slope_mid = make_mat("Jpn_MountainGreen", (0.20, 0.35, 0.23), roughness=0.92)
    m_ridge_high = make_mat("Jpn_RidgeSlate", (0.24, 0.36, 0.26), roughness=0.92)
    m_skirt = make_mat("Jpn_Skirt", (0.16, 0.17, 0.20), roughness=0.95)

    build_sculpted_terrain(
        "Japan_Terrain",
        (165.0, 165.0),
        125,
        spline_pts,
        road_half_w=3.5,
        shoulder_w=1.5,
        base_height_fn=japan_height,
        mat_low=m_moss_low,
        mat_mid=m_slope_mid,
        mat_high=m_ridge_high,
        mat_skirt=m_skirt,
        coll=env_coll,
        skirt_z=-6.0,
    )

    m_tarmac = make_mat("Jpn_Tarmac", (0.20, 0.21, 0.24), roughness=0.82)
    m_rut = make_mat("Jpn_TarmacDark", (0.16, 0.17, 0.20), roughness=0.85)
    m_line = make_mat("Jpn_WhiteLine", (0.93, 0.93, 0.91), roughness=0.65)
    m_shoulder = make_mat("Jpn_Shoulder", (0.34, 0.36, 0.31), roughness=0.92)
    m_rail = make_mat("Jpn_Armco", (0.76, 0.78, 0.80), roughness=0.45, metallic=0.35)

    build_spline_road(
        "Japan_TougeRoad",
        frames,
        half_w=3.5,
        shoulder_w=1.5,
        mat_road=m_tarmac,
        mat_rut=m_rut,
        mat_line=m_line,
        mat_shoulder=m_shoulder,
        coll=env_coll,
        is_tarmac=True,
        add_guardrail=True,
        mat_rail=m_rail,
    )

    # Sakura + Cedar forest
    m_trunk = make_mat("Jpn_Trunk", (0.28, 0.20, 0.18), roughness=0.9)
    m_sakura_a = make_mat("Jpn_SakuraPink", (0.94, 0.50, 0.64), roughness=0.82)
    m_sakura_b = make_mat("Jpn_SakuraSoft", (0.97, 0.68, 0.78), roughness=0.82)
    m_cedar = make_mat("Jpn_Cedar", (0.12, 0.28, 0.21), roughness=0.88)
    m_rock = make_mat("Jpn_Rock", (0.40, 0.42, 0.44), roughness=0.88)

    sakura_a_mesh = create_bushy_tree_mesh("SakuraMeshA", m_trunk, m_sakura_a)
    sakura_b_mesh = create_bushy_tree_mesh("SakuraMeshB", m_trunk, m_sakura_b)
    cedar_mesh = create_pine_tree_mesh("CedarMesh", m_trunk, m_cedar)
    rock_mesh = create_boulder_mesh("JapanBoulderMesh", m_rock)

    rng = random.Random(777)
    tree_meshes = [sakura_a_mesh, sakura_b_mesh, cedar_mesh, cedar_mesh]
    placed = 0
    attempts = 0
    while placed < 155 and attempts < 900:
        attempts += 1
        tx = rng.uniform(-76.0, 76.0)
        ty = rng.uniform(-76.0, 76.0)
        dist, road_z, _ = closest_spline_info(tx, ty, spline_pts)
        if dist < 7.2:
            continue
        w = smoothstep(3.9, 12.5, dist)
        tz = road_z * (1.0 - w) + japan_height(tx, ty) * w - 0.15
        tm = rng.choice(tree_meshes)
        t_obj = bpy.data.objects.new(f"JpnTree_{placed}", tm)
        s = rng.uniform(0.85, 1.50)
        t_obj.location = (tx, ty, tz)
        t_obj.scale = (s, s, s * rng.uniform(0.9, 1.15))
        t_obj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
        link_obj(t_obj, props_coll)
        placed += 1

    # Boulders
    for i in range(26):
        rx = rng.uniform(-72.0, 72.0)
        ry = rng.uniform(-72.0, 72.0)
        dist, road_z, _ = closest_spline_info(rx, ry, spline_pts)
        if dist < 6.0 or dist > 24.0:
            continue
        w = smoothstep(3.9, 12.5, dist)
        rz = road_z * (1.0 - w) + japan_height(rx, ry) * w - 0.1
        b_obj = bpy.data.objects.new(f"JpnBoulder_{i}", rock_mesh)
        sc = rng.uniform(0.7, 1.8)
        b_obj.location = (rx, ry, rz)
        b_obj.scale = (sc, sc, sc * 0.68)
        link_obj(b_obj, props_coll)

    # Torii gate beside the lower hairpin
    tp, tt, tr, _ = frames[92]
    torii_pos = tp - tr * 10.5 + Vector((0, 0, 0.35))
    create_torii_gate("Japan_ToriiGate", torii_pos, math.atan2(tr.y, tr.x), props_coll)

    # Start arch at bottom climb & chevrons on hairpins
    p0, t0, r0, _ = frames[18]
    create_start_arch("Japan_StartArch", p0, t0, r0, props_coll)
    for idx in (86, 94, 102, 168, 176, 184):
        fp, ft, fr, _ = frames[idx]
        add_chevron_sign(f"Jpn_Chevron_{idx}", fp + fr * 4.5, -ft, props_coll)

    # Hero Cars in Action!
    # 1) the_fujin sliding around upper hairpin
    car1 = cars_mod.build_the_fujin(cars_coll)
    hp, ht, hr, _ = frames[174]
    car1.location = hp + Vector((0, 0, 0.04))
    travel_yaw = math.atan2(ht.y, ht.x) - math.pi * 0.5
    drift_yaw = travel_yaw + math.radians(-26.0)
    car1.rotation_euler = (0, 0, drift_yaw)
    add_dust_trail("Japan_Smoke_Fujin", hp, drift_yaw, (0.90, 0.91, 0.94), props_coll, count=16)

    # 2) la_wedge chasing through lower hairpin
    car2 = cars_mod.build_la_wedge(cars_coll)
    lp, lt, lr, _ = frames[90]
    car2.location = lp + Vector((0, 0, 0.04))
    l_yaw = math.atan2(lt.y, lt.x) - math.pi * 0.5
    car2.rotation_euler = (0, 0, l_yaw + math.radians(18.0))
    add_dust_trail("Japan_Smoke_Wedge", lp, l_yaw + math.radians(18.0), (0.90, 0.91, 0.94), props_coll, count=12)

    # Dreamy sakura dusk / misty mountain pass lighting
    setup_world_and_lighting(
        sky_color=(0.72, 0.77, 0.88),
        sun_color=(1.0, 0.84, 0.74),
        sun_energy=4.2,
        sun_rot_deg=(60.0, -18.0, 35.0),
        mist_color=(0.80, 0.84, 0.93),
    )

    blend_path = os.path.join(TRACKS_DIR, "japan_touge_stage.blend")
    glb_path = os.path.join(TRACKS_DIR, "japan_touge_stage.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB")
    print(f"Saved {blend_path} and {glb_path}")

    # Render 1: Isometric helicopter chase angle on upper touge hairpin
    render_camera(
        "Japan_IsoCam",
        loc=(hp.x - 24.0, hp.y + 24.0, hp.z + 24.0),
        target=(hp.x + 2.0, hp.y - 3.0, hp.z + 0.4),
        lens=44.0,
        fstop=2.8,
        out_path=os.path.join(RENDERS_DIR, "japan_isometric.png"),
    )

    # Render 2: Wide mountain pass diorama overview
    render_camera(
        "Japan_WideCam",
        loc=(-94.0, -96.0, 74.0),
        target=(0.0, 2.0, 6.5),
        lens=36.0,
        fstop=5.6,
        out_path=os.path.join(RENDERS_DIR, "japan_diorama_wide.png"),
    )


if __name__ == "__main__":
    build_finland_forest_stage()
    build_japan_touge_stage()
