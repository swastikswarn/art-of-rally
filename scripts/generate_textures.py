"""
Generate seamless 512x512 stylized painterly textures for art of rally tracks
(roads, terrain biomes, cliffs, snow, water, wood) so every stage has tactile
surface detail in both Blender and Godot while keeping seasonal color tinting.
"""

import os
import numpy as np
from PIL import Image

TEX_DIR = "/Users/swastik/Documents/art of rally/assets/custom/textures"
os.makedirs(TEX_DIR, exist_ok=True)
SIZE = 512


def tileable_fbm(seed: int, size: int = SIZE, octaves=(4, 8, 16, 32, 64), weights=(0.38, 0.28, 0.18, 0.10, 0.06)):
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    for grid, w in zip(octaves, weights):
        low = rng.random((grid, grid), dtype=np.float32)
        # Tile periodically before bilinear upscaling
        img = Image.fromarray((low * 255.0).astype(np.uint8), mode="L")
        up = np.asarray(img.resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
        acc += up * w
    acc = (acc - acc.min()) / max(1e-6, acc.max() - acc.min())
    return acc


def save_gray_tint_tex(name: str, arr01: np.ndarray, lo: float = 0.72, hi: float = 1.0) -> str:
    """Save normalized high-key detail map (lo..hi) so multiplying by palette RGB keeps bright vibrancy."""
    v = np.clip(lo + arr01 * (hi - lo), 0.0, 1.0)
    rgb = np.stack([v, v, v], axis=-1)
    path = os.path.join(TEX_DIR, name)
    Image.fromarray((rgb * 255.0).astype(np.uint8), mode="RGB").save(path, optimize=True)
    return path


def save_rgb_tex(name: str, rgb01: np.ndarray) -> str:
    path = os.path.join(TEX_DIR, name)
    Image.fromarray(np.clip(rgb01 * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(path, optimize=True)
    return path


def make_road_tracks_map(seed: int, groove_strength: float, speckle_strength: float, lo: float = 0.89):
    # Subtle fine surface detail without dark blotchy mud stains
    n1 = tileable_fbm(seed, octaves=(12, 24, 64), weights=(0.30, 0.35, 0.35))
    n_fine = tileable_fbm(seed + 99, octaves=(32, 64, 128), weights=(0.45, 0.35, 0.20))
    u = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[None, :]  # across road X
    v = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[:, None]  # along road Y

    # Gentle dual tire tracks centered at u ~ 0.32 and 0.68
    g1 = np.exp(-((u - 0.32) ** 2) / 0.0055)
    g2 = np.exp(-((u - 0.68) ** 2) / 0.0055)
    grooves = (g1 + g2) * groove_strength
    streak = 0.025 * np.sin(v * np.pi * 6.0 + n1 * 2.5) * (g1 + g2)
    pebble = (n_fine - 0.5) * speckle_strength
    detail = 0.96 + (n1 - 0.5) * 0.06 + pebble - grooves + streak
    return np.clip(detail, lo, 1.0)


def generate_all():
    # 1. Compacted gravel road (clean aggregate + soft tire tracks)
    gravel = make_road_tracks_map(101, groove_strength=0.065, speckle_strength=0.08, lo=0.89)
    save_gray_tint_tex("road_gravel.png", (gravel - 0.89) / 0.11, lo=0.89, hi=1.0)

    # 2. Weathered rally tarmac (crisp asphalt + faint racing-line rubber, zero blotchy dirt)
    tarmac = make_road_tracks_map(202, groove_strength=0.060, speckle_strength=0.045, lo=0.90)
    n_crack = tileable_fbm(209, octaves=(12, 24, 64), weights=(0.3, 0.4, 0.3))
    cracks = np.clip(1.0 - np.abs(n_crack - 0.5) * 32.0, 0.0, 1.0) * 0.035
    save_gray_tint_tex("road_tarmac.png", np.clip((tarmac - cracks - 0.89) / 0.11, 0.0, 1.0), lo=0.89, hi=1.0)

    # 3. Red dirt / arid rally trail (clean warm dusty tracks)
    dirt = make_road_tracks_map(303, groove_strength=0.075, speckle_strength=0.09, lo=0.88)
    save_gray_tint_tex("road_dirt.png", (dirt - 0.88) / 0.12, lo=0.88, hi=1.0)

    # 4. Tropical mud / forest track (subtle damp tire tracks, keeps rich sunlit saturation)
    mud = make_road_tracks_map(404, groove_strength=0.085, speckle_strength=0.07, lo=0.87)
    save_gray_tint_tex("road_mud.png", (mud - 0.87) / 0.13, lo=0.87, hi=1.0)

    # 5. Packed winter snow road (bright crisp snow + gentle ski/tire tracks)
    snow_r = make_road_tracks_map(505, groove_strength=0.060, speckle_strength=0.04, lo=0.93)
    save_gray_tint_tex("road_snow.png", (snow_r - 0.93) / 0.07, lo=0.93, hi=1.0)

    # 6. Painterly grass / meadow ground (bright sunlit meadows + delicate grass blade tufts)
    g_macro = tileable_fbm(601, octaves=(8, 16, 32), weights=(0.40, 0.35, 0.25))
    g_tuft = tileable_fbm(602, octaves=(32, 64, 128), weights=(0.45, 0.35, 0.20))
    grass = np.clip(0.55 * g_macro + 0.45 * g_tuft, 0.0, 1.0)
    save_gray_tint_tex("terrain_grass.png", grass, lo=0.90, hi=1.0)

    # 7. Crisp faceted Mountain Rock strata (clean stylized shading)
    r_noise = tileable_fbm(701, octaves=(8, 16, 48), weights=(0.35, 0.35, 0.30))
    y_coord = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[:, None]
    strata = 0.5 + 0.5 * np.sin(y_coord * np.pi * 12.0 + r_noise * 4.0)
    cliff = np.clip(0.55 * r_noise + 0.45 * strata, 0.0, 1.0)
    save_gray_tint_tex("terrain_rock.png", cliff, lo=0.86, hi=1.0)

    # 8. Stylized Water Caustics (shimmering sunlit ripples)
    w1 = tileable_fbm(801, octaves=(6, 12, 24), weights=(0.45, 0.35, 0.20))
    w2 = tileable_fbm(802, octaves=(8, 16, 32), weights=(0.45, 0.35, 0.20))
    caustic = np.clip(1.0 - np.abs(w1 - w2) * 5.0, 0.0, 1.0)
    save_gray_tint_tex("water_ripples.png", caustic, lo=0.90, hi=1.0)

    # 9. Clean Leaf / Wood painterly grain
    fol = tileable_fbm(901, octaves=(16, 32, 64), weights=(0.40, 0.38, 0.22))
    save_gray_tint_tex("foliage_leaf.png", fol, lo=0.90, hi=1.0)

    # 10. Clean Red/Cream Apex Kerb texture
    kerb = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    stripes = (np.linspace(0.0, 8.0, SIZE, dtype=np.float32).astype(np.int32) % 2)[:, None]
    grain = tileable_fbm(1001, octaves=(24, 64), weights=(0.5, 0.5)) * 0.04
    red = np.array([0.90, 0.20, 0.18], dtype=np.float32)
    wht = np.array([0.97, 0.95, 0.91], dtype=np.float32)
    kerb = np.where(stripes[:, :, None] == 0, red[None, None, :], wht[None, None, :]) - grain[:, :, None]
    save_rgb_tex("road_kerb.png", kerb)

    print("Generated 10 painterly rally textures in", TEX_DIR)


if __name__ == "__main__":
    generate_all()
