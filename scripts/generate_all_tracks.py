"""
Generate all 56 official 'art of rally' tracks (8 locations x [6 Stages + 1 Free Roam])
as LONG CLOSED-LOOP RALLY CIRCUITS (~1.1 - 1.4 km per lap) on 520m x 520m sculpted 3D terrain,
packed with authentic 'art of rally' diorama props & biome richness across 4 Seasons
(Spring, Summer, Autumn, Winter) = 224 full 3D .glb files!
"""

import json
import math
import os
import random
import sys
import zlib
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

BASE_DIR = "/Users/swastik/Documents/art of rally"
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
TRACKS_ROOT = os.path.join(BASE_DIR, "assets", "custom", "tracks")
TEX_DIR = os.path.join(BASE_DIR, "assets", "custom", "textures")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(TRACKS_ROOT, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import generate_all_cars as cars_mod

SEASONS = ["spring", "summer", "autumn", "winter"]

LOCATIONS = [
    {
        "loc": "finland", "title": "Finland", "road_type": "gravel", "guardrail": False,
        "has_water": True, "water_z": -2.2, "landmark": "cabin", "tree_style": "nordic",
        "stages": [
            ("Noormarkku", "noormarkku", False), ("Lamppi", "lamppi", False),
            ("Palus", "palus", False), ("Lassila", "lassila", False),
            ("Kairila", "kairila", False), ("Haapajarvi", "haapajarvi", False),
            ("Korkatti Lakes (Free Roam)", "korkatti_lakes", True),
        ],
    },
    {
        "loc": "sardinia", "title": "Sardinia, Italy", "road_type": "dirt_dry", "guardrail": False,
        "has_water": True, "water_z": -3.0, "landmark": "stone_wall", "tree_style": "mediterranean",
        "stages": [
            ("San Gavino Monreale", "san_gavino_monreale", False), ("San Benedetto", "san_benedetto", False),
            ("Gennamari", "gennamari", False), ("Portu Maga", "portu_maga", False),
            ("Arbus", "arbus", False), ("Ingurtosu", "ingurtosu", False),
            ("San Pietro Island (Free Roam)", "san_pietro_island", True),
        ],
    },
    {
        "loc": "norway", "title": "Norway", "road_type": "snow", "guardrail": False,
        "has_water": True, "water_z": -2.4, "landmark": "snow_cabin", "tree_style": "nordic",
        "stages": [
            ("Kvannkjosen", "kvannkjosen", False), ("Grunnfor", "grunnfor", False),
            ("Lake Rostavatn", "lake_rostavatn", False), ("Stronstad", "stronstad", False),
            ("Skjervoy", "skjervoy", False), ("Hamaroy", "hamaroy", False),
            ("Gimsoymyrene (Free Roam)", "gimsoymyrene", True),
        ],
    },
    {
        "loc": "germany", "title": "Germany", "road_type": "tarmac", "guardrail": False,
        "has_water": False, "water_z": -12.0, "landmark": "hinkelstein", "tree_style": "vineyard",
        "stages": [
            ("Hockweiler", "hockweiler", False), ("Franzenheim", "franzenheim", False),
            ("Holzerath", "holzerath", False), ("Farschweiler", "farschweiler", False),
            ("Mertesdorf", "mertesdorf", False), ("Gonnesweiler", "gonnesweiler", False),
            ("Mannebach (Free Roam)", "mannebach", True),
        ],
    },
    {
        "loc": "japan", "title": "Japan", "road_type": "tarmac", "guardrail": True,
        "has_water": False, "water_z": -12.0, "landmark": "torii", "tree_style": "japan",
        "stages": [
            ("Nikko", "nikko", False), ("Tsumagoi", "tsumagoi", False),
            ("Mount Haruna", "mount_haruna", False), ("Akagi", "akagi", False),
            ("Irohazaka", "irohazaka", False), ("Shirogane", "shirogane", False),
            ("Kanto Mountains (Free Roam)", "kanto_mountains", True),
        ],
    },
    {
        "loc": "kenya", "title": "Kenya", "road_type": "red_dirt", "guardrail": False,
        "has_water": True, "water_z": -2.4, "landmark": "kopje", "tree_style": "savanna",
        "stages": [
            ("Lake Nakuru", "lake_nakuru", False), ("Elementeita", "elementeita", False),
            ("Soysambu", "soysambu", False), ("Malewa", "malewa", False),
            ("Kedong", "kedong", False), ("Ol Tepesi", "ol_tepesi", False),
            ("Mara Simba (Free Roam)", "mara_simba", True),
        ],
    },
    {
        "loc": "indonesia", "title": "Indonesia", "road_type": "mud", "guardrail": False,
        "has_water": True, "water_z": -2.2, "landmark": "village_hut", "tree_style": "tropical",
        "stages": [
            ("Cikembar", "cikembar", False), ("Loji", "loji", False),
            ("Cisolok", "cisolok", False), ("Ranca Buaya", "ranca_buaya", False),
            ("Pameungpeuk", "pameungpeuk", False), ("Kamojang", "kamojang", False),
            ("Kabeana Island (Free Roam)", "kabeana_island", True),
        ],
    },
    {
        "loc": "australia", "title": "Australia", "road_type": "red_dirt", "guardrail": False,
        "has_water": True, "water_z": -2.6, "landmark": "outback_shed", "tree_style": "outback",
        "stages": [
            ("Gum Scrub", "gum_scrub", False), ("Toorooka", "toorooka", False),
            ("Nulla Nulla", "nulla_nulla", False), ("Comara Canyon", "comara_canyon", False),
            ("Lake Lucernia", "lake_lucernia", False), ("Wombamurra", "wombamurra", False),
            ("Comara (Free Roam)", "comara", True),
        ],
    },
]


def get_palette(loc, road_type, season):
    # High-vibrancy Golden Era art-of-rally biome palettes (with distinct cliff rock color)
    base_biomes = {
        "finland":   {"t1": (0.20, 0.48, 0.22), "t2": (0.30, 0.56, 0.24), "t3": (0.44, 0.60, 0.26), "cf": (0.44, 0.45, 0.44), "ta": (0.10, 0.36, 0.23), "tb": (0.42, 0.66, 0.22), "rk": (0.50, 0.50, 0.48), "wt": (0.12, 0.48, 0.68)},
        "sardinia":  {"t1": (0.64, 0.55, 0.30), "t2": (0.74, 0.62, 0.34), "t3": (0.82, 0.70, 0.44), "cf": (0.76, 0.69, 0.57), "ta": (0.14, 0.40, 0.22), "tb": (0.38, 0.54, 0.24), "rk": (0.78, 0.72, 0.60), "wt": (0.06, 0.60, 0.78)},
        "norway":    {"t1": (0.52, 0.66, 0.72), "t2": (0.70, 0.80, 0.86), "t3": (0.88, 0.92, 0.96), "cf": (0.34, 0.39, 0.45), "ta": (0.12, 0.34, 0.30), "tb": (0.24, 0.44, 0.42), "rk": (0.42, 0.47, 0.52), "wt": (0.12, 0.42, 0.62)},
        "germany":   {"t1": (0.22, 0.50, 0.20), "t2": (0.32, 0.58, 0.24), "t3": (0.44, 0.62, 0.28), "cf": (0.48, 0.47, 0.44), "ta": (0.14, 0.44, 0.20), "tb": (0.44, 0.66, 0.24), "rk": (0.54, 0.52, 0.50), "wt": (0.18, 0.48, 0.62)},
        "japan":     {"t1": (0.16, 0.40, 0.22), "t2": (0.24, 0.46, 0.26), "t3": (0.32, 0.50, 0.32), "cf": (0.38, 0.40, 0.44), "ta": (0.10, 0.32, 0.22), "tb": (0.98, 0.54, 0.70), "rk": (0.44, 0.46, 0.49), "wt": (0.14, 0.44, 0.60)},
        "kenya":     {"t1": (0.70, 0.56, 0.25), "t2": (0.78, 0.62, 0.28), "t3": (0.84, 0.68, 0.34), "cf": (0.54, 0.41, 0.32), "ta": (0.24, 0.46, 0.19), "tb": (0.48, 0.56, 0.22), "rk": (0.58, 0.46, 0.36), "wt": (0.20, 0.54, 0.52)},
        "indonesia": {"t1": (0.14, 0.50, 0.22), "t2": (0.22, 0.56, 0.25), "t3": (0.30, 0.60, 0.28), "cf": (0.34, 0.36, 0.34), "ta": (0.11, 0.44, 0.20), "tb": (0.26, 0.62, 0.24), "rk": (0.42, 0.40, 0.38), "wt": (0.10, 0.58, 0.62)},
        "australia": {"t1": (0.72, 0.37, 0.20), "t2": (0.78, 0.44, 0.24), "t3": (0.84, 0.52, 0.30), "cf": (0.64, 0.30, 0.18), "ta": (0.24, 0.44, 0.26), "tb": (0.44, 0.54, 0.28), "rk": (0.66, 0.34, 0.20), "wt": (0.16, 0.50, 0.64)},
    }
    b = base_biomes[loc]
    road_cols = {
        "gravel":   {"r": (0.78, 0.60, 0.40), "rut": (0.60, 0.44, 0.28), "ln": (0.84, 0.68, 0.48), "sh": (0.56, 0.46, 0.28)},
        "dirt_dry": {"r": (0.82, 0.66, 0.45), "rut": (0.66, 0.50, 0.32), "ln": (0.86, 0.74, 0.54), "sh": (0.66, 0.54, 0.36)},
        "snow":     {"r": (0.88, 0.92, 0.96), "rut": (0.68, 0.78, 0.88), "ln": (0.95, 0.97, 0.99), "sh": (0.80, 0.86, 0.92)},
        "tarmac":   {"r": (0.22, 0.23, 0.26), "rut": (0.16, 0.17, 0.20), "ln": (0.95, 0.95, 0.92), "sh": (0.36, 0.38, 0.32)},
        "red_dirt": {"r": (0.76, 0.40, 0.22), "rut": (0.58, 0.28, 0.15), "ln": (0.84, 0.48, 0.28), "sh": (0.62, 0.35, 0.22)},
        "mud":      {"r": (0.44, 0.31, 0.20), "rut": (0.29, 0.19, 0.12), "ln": (0.52, 0.38, 0.25), "sh": (0.34, 0.30, 0.18)},
    }
    rc = dict(road_cols[road_type])
    cf = b["cf"]

    if season == "spring":
        t1 = (min(1, b["t1"][0] * 0.94 + 0.05), min(1, b["t1"][1] * 1.15), b["t1"][2] * 0.95)
        t2 = (min(1, b["t2"][0] * 0.94 + 0.06), min(1, b["t2"][1] * 1.15), b["t2"][2] * 0.95)
        t3 = (min(1, b["t3"][0] * 0.94 + 0.07), min(1, b["t3"][1] * 1.12), b["t3"][2] * 0.95)
        ta = b["ta"]
        tb = (0.98, 0.64, 0.78) if loc in ("japan", "germany", "finland") else (min(1, b["tb"][0] * 1.12), min(1, b["tb"][1] * 1.16), b["tb"][2])
        sky, sun, wt, rk = (0.76, 0.89, 0.98), (1.0, 0.95, 0.84), b["wt"], b["rk"]
    elif season == "summer":
        t1, t2, t3, ta, tb = b["t1"], b["t2"], b["t3"], b["ta"], b["tb"]
        sky, sun, wt, rk = (0.72, 0.85, 0.95), (1.0, 0.88, 0.64), b["wt"], b["rk"]
    elif season == "autumn":
        t1 = (min(1, b["t1"][0] * 1.32 + 0.15), b["t1"][1] * 0.90, b["t1"][2] * 0.68)
        t2 = (min(1, b["t2"][0] * 1.35 + 0.16), b["t2"][1] * 0.86, b["t2"][2] * 0.64)
        t3 = (min(1, b["t3"][0] * 1.32 + 0.16), b["t3"][1] * 0.82, b["t3"][2] * 0.62)
        ta = (0.88, 0.36, 0.12) if loc not in ("kenya", "australia") else (0.82, 0.46, 0.16)
        tb = (0.96, 0.66, 0.14)
        rc["sh"] = (0.68, 0.44, 0.22)
        sky, sun, wt, rk = (0.94, 0.82, 0.70), (1.0, 0.76, 0.46), (0.16, 0.40, 0.52), b["rk"]
    else:
        t1, t2, t3 = (0.84, 0.89, 0.95), (0.89, 0.92, 0.96), (0.94, 0.96, 0.99)
        cf = (0.58, 0.64, 0.72)
        ta, tb = (0.20, 0.36, 0.38), (0.78, 0.86, 0.92)
        if road_type == "tarmac":
            rc["r"], rc["rut"], rc["sh"] = (0.34, 0.39, 0.45), (0.24, 0.28, 0.33), (0.84, 0.88, 0.94)
        else:
            rc["r"], rc["rut"], rc["ln"], rc["sh"] = (0.88, 0.91, 0.95), (0.64, 0.74, 0.84), (0.95, 0.97, 0.99), (0.80, 0.86, 0.92)
        sky, sun, wt, rk = (0.80, 0.88, 0.96), (0.92, 0.95, 1.0), (0.72, 0.85, 0.95), (0.64, 0.68, 0.74)

    return {
        "terrain_low": t1, "terrain_mid": t2, "terrain_high": t3, "cliff": cf, "skirt": (0.18, 0.17, 0.16),
        "road": rc["r"], "rut": rc["rut"], "line": rc["ln"], "shoulder": rc["sh"],
        "tree_a": ta, "tree_b": tb, "rock": rk, "water": wt, "sky": sky, "sun": sun,
    }


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_tex_cached(tex_name):
    if not tex_name:
        return None
    img = bpy.data.images.get(tex_name)
    if img is None:
        path = os.path.join(TEX_DIR, tex_name)
        if os.path.exists(path):
            img = bpy.data.images.load(path)
            img.name = tex_name
    return img


def make_mat(name, color, roughness=0.80, metallic=0.0, tex_name=None):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    img = load_tex_cached(tex_name)
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        if color is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.name = "TintMix"
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = (*color, 1.0)
            nt.links.new(tex.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*(color or (1.0, 1.0, 1.0)), 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def update_mat_color(name, color):
    mat = bpy.data.materials.get(name)
    if mat and mat.node_tree:
        mix = mat.node_tree.nodes.get("TintMix")
        if mix:
            mix.inputs[7].default_value = (*color, 1.0)
            return
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*color, 1.0)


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


def sample_open_spline(control_pts, base_step=12.0, curve_step=6.8):
    """Curvature-aware Catmull-Rom OPEN spline sampler (unconnected start->finish): smooth hairpins (~6.8m) & straights (~12m)."""
    raw = [Vector(p) for p in control_pts]
    n = len(raw)
    if n < 2:
        return raw
    p_start_ghost = raw[0] + (raw[0] - raw[1])
    p_end_ghost = raw[-1] + (raw[-1] - raw[-2])
    out = []
    for i in range(n - 1):
        p0 = raw[i - 1] if i > 0 else p_start_ghost
        p1 = raw[i]
        p2 = raw[i + 1]
        p3 = raw[i + 2] if i + 2 < n else p_end_ghost
        seg_len = (p2 - p1).length
        v1 = (p1 - p0).normalized() if (p1 - p0).length > 1e-4 else Vector((1, 0, 0))
        v2 = (p2 - p1).normalized() if seg_len > 1e-4 else Vector((1, 0, 0))
        v3 = (p3 - p2).normalized() if (p3 - p2).length > 1e-4 else v2
        bend = max(1.0 - v1.dot(v2), 1.0 - v2.dot(v3))
        step = curve_step if bend > 0.20 else (0.5 * (curve_step + base_step) if bend > 0.06 else base_step)
        n_sub = max(3, min(18, int(round(seg_len / max(3.5, step)))))
        for s in range(n_sub):
            out.append(catmull_rom(p0, p1, p2, p3, s / float(n_sub)))
    out.append(raw[-1].copy())
    return out


def compute_open_frames(spline_pts):
    frames = []
    n = len(spline_pts)
    for i in range(n):
        p = spline_pts[i]
        p_prev = spline_pts[max(0, i - 1)]
        p_next = spline_pts[min(n - 1, i + 1)]
        tan = (p_next - p_prev).normalized()
        ht = Vector((tan.x, tan.y, 0.0))
        if ht.length < 1e-5:
            ht = Vector((1.0, 0.0, 0.0))
        ht.normalize()
        right = Vector((ht.y, -ht.x, 0.0)).normalized()
        up = right.cross(tan).normalized()
        frames.append((p, tan, right, up))
    return frames


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


class TrackSpatialIndex:
    """2D spatial bucket index over OPEN spline segments (0..n-2) for O(1) distance queries."""
    def __init__(self, pts, cell_size=48.0):
        self.pts = pts
        self.n = len(pts)
        self.cell = cell_size
        self.buckets = {}
        for i in range(self.n - 1):
            a = pts[i]
            b = pts[i + 1]
            x0 = int(math.floor(min(a.x, b.x) / cell_size))
            x1 = int(math.floor(max(a.x, b.x) / cell_size))
            y0 = int(math.floor(min(a.y, b.y) / cell_size))
            y1 = int(math.floor(max(a.y, b.y) / cell_size))
            for gx in range(x0, x1 + 1):
                for gy in range(y0, y1 + 1):
                    self.buckets.setdefault((gx, gy), []).append(i)

    def query(self, x, y):
        cx = int(math.floor(x / self.cell))
        cy = int(math.floor(y / self.cell))
        cands = []
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                lst = self.buckets.get((cx + ox, cy + oy))
                if lst:
                    cands.extend(lst)
        best_d2 = 1e18
        best_z = self.pts[0].z
        if cands:
            seen = set()
            for i in cands:
                if i in seen:
                    continue
                seen.add(i)
                a = self.pts[i]
                b = self.pts[i + 1]
                abx = b.x - a.x
                aby = b.y - a.y
                ab_len2 = abx * abx + aby * aby
                t = 0.0 if ab_len2 < 1e-6 else max(0.0, min(1.0, ((x - a.x) * abx + (y - a.y) * aby) / ab_len2))
                px = a.x + abx * t
                py = a.y + aby * t
                d2 = (x - px) * (x - px) + (y - py) * (y - py)
                if d2 < best_d2:
                    best_d2 = d2
                    best_z = a.z + (b.z - a.z) * t
            if best_d2 <= (self.cell * 0.95) ** 2:
                return math.sqrt(best_d2), best_z
        best_i = 0
        coarse_d2 = 1e18
        stride = max(1, (self.n - 1) // 360)
        for i in range(0, self.n, stride):
            p = self.pts[i]
            d2 = (x - p.x) ** 2 + (y - p.y) ** 2
            if d2 < coarse_d2:
                coarse_d2 = d2
                best_i = i
        win = stride + 6
        lo_i = max(0, best_i - win)
        hi_i = min(self.n - 2, best_i + win)
        for i in range(lo_i, hi_i + 1):
            a = self.pts[i]
            b = self.pts[i + 1]
            abx = b.x - a.x
            aby = b.y - a.y
            ab_len2 = abx * abx + aby * aby
            t = 0.0 if ab_len2 < 1e-6 else max(0.0, min(1.0, ((x - a.x) * abx + (y - a.y) * aby) / ab_len2))
            px = a.x + abx * t
            py = a.y + aby * t
            d2 = (x - px) * (x - px) + (y - py) * (y - py)
            if d2 < best_d2:
                best_d2 = d2
                best_z = a.z + (b.z - a.z) * t
        return math.sqrt(best_d2), best_z


def closest_spline(x, y, pts, sidx=None):
    if sidx is not None:
        return sidx.query(x, y)
    n = len(pts)
    best_seg_d2 = 1e18
    best_z = pts[0].z
    for i in range(n - 1):
        a = pts[i]
        b = pts[i + 1]
        abx = b.x - a.x
        aby = b.y - a.y
        ab_len2 = abx * abx + aby * aby
        t = 0.0 if ab_len2 < 1e-6 else max(0.0, min(1.0, ((x - a.x) * abx + (y - a.y) * aby) / ab_len2))
        px = a.x + abx * t
        py = a.y + aby * t
        d2 = (x - px) * (x - px) + (y - py) * (y - py)
        if d2 < best_seg_d2:
            best_seg_d2 = d2
            best_z = a.z + (b.z - a.z) * t
    return math.sqrt(best_seg_d2), best_z


def _pt_seg_dist2_2d(px, py, ax, ay, bx, by):
    abx = bx - ax
    aby = by - ay
    l2 = abx * abx + aby * aby
    t = 0.0 if l2 < 1e-8 else max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / l2))
    dx = px - (ax + abx * t)
    dy = py - (ay + aby * t)
    return dx * dx + dy * dy


