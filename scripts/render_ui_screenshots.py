"""
Generate 4 authentic 1920x1080 'art of rally'-style UI screenshots using
Google Chrome headless composited over our real Blender 3D renders:
  1. ui_1_homescreen.png
  2. ui_2_track_selection.png
  3. ui_3_car_selection_unlock.png
  4. ui_4_gameplay_hud.png
"""

import os
import subprocess

BASE_DIR = "/Users/swastik/Documents/art of rally"
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
UI_HTML_DIR = os.path.join(BASE_DIR, "scripts", "ui_html")
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
os.makedirs(UI_HTML_DIR, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)

COMMON_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px; height: 1080px; overflow: hidden;
    font-family: 'Avenir Next', 'Helvetica Neue', 'SF Pro Display', -apple-system, sans-serif;
    color: #f7f4ec;
    -webkit-font-smoothing: antialiased;
    user-select: none;
  }
  .bg {
    position: absolute; inset: 0;
    width: 1920px; height: 1080px;
    object-fit: cover;
    z-index: 0;
  }
  .vignette {
    position: absolute; inset: 0; z-index: 1;
    background: linear-gradient(90deg, rgba(16,20,24,0.68) 0%, rgba(16,20,24,0.34) 45%, rgba(16,20,24,0.08) 100%);
  }
  .layer { position: relative; z-index: 2; width: 100%; height: 100%; }
  .hint-bar {
    position: absolute; bottom: 38px; right: 56px;
    display: flex; gap: 28px; align-items: center;
    font-size: 16px; letter-spacing: 0.10em; text-transform: lowercase;
    color: rgba(247,244,236,0.85);
  }
  .key {
    display: inline-flex; align-items: center; justify-content: center;
    min-width: 28px; height: 28px; padding: 0 8px;
    border: 1.5px solid rgba(247,244,236,0.75); border-radius: 5px;
    font-size: 13px; font-weight: 600; margin-right: 8px;
    background: rgba(20,24,28,0.45);
  }
