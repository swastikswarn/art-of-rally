<p align="center">
  <img src="renders/ui_1_homescreen.png" alt="art of rally home screen" width="920">
</p>

<h1 align="center">art of rally</h1>

<p align="center">
  A stylized top-down rally racer built in Godot 4.8.<br>
  66 cars, 8 locations, 56 stages, and 4 seasons.
</p>

<p align="center">
  <a href="https://github.com/swastikswarn/art-of-rally/releases/latest"><img src="https://img.shields.io/github/v/release/swastikswarn/art-of-rally?style=for-the-badge&label=Download" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Godot-4.8-478CBF?style=for-the-badge&logo=godotengine&logoColor=white" alt="Godot 4.8">
  <img src="https://img.shields.io/badge/Platforms-macOS%20%7C%20Windows-2f6f4e?style=for-the-badge" alt="macOS and Windows">
  <img src="https://img.shields.io/badge/Cars-66-c45c26?style=for-the-badge" alt="66 cars">
</p>

<p align="center">
  <a href="#download">Download</a> ·
  <a href="#how-to-play">How to play</a> ·
  <a href="#cars-and-stages">Cars and stages</a> ·
  <a href="#run-from-source">Run from source</a>
</p>

---

## About

**art of rally** is a miniature-diorama rally game. Pick a car, choose a stage, and drive gravel, tarmac, and snow roads from a high chase camera. Modes include career, time attack, custom rally, and free roam.

| | |
| --- | --- |
| **Engine** | Godot 4.8 (Forward+, Jolt Physics) |
| **Cars** | 66 vehicles across Group 2, 3, 4, B, S, A, and bonus |
| **World** | Finland, Sardinia, Norway, Germany, Japan, Kenya, Indonesia, Australia |
| **Stages** | 56 circuits, each with spring, summer, autumn, and winter variants |
| **Weather** | Morning, sunset, fog, rain, and night |
| **Input** | Keyboard, gamepad, and touch |

This is an original fan-style project inspired by Funselektor's *art of rally*. It is not affiliated with Funselektor Labs.

---

## Download

Get the latest builds from **[GitHub Releases](https://github.com/swastikswarn/art-of-rally/releases/latest)**.

| Platform | File | How to run |
| --- | --- | --- |
| **macOS** | `ArtOfRally-macOS.dmg` | Open the disk image and drag **art of rally** into Applications. |
| **Windows** | `ArtOfRally-Windows-x64.zip` | Unzip and run `art_of_rally.exe`. |

These builds are unsigned hobby exports:

- **macOS:** if Gatekeeper blocks the app, right-click it and choose **Open**.
- **Windows:** if SmartScreen appears, choose **More info → Run anyway**.

The downloads are large, about 1.1 GB each, because the car and track assets are packed into the game.

---

## How to play

| Action | Keyboard | Gamepad |
| --- | --- | --- |
| Throttle | `W` / Up | Right trigger |
| Brake | `S` / Down | Left trigger |
| Steer | `A` `D` / Left Right | Left stick |
| Handbrake | `Space` | `A` / `B` |
| Shift up | `E` | Right shoulder |
| Shift down | `Q` | Left shoulder |
| Camera | `C` | `Y` |
| Reset car | `R` | `X` |
| Photo mode | `P` | Left bumper |
| Pause | `Esc` | Start |

<p align="center">
  <img src="renders/ui_4_gameplay_hud.png" alt="Rally stage gameplay HUD" width="860">
</p>

---

## Cars and stages

<p align="center">
  <img src="renders/cars_showcase.png" alt="Stylized rally cars" width="860">
</p>

| Group | Cars |
| --- | --- |
| Group 2 | 8 |
| Group 3 | 10 |
| Group 4 | 10 |
| Group B | 17 |
| Group S | 8 |
| Group A | 6 |
| Bonus | 7 |

<p align="center">
  <img src="renders/finland_diorama_wide.png" alt="Finland rally diorama" width="420">
  <img src="renders/japan_diorama_wide.png" alt="Japan rally diorama" width="420">
</p>

Each of the 8 locations has 7 stages. Every stage can be driven in spring, summer, autumn, or winter, with morning, sunset, fog, rain, or night lighting.

| Location | Stages |
| --- | --- |
| Finland | 7 |
| Sardinia, Italy | 7 |
| Norway | 7 |
| Germany | 7 |
| Japan | 7 |
| Kenya | 7 |
| Indonesia | 7 |
| Australia | 7 |

---

## Run from source

1. Install [Godot 4.8](https://godotengine.org/download).
2. Open Godot and import `project.godot` from this folder.
3. Press **Play**. The main scene is `src/ui/HomeScreen.tscn`.

Export presets for macOS, Windows, and iOS are in `export_presets.cfg`.

---

## Project layout

```text
art of rally/
├── project.godot          Godot project file
├── export_presets.cfg     macOS, Windows, and iOS exports
├── src/                   Gameplay, UI, camera, audio, and race logic
├── assets/
│   ├── custom/            Cars, tracks, textures, and fonts
│   └── downloaded/        Kenney starter kits
├── scripts/               Blender and asset generation scripts
├── renders/               Preview images
├── plan.md                Design notes
└── README.md
```

Local export builds stay out of git and are published on the Releases page instead.

---

## Credits

- Game, cars, tracks, and UI by [swastikswarn](https://github.com/swastikswarn)
- Starter kits by [Kenney](https://kenney.nl/)

Inspired by Funselektor Labs' *art of rally*. Not affiliated with or endorsed by Funselektor Labs.