def _seg_seg_dist2_2d(ax, ay, bx, by, cx, cy, dx, dy):
    def orient(p1x, p1y, p2x, p2y, p3x, p3y):
        return (p2x - p1x) * (p3y - p1y) - (p2y - p1y) * (p3x - p1x)

    if max(ax, bx) >= min(cx, dx) and max(cx, dx) >= min(ax, bx) and max(ay, by) >= min(cy, dy) and max(cy, dy) >= min(ay, by):
        o1 = orient(ax, ay, bx, by, cx, cy)
        o2 = orient(ax, ay, bx, by, dx, dy)
        o3 = orient(cx, cy, dx, dy, ax, ay)
        o4 = orient(cx, cy, dx, dy, bx, by)
        if (o1 * o2 < 0.0) and (o3 * o4 < 0.0):
            return 0.0
    return min(
        _pt_seg_dist2_2d(ax, ay, cx, cy, dx, dy),
        _pt_seg_dist2_2d(bx, by, cx, cy, dx, dy),
        _pt_seg_dist2_2d(cx, cy, ax, ay, bx, by),
        _pt_seg_dist2_2d(dx, dy, ax, ay, bx, by),
    )


def generate_long_circuit_points(loc, stage_slug, is_free_roam):
    """Build OPEN point-to-point 15 - 22 km rally stages (unconnected start -> finish!) with hairpins, chicanes & crests."""
    seed = zlib.crc32(f"{loc}:{stage_slug}".encode()) & 0xFFFFFFFF
    rng = random.Random(seed)

    # Start straight near south edge (-140, -1180) -> (100, -1180); ends cleanly at an unconnected Finish far away!
    pts2d = [(-140.0, -1180.0), (100.0, -1180.0)]
    n_base = 11
    skew_x = rng.uniform(0.80, 1.18)
    skew_y = rng.uniform(0.82, 1.16)
    lobe_rot = rng.uniform(0.0, math.tau)
    # Open arc ~ 255 deg so finish lands far across western/northern hills (>1,100m away from start!)
    for k in range(n_base):
        frac = (k + 0.5) / float(n_base)
        ang = -0.30 * math.pi + frac * (1.38 * math.pi)
        ang_j = ang + rng.uniform(-0.07, 0.07)
        r = rng.uniform(1040.0, 1480.0) * (0.86 + 0.20 * math.sin(ang * 2.0 + lobe_rot))
        x = max(-1520.0, min(1520.0, math.cos(ang_j) * r * skew_x))
        y = max(-1520.0, min(1520.0, math.sin(ang_j) * r * skew_y + 110.0))
        pts2d.append((x, y))
    # Final 180m straight Finish run-off pointing outward
    fx_prev, fy_prev = pts2d[-1]
    fx_pre2, fy_pre2 = pts2d[-2]
    fdir = Vector((fx_prev - fx_pre2, fy_prev - fy_pre2)).normalized()
    fin_pt = (max(-1540.0, min(1540.0, fx_prev + fdir.x * 165.0)), max(-1540.0, min(1540.0, fy_prev + fdir.y * 165.0)))
    pts2d.append(fin_pt)

    def path_length(poly):
        return sum(math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1]) for i in range(len(poly) - 1))

    def can_replace_with_pts(poly, seg_idx, new_mid_pts, min_clear2):
        n_segs = len(poly) - 1
        pad = math.sqrt(min_clear2)
        ax, ay = poly[seg_idx]
        bx, by = poly[seg_idx + 1]
        chain = [(ax, ay)] + new_mid_pts + [(bx, by)]
        for ci in range(len(chain) - 1):
            p1x, p1y = chain[ci]
            p2x, p2y = chain[ci + 1]
            if abs(p1x) > 1590.0 or abs(p1y) > 1590.0 or abs(p2x) > 1590.0 or abs(p2y) > 1590.0:
                return False
            px_lo = (p1x if p1x < p2x else p2x) - pad
            px_hi = (p1x if p1x > p2x else p2x) + pad
            py_lo = (p1y if p1y < p2y else p2y) - pad
            py_hi = (p1y if p1y > p2y else p2y) + pad
            for j in range(n_segs):
                if j == seg_idx:
                    continue
                if (ci == 0 and j == seg_idx - 1) or (ci == len(chain) - 2 and j == seg_idx + 1):
                    continue
                cx, cy = poly[j]
                dx, dy = poly[j + 1]
                if (cx < px_lo and dx < px_lo) or (cx > px_hi and dx > px_hi) or (cy < py_lo and dy < py_lo) or (cy > py_hi and dy > py_hi):
                    continue
                if _seg_seg_dist2_2d(p1x, p1y, p2x, p2y, cx, cy, dx, dy) < min_clear2:
                    return False
        if len(new_mid_pts) >= 2:
            if _seg_seg_dist2_2d(*chain[0], *chain[1], *chain[2], *chain[3]) < 32.0 * 32.0:
                return False
        return True

    target_len = rng.uniform(18800.0, 22800.0) if not is_free_roam else rng.uniform(19800.0, 23800.0)
    passes = [
        (170.0, 0.64, 114.0),
        (110.0, 0.60, 78.0),
        (76.0,  0.56, 54.0),
        (56.0,  0.52, 44.0),
        (42.0,  0.48, 38.0),
    ]
    for min_seg_l, amp_scale, min_clear in passes:
        min_clear2 = min_clear * min_clear
        if path_length(pts2d) >= target_len and min_clear < 58.0:
            break
        did_any = True
        round_cnt = 0
        while did_any and round_cnt < 5:
            did_any = False
            round_cnt += 1
            # Keep segment 0 (Start paddock) and last segment (Finish paddock) straight!
            cur = 1 if (round_cnt % 2 == 1) else max(1, len(pts2d) - 3)
            step_dir = 1 if (round_cnt % 2 == 1) else -1
            steps_left = len(pts2d)
            while 1 <= cur <= len(pts2d) - 3 and steps_left > 0:
                steps_left -= 1
                if path_length(pts2d) >= target_len * 1.03:
                    break
                ax, ay = pts2d[cur]
                bx, by = pts2d[cur + 1]
                slen = math.hypot(bx - ax, by - ay)
                if slen >= min_seg_l:
                    tx, ty = (bx - ax) / slen, (by - ay) / slen
                    nx, ny = -ty, tx
                    style = rng.random()
                    for _ in range(12):
                        if style < 0.42 and slen > 115.0:
                            sgn = rng.choice((-1.0, 1.0))
                            a1 = rng.uniform(0.32, 0.58) * amp_scale * slen
                            a2 = rng.uniform(0.32, 0.58) * amp_scale * slen
                            m1 = (ax + (bx - ax) * rng.uniform(0.27, 0.39) + nx * sgn * a1, ay + (by - ay) * rng.uniform(0.27, 0.39) + ny * sgn * a1)
                            m2 = (ax + (bx - ax) * rng.uniform(0.61, 0.73) - nx * sgn * a2, ay + (by - ay) * rng.uniform(0.61, 0.73) - ny * sgn * a2)
                            cand = [m1, m2]
                        else:
                            sgn = rng.choice((-1.0, 1.0))
                            t_mid = rng.uniform(0.30, 0.70)
                            amp = rng.uniform(0.32, 0.68) * amp_scale * slen * sgn
                            cand = [(ax + (bx - ax) * t_mid + nx * amp, ay + (by - ay) * t_mid + ny * amp)]
                        if can_replace_with_pts(pts2d, cur, cand, min_clear2):
                            pts2d = pts2d[: cur + 1] + cand + pts2d[cur + 1 :]
                            if step_dir > 0:
                                cur += len(cand)
                            did_any = True
                            break
                cur += step_dir

    # Reliable multi-candidate lengthener so full 5-part stage always exceeds >= 14.5 km spline length
    guard = 0
    while path_length(pts2d) < 18200.0 and guard < 180:
        guard += 1
        n_segs = len(pts2d) - 1
        cands_idx = sorted(
            range(1, n_segs - 1),
            key=lambda k: math.hypot(pts2d[k + 1][0] - pts2d[k][0], pts2d[k + 1][1] - pts2d[k][1]),
            reverse=True,
        )[:26]
        inserted = False
        for seg_i in cands_idx:
            ax, ay = pts2d[seg_i]
            bx, by = pts2d[seg_i + 1]
            slen = math.hypot(bx - ax, by - ay)
            if slen < 40.0:
                break
            tx, ty = (bx - ax) / slen, (by - ay) / slen
            nx, ny = -ty, tx
            for sgn in ((1.0, -1.0) if (guard % 2 == 0) else (-1.0, 1.0)):
                for amp_k in (0.62, 0.48, 0.34):
                    m1 = (ax + (bx - ax) * 0.32 + nx * sgn * slen * amp_k, ay + (by - ay) * 0.32 + ny * sgn * slen * amp_k)
                    m2 = (ax + (bx - ax) * 0.68 - nx * sgn * slen * amp_k, ay + (by - ay) * 0.68 - ny * sgn * slen * amp_k)
                    if can_replace_with_pts(pts2d, seg_i, [m1, m2], 38.0 * 38.0):
                        pts2d = pts2d[: seg_i + 1] + [m1, m2] + pts2d[seg_i + 1 :]
                        inserted = True
                        break
                    m0 = (ax + (bx - ax) * 0.5 + nx * sgn * slen * amp_k, ay + (by - ay) * 0.5 + ny * sgn * slen * amp_k)
                    if can_replace_with_pts(pts2d, seg_i, [m0], 38.0 * 38.0):
                        pts2d = pts2d[: seg_i + 1] + [m0] + pts2d[seg_i + 1 :]
                        inserted = True
                        break
                if inserted:
                    break
            if inserted:
                break
        if not inserted:
            break

    n = len(pts2d)
    cum = [0.0] * n
    for i in range(n - 1):
        ax, ay = pts2d[i]
        bx, by = pts2d[i + 1]
        cum[i + 1] = cum[i] + math.hypot(bx - ax, by - ay)
    total_l = max(1.0, cum[-1])

    ph1 = rng.uniform(0.0, math.tau)
    ph2 = rng.uniform(0.0, math.tau)
    pts3d = []
    for i, (x, y) in enumerate(pts2d):
        s = cum[i]
        u = s / total_l
        edge_d = min(s, total_l - s)
        end_blend = smoothstep(55.0, 210.0, edge_d)
        if loc == "japan":
            # Touge mountain ascent finishing high at the summit overlook (+62m climb)
            z = 4.5 + 56.0 * (0.5 - 0.5 * math.cos(u * math.pi)) + 10.0 * math.sin(u * math.tau * 7.0 + ph1) * end_blend
        elif loc == "norway":
            z = 3.6 + 48.0 * (0.5 + 0.5 * math.sin(u * math.tau * 1.5 + ph1 - 1.57)) + 9.0 * math.cos(u * math.tau * 6.0 + ph2) * end_blend
        elif loc == "sardinia":
            z = 3.2 + 30.0 * math.sin(u * math.pi) + 8.0 * math.sin(u * math.tau * 5.0 + ph1) * end_blend
        elif loc == "indonesia":
            z = 3.4 + 46.0 * (0.5 - 0.5 * math.cos(u * math.pi)) + 10.5 * math.sin(u * math.tau * 8.0 + ph2) * end_blend
        elif loc == "germany":
            raw = 3.2 + 28.0 * (0.5 - 0.5 * math.cos(u * math.tau * 1.5)) + 6.5 * math.sin(u * math.tau * 6.0 + ph1)
            z = 3.2 + (raw - 3.2) * end_blend
        elif loc == "kenya":
            z = 2.6 + (13.0 * math.sin(u * math.tau * 3.0 + ph1) + 5.5 * math.cos(u * math.tau * 9.0 + ph2)) * end_blend
        elif loc == "australia":
            z = 2.8 + (24.0 * (0.5 - 0.5 * math.cos(u * math.tau * 1.5)) + 6.0 * math.sin(u * math.tau * 7.0 + ph2)) * end_blend
        else:
            yumps = 5.2 * (math.sin(u * math.tau * 10.0 + ph1) ** 3)
            z = 3.6 + (16.0 * (0.5 - 0.5 * math.cos(u * math.tau * 2.0)) + 6.0 * math.cos(u * math.tau * 5.0 + ph2) + yumps) * end_blend
        pts3d.append([x, y, max(1.4, z)])

    # Flatten start straight (0..1) and finish straight (n-2..n-1) cleanly
    pts3d[1][2] = pts3d[0][2]
    pts3d[-2][2] = pts3d[-1][2]
    for _ in range(4):
        for i in range(2, n - 2):
            seg_xy = max(12.0, math.hypot(pts3d[i + 1][0] - pts3d[i][0], pts3d[i + 1][1] - pts3d[i][1]))
            dz_lim = seg_xy * 0.14
            z_avg = 0.5 * (pts3d[i - 1][2] + pts3d[i + 1][2])
            pts3d[i][2] = max(1.4, 0.45 * pts3d[i][2] + 0.55 * max(z_avg - dz_lim, min(z_avg + dz_lim, pts3d[i][2])))

    return [(x, y, z) for x, y, z in pts3d]