"""


def write_and_shot(html_name, html_body, out_png):
    html_path = os.path.join(UI_HTML_DIR, html_name)
    out_path = os.path.join(RENDERS_DIR, out_png)
    with open(html_path, "w") as f:
        f.write(html_body)
    cmd = [
        CHROME_BIN,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--window-size=1920,1080",
        f"--screenshot={out_path}",
        f"file://{html_path}",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Rendered {out_path}")


def build_homescreen():
    bg_path = os.path.join(RENDERS_DIR, "_bg_homescreen.png")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    .logo-wrap {{
      position: absolute; top: 82px; left: 92px;
    }}
    .logo-title {{
      font-size: 64px; font-weight: 300; letter-spacing: 0.22em;
      text-transform: lowercase; color: #fbf8f1;
      text-shadow: 0 4px 24px rgba(0,0,0,0.35);
    }}
    .logo-title strong {{ font-weight: 700; }}
    .stripe-bar {{
      display: flex; gap: 6px; margin-top: 14px;
    }}
    .stripe {{ height: 4px; border-radius: 2px; }}
    .menu-stack {{
      position: absolute; top: 280px; left: 92px;
      display: flex; flex-direction: column; gap: 10px; width: 380px;
    }}
    .menu-item {{
      padding: 15px 24px;
      font-size: 24px; font-weight: 400; letter-spacing: 0.14em;
      text-transform: lowercase; color: rgba(251,248,241,0.78);
      border-radius: 4px;
      display: flex; align-items: center; justify-content: space-between;
      transition: all 0.2s;
    }}
    .menu-item.active {{
      background: rgba(251,248,241,0.94);
      color: #1a1f24;
      font-weight: 600;
      box-shadow: 0 12px 30px rgba(0,0,0,0.22);
      transform: translateX(10px);
    }}
    .menu-sub {{
      font-size: 12px; letter-spacing: 0.16em; opacity: 0.65;
    }}
    .footer-meta {{
      position: absolute; bottom: 38px; left: 92px;
      font-size: 14px; letter-spacing: 0.16em; color: rgba(251,248,241,0.62);
      text-transform: lowercase;
    }}
    .daily-badge {{
      position: absolute; top: 96px; right: 64px;
      background: rgba(22,26,30,0.62); backdrop-filter: blur(10px);
      border: 1px solid rgba(255,255,255,0.16);
      padding: 16px 24px; border-radius: 6px;
      text-align: right;
    }}
    .daily-badge .lbl {{ font-size: 11px; letter-spacing: 0.20em; color: #f2be42; text-transform: lowercase; }}
    .daily-badge .val {{ font-size: 18px; letter-spacing: 0.10em; margin-top: 4px; text-transform: lowercase; }}
    </style></head><body>
      <img class="bg" src="file://{bg_path}" />
      <div class="vignette"></div>
      <div class="layer">
        <div class="logo-wrap">
          <div class="logo-title">art of <strong>rally</strong></div>
          <div class="stripe-bar">
            <div class="stripe" style="width: 58px; background:#e8483c;"></div>
            <div class="stripe" style="width: 34px; background:#f2be42;"></div>
            <div class="stripe" style="width: 24px; background:#3b82d6;"></div>
          </div>
        </div>

        <div class="daily-badge">
          <div class="lbl">daily event — group b</div>
          <div class="val">finland / noormarkku • autumn</div>
        </div>

        <div class="menu-stack">
          <div class="menu-item active"><span>career</span><span class="menu-sub">1967 — 1999</span></div>
          <div class="menu-item"><span>time attack</span></div>
          <div class="menu-item"><span>custom rally</span></div>
          <div class="menu-item"><span>free roam</span></div>
          <div class="menu-item"><span>online events</span></div>
          <div class="menu-item"><span>replays</span></div>
          <div class="menu-item"><span>options</span></div>
          <div class="menu-item"><span>quit</span></div>
        </div>

        <div class="footer-meta">funselektor-inspired edition • 66 vehicles • 8 locations • 4 seasons</div>
        <div class="hint-bar">
          <div><span class="key">enter</span>select</div>
          <div><span class="key">p</span>photo mode</div>
          <div><span class="key">esc</span>back</div>
        </div>
      </div>
    </body></html>"""
    write_and_shot("home.html", html, "ui_1_homescreen.png")


