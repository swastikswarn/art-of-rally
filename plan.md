# Art of Rally — Game Research, Visual Breakdown & 3D Asset Production Plan

> **Purpose:** This document captures comprehensive research on Funselektor Labs' *art of rally*—covering its visual aesthetic, cars, tracks, gameplay systems, and technical architecture—followed by a practical research guide and production plan for **creating vs. downloading 3D assets** for both **cars** and **tracks/environments**.

---

## Part 1: Game Research — *art of rally*

### 1.1 High-Level Identity & Core Pillars
- **Developer:** Funselektor Labs (founded by Dune Casu, successor to *Absolute Drift*)
- **Engine:** Unity (custom C# vehicle physics, custom shaders, terrain & spline road tooling)
- **Genre:** Stylized top-down / isometric "sim-cade" rally racer
- **Core Fantasy:** Experience the "golden era of rallying" (1960s–1990s) inside living, minimalist tabletop dioramas while mastering weight transfer, Scandinavian flicks, and surface grip.

---

### 1.2 Visual Style, Aesthetic & "How It Looks"

*art of rally* avoids photo-realism, gritty textures, and PBR noise in favor of a **"playable painting"** / miniature diorama aesthetic:

1. **Minimalist Diorama & Color Blocking**
   - Evolved from the stark *Mirror's Edge*-inspired minimalism of *Absolute Drift* toward an organic, nature-rich style heavily influenced by *The Witness*.
   - **No noisy photographic textures:** Surfaces rely on clean flat/solid colors, subtle gradients, crisp geometric silhouettes, and intentional color blocking.
   - **Smooth, sculpted terrain:** Rolling hills and soft slopes replace jagged micro-detail so the landscape reads clearly from a zoomed-out camera.
   - **Lush stylized foliage:** Rounded, bushy tree clusters and dense grass patches frame the road and define regional silhouettes (pine forests in Finland, bamboo & cherry blossoms in Japan, eucalyptus in Australia).

2. **Lighting, Shaders & Atmosphere**
   - **Stylized / Toon-adjacent Shading:** Crisp lighting steps and clean normal shading give cars and props a tactile, model-kit or clay-like finish.
   - **Time of Day & Weather:** Dynamic variations—Morning, Afternoon, Sunset (golden hour with long soft shadows), Fog, Rain, Snow, and Night—dramatically transform stage mood and visibility.
   - **Post-Processing:**
     - **Tilt-shift / Depth of Field (DOF):** Gently blurs the foreground/background edges to reinforce the miniature tabletop scale.
     - **Atmospheric Haze & Fog:** Blends distant horizons for painterly depth.
     - **Color Grading & Bloom:** Warm nostalgic tones, glowing headlights/taillights in fog and night stages.
   - **Surface Readability:** Road shoulders, tire tracks, dust plumes, snow spray, and mud kick-up provide immediate visual feedback on grip without cluttering the screen.

3. **Dynamic Top-Down / Isometric Camera**
   - Instead of a locked chase cam or cockpit view, the camera behaves like a sweeping broadcast helicopter or roadside spectator.
   - It dynamically pans, zooms, and leads ahead of the car based on speed and upcoming road curvature so the player can read corners early while appreciating the surrounding diorama.

---

### 1.3 Cars & Historical Classes

Due to licensing, vehicles use playful fictional names inspired by real-world rally legends (50+ cars across 6 main classes plus bonus/unlockable vehicles):

| Class | Era | In-Game Name Examples | Real-World Inspiration |
| :--- | :--- | :--- | :--- |
| **Group 2** | 1960s | *the esky v1*, *the meanie*, *la montaine*, *das 220*, *la 119i* / *das 119i*, *le gorde*, *la regina* | Ford Escort RS1600, Austin Mini Cooper S, Alpine A110, BMW 2002 Ti, Porsche 911, Renault 8 Gordini, Lancia Fulvia Coupé |
| **Group 3** | 1970s | *the esky v2*, *il nonno 313*, *the rotary 3*, *la wedge*, *il cavallo 803*, *das 119e*, *la hepta*, *the pebble v1/v2*, *the zetto* | Ford Escort RS1800, Fiat 131 Abarth, Mazda RX-3, Lancia Stratos, Ferrari 308 GTB, Porsche 911 SC Safari, Renault 17 TL, Škoda 200/130 RS, Datsun 240Z |
| **Group 4** | Early 1980s | *le cinq*, *das whip*, *turbo brick*, *das uberwhip*, *the cozzie sr5*, *the original*, *la super montaine*, *la longana* | Renault 5 Turbo, BMW M3, Volvo 240 Turbo, BMW M1, Ford Sierra RS Cosworth, Toyota AE86 Trueno, Alpine A310, Alfa Romeo Alfetta Turbodelta |
| **Group B** | Mid 1980s | *the 4r6*, *le 502*, *das hammer v1/v2/v3*, *il gorilla 4s*, *the cozzie sr2*, *the cozzie sr71*, *the rotary b7*, *il monster*, *il cavallo 882*, *la cinq b* | MG Metro 6R4, Peugeot 205 T16, Audi quattro / Sport quattro S1 / RS 001, Lancia Delta S4, Ford RS200, Ford Escort RS1700T, Mazda RX-7, Lancia 037, Ferrari 288 GTO Evoluzione, Renault 5 Maxi Turbo |
| **Group S** | Late 1980s (Cancelled "What-If" Prototypes) | *das eibenhammer*, *the rotary s7*, *the umibozu*, *il gorilla e1/e2*, *le 504*, *das superbaus*, *the t22* | Audi quattro RS 002, Mazda RX-7 Group S, Toyota 222D, Lancia ECV / ECV 2, Peugeot 405 T16, Opel Kadett, Lada Samara S-proto (EVA) |
| **Group A** | Late 1980s–1990s | *il gorillona*, *the fujin*, *the liftback*, *the max attack*, *the cozzie 90* | Lancia Delta, Subaru Impreza WRC, Toyota Celica GT-Four, Mitsubishi Lancer Evo VI, Ford Escort RS Cosworth |
| **Bonus / Special** | Various | *Das Uberspeedvan*, micro/novelty vehicles | Volkswagen LT 35 support van / developer van, novelty unlockables |

**Visual Design of the Cars:**
- Compact, slightly chunky proportions that read cleanly from high camera altitudes.
- Iconic silhouettes (box flares, wide Group B wings, roof scoops, rally light pods, mud flaps) emphasized over tiny surface details.
- Clean racing liveries (stripes, number plates, color blocks) that pop against natural terrain colors.

---

### 1.4 Locations, Biomes & Stages

Each location features **6 distinct rally stages** (all playable in **Forward** and **Reverse (`- R`)**) plus **1 Free Roam** map with collectibles (cassettes, rally letters, photo spots, and Dune's van):

1. **Finland** *(Free Roam: Korkatti Lakes)*
   - **Stages:** Noormarkku, Lamppi, Palus, Lassila, Kairila, Haapajarvi
   - **Look & Feel:** Fast, sweeping gravel roads, dense pine forests, big elevation crests/jumps, red-and-white wooden cabins, lakes.
2. **Sardinia, Italy** *(Free Roam: San Pietro Island)*
   - **Stages:** San Gavino Monreale, San Benedetto, Gennamari, Portu Maga, Arbus, Ingurtosu
   - **Look & Feel:** Narrow dusty dirt trails, Mediterranean scrub, stone walls, steep coastal cliffs, warm sunlit rock palettes.
3. **Norway** *(Free Roam: Gimsøymyrene)*
   - **Stages:** Kvannkjosen, Grunnfor, Lake Rostavatn, Stronstad, Skjervoy, Hamarøy
   - **Look & Feel:** Low-grip snow and ice roads, frozen fjords, snow-laden pines, wooden cabins, aurora borealis night skies.
4. **Germany** *(Free Roam: Mannebach)*
   - **Stages:** Hockweiler, Franzenheim, Holzerath, Farschweiler, Mertesdorf, Gonnesweiler
   - **Look & Feel:** Tight, fast tarmac stages through vineyards, concrete slabs, and punishing *hinkelstein* roadside boundary stones.
5. **Japan** *(Free Roam: Kanto Mountains)*
   - **Stages:** Nikko, Tsumagoi, Mount Haruna, Akagi, Irohazaka, Shirogane
   - **Look & Feel:** Narrow *touge* mountain passes, endless technical hairpins, guardrails, misty cedar/bamboo forests, cherry blossoms, roadside shrines.
6. **Kenya** *(Free Roam: Mara Simba — free update)*
   - **Stages:** Lake Nakuru, Elementeita, Soysambu, Malewa, Kedong, Ol Tepesi
   - **Look & Feel:** Expansive red-dirt savannah tracks, wide plains, acacia-style trees, wildlife, long high-speed endurance stretches.
7. **Indonesia** *(Free Roam: Kabeana Island — free update)*
   - **Stages:** Cikembar, Loji, Cisolok, Ranca Buaya, Pameungpeuk, Kamojang
   - **Look & Feel:** Muddy tropical logging paths, dense jungle foliage, wet weather, island villages.
8. **Australia** *(Free Roam: Comara — DLC)*
   - **Stages:** Gum Scrub, Toorooka, Nulla Nulla, Comara Canyon, Lake Lucernia, Wombamurra
   - **Look & Feel:** Red outback dirt mixed with asphalt sections, eucalyptus forests, canyons, kangaroos and emus.

---

### 1.5 Gameplay, Physics, Audio & UI

- **Game Modes:** Career Mode (chronological historical progression across classes with damage/repair management), Time Attack (global leaderboards + custom weather/time), Custom Rally, Free Roam, and Daily/Weekly Challenges.
- **Physics ("Sim-cade"):** Custom C# physics emphasizing weight transfer, body roll, suspension compression, momentum, and surface friction differences (asphalt vs. gravel vs. mud vs. snow/ice).
- **Audio & Music:**
  - Retro **Synthwave OST** by **Tatreal** (Slava Korystov), tailored to 70s/80s/90s vibes (plus didgeridoo elements in Australia DLC).
  - Tactile SFX: gravel crunch, turbo flutter, blow-off valves, transmission whine, engine notes distinct per class.
- **UI/UX:** Minimalist typography, clean geometric cards, unobtrusive HUD (tachometer, gear, stage progress bar, split delta).

---

### 1.6 How *art of rally* Was Built Technically (Reference Stack)
- **Engine:** Unity
- **Terrain:** Unity Terrain sculpted smoothly + **Gaia** stamps for mountain/valley heightmaps
- **Roads:** **EasyRoads3D** + custom spline tooling to loft road meshes along paths and conform terrain heightmaps/splatmaps cleanly
- **Environment Assets:** Low-poly assets modeled in **Blender**, scattered via Unity terrain tools and custom placement scripts (constrained by slope/height), using distance culling and low vertex counts for smooth multi-platform performance
- **Physics:** Custom vehicle physics written in C# rather than relying unmodified on out-of-the-box presets

---

## Part 2: 3D Asset Research — Making vs. Downloading (Cars & Tracks)

When building a game or prototype in the style of *art of rally*, visual cohesion is more important than high polygon counts. Below is a full comparison of **downloading existing 3D assets** vs. **making custom 3D assets**, for both **cars** and **tracks/environments**.

### 2.1 Option A: Downloading Existing 3D Assets

#### Best Sources for Cars
| Source | License | Best For | Pros & Cons |
| :--- | :--- | :--- | :--- |
| **Kenney — Car Kit / Racing Kit** (`kenney.nl`) | **CC0** (Public Domain) | Rapid prototyping, arcade/blocky cars, modular wheels & barriers | Free, commercial-safe, clean topology, consistent scale. *Con:* Very toy-like; lacks iconic Group B/rally silhouettes without modification. |
| **itch.io Low-Poly Car Packs** (`3d-car`, `low-poly`, `racing`) | Varies (CC0 / CC-BY / Paid) | Retro / PS1-style & starter rally packs | Many indie packs specifically mimic classic rally/PS1 proportions and come Unity/Godot-ready. *Con:* Quality and wheel hierarchy vary per creator. |
| **Poly Pizza** (`poly.pizza`) | Mostly **CC0** / **CC-BY** | Quick `.glb`/`.gltf`/`.fbx` vehicles & props | Fast search, lightweight meshes, web/Godot/Unity ready. *Con:* Mixed art styles if pulling from different authors. |
| **Sketchfab** (Filter: *Downloadable* + *CC* / *Free*) | **CC-BY** / **CC0** / Standard | Specific rally-inspired silhouettes, PS1/low-poly cars | Huge selection of fan-made low-poly rally cars. *Con:* Must verify license (attribution or non-commercial restrictions) and often needs mesh cleanup/wheel separation in Blender. |
| **Asset Store / Synty / Leartes Minipoly** | Commercial Paid License | Complete stylized packs (e.g., race tracks, props) | Cohesive look out of the box. *Con:* Paid; looks recognizable if unmodified. |

#### Best Sources for Tracks & Environment Props
| Source | License | Best For | Notes |
| :--- | :--- | :--- | :--- |
| **Quaternius** (`quaternius.com` — *Ultimate Nature Pack*, *Simple Nature Pack*, *Stylized Nature MegaKit*) | **CC0** | Trees, rocks, bushes, grass, stylized natural props | Includes `.blend`, `.fbx`, `.obj`; ideal base for *art of rally*-style forests and cliffs once recolored to your biome palette. |
| **Kenney — Nature Kit / Racing Kit** | **CC0** | Modular road tiles, curbs, signs, grandstands, trees | Great for prototyping track loops quickly before moving to splines. |
| **Poly Pizza** | **CC0** / **CC-BY** | Roadside props (barriers, tents, cones, cabins, shrines) | Good for filling out regional landmarks (Japan shrines, Finland cabins, etc.). |
| **Spline / Terrain Tools (Unity / Godot)** | Engine / Asset Store | Generating actual driving surfaces | Track roads themselves are almost always better generated via **splines** than downloaded as static rigid meshes. |

> **Key Caveat with Downloaded Assets:** Mixing models from multiple authors breaks the *art of rally* "unified diorama" feel unless you **unify their shaders/color palettes** (e.g., re-mapping UVs to a single shared palette or overriding materials with a custom flat/toon shader).

---

### 2.2 Option B: Making Custom 3D Assets (Blender Pipeline)

Making your own assets gives total control over silhouette, color harmony, and physics-ready hierarchy—and low-poly stylized assets are very fast to produce once a pipeline is set up.

#### A. Making Cars in Blender
1. **Silhouette & Modeling Method**
   - Use **Box Modeling** starting from a primitive cube with a **Mirror Modifier** (X-axis) so left/right stay symmetrical.
   - Keep topology clean (quads/tris), targeting roughly **800–3,000 triangles** per car depending on detail (enough for crisp wheel arches, roof scoops, spoilers, and light pods without wasting vertices).
   - **Rally-Defining Details:** Boxed fender flares, front fog-light pods, roof air vents, rear wings, mud flaps, and visible roll-cage bars inside darkened windows.
2. **Physics-Ready Object Hierarchy (Critical!)**
   - Never export a car as one merged mesh. Separate into:
     - `Body / Chassis` (pivot at center of mass / bottom-center)
     - `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR` (each wheel's origin centered exactly at its rotation axis, facing `+Z` forward or matching your engine's axis convention)
     - Optional: `Lights_Head`, `Lights_Brake` (separate material slots or emissive meshes for night/braking), `Spoiler`, `Exhaust`
   - Run `Ctrl + A` → **Apply All Transforms** (Scale = 1, Rotation = 0) before exporting to `.fbx` or `.glb`.
3. **Texturing & Color Pipeline (The Imphenzia / Palette Method)**
   - Instead of painting large `2048x2048` PBR textures for every car:
     - Create a single tiny **Color Palette Texture** (e.g., `256x1` or `16x16` swatch grid) or use **Vertex Colors** + a tiny UV livery mask.
     - Unwrap face groups in Blender's UV Editor, scale UVs down to points (`S -> 0`), and place them on the target color swatches (body paint, stripe accent, matte black trim, tire rubber, rim metal, dark glass).
     - Set texture filtering in Unity/Godot to **Point / Nearest (No Filter)** so colors stay razor-sharp with zero bleeding.
     - **Result:** An entire fleet of cars can share **1 material / 1 draw call**, making batching trivial and keeping liveries cohesive.

#### B. Making Tracks & Environments in Blender / Game Engine
1. **Terrain Foundation**
   - **Option 1 (Engine Terrain — Recommended for open stages like *art of rally*):** Sculpt smooth rolling hills in **Unity Terrain** (optionally with heightmap stamps) or **Godot Terrain3D**, keeping micro-noise low so slopes stay clean and painterly.
   - **Option 2 (Blender Terrain):** Use a subdivided plane + Proportional Editing / Displacement / Geometry Nodes, then decimate gently for clean faceted/smooth shading.
2. **Road Generation via Splines (Best Practice for Rally Stages)**
   - **In Blender:** Model one tileable road cross-section (road surface + bevelled gravel/grass shoulder + optional drainage ditch), then combine **Array Modifier** + **Curve Modifier** along a Bezier Curve to build winding mountain passes and hairpins.
   - **In Unity:** Use **Unity Splines** (free official package) or **EasyRoads3D** to draw stages directly over terrain, automatically conforming terrain height beneath the road and applying road/shoulder splatmaps.
   - **In Godot 4.x:** Use `Path3D` + a `CSGPolygon3D` (in Path mode) or a custom `@tool` mesh-lofting script to extrude a road profile smoothly along curves with banking/camber.
   - **Road Texturing:** Use a single tiling road strip texture (center wear, subtle edge blend, shoulder transition) with UV `V` scrolling along spline distance.
3. **Environmental Props & Foliage**
   - **Trees:** Simple multi-tiered cones (pines), rounded icospheres/blobs (deciduous/cherry blossoms), or bent cylinders + canopy clusters (palm/acacia). Keep under ~100–300 tris per tree.
   - **Stage Landmarks & Trackside Details:** Guardrails, wooden fences, *hinkelstein* stones, hay bales, rally banners/tents, spectator clusters (ultra-low-poly capsule/block figures), start/finish gates, caution signs.
   - **Performance Optimization:**
     - **Godot 4:** Use `MultiMeshInstance3D` to render thousands of trees/rocks in a single draw call.
     - **Unity:** Use Terrain Tree/Detail instancing or GPU Instancing on shared palette materials, plus distance culling / simplified LODs.

---

### 2.3 Comparison & Recommended Production Plan

| Dimension | Download Assets | Make Custom Assets | Recommended Hybrid Approach |
| :--- | :--- | :--- | :--- |
| **Speed to Prototype** | Very Fast (hours) | Slower upfront (days/weeks) | **Download** CC0 nature/props to test physics immediately |
| **Art Style Cohesion** | Hard if mixing packs | 100% cohesive diorama look | **Re-map / re-shade** downloaded props onto your custom color palette |
| **Car Silhouettes** | Limited to generic packs or mixed licenses | Exact iconic rally eras & physics-ready wheel pivots | **Make custom low-poly cars** in Blender (1–2 hours each once practiced) |
| **Track Layouts** | Modular tiles feel rigid/grid-like | Organic sweeping rally hairpins, crests, and camber | **Generate tracks via Splines** (Unity Splines / Godot `Path3D` / Blender Curve) |

---

## Part 3: Suggested Next Steps (Execution Roadmap)

1. **Choose Target Engine & Art Pipeline**
   - Decide between **Unity** (closest to *art of rally*'s exact stack: URP + Unity Splines + Terrain + Custom Shader Graph) or **Godot 4** (`Path3D` + `MultiMeshInstance3D` + `VehicleBody3D`/custom raycast car + Spatial Shader).
2. **Define Master Color Palettes (1 per Biome)**
   - Create 2–3 starter biome swatches (e.g., *Finland Pine/Gravel*, *Japan Misty Touge*, *Norway Snow*) using a shared palette texture so every car, tree, rock, and road harmonizes.
3. **Build or Source a Starter Kit**
   - **Starter Cars:** Download 1–2 CC0 cars (Kenney/Poly Pizza) purely to test driving physics, then model your first custom Group B / Group 2 rally car in Blender with separated wheel origins.
   - **Starter Track:** Download Quaternius *Stylized Nature MegaKit* (CC0) for trees/rocks, build 1 short spline test stage (~1–2 km) with elevation crests and hairpins, and dial in the **top-down dynamic camera + tilt-shift fog + car drift physics**.
4. **Iterate on Feel Before Content Scale**
   - Lock in the driving physics, camera lead, dust/skid particle feedback, and shader look on 1 car + 1 stage before scaling up to a full roster of cars and multi-biome stages.