def build_shared_prop_meshes(m_trunk, m_tree_a, m_tree_b, m_rock, m_straw, m_tire, m_wood, m_tape_r, m_tape_w, m_stone):
    """Build reusable instanced low-poly art-of-rally prop meshes for zero bloat and huge diorama richness."""
    meshes = {}

    # 1. Bush / Shrub cluster (adds ground-level lushness around trees and roadside)
    bm = bmesh.new()
    for pos, r in [((0, 0, 0.35), 0.58), ((0.4, 0.25, 0.28), 0.42), ((-0.35, -0.2, 0.28), 0.40)]:
        iv = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)["verts"]
        bmesh.ops.scale(bm, vec=(1.1, 1.1, 0.72), verts=iv)
        bmesh.ops.translate(bm, verts=iv, vec=pos)
    for f in bm.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_bush = bpy.data.meshes.new("BushMesh")
    bm.to_mesh(m_bush)
    bm.free()
    m_bush.materials.append(m_tree_b)
    meshes["bush"] = m_bush

    # 2. Hay Bale (classic rally chicane/corner barrier)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(1.35, 0.85, 0.75), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.06, segments=1, affect="EDGES")
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.375))
    m_hay = bpy.data.meshes.new("HayBaleMesh")
    bm.to_mesh(m_hay)
    bm.free()
    m_hay.materials.append(m_straw)
    meshes["hay_bale"] = m_hay

    # 3. Stacked Tire Barrier (3-tire stack)
    bm = bmesh.new()
    for tz in (0.16, 0.48, 0.80):
        tv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.45, radius2=0.45, depth=0.30)["verts"]
        bmesh.ops.translate(bm, verts=tv, vec=(0, 0, tz))
    m_tstack = bpy.data.meshes.new("TireStackMesh")
    bm.to_mesh(m_tstack)
    bm.free()
    m_tstack.materials.append(m_tire)
    meshes["tire_stack"] = m_tstack

    # 4. Rally Safety Tape Fence Segment (2.8m wide wooden posts + red/white tape)
    bm = bmesh.new()
    for sx in (-1.3, 1.3):
        pv = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        bmesh.ops.scale(bm, vec=(0.10, 0.10, 1.05), verts=pv)
        bmesh.ops.translate(bm, verts=pv, vec=(sx, 0, 0.52))
        for v in pv:
            for f in v.link_faces:
                f.material_index = 0
    for ti, tz, mat_i in [(0, 0.88, 1), (1, 0.58, 2)]:
        tv = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        bmesh.ops.scale(bm, vec=(2.7, 0.04, 0.12), verts=tv)
        bmesh.ops.translate(bm, verts=tv, vec=(0, 0, tz))
        for v in tv:
            for f in v.link_faces:
                f.material_index = mat_i
    m_fence = bpy.data.meshes.new("RallyFenceMesh")
    bm.to_mesh(m_fence)
    bm.free()
    m_fence.materials.append(m_wood)
    m_fence.materials.append(m_tape_r)
    m_fence.materials.append(m_tape_w)
    meshes["fence"] = m_fence

    # 5. Palm Tree (Indonesia / Sardinia)
    bm = bmesh.new()
    # Curved segmented trunk
    for si in range(4):
        sv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.26 - si * 0.03, radius2=0.23 - si * 0.03, depth=1.35)["verts"]
        bmesh.ops.rotate(bm, verts=sv, cent=(0, 0, 0), matrix=Matrix.Rotation(0.08 * si, 4, "Y"))
        bmesh.ops.translate(bm, verts=sv, vec=(0.18 * si, 0, 0.65 + si * 1.25))
        for v in sv:
            for f in v.link_faces:
                f.material_index = 0
    top = Vector((0.54, 0, 5.1))
    for fi in range(6):
        ang = fi * (math.tau / 6.0)
        fv = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        bmesh.ops.scale(bm, vec=(2.2, 0.65, 0.12), verts=fv)
        bmesh.ops.translate(bm, verts=fv, vec=(1.1, 0, 0))
        bmesh.ops.rotate(bm, verts=fv, cent=(0, 0, 0), matrix=Matrix.Rotation(0.28, 4, "Y"))
        bmesh.ops.rotate(bm, verts=fv, cent=(0, 0, 0), matrix=Matrix.Rotation(ang, 4, "Z"))
        bmesh.ops.translate(bm, verts=fv, vec=top)
        for v in fv:
            for f in v.link_faces:
                f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_palm = bpy.data.meshes.new("PalmTreeMesh")
    bm.to_mesh(m_palm)
    bm.free()
    m_palm.materials.append(m_trunk)
    m_palm.materials.append(m_tree_a)
    meshes["palm"] = m_palm

    # 6. Stone Wall Segment (Sardinia / Germany)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(3.2, 0.55, 0.85), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.06, segments=1, affect="EDGES")
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.42))
    m_wall = bpy.data.meshes.new("StoneWallMesh")
    bm.to_mesh(m_wall)
    bm.free()
    m_wall.materials.append(m_stone)
    meshes["stone_wall"] = m_wall

    # 7. Japanese Stone Lantern (Toro)
    bm = bmesh.new()
    for zc, r1, r2, h in [(0.2, 0.35, 0.28, 0.4), (0.75, 0.16, 0.14, 0.7), (1.28, 0.32, 0.32, 0.36), (1.6, 0.48, 0.08, 0.32)]:
        lv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r1, radius2=r2, depth=h)["verts"]
        bmesh.ops.translate(bm, verts=lv, vec=(0, 0, zc))
    m_lantern = bpy.data.meshes.new("StoneLanternMesh")
    bm.to_mesh(m_lantern)
    bm.free()
    m_lantern.materials.append(m_stone)
    meshes["lantern"] = m_lantern

    # 8. Boulder
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.2)
    bmesh.ops.scale(bm, vec=(1.2, 0.95, 0.7), verts=bm.verts)
    m_boulder = bpy.data.meshes.new("BoulderMesh")
    bm.to_mesh(m_boulder)
    bm.free()
    m_boulder.materials.append(m_rock)
    meshes["boulder"] = m_boulder

    # 9. Tall Mediterranean Cypress Tree (Sardinia / Germany)
    bm = bmesh.new()
    tv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.22, radius2=0.14, depth=1.6)["verts"]
    bmesh.ops.translate(bm, verts=tv, vec=(0, 0, 0.8))
    for v in tv:
        for f in v.link_faces:
            f.material_index = 0
    cv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.85, radius2=0.12, depth=5.6)["verts"]
    bmesh.ops.translate(bm, verts=cv, vec=(0, 0, 4.1))
    for v in cv:
        for f in v.link_faces:
            f.material_index = 1
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_cyp = bpy.data.meshes.new("CypressMesh")
    bm.to_mesh(m_cyp)
    bm.free()
    m_cyp.materials.append(m_trunk)
    m_cyp.materials.append(m_tree_a)
    meshes["cypress"] = m_cyp

    # 10. Vibrant Roadside Wildflower / Meadow Tuft (pass-through color bursts)
    bm = bmesh.new()
    for fx, fy, fr in [(0, 0, 0.36), (0.35, 0.25, 0.28), (-0.30, 0.22, 0.26), (0.15, -0.32, 0.25)]:
        fv = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=fr)["verts"]
        bmesh.ops.scale(bm, vec=(1.0, 1.0, 0.55), verts=fv)
        bmesh.ops.translate(bm, verts=fv, vec=(fx, fy, fr * 0.45))
        for v in fv:
            for f in v.link_faces:
                f.material_index = 0
                f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_wf = bpy.data.meshes.new("WildflowerMesh")
    bm.to_mesh(m_wf)
    bm.free()
    m_wf.materials.append(m_straw)
    meshes["wildflower"] = m_wf

    # 11. Rally Corner Banner Flag (tall pole + vibrant pennant)
    bm = bmesh.new()
    pv = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=(0.08, 0.08, 3.4), verts=pv)
    bmesh.ops.translate(bm, verts=pv, vec=(0, 0, 1.7))
    for v in pv:
        for f in v.link_faces:
            f.material_index = 0
    bv = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=(0.95, 0.05, 0.65), verts=bv)
    bmesh.ops.translate(bm, verts=bv, vec=(0.50, 0, 2.95))
    for v in bv:
        for f in v.link_faces:
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_flag = bpy.data.meshes.new("RallyFlagMesh")
    bm.to_mesh(m_flag)
    bm.free()
    m_flag.materials.append(m_tape_w)
    m_flag.materials.append(m_tape_r)
    meshes["flag"] = m_flag

    return meshes