def build_track_selection():
    bg_path = os.path.join(RENDERS_DIR, "finland_noormarkku_autumn.png")
    preview_spring = os.path.join(RENDERS_DIR, "finland_noormarkku_spring.png")
    preview_summer = os.path.join(RENDERS_DIR, "finland_noormarkku_summer.png")
    preview_autumn = os.path.join(RENDERS_DIR, "finland_noormarkku_autumn.png")
    preview_winter = os.path.join(RENDERS_DIR, "finland_noormarkku_winter.png")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    .vignette {{
      background: rgba(16, 20, 25, 0.72);
      backdrop-filter: blur(8px);
    }}
    .header {{
      position: absolute; top: 44px; left: 72px; right: 72px;
      display: flex; justify-content: space-between; align-items: baseline;
      border-bottom: 1px solid rgba(255,255,255,0.16); padding-bottom: 18px;
    }}
    .crumb {{ font-size: 30px; font-weight: 300; letter-spacing: 0.16em; text-transform: lowercase; }}
    .crumb strong {{ font-weight: 600; color: #f2be42; }}
    .step-pill {{ font-size: 14px; letter-spacing: 0.18em; color: rgba(247,244,236,0.72); text-transform: lowercase; }}

    .loc-tabs {{
      position: absolute; top: 122px; left: 72px; right: 72px;
      display: flex; gap: 10px;
    }}
    .loc-tab {{
      flex: 1; text-align: center; padding: 12px 10px;
      background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.10);
      border-radius: 4px; font-size: 15px; letter-spacing: 0.14em; text-transform: lowercase;
      color: rgba(247,244,236,0.72);
    }}
    .loc-tab.active {{
      background: #f7f4ec; color: #1a1f24; font-weight: 600; border-color: #f7f4ec;
    }}

    .stage-list {{
      position: absolute; top: 196px; left: 72px; width: 510px;
      display: flex; flex-direction: column; gap: 9px;
    }}
    .stage-row {{
      padding: 16px 22px; border-radius: 5px;
      background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.08);
      display: flex; justify-content: space-between; align-items: center;
    }}
    .stage-row.active {{
      background: rgba(247,244,236,0.95); color: #1a1f24;
      border-color: #f7f4ec; transform: translateX(8px);
    }}
    .stage-name {{ font-size: 20px; letter-spacing: 0.10em; text-transform: lowercase; font-weight: 500; }}
    .stage-row.active .stage-name {{ font-weight: 700; }}
    .stage-meta {{ font-size: 13px; letter-spacing: 0.12em; opacity: 0.74; text-transform: lowercase; }}

    .detail-card {{
      position: absolute; top: 196px; left: 622px; right: 72px; bottom: 112px;
      background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.14);
      border-radius: 8px; padding: 28px 32px;
      display: grid; grid-template-columns: 1.25fr 1fr; gap: 28px;
    }}
    .preview-col {{ display: flex; flex-direction: column; gap: 16px; }}
    .main-thumb {{
      width: 100%; height: 370px; border-radius: 6px; overflow: hidden;
      position: relative; border: 1px solid rgba(255,255,255,0.18);
    }}
    .main-thumb img {{ width: 100%; height: 100%; object-fit: cover; }}
    .thumb-tag {{
      position: absolute; top: 14px; left: 14px;
      background: rgba(18,22,26,0.78); padding: 6px 14px; border-radius: 4px;
      font-size: 12px; letter-spacing: 0.16em; text-transform: lowercase;
    }}
    .season-thumbs {{
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;
    }}
    .s-card {{
      border-radius: 5px; overflow: hidden; border: 2px solid rgba(255,255,255,0.12);
      background: rgba(0,0,0,0.28); text-align: center;
    }}
    .s-card.active {{ border-color: #f2be42; }}
    .s-card img {{ width: 100%; height: 82px; object-fit: cover; display: block; }}
    .s-card span {{ display: block; padding: 6px; font-size: 13px; letter-spacing: 0.14em; text-transform: lowercase; }}
    .s-card.active span {{ color: #f2be42; font-weight: 600; }}

    .opts-col {{ display: flex; flex-direction: column; justify-content: space-between; }}
    .section-lbl {{ font-size: 12px; letter-spacing: 0.20em; color: rgba(247,244,236,0.60); text-transform: lowercase; margin-bottom: 8px; }}
    .minimap-box {{
      background: rgba(14,18,22,0.45); border: 1px solid rgba(255,255,255,0.10);
      border-radius: 6px; padding: 14px 18px; display: flex; align-items: center; justify-content: space-between;
    }}
    .pill-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
    .pill {{
      padding: 9px 15px; border-radius: 4px; font-size: 14px; letter-spacing: 0.12em;
      text-transform: lowercase; background: rgba(255,255,255,0.08);
      border: 1px solid rgba(255,255,255,0.12); color: rgba(247,244,236,0.82);
    }}
    .pill.active {{ background: #f2be42; color: #181c20; font-weight: 600; border-color: #f2be42; }}
    .surface-bar {{
      height: 8px; border-radius: 4px; overflow: hidden; display: flex; margin-top: 8px;
    }}
    .cta-btn {{
      padding: 18px 28px; border-radius: 5px; text-align: center;
      background: #e8483c; color: #fbf8f1; font-size: 20px; font-weight: 600;
      letter-spacing: 0.18em; text-transform: lowercase;
      box-shadow: 0 10px 26px rgba(232,72,60,0.35);
    }}
    </style></head><body>
      <img class="bg" src="file://{bg_path}" />
      <div class="vignette"></div>
      <div class="layer">
        <div class="header">
          <div class="crumb">custom rally &nbsp;/&nbsp; <strong>select stage</strong></div>
          <div class="step-pill">step 1 of 2 • location &amp; season</div>
        </div>

        <div class="loc-tabs">
          <div class="loc-tab active">finland</div>
          <div class="loc-tab">sardinia</div>
          <div class="loc-tab">norway</div>
          <div class="loc-tab">germany</div>
          <div class="loc-tab">japan</div>
          <div class="loc-tab">kenya</div>
          <div class="loc-tab">indonesia</div>
          <div class="loc-tab">australia</div>
        </div>

        <div class="stage-list">
          <div class="stage-row active"><span class="stage-name">noormarkku</span><span class="stage-meta">7.8 km • gravel</span></div>
          <div class="stage-row"><span class="stage-name">lamppi</span><span class="stage-meta">6.4 km • gravel</span></div>
          <div class="stage-row"><span class="stage-name">palus</span><span class="stage-meta">8.2 km • gravel</span></div>
          <div class="stage-row"><span class="stage-name">lassila</span><span class="stage-meta">5.9 km • gravel</span></div>
          <div class="stage-row"><span class="stage-name">kairila</span><span class="stage-meta">7.1 km • gravel</span></div>
          <div class="stage-row"><span class="stage-name">haapajarvi</span><span class="stage-meta">9.4 km • gravel</span></div>
          <div class="stage-row"><span class="stage-name">korkatti lakes</span><span class="stage-meta">free roam • open map</span></div>
        </div>

        <div class="detail-card">
          <div class="preview-col">
            <div class="main-thumb">
              <img src="file://{preview_autumn}" />
              <div class="thumb-tag">finland / noormarkku — autumn</div>
            </div>
            <div>
              <div class="section-lbl">season terrain preview (4 seasons)</div>
              <div class="season-thumbs">
                <div class="s-card"><img src="file://{preview_spring}" /><span>spring</span></div>
                <div class="s-card"><img src="file://{preview_summer}" /><span>summer</span></div>
                <div class="s-card active"><img src="file://{preview_autumn}" /><span>autumn</span></div>
                <div class="s-card"><img src="file://{preview_winter}" /><span>winter</span></div>
              </div>
            </div>
          </div>

          <div class="opts-col">
            <div>
              <div class="section-lbl">stage route &amp; elevation</div>
              <div class="minimap-box">
                <svg width="150" height="96" viewBox="0 0 150 96" fill="none">
                  <path d="M16 82 C36 62, 30 28, 62 20 C96 12, 126 32, 114 54 C102 74, 78 60, 92 84" stroke="#f2be42" stroke-width="4.5" stroke-linecap="round"/>
                  <circle cx="16" cy="82" r="5" fill="#4cd97b"/>
                  <circle cx="92" cy="84" r="5" fill="#e8483c"/>
                </svg>
                <div style="text-align:right">
                  <div style="font-size:20px;font-weight:600;letter-spacing:0.1em">7.8 km</div>
                  <div style="font-size:12px;opacity:0.7;letter-spacing:0.12em;margin-top:4px">elevation +84m</div>
                </div>
              </div>

              <div class="section-lbl" style="margin-top:16px">surface mix (gravel 92% / tarmac 8%)</div>
              <div class="surface-bar">
                <div style="width:92%; background:#d49d56;"></div>
                <div style="width:8%; background:#646a73;"></div>
              </div>

              <div class="section-lbl" style="margin-top:18px">direction</div>
              <div class="pill-row">
                <div class="pill active">forward</div>
                <div class="pill">reverse (- r)</div>
              </div>

              <div class="section-lbl">weather &amp; time of day</div>
              <div class="pill-row">
                <div class="pill">morning</div>
                <div class="pill active">sunset</div>
                <div class="pill">fog</div>
                <div class="pill">rain</div>
                <div class="pill">night</div>
              </div>
            </div>

            <div class="cta-btn">select car &nbsp;&rarr;</div>
          </div>
        </div>

        <div class="hint-bar">
          <div><span class="key">q / e</span>switch country</div>
          <div><span class="key">enter</span>confirm stage</div>
          <div><span class="key">esc</span>back</div>
        </div>
      </div>
    </body></html>"""
    write_and_shot("tracks.html", html, "ui_2_track_selection.png")


def build_car_selection_unlock():
    bg_path = os.path.join(RENDERS_DIR, "_bg_garage.png")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    .vignette {{
      background: radial-gradient(circle at 54% 48%, rgba(16,20,24,0.05) 20%, rgba(16,20,24,0.68) 90%);
    }}
    .header {{
      position: absolute; top: 44px; left: 72px; right: 72px;
      display: flex; justify-content: space-between; align-items: baseline;
    }}
    .crumb {{ font-size: 30px; font-weight: 300; letter-spacing: 0.16em; text-transform: lowercase; }}
    .crumb strong {{ font-weight: 600; color: #f2be42; }}

    .group-tabs {{
      position: absolute; top: 108px; left: 72px;
      display: flex; gap: 8px;
    }}
    .gtab {{
      padding: 10px 18px; border-radius: 4px;
      background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.12);
      font-size: 14px; letter-spacing: 0.15em; text-transform: lowercase; color: rgba(247,244,236,0.75);
    }}
    .gtab.active {{ background: #f7f4ec; color: #1a1f24; font-weight: 700; }}

    /* Unlock Banner Notification */
    .unlock-toast {{
      position: absolute; top: 102px; right: 72px;
      background: rgba(22,26,32,0.88); backdrop-filter: blur(12px);
      border: 1.5px solid #f2be42; border-radius: 8px;
      padding: 16px 26px; display: flex; align-items: center; gap: 18px;
      box-shadow: 0 18px 40px rgba(0,0,0,0.45);
    }}
    .unlock-icon {{
      width: 44px; height: 44px; border-radius: 50%;
      background: rgba(242,190,66,0.18); border: 1.5px solid #f2be42;
      display: flex; align-items: center; justify-content: center;
    }}
    .unlock-kicker {{ font-size: 11px; letter-spacing: 0.22em; color: #f2be42; text-transform: lowercase; font-weight: 600; }}
    .unlock-name {{ font-size: 20px; letter-spacing: 0.10em; text-transform: lowercase; margin-top: 2px; font-weight: 600; }}

    /* Right Spec Panel */
    .spec-panel {{
      position: absolute; top: 225px; right: 72px; width: 390px;
      background: rgba(20,24,29,0.78); backdrop-filter: blur(12px);
      border: 1px solid rgba(255,255,255,0.14); border-radius: 8px;
      padding: 26px 28px;
    }}
    .car-era {{ font-size: 12px; letter-spacing: 0.22em; color: #f2be42; text-transform: lowercase; }}
    .car-title {{ font-size: 32px; font-weight: 600; letter-spacing: 0.10em; text-transform: lowercase; margin-top: 4px; }}
    .car-desc {{ font-size: 14px; line-height: 1.55; color: rgba(247,244,236,0.76); margin: 12px 0 20px; text-transform: lowercase; }}
    .stat-row {{ margin-bottom: 13px; }}
    .stat-top {{ display: flex; justify-content: space-between; font-size: 13px; letter-spacing: 0.14em; text-transform: lowercase; margin-bottom: 6px; }}
    .stat-bar {{ height: 6px; background: rgba(255,255,255,0.12); border-radius: 3px; overflow: hidden; }}
    .stat-fill {{ height: 100%; background: #f2be42; border-radius: 3px; }}

    .livery-row {{ display: flex; gap: 10px; margin-top: 18px; align-items: center; }}
    .swatch {{ width: 28px; height: 28px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.25); }}
    .swatch.active {{ border-color: #ffffff; transform: scale(1.16); box-shadow: 0 0 0 2px #f2be42; }}

    .start-race-btn {{
      margin-top: 22px; padding: 15px 20px; border-radius: 5px; text-align: center;
      background: #4cd97b; color: #122017; font-size: 18px; font-weight: 700;
      letter-spacing: 0.16em; text-transform: lowercase;
    }}

    /* Bottom Car Carousel showing Unlocked + Locked Cars */
    .carousel {{
      position: absolute; bottom: 86px; left: 72px; right: 72px;
      display: grid; grid-template-columns: repeat(6, 1fr); gap: 14px;
    }}
    .car-card {{
      background: rgba(20,24,29,0.78); border: 1.5px solid rgba(255,255,255,0.14);
      border-radius: 6px; padding: 16px 18px; position: relative;
    }}
    .car-card.active {{
      background: rgba(247,244,236,0.95); color: #1a1f24;
      border-color: #f2be42; transform: translateY(-6px);
      box-shadow: 0 12px 28px rgba(0,0,0,0.35);
    }}
    .car-card.locked {{
      background: rgba(16,19,24,0.68); border-style: dashed;
      border-color: rgba(255,255,255,0.20); color: rgba(247,244,236,0.45);
    }}
    .c-name {{ font-size: 17px; font-weight: 600; letter-spacing: 0.08em; text-transform: lowercase; }}
    .c-sub {{ font-size: 12px; letter-spacing: 0.12em; opacity: 0.72; margin-top: 5px; text-transform: lowercase; }}
    .lock-badge {{
      position: absolute; top: 14px; right: 14px;
      display: flex; align-items: center; gap: 5px; font-size: 11px; color: #f2be42;
    }}
    </style></head><body>
      <img class="bg" src="file://{bg_path}" />
      <div class="vignette"></div>
      <div class="layer">
        <div class="header">
          <div class="crumb">finland / noormarkku &nbsp;/&nbsp; <strong>select car</strong></div>
        </div>

        <div class="group-tabs">
          <div class="gtab">group 2</div>
          <div class="gtab">group 3</div>
          <div class="gtab">group 4</div>
          <div class="gtab active">group b (11 / 17)</div>
          <div class="gtab">group s</div>
          <div class="gtab">group a</div>
          <div class="gtab">bonus</div>
        </div>

        <div class="unlock-toast">
          <div class="unlock-icon">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#f2be42" stroke-width="2.2">
              <path d="M12 2l2.9 6.2L22 9.2l-5 4.9 1.2 6.9L12 17.8 5.8 21l1.2-6.9-5-4.9 7.1-1z"/>
            </svg>
          </div>
          <div>
            <div class="unlock-kicker">new vehicle unlocked</div>
            <div class="unlock-name">das hammer v2 — group b</div>
          </div>
        </div>

        <div class="spec-panel">
          <div class="car-era">1985 • group b • awd</div>
          <div class="car-title">das hammer v2</div>
          <div class="car-desc">short-wheelbase winged monster built for the peak of 1980s rallying. massive turbo surge and snowplow front aero.</div>

          <div class="stat-row"><div class="stat-top"><span>power</span><span>470 hp</span></div><div class="stat-bar"><div class="stat-fill" style="width:92%"></div></div></div>
          <div class="stat-row"><div class="stat-top"><span>weight</span><span>1090 kg</span></div><div class="stat-bar"><div class="stat-fill" style="width:74%"></div></div></div>
          <div class="stat-row"><div class="stat-top"><span>grip &amp; aero</span><span>high downforce</span></div><div class="stat-bar"><div class="stat-fill" style="width:86%"></div></div></div>

          <div class="livery-row">
            <span style="font-size:12px;letter-spacing:0.16em;opacity:0.7;margin-right:6px;">livery</span>
            <div class="swatch active" style="background: linear-gradient(135deg, #f0eee6 55%, #f2b814 55%);"></div>
            <div class="swatch" style="background: linear-gradient(135deg, #f0eee6 55%, #d92b24 55%);"></div>
            <div class="swatch" style="background: linear-gradient(135deg, #1f242b 55%, #f2b814 55%);"></div>
            <div class="swatch" style="background: linear-gradient(135deg, #2157b8 55%, #f0eee6 55%);"></div>
          </div>

          <div class="start-race-btn">start rally stage</div>
        </div>

        <div class="carousel">
          <div class="car-card">
            <div class="c-name">das hammer v1</div>
            <div class="c-sub">1981 • unlocked</div>
          </div>
          <div class="car-card active">
            <div class="c-name">das hammer v2</div>
            <div class="c-sub">1985 • just unlocked!</div>
          </div>
          <div class="car-card">
            <div class="c-name">le 502</div>
            <div class="c-sub">1985 • unlocked</div>
          </div>
          <div class="car-card">
            <div class="c-name">the 4r6</div>
            <div class="c-sub">1986 • unlocked</div>
          </div>
          <div class="car-card locked">
            <div class="c-name">il gorilla 4s</div>
            <div class="c-sub">win 1986 finland rally</div>
            <div class="lock-badge">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
              locked
            </div>
          </div>
          <div class="car-card locked">
            <div class="c-name">das uberspeedvan</div>
            <div class="c-sub">reach 2,500 career km</div>
            <div class="lock-badge">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
              locked
            </div>
          </div>
        </div>

        <div class="hint-bar" style="bottom: 24px;">
          <div><span class="key">a / d</span>browse cars</div>
          <div><span class="key">w / s</span>livery</div>
          <div><span class="key">enter</span>start race</div>
        </div>
      </div>
    </body></html>"""
    write_and_shot("cars.html", html, "ui_3_car_selection_unlock.png")


def build_gameplay_hud():
    bg_path = os.path.join(RENDERS_DIR, "_bg_hud_gameplay.png")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    /* Minimalist HUD: almost zero background tint so diorama breathes */
    .hud-top-left {{
      position: absolute; top: 44px; left: 52px;
      display: flex; align-items: flex-start; gap: 22px;
    }}
    .progress-track {{
      width: 6px; height: 250px; border-radius: 3px;
      background: rgba(255,255,255,0.28); position: relative;
      box-shadow: 0 2px 10px rgba(0,0,0,0.25);
    }}
    .progress-fill {{
      position: absolute; bottom: 0; left: 0; right: 0; height: 58%;
      background: #fbf8f1; border-radius: 3px;
    }}
    .progress-dot {{
      position: absolute; bottom: 58%; left: 50%; transform: translate(-50%, 50%);
      width: 14px; height: 14px; border-radius: 50%;
      background: #f2be42; border: 2.5px solid #fbf8f1;
      box-shadow: 0 2px 8px rgba(0,0,0,0.45);
    }}
    .sector-tick {{
      position: absolute; left: -4px; right: -4px; height: 2px;
      background: rgba(255,255,255,0.65);
    }}
    .timer-block {{
      text-shadow: 0 2px 12px rgba(0,0,0,0.45);
    }}
    .stage-label {{ font-size: 13px; letter-spacing: 0.20em; text-transform: lowercase; opacity: 0.85; }}
    .time-main {{ font-size: 46px; font-weight: 300; letter-spacing: 0.06em; margin-top: 2px; font-variant-numeric: tabular-nums; }}
    .delta-pill {{
      display: inline-block; margin-top: 4px; padding: 4px 12px; border-radius: 4px;
      background: rgba(24,148,76,0.88); color: #ffffff;
      font-size: 18px; font-weight: 600; letter-spacing: 0.08em;
      font-variant-numeric: tabular-nums;
    }}
    .sector-sub {{ font-size: 12px; letter-spacing: 0.16em; opacity: 0.78; margin-top: 8px; text-transform: lowercase; }}

    /* Top-right minimal leaderboard/ghost indicator */
    .hud-top-right {{
      position: absolute; top: 44px; right: 52px;
      text-align: right; text-shadow: 0 2px 10px rgba(0,0,0,0.40);
    }}
    .car-tag {{ font-size: 14px; letter-spacing: 0.18em; text-transform: lowercase; opacity: 0.85; }}
    .pos-tag {{ font-size: 22px; font-weight: 600; letter-spacing: 0.10em; margin-top: 4px; text-transform: lowercase; color: #f2be42; }}

    /* Bottom-right Art of Rally signature minimalist circular RPM & Gear HUD */
    .hud-tach {{
      position: absolute; bottom: 40px; right: 50px;
      width: 230px; height: 230px;
      display: flex; align-items: center; justify-content: center;
    }}
    .tach-center {{
      position: relative; z-index: 2; text-align: center;
      text-shadow: 0 3px 14px rgba(0,0,0,0.55);
      margin-top: 8px;
    }}
    .gear-num {{ font-size: 74px; font-weight: 600; line-height: 0.95; color: #fbf8f1; }}
    .speed-val {{ font-size: 22px; font-weight: 400; letter-spacing: 0.08em; margin-top: 6px; font-variant-numeric: tabular-nums; }}
    .speed-unit {{ font-size: 11px; letter-spacing: 0.22em; opacity: 0.75; text-transform: lowercase; }}

    /* Bottom-left minimal assist/damage dots */
    .hud-bottom-left {{
      position: absolute; bottom: 44px; left: 52px;
      display: flex; gap: 16px; align-items: center;
      font-size: 12px; letter-spacing: 0.18em; text-transform: lowercase;
      text-shadow: 0 2px 10px rgba(0,0,0,0.45);
    }}
    .dmg-dot {{ width: 9px; height: 9px; border-radius: 50%; background: #4cd97b; display: inline-block; margin-right: 6px; }}
    </style></head><body>
      <img class="bg" src="file://{bg_path}" />
      <div class="layer">
        <div class="hud-top-left">
          <div class="progress-track">
            <div class="sector-tick" style="bottom: 33%;"></div>
            <div class="sector-tick" style="bottom: 66%;"></div>
            <div class="progress-fill"></div>
            <div class="progress-dot"></div>
          </div>
          <div class="timer-block">
            <div class="stage-label">finland / noormarkku • autumn</div>
            <div class="time-main">01:24.68</div>
            <div class="delta-pill">-0.84</div>
            <div class="sector-sub">sector 2 &nbsp;•&nbsp; 58%</div>
          </div>
        </div>

        <div class="hud-top-right">
          <div class="car-tag">das hammer v2 • group b</div>
          <div class="pos-tag">ghost +0.84s ahead</div>
        </div>

        <div class="hud-bottom-left">
          <div><span class="dmg-dot"></span>car 100%</div>
          <div style="opacity:0.7">abs off • tc off</div>
        </div>

        <div class="hud-tach">
          <svg width="230" height="230" viewBox="0 0 230 230" style="position:absolute;inset:0;">
            <!-- Subtle dark backdrop disc -->
            <circle cx="115" cy="115" r="96" fill="rgba(18,22,28,0.42)" />
            <!-- Track arc (240 deg sweep from 150deg to 390deg) -->
            <circle cx="115" cy="115" r="84" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="10"
              stroke-dasharray="352 528" stroke-linecap="round" transform="rotate(150 115 115)" />
            <!-- Active RPM fill (~74% RPM) -->
            <circle cx="115" cy="115" r="84" fill="none" stroke="#fbf8f1" stroke-width="10"
              stroke-dasharray="262 528" stroke-linecap="round" transform="rotate(150 115 115)" />
            <!-- Redline zone marker at end -->
            <circle cx="115" cy="115" r="84" fill="none" stroke="#e8483c" stroke-width="10"
              stroke-dasharray="48 528" stroke-linecap="round" transform="rotate(352 115 115)" />
          </svg>
          <div class="tach-center">
            <div class="gear-num">3</div>
            <div class="speed-val">118</div>
            <div class="speed-unit">km/h</div>
          </div>
        </div>
      </div>
    </body></html>"""
    write_and_shot("hud.html", html, "ui_4_gameplay_hud.png")


if __name__ == "__main__":
    build_homescreen()
    build_track_selection()
    build_car_selection_unlock()
    build_gameplay_hud()
