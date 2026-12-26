"""Render 1920x1080 Blender 3D backdrops for the Home Screen, Car Selection/Unlock, and Gameplay HUD screenshots."""

import math
import os
import sys
import bpy
from mathutils import Vector

BASE_DIR = "/Users/swastik/Documents/art of rally"
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(RENDERS_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import generate_all_cars as cars_mod
import generate_all_tracks as tracks_mod


def render_homescreen_backdrop():
    fin_cfg = tracks_mod.LOCATIONS[0]
    frames, world, bg, sun_d, fill_d = tracks_mod.build_stage_scene(
        fin_cfg, "Noormarkku", "noormarkku", False, default_season="summer"
    )
    scene = bpy.context.scene
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.eevee.taa_render_samples = 32
    sun_d.energy = 4.8
    sun_d.color = (1.0, 0.84, 0.60)
    fill_d.energy = 5500.0

    cc = bpy.data.collections.new("HeroCar")
    scene.collection.children.link(cc)
    spec = next(c for c in cars_mod.CAR_ROSTER if c["slug"] == "das_hammer_v2")
    car = cars_mod.build_car(spec, cc)
    hp, ht, hr, _ = frames[len(frames) // 2 + 12]
    car.location = hp + hr * 1.4 + Vector((0, 0, 0.04))
    yaw = math.atan2(ht.y, ht.x) - math.pi * 0.5
    car.rotation_euler = (0, 0, yaw + math.radians(-18))

    # Frame car on the right side so left-side main menu has calm open forest/lake space!
    cam_d = bpy.data.cameras.new("HomeCam")
    cam_d.lens = 38.0
    cam_d.clip_end = 500.0
    cam_d.dof.use_dof = True
    cam = bpy.data.objects.new("HomeCam", cam_d)
    # Looking along -ht: +hr is camera-left, -hr is camera-right.
    # Aiming camera left of the car (+hr) places the car cleanly on the right side!
    cam.location = hp + ht * 14.5 + hr * 6.5 + Vector((0, 0, 5.6))
    target = hp + ht * 1.0 + hr * 4.8 + Vector((0, 0, 0.8))
    cam_d.dof.focus_distance = (hp - cam.location).length
    cam_d.dof.aperture_fstop = 3.2
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = os.path.join(RENDERS_DIR, "_bg_homescreen.png")
    bpy.ops.render.render(write_still=True)


def render_garage_backdrop():
    tracks_mod.clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.15

    world = bpy.data.worlds.new("GarageWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.16, 0.19, 0.23, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    # Minimalist circular diorama turntable floor
    m_floor = cars_mod.make_mat("GarageFloor", (0.20, 0.23, 0.27), roughness=0.75)
    m_pad = cars_mod.make_mat("TurntablePad", (0.27, 0.30, 0.35), roughness=0.65)
    m_ring = cars_mod.make_mat("TurntableRing", (0.94, 0.72, 0.14), roughness=0.4)
    floor = cars_mod.box_mesh("Floor", (50, 50, 0.2), (0, 0, -0.15), m_floor, bevel=0.0)
    scene.collection.objects.link(floor)

    import bmesh
    pm = bpy.data.meshes.new("Pad")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=3.6, radius2=3.6, depth=0.10)
    bm.to_mesh(pm)
    bm.free()
    pad = bpy.data.objects.new("Pad", pm)
    pad.location = (0, 0, -0.02)
    pad.data.materials.append(m_pad)
    scene.collection.objects.link(pad)

    rm = bpy.data.meshes.new("Ring")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=3.75, radius2=3.75, depth=0.06)
    bm.to_mesh(rm)
    bm.free()
    ring = bpy.data.objects.new("Ring", rm)
    ring.location = (0, 0, -0.04)
    ring.data.materials.append(m_ring)
    scene.collection.objects.link(ring)

    cc = bpy.data.collections.new("GarageCar")
    scene.collection.children.link(cc)
    spec = next(c for c in cars_mod.CAR_ROSTER if c["slug"] == "das_hammer_v2")
    car = cars_mod.build_car(spec, cc)
    car.location = (0, 0, 0.03)
    car.rotation_euler = (0, 0, math.radians(-35))

    sun_d = bpy.data.lights.new("KeySun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.94, 0.86)
    sun = bpy.data.objects.new("KeySun", sun_d)
    sun.rotation_euler = (math.radians(52), math.radians(12), math.radians(-30))
    scene.collection.objects.link(sun)

    rim_d = bpy.data.lights.new("RimLight", type="AREA")
    rim_d.energy = 800.0
    rim_d.size = 6.0
    rim_d.color = (0.55, 0.78, 1.0)
    rim = bpy.data.objects.new("RimLight", rim_d)
    rim.location = (-5.0, 5.5, 4.0)
    rim.rotation_euler = (Vector((0, 0, 0.6)) - rim.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(rim)

    cam_d = bpy.data.cameras.new("GarageCam")
    cam_d.lens = 48.0
    cam = bpy.data.objects.new("GarageCam", cam_d)
    cam.location = (1.6, -7.8, 2.7)
    cam.rotation_euler = (Vector((0.6, 0.0, 0.55)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = os.path.join(RENDERS_DIR, "_bg_garage.png")
    bpy.ops.render.render(write_still=True)


def render_hud_gameplay_backdrop():
    fin_cfg = tracks_mod.LOCATIONS[0]
    frames, world, bg, sun_d, fill_d = tracks_mod.build_stage_scene(
        fin_cfg, "Noormarkku", "noormarkku", False, default_season="autumn"
    )
    scene = bpy.context.scene
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.eevee.taa_render_samples = 32
    sun_d.energy = 4.6
    fill_d.energy = 5800.0

    cc = bpy.data.collections.new("HudCar")
    scene.collection.children.link(cc)
    spec = next(c for c in cars_mod.CAR_ROSTER if c["slug"] == "das_hammer_v2")
    car = cars_mod.build_car(spec, cc)
    hp, ht, hr, _ = frames[len(frames) // 2 + 4]
    car.location = hp + Vector((0, 0, 0.04))
    yaw = math.atan2(ht.y, ht.x) - math.pi * 0.5 + math.radians(26.0)
    car.rotation_euler = (0, 0, yaw)

    # Low-poly dust puffs behind drifting car
    import bmesh, random
    rng = random.Random(77)
    m_dust = cars_mod.make_mat("HudDust", (0.86, 0.72, 0.52), roughness=0.95)
    dmesh = bpy.data.meshes.new("DustPuffs")
    bm = bmesh.new()
    back_dir = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
    for i in range(16):
        t = i / 16.0
        sp = 0.6 + t * 2.0
        p = hp + back_dir * (1.8 + t * 7.2) + Vector((rng.uniform(-sp, sp), rng.uniform(-sp, sp), 0.25 + t * 1.0))
        iv = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.30, 0.62) * (0.7 + t * 0.6))["verts"]
        bmesh.ops.translate(bm, verts=iv, vec=p)
    bm.to_mesh(dmesh)
    bm.free()
    dobj = bpy.data.objects.new("DustPuffs", dmesh)
    dobj.data.materials.append(m_dust)
    scene.collection.objects.link(dobj)

    cam_d = bpy.data.cameras.new("HudCam")
    cam_d.lens = 42.0
    cam_d.clip_end = 500.0
    cam_d.dof.use_dof = True
    cam = bpy.data.objects.new("HudCam", cam_d)
    cam.location = hp + Vector((-20.0, -22.0, 22.0))
    target = hp + ht * 3.0 + Vector((0, 0, 0.4))
    cam_d.dof.focus_distance = (hp - cam.location).length
    cam_d.dof.aperture_fstop = 2.8
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = os.path.join(RENDERS_DIR, "_bg_hud_gameplay.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_homescreen_backdrop()
    render_garage_backdrop()
    render_hud_gameplay_backdrop()