def add_spectator_crowd(name, center_pos, look_dir, coll, rng, m_head, jacket_mats, count=7, z_fn=None):
    right = Vector((-look_dir.y, look_dir.x, 0.0)).normalized()
    for i in range(count):
        off = right * ((i - count * 0.5) * 0.9 + rng.uniform(-0.15, 0.15)) + look_dir * rng.uniform(-0.5, 0.5)
        p = center_pos + off
        pz = (z_fn(p.x, p.y) - 0.06) if z_fn else p.z
        jm = jacket_mats[i % len(jacket_mats)]
        b = cars_mod.box_mesh(f"{name}_B{i}", (0.38, 0.28, 0.86), (p.x, p.y, pz + 0.43), jm, bevel=0.05)
        h = cars_mod.box_mesh(f"{name}_H{i}", (0.25, 0.25, 0.25), (p.x, p.y, pz + 1.00), m_head, bevel=0.06)
        link_obj(b, coll)
        link_obj(h, coll)


def add_service_tent(name, pos, rot_z, m_frame, m_canopy, coll, z_fn=None):
    pz = pos.z
    if z_fn:
        pz = min(z_fn(pos.x + dx, pos.y + dy) for dx in (-1.8, 1.8) for dy in (-1.8, 1.8)) - 0.22
    root = bpy.data.objects.new(name, None)
    root.location = (pos.x, pos.y, pz)
    root.rotation_euler = (0, 0, rot_z)
    link_obj(root, coll)
    for lx, ly in [(-1.8, -1.8), (1.8, -1.8), (-1.8, 1.8), (1.8, 1.8)]:
        p = cars_mod.box_mesh(f"{name}_P_{lx}_{ly}", (0.12, 0.12, 2.9), (lx, ly, 1.25), m_frame)
        link_obj(p, coll)
        p.parent = root
    roof = cars_mod.box_mesh(f"{name}_Roof", (4.0, 4.0, 0.45), (0, 0, 2.65), m_canopy)
    link_obj(roof, coll)
    roof.parent = root


def build_stage_scene(loc_cfg, stage_name, stage_slug, is_free_roam, default_season="summer"):
    clear_scene()
    scene = bpy.context.scene
    loc = loc_cfg["loc"]
    pal = get_palette(loc, loc_cfg["road_type"], default_season)

    env_coll = bpy.data.collections.new("Environment")
    props_coll = bpy.data.collections.new("Props")
    scene.collection.children.link(env_coll)
    scene.collection.children.link(props_coll)

    road_tex_map = {
        "gravel": "road_gravel.png",
        "dirt_dry": "road_dirt.png",
        "snow": "road_snow.png",
        "tarmac": "road_tarmac.png",
        "red_dirt": "road_dirt.png",
        "mud": "road_mud.png",
    }
    rtex = road_tex_map.get(loc_cfg["road_type"], "road_gravel.png")
    if default_season == "winter" and loc_cfg["road_type"] != "tarmac":
        rtex = "road_snow.png"
    ttex = "terrain_grass.png"

    m_tlow = make_mat("Biome_TerrainLow", pal["terrain_low"], roughness=0.92, tex_name=ttex)
    m_tmid = make_mat("Biome_TerrainMid", pal["terrain_mid"], roughness=0.92, tex_name=ttex)
    m_thigh = make_mat("Biome_TerrainHigh", pal["terrain_high"], roughness=0.92, tex_name=ttex)
    m_cliff = make_mat("Biome_Cliff", pal["cliff"], roughness=0.94, tex_name="terrain_rock.png")
    m_skirt = make_mat("Biome_Skirt", pal["skirt"], roughness=0.96)
    m_road = make_mat("Biome_Road", pal["road"], roughness=0.86 if loc_cfg["road_type"] == "tarmac" else 0.92, tex_name=rtex)
    m_rut = make_mat("Biome_Rut", pal["rut"], roughness=0.78 if loc_cfg["road_type"] == "mud" else 0.90, tex_name=rtex)
    m_line = make_mat("Biome_Line", pal["line"], roughness=0.72)
    m_shoulder = make_mat("Biome_Shoulder", pal["shoulder"], roughness=0.94, tex_name=ttex)
    m_kerb = make_mat("Biome_Kerb", (1.0, 1.0, 1.0), roughness=0.78, tex_name="road_kerb.png")
    m_tree_a = make_mat("Biome_TreeA", pal["tree_a"], roughness=0.84, tex_name="foliage_leaf.png")
    m_tree_b = make_mat("Biome_TreeB", pal["tree_b"], roughness=0.84, tex_name="foliage_leaf.png")
    tc_col = (
        (min(1.0, pal["tree_a"][0] * 0.55 + pal["tree_b"][0] * 0.45 + 0.10),
         min(1.0, pal["tree_a"][1] * 0.55 + pal["tree_b"][1] * 0.45 + 0.06),
         min(1.0, pal["tree_a"][2] * 0.55 + pal["tree_b"][2] * 0.45))
    )
    m_tree_c = make_mat("Biome_TreeC", tc_col, roughness=0.84, tex_name="foliage_leaf.png")
    m_trunk = make_mat("Biome_Trunk", (0.30, 0.22, 0.17), roughness=0.90)
    m_trunk_birch = make_mat("Biome_BirchBark", (0.86, 0.85, 0.80), roughness=0.86)
    m_rock = make_mat("Biome_Rock", pal["rock"], roughness=0.88, tex_name="terrain_rock.png")
    m_water = make_mat("Biome_Water", pal["water"], roughness=0.14, metallic=0.12, tex_name="water_ripples.png")
    m_rail = make_mat("Biome_Rail", (0.76, 0.78, 0.80), roughness=0.45, metallic=0.35)

    # Prop materials
    m_straw = make_mat("Prop_Straw", (0.86, 0.70, 0.26), roughness=0.92)
    m_tire = make_mat("Prop_Tire", (0.10, 0.10, 0.11), roughness=0.85)
    m_wood = make_mat("Prop_Wood", (0.42, 0.30, 0.20), roughness=0.88)
    m_tape_r = make_mat("Prop_Red", (0.86, 0.16, 0.14), roughness=0.45)
    m_tape_w = make_mat("Prop_Post", (0.94, 0.94, 0.92), roughness=0.50)
    m_gold = make_mat("Prop_Gold", (0.94, 0.76, 0.14), roughness=0.45)
    m_blue = make_mat("Prop_Blue", (0.16, 0.44, 0.82), roughness=0.45)
    m_stone = make_mat("Prop_Stone", (0.66, 0.64, 0.58), roughness=0.90)
    m_head = make_mat("Spec_Head", (0.90, 0.74, 0.62), roughness=0.70)
    jacket_mats = [
        m_tape_r,
        m_blue,
        m_gold,
        make_mat("Spec_Green", (0.20, 0.65, 0.34), roughness=0.75),
        m_tape_w,
    ]

    ctrl_pts = generate_long_circuit_points(loc, stage_slug, is_free_roam)
    spline_pts = sample_open_spline(ctrl_pts, base_step=12.0, curve_step=6.8)
    frames = compute_open_frames(spline_pts)
    n_rings = len(frames)

    lap_len = 0.0
    arc_dists = [0.0] * n_rings
    for i in range(n_rings - 1):
        seg_l = (spline_pts[i + 1] - spline_pts[i]).length
        lap_len += seg_l
        arc_dists[i + 1] = lap_len
    assert lap_len >= 14000.0, f"{loc}/{stage_slug} length {lap_len:.1f}m < 14000m minimum!"

    # Divide open stage evenly by distance into 5 Parts separated by arch Gates
    part_gate_indices = [0]
    for part_k in (1, 2, 3, 4):
        target_d = lap_len * (part_k / 5.0)
        g_idx = min(range(n_rings), key=lambda k: abs(arc_dists[k] - target_d))
        part_gate_indices.append(g_idx)
    part_gate_indices.append(n_rings - 1)

    sidx = TrackSpatialIndex(spline_pts, cell_size=48.0)

    seed = zlib.crc32(f"{loc}:{stage_slug}".encode()) & 0xFFFFFFFF
    rng = random.Random(seed)
    phase_x = rng.uniform(0, 6.28)
    phase_y = rng.uniform(0, 6.28)

    def terrain_height(x, y):
        r_dist = math.hypot(x, y)
        ang = math.atan2(y, x)
        # Grand perimeter mountain range framing 3.6 km world horizon beyond track corridor
        rim = smoothstep(1420.0, 1790.0, r_dist) * (76.0 + 32.0 * math.sin(ang * 5.0 + phase_x) + 18.0 * math.cos(ang * 9.0 + phase_y))
        base_undul = (
            7.5 * math.sin(x * 0.0034 + phase_x) * math.cos(y * 0.0031 + phase_y)
            + 3.6 * math.sin((x - y) * 0.0062 + phase_y)
        )

        if loc == "japan":
            h = max(0.8, 18.0 + (y + 1200.0) * 0.022 + base_undul * 1.45 + rim * 1.2)
        elif loc == "sardinia":
            sea_drop = smoothstep(120.0, 980.0, -y + 220.0 * math.sin(x * 0.0032))
            h = 14.0 + base_undul * 1.25 - sea_drop * 18.5 + rim * (1.0 - 0.65 * sea_drop)
        elif loc == "norway":
            fjord = math.exp(-((y - 160.0 * math.sin(x * 0.0025)) ** 2) / (320.0 ** 2))
            h = 15.0 + base_undul * 1.35 + rim * 1.28 - fjord * 16.5
        elif loc == "germany":
            raw = 7.5 + (y + 1100.0) * 0.011 + base_undul * 1.15
            terraced = round(raw / 3.0) * 3.0 * 0.42 + raw * 0.58
            h = terraced + rim * 0.78
        elif loc == "kenya":
            kopje1 = 36.0 * math.exp(-((x - 480.0 * math.cos(phase_x)) ** 2 + (y - 420.0 * math.sin(phase_y)) ** 2) / (115.0 ** 2))
            kopje2 = 30.0 * math.exp(-((x + 540.0 * math.sin(phase_x)) ** 2 + (y + 480.0 * math.cos(phase_y)) ** 2) / (105.0 ** 2))
            h = 2.8 + 4.0 * math.sin(x * 0.0026 + phase_x) * math.cos(y * 0.0028) + kopje1 + kopje2 + rim * 0.58
        elif loc == "australia":
            canyon_w = abs(x + 210.0 * math.sin(y * 0.0028 + phase_x))
            mesa = 24.0 * smoothstep(520.0, 780.0, canyon_w) + 14.0 * smoothstep(980.0, 1280.0, canyon_w)
            h = 2.2 + mesa + base_undul * 0.85 + rim * 0.68
        elif loc == "indonesia":
            raw = 9.0 + base_undul * 1.50 + rim * 1.02
            h = raw * 0.68 + round(raw / 2.4) * 2.4 * 0.32
        else:
            # Finland: forest drumlins + rolling glacier hills
            h = 5.4 + base_undul * 1.35 + rim * 0.80

        if loc_cfg["has_water"] and loc != "sardinia" and loc != "norway":
            for lx_k, ly_k, lr_k in ((340.0, 260.0, 310.0), (-580.0, -420.0, 270.0)):
                d_lake = math.hypot(x - lx_k * math.cos(phase_x), y - ly_k * math.sin(phase_y))
                if d_lake < lr_k:
                    h -= 11.0 * (1.0 - smoothstep(65.0, lr_k, d_lake))
        return h

    # 1. Expansive 3600m x 3600m Sculpted 3D Macro Terrain (150x150 grid + UV + cliff + closed underside)
    grid_n = 150
    size_xy = 3600.0
    t_mesh = bpy.data.meshes.new(f"{stage_slug}_Terrain")
    bm = bmesh.new()
    uv_t = bm.loops.layers.uv.new("UVMap")
    vgrid = [[None] * (grid_n + 1) for _ in range(grid_n + 1)]
    dgrid = [[0.0] * (grid_n + 1) for _ in range(grid_n + 1)]
    half_w = 1.92 if loc_cfg["road_type"] == "tarmac" else 2.08
    sh_w = 1.20

    for iy in range(grid_n + 1):
        vy = -size_xy * 0.5 + (iy / float(grid_n)) * size_xy
        for ix in range(grid_n + 1):
            vx = -size_xy * 0.5 + (ix / float(grid_n)) * size_xy
            dist, r_z = closest_spline(vx, vy, spline_pts, sidx)
            dgrid[iy][ix] = dist
            n_z = terrain_height(vx, vy)
            # Sink coarse 24m macro grid below road+verge so 24m triangles NEVER poke through road!
            trench_inner = half_w + sh_w + 15.0
            trench_outer = half_w + sh_w + 35.0
            w = smoothstep(trench_inner, trench_outer, dist)
            road_bed_z = r_z - 3.0
            vz = road_bed_z * (1.0 - w) + n_z * w
            vgrid[iy][ix] = bm.verts.new((vx, vy, vz))

    cliff_min_d = half_w + sh_w + 18.0
    for iy in range(grid_n):
        for ix in range(grid_n):
            v00, v10, v11, v01 = vgrid[iy][ix], vgrid[iy][ix + 1], vgrid[iy + 1][ix + 1], vgrid[iy + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            f.normal_update()
            az = (v00.co.z + v10.co.z + v11.co.z + v01.co.z) * 0.25
            qd = min(dgrid[iy][ix], dgrid[iy][ix + 1], dgrid[iy + 1][ix + 1], dgrid[iy + 1][ix])
            if qd > cliff_min_d and f.normal.z < 0.78:
                f.material_index = 3  # Biome_Cliff rock strata on outer steep mountains/canyons only
            else:
                f.material_index = 2 if az > 22.0 else (1 if az > 8.5 else 0)
            f.smooth = True
            for lp in f.loops:
                lp[uv_t].uv = (lp.vert.co.x / 26.0, lp.vert.co.y / 26.0)

    skirt_z = -36.0
    loops = [
        [vgrid[0][ix] for ix in range(grid_n + 1)],
        [vgrid[iy][grid_n] for iy in range(grid_n + 1)],
        [vgrid[grid_n][ix] for ix in range(grid_n, -1, -1)],
        [vgrid[iy][0] for iy in range(grid_n, -1, -1)],
    ]
    corner_bots = []
    for lp in loops:
        bv = [bm.verts.new((v.co.x, v.co.y, skirt_z)) for v in lp]
        corner_bots.append(bv[0])
        for k in range(len(lp) - 1):
            f = bm.faces.new((lp[k], bv[k], bv[k + 1], lp[k + 1]))
            f.material_index = 4  # Biome_Skirt
            for fl in f.loops:
                fl[uv_t].uv = (fl.vert.co.x / 32.0, fl.vert.co.z / 32.0)
    f_bot = bm.faces.new((corner_bots[3], corner_bots[2], corner_bots[1], corner_bots[0]))
    f_bot.material_index = 4

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    terr_bvh = BVHTree.FromBMesh(bm)
    bm.to_mesh(t_mesh)
    bm.free()
    t_obj = bpy.data.objects.new(f"{stage_slug}_Terrain", t_mesh)
    for m in (m_tlow, m_tmid, m_thigh, m_cliff, m_skirt):
        t_obj.data.materials.append(m)
    link_obj(t_obj, env_coll)

    if loc_cfg["has_water"]:
        w_mesh = bpy.data.meshes.new(f"{stage_slug}_Water")
        wbm = bmesh.new()
        uv_w = wbm.loops.layers.uv.new("UVMap")
        bmesh.ops.create_grid(wbm, x_segments=32, y_segments=32, size=1800.0)
        bmesh.ops.translate(wbm, verts=wbm.verts, vec=(0, 0, loc_cfg["water_z"]))
        for f in wbm.faces:
            for fl in f.loops:
                fl[uv_w].uv = (fl.vert.co.x / 48.0, fl.vert.co.y / 48.0)
        wbm.to_mesh(w_mesh)
        wbm.free()
        w_obj = bpy.data.objects.new(f"{stage_slug}_Water", w_mesh)
        w_obj.data.materials.append(m_water)
        link_obj(w_obj, env_coll)

    # 2. Watertight Closed-Loop Spline Road Slab with UVs + Apex Kerbs on tight tarmac turns
    is_tarmac = loc_cfg["road_type"] == "tarmac"
    r_mesh = bpy.data.meshes.new(f"{stage_slug}_Road")
    rbm = bmesh.new()
    uv_r = rbm.loops.layers.uv.new("UVMap")
    if is_tarmac:
        offsets = [
            (-half_w - sh_w, -0.92),
            (-half_w - sh_w, -0.44),
            (-half_w, 0.03),
            (-half_w + 0.22, 0.035),
            (-0.10, 0.035),
            (0.10, 0.035),
            (half_w - 0.22, 0.035),
            (half_w, 0.03),
            (half_w + sh_w, -0.44),
            (half_w + sh_w, -0.92),
        ]
        smats = [3, 3, 2, 0, 2, 0, 2, 3, 3]
    else:
        offsets = [
            (-half_w - sh_w, -0.92),
            (-half_w - sh_w, -0.46),
            (-half_w, 0.03),
            (-half_w * 0.56, 0.032),
            (-half_w * 0.24, 0.028),
            (half_w * 0.24, 0.028),
            (half_w * 0.56, 0.032),
            (half_w, 0.03),
            (half_w + sh_w, -0.46),
            (half_w + sh_w, -0.92),
        ]
        smats = [3, 3, 0, 1, 0, 1, 0, 3, 3]

    u_norms = [(u + half_w + sh_w) / max(0.01, 2.0 * (half_w + sh_w)) for u, _ in offsets]
    rings = []
    for pos, _, right, _ in frames:
        rings.append([rbm.verts.new(pos + right * u + Vector((0, 0, dz))) for u, dz in offsets])
    last_v = len(offsets) - 1
    for i in range(n_rings - 1):
        r0, r1 = rings[i], rings[i + 1]
        v0_uv = arc_dists[i] / 8.5
        v1_uv = arc_dists[i + 1] / 8.5
        for s_idx, m_idx in enumerate(smats):
            am = 0 if (is_tarmac and s_idx == 4 and (i % 4 >= 2)) else m_idx
            f = rbm.faces.new((r0[s_idx], r0[s_idx + 1], r1[s_idx + 1], r1[s_idx]))
            f.material_index = am
            f.smooth = True
            f.loops[0][uv_r].uv = (u_norms[s_idx], v0_uv)
            f.loops[1][uv_r].uv = (u_norms[s_idx + 1], v0_uv)
            f.loops[2][uv_r].uv = (u_norms[s_idx + 1], v1_uv)
            f.loops[3][uv_r].uv = (u_norms[s_idx], v1_uv)
        f_under = rbm.faces.new((r0[last_v], r0[0], r1[0], r1[last_v]))
        f_under.material_index = 3
        f_under.smooth = False
        for fl in f_under.loops:
            fl[uv_r].uv = (0.0, 0.0)
    # Seal start and end faces cleanly on open stage slab
    for cap_verts in (rings[0], list(reversed(rings[-1]))):
        fc = rbm.faces.new(cap_verts)
        fc.material_index = 3
        fc.smooth = False
        for fl in fc.loops:
            fl[uv_r].uv = (0.0, 0.0)

    # Tarmac apex red/cream kerbs on sharp corners (keep start/finish paddocks clear)
    if is_tarmac:
        for i in range(14, n_rings - 14):
            t_a = frames[i - 2][1]
            t_b = frames[i + 2][1]
            turn_cross = t_a.x * t_b.y - t_a.y * t_b.x
            if abs(turn_cross) > 0.14:
                side_k = -1.0 if turn_cross > 0 else 1.0
                p0_k, _, r0_k, _ = frames[i]
                p1_k, _, r1_k, _ = frames[i + 1]
                in_u = side_k * (half_w - 0.05)
                out_u = side_k * (half_w + 0.55)
                ka = rbm.verts.new(p0_k + r0_k * min(in_u, out_u) + Vector((0, 0, 0.045)))
                kb = rbm.verts.new(p0_k + r0_k * max(in_u, out_u) + Vector((0, 0, 0.045)))
                kc = rbm.verts.new(p1_k + r1_k * max(in_u, out_u) + Vector((0, 0, 0.045)))
                kd = rbm.verts.new(p1_k + r1_k * min(in_u, out_u) + Vector((0, 0, 0.045)))
                fk = rbm.faces.new((ka, kb, kc, kd))
                fk.material_index = 4  # m_kerb
                v0_uv = arc_dists[i] / 5.0
                v1_uv = arc_dists[i + 1] / 5.0
                fk.loops[0][uv_r].uv = (0.0, v0_uv)
                fk.loops[1][uv_r].uv = (1.0, v0_uv)
                fk.loops[2][uv_r].uv = (1.0, v1_uv)
                fk.loops[3][uv_r].uv = (0.0, v1_uv)

    bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
    road_bvh = BVHTree.FromBMesh(rbm)
    rbm.to_mesh(r_mesh)
    rbm.free()
    r_obj = bpy.data.objects.new(f"{stage_slug}_Road", r_mesh)
    for m in (m_road, m_rut, m_line, m_shoulder, m_kerb):
        r_obj.data.materials.append(m)
    link_obj(r_obj, env_coll)

    # 2b. Sculpted Roadside Embankment Verge (+Z upward triangles, raised roadside berms framing road & hiding trench!)
    v_mesh = bpy.data.meshes.new(f"{stage_slug}_Verge")
    vbm = bmesh.new()
    uv_v = vbm.loops.layers.uv.new("UVMap")
    v_rings_l = []
    v_rings_r = []
    trench_in_v = half_w + sh_w + 15.0
    trench_out_v = half_w + sh_w + 35.0
    for idx_v, (pos, _, right, _) in enumerate(frames):
        row_l = []
        row_r = []
        berm_wave = 0.25 * math.sin(arc_dists[idx_v] * 0.055 + phase_x) + 0.18 * math.cos(arc_dists[idx_v] * 0.11 + phase_y)
        for sgn, row in ((-1.0, row_l), (1.0, row_r)):
            p_in = pos + right * (sgn * (half_w + sh_w * 0.85)) + Vector((0, 0, -0.34))
            p_m1_xy = pos + right * (sgn * (half_w + sh_w + 2.8))
            p_m1 = Vector((p_m1_xy.x, p_m1_xy.y, pos.z - 0.30 + max(0.0, berm_wave * sgn) * 0.7))
            m2_xy = pos + right * (sgn * (half_w + sh_w + 7.2))
            z_m2 = pos.z - 0.55 + (terrain_height(m2_xy.x, m2_xy.y) - pos.z) * 0.35 + max(0.0, berm_wave * sgn) * 1.1
            p_m2 = Vector((m2_xy.x, m2_xy.y, max(pos.z - 3.2, min(pos.z + 2.4, z_m2))))
            outer_xy = pos + right * (sgn * (half_w + sh_w + 22.0))
            d_o, rz_o = closest_spline(outer_xy.x, outer_xy.y, spline_pts, sidx)
            w_o = smoothstep(trench_in_v, trench_out_v, d_o)
            z_terr_o = (rz_o - 3.0) * (1.0 - w_o) + terrain_height(outer_xy.x, outer_xy.y) * w_o
            p_out = Vector((outer_xy.x, outer_xy.y, z_terr_o - 0.30))
            pts_side = (p_in, p_m1, p_m2, p_out) if sgn < 0 else (p_out, p_m2, p_m1, p_in)
            for vp in pts_side:
                row.append(vbm.verts.new(vp))
        v_rings_l.append(row_l)
        v_rings_r.append(row_r)
    for rings_side in (v_rings_l, v_rings_r):
        for i in range(n_rings - 1):
            a0 = rings_side[i]
            a1 = rings_side[i + 1]
            for k in range(3):
                f = vbm.faces.new((a0[k], a0[k + 1], a1[k + 1], a1[k]))
                f.normal_update()
                if f.normal.z < 0.0:
                    f.normal_flip()
                f.material_index = 0
                f.smooth = True
                for lp in f.loops:
                    lp[uv_v].uv = (lp.vert.co.x / 26.0, lp.vert.co.y / 26.0)
    bmesh.ops.triangulate(vbm, faces=vbm.faces)
    for f in vbm.faces:
        f.normal_update()
        if f.normal.z < 0.0:
            f.normal_flip()
        f.smooth = True
    verge_bvh = BVHTree.FromBMesh(vbm)
    vbm.to_mesh(v_mesh)
    vbm.free()
    v_obj = bpy.data.objects.new(f"{stage_slug}_Verge", v_mesh)
    v_obj.data.materials.append(m_tlow)
    link_obj(v_obj, env_coll)

    if loc_cfg["guardrail"]:
        g_mesh = bpy.data.meshes.new(f"{stage_slug}_Guardrail")
        gbm = bmesh.new()
        for side_s in (-1.0, 1.0):
            roff = side_s * (half_w + 0.55)
            pts_rail = []
            for i in range(0, n_rings, 2):
                pos, _, right, _ = frames[i]
                bp = pos + right * roff
                pts_rail.append((bp, gbm.verts.new(bp + Vector((0, 0, 0.34))), gbm.verts.new(bp + Vector((0, 0, 0.56)))))
                if i % 8 == 0:
                    pv = bmesh.ops.create_cube(gbm, size=1.0)["verts"]
                    bmesh.ops.scale(gbm, vec=(0.08, 0.08, 0.60), verts=pv)
                    bmesh.ops.translate(gbm, verts=pv, vec=bp + Vector((0, 0, 0.28)))
            for k in range(len(pts_rail) - 1):
                _, pb, pt = pts_rail[k]
                _, nb, nt = pts_rail[k + 1]
                gbm.faces.new((pb, pt, nt, nb))
        bmesh.ops.recalc_face_normals(gbm, faces=gbm.faces)
        gbm.to_mesh(g_mesh)
        gbm.free()
        g_obj = bpy.data.objects.new(f"{stage_slug}_Guardrail", g_mesh)
        g_obj.data.materials.append(m_rail)
        link_obj(g_obj, env_coll)

    # 3. Trees, Bushes, Boulders & Biome Foliage Groves
    def make_cone_tree(mname, mfol, segs=7, tiers=3, mbark=None):
        mesh = bpy.data.meshes.new(mname)
        bm_t = bmesh.new()
        tv = bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=6, radius1=0.26, radius2=0.14, depth=2.5)["verts"]
        bmesh.ops.translate(bm_t, verts=tv, vec=(0, 0, 1.25))
        for v in tv:
            for f in v.link_faces:
                f.material_index = 0
        for ti in range(tiers):
            rad = 1.90 - ti * 0.42
            zc = 2.2 + ti * 1.4
            cv = bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad * 0.20, depth=2.35)["verts"]
            bmesh.ops.translate(bm_t, verts=cv, vec=(0, 0, zc))
            for v in cv:
                for f in v.link_faces:
                    f.material_index = 1
        bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
        bm_t.to_mesh(mesh)
        bm_t.free()
        mesh.materials.append(mbark or m_trunk)
        mesh.materials.append(mfol)
        return mesh

    def make_round_tree(mname, mfol, flat_canopy=False, mbark=None, multi_clump=False):
        mesh = bpy.data.meshes.new(mname)
        bm_t = bmesh.new()
        tv = bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=6, radius1=0.28, radius2=0.15, depth=2.9)["verts"]
        bmesh.ops.translate(bm_t, verts=tv, vec=(0, 0, 1.45))
        for v in tv:
            for f in v.link_faces:
                f.material_index = 0
        if multi_clump:
            blobs = [((0, 0, 4.1), (1.45, 1.45, 1.5)), ((0.95, 0.45, 3.4), (1.05, 1.05, 1.15)), ((-0.85, -0.45, 3.2), (1.0, 1.0, 1.05))]
        else:
            blobs = [((0, 0, 3.6), (2.35, 2.35, 0.72) if flat_canopy else (1.85, 1.85, 1.45)),
                     ((0.9, 0.5, 3.2), (1.5, 1.5, 0.55) if flat_canopy else (1.25, 1.25, 1.0))]
        for pos, sc in blobs:
            iv = bmesh.ops.create_icosphere(bm_t, subdivisions=1, radius=1.0)["verts"]
            bmesh.ops.scale(bm_t, vec=sc, verts=iv)
            bmesh.ops.translate(bm_t, verts=iv, vec=pos)
            for v in iv:
                for f in v.link_faces:
                    f.material_index = 1
                    f.smooth = True
        bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
        bm_t.to_mesh(mesh)
        bm_t.free()
        mesh.materials.append(mbark or m_trunk)
        mesh.materials.append(mfol)
        return mesh

    props = build_shared_prop_meshes(m_trunk, m_tree_a, m_tree_b, m_rock, m_straw, m_tire, m_wood, m_tape_r, m_tape_w, m_stone)
    tstyle = loc_cfg["tree_style"]
    if tstyle in ("nordic", "japan"):
        tree_meshes = [
            make_cone_tree("TreeA", m_tree_a, segs=7, tiers=3),
            make_round_tree("TreeB", m_tree_b, flat_canopy=False, multi_clump=True),
            make_round_tree("TreeC", m_tree_c, flat_canopy=False, mbark=m_trunk_birch),
            make_cone_tree("TreeD", m_tree_b, segs=6, tiers=4),
        ]
    elif tstyle == "tropical":
        tree_meshes = [
            props["palm"],
            make_round_tree("TreeB", m_tree_b, flat_canopy=True, multi_clump=True),
            make_round_tree("TreeC", m_tree_c, flat_canopy=True),
            make_round_tree("TreeD", m_tree_a, flat_canopy=False),
        ]
    elif tstyle == "mediterranean":
        tree_meshes = [
            props["cypress"],
            make_round_tree("TreeB", m_tree_b, flat_canopy=True, multi_clump=True),
            make_round_tree("TreeC", m_tree_c, flat_canopy=False),
            make_cone_tree("TreeD", m_tree_a, segs=8, tiers=2),
        ]
    elif tstyle == "vineyard":
        tree_meshes = [
            make_cone_tree("TreeA", m_tree_a, segs=7, tiers=2),
            make_round_tree("TreeB", m_tree_b, flat_canopy=False, multi_clump=True),
            props["cypress"],
            make_round_tree("TreeC", m_tree_c, flat_canopy=False, mbark=m_trunk_birch),
        ]
    elif tstyle in ("savanna", "outback"):
        tree_meshes = [
            make_round_tree("TreeA", m_tree_a, flat_canopy=(tstyle == "savanna")),
            make_round_tree("TreeB", m_tree_b, flat_canopy=(tstyle == "savanna"), multi_clump=True),
            make_round_tree("TreeC", m_tree_c, flat_canopy=(tstyle == "savanna")),
        ]
    else:
        tree_meshes = [
            make_cone_tree("TreeA", m_tree_a, segs=7, tiers=2),
            make_round_tree("TreeB", m_tree_b, flat_canopy=False, multi_clump=True),
            make_round_tree("TreeC", m_tree_c, flat_canopy=False),
        ]

    def surface_z(px, py):
        d, rz_sp = closest_spline(px, py, spline_pts, sidx)
        w = smoothstep(half_w + sh_w + 15.0, half_w + sh_w + 35.0, d)
        return (rz_sp - 3.0) * (1.0 - w) + terrain_height(px, py) * w

    def ground_z(px, py):
        best = None
        o = Vector((px, py, 360.0))
        dvec = Vector((0.0, 0.0, -1.0))
        loc_r, _, _, _ = road_bvh.ray_cast(o, dvec, 720.0)
        loc_v, _, _, _ = verge_bvh.ray_cast(o, dvec, 720.0)
        loc_t, _, _, _ = terr_bvh.ray_cast(o, dvec, 720.0)
        for hit in (loc_r, loc_v, loc_t):
            if hit is not None:
                best = hit.z if (best is None or hit.z > best) else best
        if best is not None:
            return best
        return surface_z(px, py)

    gate_positions = [frames[gi][0] for gi in part_gate_indices]

    def near_gate(px, py, radius=15.0):
        for gp in gate_positions:
            if math.hypot(px - gp.x, py - gp.y) < radius:
                return True
        return False

    # 3a. Anti-Cut Inside-Corner Rocks, Walls & Tree Thickets (prevents corner cutting & adds natural variety)
    cut_trees = 0
    cut_rocks = 0
    for ci in range(16, n_rings - 16, 4):
        t_a = frames[ci - 2][1]
        t_b = frames[ci + 2][1]
        turn_cross = t_a.x * t_b.y - t_a.y * t_b.x
        if abs(turn_cross) < 0.085:
            continue
        fp, ft, fr, _ = frames[ci]
        if near_gate(fp.x, fp.y, 16.0):
            continue
        in_side = -1.0 if turn_cross > 0 else 1.0
        # Inside apex cluster (5.2m - 9.8m off centerline, blocking deep corner cuts without touching the 2m road)
        if ci % 8 == 0:
            off_d = rng.uniform(5.4, 8.6)
            rx = fp.x + fr.x * in_side * off_d
            ry = fp.y + fr.y * in_side * off_d
            dist_c, _ = closest_spline(rx, ry, spline_pts, sidx)
            if dist_c >= half_w + 2.8:
                sc = rng.uniform(0.95, 1.85)
                rad_r = 1.38 * sc
                cfz = ground_z(rx, ry)
                min_fz = min(cfz, *(ground_z(rx + math.cos(k * math.tau / 6.0) * rad_r, ry + math.sin(k * math.tau / 6.0) * rad_r) for k in range(6)))
                if cfz - min_fz <= 0.85 * sc and (not loc_cfg["has_water"] or min_fz >= loc_cfg["water_z"] + 0.4):
                    bobj = bpy.data.objects.new(f"Rock_Cut_{cut_rocks}", props["boulder"])
                    bobj.location = (rx, ry, min_fz - 0.24 * sc)
                    bobj.scale = (sc, sc * 1.12, sc * 0.82)
                    bobj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
                    link_obj(bobj, props_coll)
                    cut_rocks += 1
        elif ci % 12 == 4:
            off_d = rng.uniform(6.0, 9.6)
            tx = fp.x + fr.x * in_side * off_d
            ty = fp.y + fr.y * in_side * off_d
            dist_c, _ = closest_spline(tx, ty, spline_pts, sidx)
            if dist_c >= half_w + 3.4:
                sc = rng.uniform(1.0, 1.85)
                tz = min(ground_z(tx, ty), ground_z(tx + 0.5 * sc, ty), ground_z(tx - 0.5 * sc, ty)) - 0.24
                if not loc_cfg["has_water"] or tz >= loc_cfg["water_z"] + 0.45:
                    tm = tree_meshes[cut_trees % len(tree_meshes)]
                    tobj = bpy.data.objects.new(f"Tree_Cut_{cut_trees}", tm)
                    tobj.location = (tx, ty, tz)
                    tobj.scale = (sc, sc, sc * rng.uniform(0.9, 1.25))
                    tobj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
                    link_obj(tobj, props_coll)
                    cut_trees += 1

    # 3b. Rich, Dense & Varied Multi-Species Forests across the 14+ km valley (2,300 trees!)
    placed = 0
    attempts = 0
    while placed < 2300 and attempts < 9600:
        attempts += 1
        if placed < 1750:
            fp, _, fr, _ = frames[rng.randrange(0, n_rings)]
            side = -1.0 if (placed % 2 == 0) else 1.0
            off_d = rng.uniform(6.6, 56.0)
            tx = fp.x + fr.x * side * off_d + rng.uniform(-4.5, 4.5)
            ty = fp.y + fr.y * side * off_d + rng.uniform(-4.5, 4.5)
        else:
            tx = rng.uniform(-1620.0, 1620.0)
            ty = rng.uniform(-1620.0, 1620.0)
        if abs(tx) > 1680.0 or abs(ty) > 1680.0:
            continue
        if near_gate(tx, ty, 14.5):
            continue
        dist, _ = closest_spline(tx, ty, spline_pts, sidx)
        if dist < 6.4:
            continue
        sc = rng.uniform(0.95, 2.35)
        tz = min(
            ground_z(tx, ty),
            ground_z(tx + 0.55 * sc, ty),
            ground_z(tx - 0.55 * sc, ty),
            ground_z(tx, ty + 0.55 * sc),
            ground_z(tx, ty - 0.55 * sc),
        ) - 0.24
        if loc_cfg["has_water"] and tz < loc_cfg["water_z"] + 0.55:
            continue
        tm = tree_meshes[(placed + rng.randrange(0, 2)) % len(tree_meshes)]
        tobj = bpy.data.objects.new(f"Tree_{placed}", tm)
        tobj.location = (tx, ty, tz)
        tobj.scale = (sc, sc, sc * rng.uniform(0.85, 1.38))
        tobj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
        link_obj(tobj, props_coll)
        if placed % 3 == 0:
            bsh = bpy.data.objects.new(f"BushT_{placed}", props["bush"])
            bx, by = tx + rng.uniform(-2.6, 2.6), ty + rng.uniform(-2.6, 2.6)
            bsh.location = (bx, by, ground_z(bx, by) - 0.08)
            bsc = rng.uniform(0.9, 1.9)
            bsh.scale = (bsc, bsc, bsc * 0.85)
            link_obj(bsh, props_coll)
        placed += 1

    # Vibrant roadside shrubs & meadow wildflowers distributed lushly across the stage (760 clusters)
    for si in range(760):
        idx_s = int((si / 760.0) * (n_rings - 10) + 5) % n_rings
        fp, _, fr, _ = frames[idx_s]
        side = -1.0 if (si % 2 == 0) else 1.0
        sp = fp + fr * (side * rng.uniform(half_w + 1.4, half_w + 6.5))
        if near_gate(sp.x, sp.y, 12.0):
            continue
        sz_g = ground_z(sp.x, sp.y)
        if loc_cfg["has_water"] and sz_g < loc_cfg["water_z"] + 0.2:
            continue
        if si % 2 == 0 and default_season != "winter":
            wobj = bpy.data.objects.new(f"Wildflower_{si}", props["wildflower"])
            wobj.location = (sp.x, sp.y, sz_g - 0.02)
            wsc = rng.uniform(0.90, 1.65)
            wobj.scale = (wsc, wsc, wsc * 0.9)
            wobj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
            link_obj(wobj, props_coll)
        else:
            bsh = bpy.data.objects.new(f"RoadBush_{si}", props["bush"])
            bsh.location = (sp.x, sp.y, sz_g - 0.08)
            bsc = rng.uniform(0.80, 1.55)
            bsh.scale = (bsc, bsc, bsc * 0.82)
            bsh.rotation_euler = (0, 0, rng.uniform(0, math.tau))
            link_obj(bsh, props_coll)

    # Hard boulders & granite outcrops grounded along the corridor (150 outcrops)
    for i in range(150):
        fp, _, fr, _ = frames[rng.randrange(0, n_rings)]
        side = rng.choice((-1.0, 1.0))
        bp = fp + fr * (side * rng.uniform(7.5, 72.0))
        rx, ry = bp.x + rng.uniform(-6.0, 6.0), bp.y + rng.uniform(-6.0, 6.0)
        if near_gate(rx, ry, 14.0):
            continue
        dist, _ = closest_spline(rx, ry, spline_pts, sidx)
        if dist < 7.2 or dist > 95.0:
            continue
        sc = rng.uniform(0.9, 2.8)
        rad = 1.38 * sc
        center_fz = ground_z(rx, ry)
        ring_zs = [
            ground_z(rx + math.cos(k * math.tau / 8.0) * rad, ry + math.sin(k * math.tau / 8.0) * rad)
            for k in range(8)
        ]
        min_fz = min(center_fz, *ring_zs)
        if center_fz - min_fz > 1.35 * sc:
            continue
        rz = min_fz - 0.16 * sc
        if loc_cfg["has_water"] and rz < loc_cfg["water_z"] + 0.35:
            continue
        bobj = bpy.data.objects.new(f"Rock_{i}", props["boulder"])
        bobj.location = (rx, ry, rz)
        bobj.scale = (sc, sc * 1.15, sc * 0.78)
        bobj.rotation_euler = (0, 0, rng.uniform(0, math.tau))
        link_obj(bobj, props_coll)

    # 4. Stage Start Arch + 4 Part Sector Gates + Finish Arch (Open Point-to-Point Stages!)
    def build_gate_arch(gate_name, suffix, fp, ft, banner_mat, trim_mat):
        gang = math.atan2(ft.y, ft.x) - math.pi * 0.5
        groot = bpy.data.objects.new(gate_name, None)
        groot.location = fp
        groot.rotation_euler = (0, 0, gang)
        link_obj(groot, props_coll)
        for nm, sz, lc, mt in [
            (f"ArchL_{suffix}", (0.38, 0.38, 4.6), (-3.55, 0, 1.9), m_tape_w),
            (f"ArchR_{suffix}", (0.38, 0.38, 4.6), (3.55, 0, 1.9), m_tape_w),
            (f"ArchTop_{suffix}", (7.7, 0.56, 0.92), (0, 0, 3.9), banner_mat),
            (f"ArchTrim_{suffix}", (7.8, 0.58, 0.20), (0, 0, 4.34), trim_mat),
        ]:
            bo = cars_mod.box_mesh(nm, sz, lc, mt)
            link_obj(bo, props_coll)
            bo.parent = groot
        return gang

    p0, t0, r0, _ = frames[0]
    arch_ang = build_gate_arch("StartFinishArch", "Start", p0, t0, m_tape_r, m_gold)
    add_service_tent("PaddockTent_1", p0 - r0 * 6.8 + t0 * 6.0, arch_ang, m_tape_w, m_tape_r, props_coll, z_fn=ground_z)
    add_service_tent("PaddockTent_2", p0 - r0 * 6.8 + t0 * 13.0, arch_ang, m_tape_w, m_blue, props_coll, z_fn=ground_z)
    van_p = p0 - r0 * 6.8 + t0 * 21.0
    van_z = ground_z(van_p.x, van_p.y)
    link_obj(cars_mod.box_mesh("PaddockVan_Body", (4.2, 2.0, 1.85), (van_p.x, van_p.y, van_z + 0.92), m_tape_w, rot=(0, 0, arch_ang + math.pi * 0.5)), props_coll)
    link_obj(cars_mod.box_mesh("PaddockVan_Stripe", (4.24, 2.04, 0.38), (van_p.x, van_p.y, van_z + 0.96), m_tape_r, rot=(0, 0, arch_ang + math.pi * 0.5)), props_coll)
    add_spectator_crowd("StartCrowd", p0 + r0 * 5.2 + t0 * 5.0, -r0, props_coll, rng, m_head, jacket_mats, count=10, z_fn=ground_z)

    # 4 intermediate Stage Part Gates (separating Parts 1..5 cleanly across the 14+ km road!)
    for part_k, gi in enumerate(part_gate_indices[1:5], start=1):
        gp, gt, gr, _ = frames[gi]
        gang = build_gate_arch(f"PartGate_{part_k}", f"G{part_k}", gp, gt, m_blue if part_k % 2 == 1 else m_tape_r, m_gold)
        add_service_tent(f"GateTent_{part_k}", gp - gr * 6.4 + gt * 4.5, gang, m_tape_w, m_gold if part_k % 2 == 1 else m_blue, props_coll, z_fn=ground_z)
        add_spectator_crowd(f"GateCrowd_{part_k}", gp + gr * 5.2 + gt * 4.0, -gr, props_coll, rng, m_head, jacket_mats, count=8, z_fn=ground_z)

    # Disconnected Finish Arch & Finish Marshal Paddock at end of road!
    pf, tf, rf, _ = frames[-1]
    fin_ang = build_gate_arch("FinishArch", "Fin", pf, tf, m_gold, m_tape_r)
    add_service_tent("FinishTent", pf + rf * 6.5 - tf * 6.0, fin_ang, m_tape_w, m_gold, props_coll, z_fn=ground_z)
    add_spectator_crowd("FinishCrowd", pf - rf * 5.2 - tf * 5.0, rf, props_coll, rng, m_head, jacket_mats, count=10, z_fn=ground_z)

    # Spectator zones + safety tape fences + rally flags at 10 scenic turns
    for zi in range(10):
        frac = 0.08 + zi * 0.09
        c_idx = max(12, min(n_rings - 12, int(n_rings * frac)))
        fp, ft, fr, _ = frames[c_idx]
        if near_gate(fp.x, fp.y, 20.0):
            continue
        side = 1.0 if (zi % 2 == 0) else -1.0
        for fi in range(-1, 2):
            f_pos = frames[max(0, min(n_rings - 1, c_idx + fi * 2))][0] + fr * (side * (half_w + 2.0))
            fz = min(ground_z(f_pos.x, f_pos.y), ground_z(f_pos.x + ft.x * 1.3, f_pos.y + ft.y * 1.3), ground_z(f_pos.x - ft.x * 1.3, f_pos.y - ft.y * 1.3))
            fobj = bpy.data.objects.new(f"Fence_{zi}_{fi}", props["fence"])
            fobj.location = (f_pos.x, f_pos.y, fz)
            fobj.rotation_euler = (0, 0, math.atan2(ft.y, ft.x))
            link_obj(fobj, props_coll)
        flag_p = fp + fr * (side * (half_w + 2.6))
        fl_obj = bpy.data.objects.new(f"Flag_{zi}", props["flag"])
        fl_obj.location = (flag_p.x, flag_p.y, ground_z(flag_p.x, flag_p.y) - 0.08)
        fl_obj.rotation_euler = (0, 0, math.atan2(ft.y, ft.x))
        link_obj(fl_obj, props_coll)
        crowd_p = fp + fr * (side * (half_w + 3.7))
        add_spectator_crowd(f"CornerCrowd_{zi}", crowd_p, -fr * side, props_coll, rng, m_head, jacket_mats, count=7, z_fn=ground_z)

    # Hay Bales & Tire Barriers set cleanly off shoulder around the 14+ km course
    for bi in range(18, n_rings - 14, 34):
        fp, ft, fr, _ = frames[bi]
        if near_gate(fp.x, fp.y, 16.0):
            continue
        side = -1.0 if ((bi // 34) % 2 == 0) else 1.0
        bp = fp + fr * (side * (half_w + 1.55))
        bz = ground_z(bp.x, bp.y) + 0.01
        mesh_key = "hay_bale" if (loc_cfg["road_type"] != "tarmac" and (bi // 34) % 2 == 0) else "tire_stack"
        pobj = bpy.data.objects.new(f"Barrier_{bi}", props[mesh_key])
        pobj.location = (bp.x, bp.y, bz)
        pobj.rotation_euler = (0, 0, math.atan2(ft.y, ft.x))
        link_obj(pobj, props_coll)

    # Corner chevron signs placed authentically on OUTSIDE of tight turns & hairpins!
    last_chev = -30
    for ci in range(18, n_rings - 14, 5):
        if ci - last_chev < 20:
            continue
        t_a = frames[ci - 2][1]
        t_b = frames[ci + 2][1]
        turn_cross = t_a.x * t_b.y - t_a.y * t_b.x
        if abs(turn_cross) < 0.13:
            continue
        fp, ft, fr, _ = frames[ci]
        if near_gate(fp.x, fp.y, 15.0):
            continue
        last_chev = ci
        out_side = 1.0 if turn_cross > 0 else -1.0
        cp = fp + fr * (out_side * (half_w + 1.55))
        cz = ground_z(cp.x, cp.y) - 0.04
        sroot = bpy.data.objects.new(f"Chevron_{ci}", None)
        sroot.location = (cp.x, cp.y, cz)
        sroot.rotation_euler = (0, 0, math.atan2(ft.y, ft.x) + math.pi * 0.5)
        link_obj(sroot, props_coll)
        for nm, sz, lc, mt in [
            (f"CP_{ci}", (0.12, 0.12, 1.4), (0, 0, 0.7), m_tape_w),
            (f"CB_{ci}", (1.05, 0.09, 0.55), (0, 0, 1.4), m_tape_r),
            (f"CS_{ci}", (0.36, 0.11, 0.46), (0, 0, 1.4), m_tape_w),
        ]:
            co = cars_mod.box_mesh(nm, sz, lc, mt)
            link_obj(co, props_coll)
            co.parent = sroot

    # 5. Rich Biome-Specific Landmarks along the open 14+ km stage (18 zones for low monotony, fully grounded)
    for li in range(18):
        frac = 0.05 + li * 0.052
        lm_idx = max(12, min(n_rings - 12, int(n_rings * frac)))
        lp, lt, lr, _ = frames[lm_idx]
        if near_gate(lp.x, lp.y, 18.0):
            continue
        side = -1.0 if (li % 2 == 0) else 1.0
        lm_pos = lp + lr * (side * (half_w + 7.0))
        lm_pos.z = min(ground_z(lm_pos.x + dx, lm_pos.y + dy) for dx in (-2.5, 0.0, 2.5) for dy in (-2.5, 0.0, 2.5)) - 0.24

        if loc_cfg["landmark"] in ("cabin", "snow_cabin", "village_hut", "outback_shed"):
            wall_col = (0.68, 0.17, 0.14) if "cabin" in loc_cfg["landmark"] else ((0.58, 0.40, 0.24) if loc_cfg["landmark"] == "village_hut" else (0.54, 0.48, 0.42))
            roof_col = (0.90, 0.93, 0.97) if loc_cfg["landmark"] == "snow_cabin" else ((0.60, 0.25, 0.16) if loc_cfg["landmark"] == "outback_shed" else (0.20, 0.21, 0.24))
            m_wall = make_mat(f"LandmarkWall_{li}", wall_col, roughness=0.8)
            m_roof = make_mat("LandmarkRoof", roof_col, roughness=0.8)
            link_obj(cars_mod.box_mesh(f"LandmarkBody_{li}", (5.6, 4.4, 2.9), (lm_pos.x, lm_pos.y, lm_pos.z + 1.35), m_wall), props_coll)
            link_obj(cars_mod.box_mesh(f"LandmarkRoof_{li}", (6.1, 4.9, 0.80), (lm_pos.x, lm_pos.y, lm_pos.z + 3.05), m_roof), props_coll)
        elif loc_cfg["landmark"] == "torii":
            tr_rot = (0, 0, math.atan2(lr.y, lr.x))
            for nm, sz, dx, dz in [(f"TP_L_{li}", (0.44, 0.44, 5.2), -1.8, 2.4), (f"TP_R_{li}", (0.44, 0.44, 5.2), 1.8, 2.4), (f"TP_Top_{li}", (5.5, 0.48, 0.44), 0.0, 4.9)]:
                off = Vector((dx, 0, dz))
                off.rotate(Matrix.Rotation(tr_rot[2], 3, "Z"))
                link_obj(cars_mod.box_mesh(nm, sz, lm_pos + off, m_tape_r, rot=tr_rot), props_coll)
            lx = lm_pos.x + 2.5
            ly = lm_pos.y
            lz = min(ground_z(lx + dx, ly + dy) for dx in (-0.5, 0.5) for dy in (-0.5, 0.5)) - 0.12
            lan = bpy.data.objects.new(f"Lantern_{li}", props["lantern"])
            lan.location = (lx, ly, lz)
            link_obj(lan, props_coll)
        elif loc_cfg["landmark"] == "stone_wall":
            for wi in range(-2, 3):
                wp = frames[max(0, min(n_rings - 1, lm_idx + wi * 3))][0] + lr * (side * (half_w + 3.4))
                wz = min(ground_z(wp.x + lt.x * d, wp.y + lt.y * d) for d in (-1.4, -0.7, 0.0, 0.7, 1.4)) - 0.25
                sw = bpy.data.objects.new(f"StoneWall_{li}_{wi}", props["stone_wall"])
                sw.location = (wp.x, wp.y, wz)
                sw.rotation_euler = (0, 0, math.atan2(lt.y, lt.x))
                link_obj(sw, props_coll)
        elif loc_cfg["landmark"] == "hinkelstein":
            for hi in range(6):
                hp, _, hr, _ = frames[max(0, min(n_rings - 1, lm_idx - 8 + hi * 4))]
                hpos = hp + hr * (side * (half_w + 3.2))
                hz = min(ground_z(hpos.x + dx, hpos.y + dy) for dx in (-0.45, 0.0, 0.45) for dy in (-0.45, 0.0, 0.45)) - 0.22
                link_obj(cars_mod.box_mesh(f"Hinkelstein_{li}_{hi}", (0.85, 0.85, 1.45), (hpos.x, hpos.y, hz + 0.72), m_stone), props_coll)
        elif loc_cfg["landmark"] == "kopje":
            for ki, k_off in enumerate((-3.2, 0.0, 3.4)):
                kp = lm_pos + lt * k_off
                kz = min(ground_z(kp.x + dx, kp.y + dy) for dx in (-1.5, 1.5) for dy in (-1.5, 1.5)) - 0.4
                kb = bpy.data.objects.new(f"Rock_Kopje_{li}_{ki}", props["boulder"])
                ksc = 2.6 if ki == 1 else 1.85
                kb.location = (kp.x, kp.y, kz)
                kb.scale = (ksc, ksc * 1.1, ksc * (1.25 if ki == 1 else 0.85))
                link_obj(kb, props_coll)

    # 6. Forza Horizon / art of rally Checkpoint Flags Data (small intervals ~185m, dense ~72m near sharp turns!)
    cp_indices = []
    gate_set = set(part_gate_indices[1:])
    last_cp_d = 0.0
    for i in range(6, n_rings):
        d_now = arc_dists[i]
        t_a = frames[max(0, i - 3)][1]
        t_b = frames[min(n_rings - 1, i + 3)][1]
        turn_now = abs(t_a.x * t_b.y - t_a.y * t_b.x)
        # Also look slightly ahead to drop pre-turn checkpoints right before hairpins!
        t_c = frames[min(n_rings - 1, i + 6)][1]
        turn_ahead = abs(t_b.x * t_c.y - t_b.y * t_c.x)
        req_step = 72.0 if max(turn_now, turn_ahead) > 0.08 else 185.0
        if (i in gate_set) or (d_now - last_cp_d >= req_step):
            # Avoid duplicates within 35m right before a pinned gate
            if (i in gate_set) and cp_indices and (d_now - arc_dists[cp_indices[-1]] < 35.0) and (cp_indices[-1] not in gate_set):
                cp_indices.pop()
            cp_indices.append(i)
            last_cp_d = d_now
    if cp_indices[-1] != n_rings - 1:
        cp_indices.append(n_rings - 1)

    checkpoints = []
    for ci in cp_indices:
        p_c, t_c, r_c, _ = frames[ci]
        # Ground left & right pole base heights cleanly in Godot world space (x, ground_z, -y)
        lp_b = p_c - r_c * (half_w + 1.30)
        rp_b = p_c + r_c * (half_w + 1.30)
        l_gz = ground_z(lp_b.x, lp_b.y)
        r_gz = ground_z(rp_b.x, rp_b.y)
        ht_c = Vector((t_c.x, t_c.y, 0.0)).normalized()
        checkpoints.append({
            "idx": int(ci),
            "pos": [round(p_c.x, 3), round(p_c.z, 3), round(-p_c.y, 3)],
            "dir": [round(ht_c.x, 4), round(-ht_c.y, 4)],
            "half_w": round(half_w + 3.0, 2),
            "left_pos": [round(lp_b.x, 3), round(l_gz, 3), round(-lp_b.y, 3)],
            "right_pos": [round(rp_b.x, 3), round(r_gz, 3), round(-rp_b.y, 3)],
        })

    # World & Sun
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.15

    world = bpy.data.worlds.new("StageWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*pal["sky"], 1.0)
        bg.inputs["Strength"].default_value = 1.0

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 4.2
    sun_d.color = pal["sun"]
    sun_d.angle = math.radians(4.0)
    sun = bpy.data.objects.new("Sun", sun_d)
    sun.rotation_euler = (math.radians(62), math.radians(14), math.radians(-42))
    scene.collection.objects.link(sun)

    fill_d = bpy.data.lights.new("SkyFill", type="AREA")
    fill_d.energy = 12000.0
    fill_d.size = 240.0
    fill_d.color = pal["sky"]
    fill = bpy.data.objects.new("SkyFill", fill_d)
    fill.location = (-30, 30, 140)
    scene.collection.objects.link(fill)

    godot_pts = [[round(p.x, 3), round(p.z, 3), round(-p.y, 3)] for p in spline_pts]
    return frames, godot_pts, round(lap_len, 1), part_gate_indices, checkpoints, world, bg, sun_d, fill_d


def apply_season_to_scene(loc, road_type, season, world, bg, sun_d, fill_d):
    pal = get_palette(loc, road_type, season)
    update_mat_color("Biome_TerrainLow", pal["terrain_low"])
    update_mat_color("Biome_TerrainMid", pal["terrain_mid"])
    update_mat_color("Biome_TerrainHigh", pal["terrain_high"])
    update_mat_color("Biome_Cliff", pal["cliff"])
    update_mat_color("Biome_Road", pal["road"])
    update_mat_color("Biome_Rut", pal["rut"])
    update_mat_color("Biome_Line", pal["line"])
    update_mat_color("Biome_Shoulder", pal["shoulder"])
    update_mat_color("Biome_TreeA", pal["tree_a"])
    update_mat_color("Biome_TreeB", pal["tree_b"])
    tc_col = (
        min(1.0, pal["tree_a"][0] * 0.55 + pal["tree_b"][0] * 0.45 + 0.10),
        min(1.0, pal["tree_a"][1] * 0.55 + pal["tree_b"][1] * 0.45 + 0.06),
        min(1.0, pal["tree_a"][2] * 0.55 + pal["tree_b"][2] * 0.45),
    )
    update_mat_color("Biome_TreeC", tc_col)
    update_mat_color("Biome_Rock", pal["rock"])
    update_mat_color("Biome_Water", pal["water"])
    if bg:
        bg.inputs["Color"].default_value = (*pal["sky"], 1.0)
    sun_d.color = pal["sun"]
    fill_d.color = pal["sky"]
    if season == "winter":
        update_mat_color("LandmarkRoof", (0.90, 0.94, 0.98))
        if road_type != "tarmac":
            snow_img = load_tex_cached("road_snow.png")
            for mn in ("Biome_Road", "Biome_Rut", "Biome_Shoulder"):
                m = bpy.data.materials.get(mn)
                if m and m.node_tree and snow_img:
                    for nd in m.node_tree.nodes:
                        if nd.type == "TEX_IMAGE":
                            nd.image = snow_img
    elif season == "autumn":
        update_mat_color("LandmarkRoof", (0.28, 0.22, 0.18))
    else:
        update_mat_color("LandmarkRoof", (0.22, 0.22, 0.24))


def generate_all_tracks():
    manifest = []
    wp_map = {}
    for loc_cfg in LOCATIONS:
        loc = loc_cfg["loc"]
        for stage_title, stage_slug, is_free_roam in loc_cfg["stages"]:
            stage_dir = os.path.join(TRACKS_ROOT, loc, stage_slug)
            os.makedirs(stage_dir, exist_ok=True)
            frames, godot_pts, lap_len_m, part_gates, checkpoints, world, bg, sun_d, fill_d = build_stage_scene(
                loc_cfg, stage_title, stage_slug, is_free_roam, default_season="summer"
            )
            blend_path = os.path.join(stage_dir, f"{stage_slug}.blend")
            bpy.ops.wm.save_as_mainfile(filepath=blend_path)

            season_files = {}
            for season in SEASONS:
                apply_season_to_scene(loc, loc_cfg["road_type"], season, world, bg, sun_d, fill_d)
                glb_path = os.path.join(stage_dir, f"{stage_slug}_{season}.glb")
                bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB")
                season_files[season] = os.path.relpath(glb_path, BASE_DIR)

            manifest.append({
                "location": loc_cfg["title"],
                "location_slug": loc,
                "stage_name": stage_title,
                "stage_slug": stage_slug,
                "is_free_roam": is_free_roam,
                "closed_circuit": False,
                "stage_parts": 5,
                "lap_length_m": lap_len_m,
                "road_type": loc_cfg["road_type"],
                "blend": os.path.relpath(blend_path, BASE_DIR),
                "seasons": season_files,
            })
            wp_map[f"{loc}/{stage_slug}"] = {
                "closed": False,
                "lap_length_m": lap_len_m,
                "part_gate_indices": part_gates,
                "checkpoints": checkpoints,
                "points": godot_pts,
            }
            print(f"Built open stage {loc}/{stage_slug} ({lap_len_m}m, {len(checkpoints)} checkpoints, 5 parts x 4 seasons)")

    with open(os.path.join(TRACKS_ROOT, "tracks_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    with open(os.path.join(TRACKS_ROOT, "stage_waypoints.json"), "w") as f:
        json.dump(wp_map, f)
    print(f"Generated {len(manifest)} open 5-part stages ({len(manifest) * 4} seasonal GLBs)")


def render_richness_previews():
    for loc_idx, slug, season, car_slug in [
        (0, "noormarkku", "autumn", "das_hammer_v2"),
        (4, "nikko", "spring", "the_fujin"),
        (6, "cikembar", "summer", "the_max_attack"),
    ]:
        loc_cfg = LOCATIONS[loc_idx]
        frames, _, _, _, _, _, _, _, _ = build_stage_scene(loc_cfg, slug.title(), slug, False, default_season=season)
        cc = bpy.data.collections.new("HeroCar")
        bpy.context.scene.collection.children.link(cc)
        spec = next(c for c in cars_mod.CAR_ROSTER if c["slug"] == car_slug)
        car = cars_mod.build_car(spec, cc)
        hp, ht, _, _ = frames[0]
        car.location = hp + Vector((0, 0, 0.04))
        car.rotation_euler = (0, 0, math.atan2(ht.y, ht.x) - math.pi * 0.5)

        cam_d = bpy.data.cameras.new("RichCam")
        cam_d.lens = 38.0
        cam_d.clip_end = 3800.0
        cam = bpy.data.objects.new("RichCam", cam_d)
        cam.location = hp - ht * 24.0 + Vector((14.0, -14.0, 22.0))
        cam.rotation_euler = (hp + ht * 6.0 - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(cam)
        bpy.context.scene.camera = cam
        bpy.context.scene.render.filepath = os.path.join(RENDERS_DIR, f"rich_{loc_cfg['loc']}_{slug}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    only_arg = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")), None)
    if only_arg:
        t_loc, t_slug = only_arg.split("/", 1)
        loc_cfg = next(c for c in LOCATIONS if c["loc"] == t_loc)
        stage_title, stage_slug, is_free_roam = next(s for s in loc_cfg["stages"] if s[1] == t_slug)
        frames, godot_pts, lap_len_m, part_gates, checkpoints, world, bg, sun_d, fill_d = build_stage_scene(
            loc_cfg, stage_title, stage_slug, is_free_roam, default_season="summer"
        )
        test_glb = os.path.join(TRACKS_ROOT, t_loc, t_slug, f"{t_slug}_summer.glb")
        os.makedirs(os.path.dirname(test_glb), exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=test_glb, export_format="GLB")
        sz_mb = os.path.getsize(test_glb) / (1024.0 * 1024.0)
        print(f"TEST_STAGE_OK {only_arg} lap_len={lap_len_m}m rings={len(frames)} gates={part_gates} cps={len(checkpoints)} glb_size={sz_mb:.2f}MB")
    else:
        generate_all_tracks()
        render_richness_previews()
