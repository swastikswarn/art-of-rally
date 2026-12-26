extends Control
## Refined art-of-rally Race Selection UI: flag-striped country tabs, two-column stage cards,
## seasonal accent cards, live 3D diorama + circuit/elevation minimap, and full controller support.

@onready var mode_label: Label = $Header/TitleBox/ModeLabel
@onready var loc_tabs: HBoxContainer = $LocTabs
@onready var stage_list: VBoxContainer = $StageList
@onready var preview_root: Node3D = $DetailCard/HBox/LeftCol/PreviewContainer/SubViewport/PreviewWorld
@onready var preview_cam: Camera3D = $DetailCard/HBox/LeftCol/PreviewContainer/SubViewport/PreviewWorld/PreviewCam
@onready var preview_env: WorldEnvironment = $DetailCard/HBox/LeftCol/PreviewContainer/SubViewport/PreviewWorld/WorldEnvironment
@onready var preview_tag: Label = $DetailCard/HBox/LeftCol/PreviewContainer/TagPanel/StageTag
@onready var season_row: HBoxContainer = $DetailCard/HBox/LeftCol/SeasonRow
@onready var minimap_ctrl: Control = $DetailCard/HBox/RightCol/MinimapCard/HBox/MinimapDraw
@onready var elev_ctrl: Control = $DetailCard/HBox/RightCol/MinimapCard/HBox/InfoVBox/ElevDraw
@onready var stage_info_label: Label = $DetailCard/HBox/RightCol/MinimapCard/HBox/InfoVBox/InfoLabel
@onready var surface_fill: ColorRect = $DetailCard/HBox/RightCol/SurfaceBarBg/SurfaceFill
@onready var surface_lbl: Label = $DetailCard/HBox/RightCol/SurfaceLbl
@onready var laps_row: HBoxContainer = $DetailCard/HBox/RightCol/LapsRow
@onready var dir_row: HBoxContainer = $DetailCard/HBox/RightCol/DirRow
@onready var weather_row: HBoxContainer = $DetailCard/HBox/RightCol/WeatherRow

const SEASON_COLORS := {
	"spring": Color(0.95, 0.64, 0.76),
	"summer": Color(0.42, 0.78, 0.44),
	"autumn": Color(0.95, 0.65, 0.24),
	"winter": Color(0.72, 0.86, 0.98),
}

const LOC_FLAGS := {
	"finland": Color(0.18, 0.46, 0.84),
	"sardinia": Color(0.16, 0.64, 0.36),
	"norway": Color(0.84, 0.20, 0.22),
	"germany": Color(0.92, 0.74, 0.16),
	"japan": Color(0.90, 0.20, 0.26),
	"kenya": Color(0.24, 0.66, 0.30),
	"indonesia": Color(0.86, 0.22, 0.20),
	"australia": Color(0.92, 0.66, 0.18),
}

var _preview_model: Node3D
var _orbit_t: float = 0.4
var _minimap_pts: Array[Vector2] = []
var _minimap_active_end: int = 0
var _elev_vals: Array[float] = []


func _ready() -> void:
	RallyTheme.apply_to(self)
	RallyTheme.apply_twilight_backdrop($Bg)
	stage_info_label.add_theme_font_override("font", RallyTheme.get_mono_font())
	mode_label.text = "%s  /  select stage & season" % GameState.game_mode.replace("_", " ")
	minimap_ctrl.draw.connect(_on_minimap_draw)
	elev_ctrl.draw.connect(_on_elev_draw)

	RallyTheme.style_pill($Header/BackBtn, false, RallyTheme.CREAM, 18, 10)
	$Header/BackBtn.pressed.connect(func(): get_tree().change_scene_to_file("res://src/ui/HomeScreen.tscn"))

	RallyTheme.style_cta($DetailCard/HBox/RightCol/NextBtn, RallyTheme.VERMILION, RallyTheme.CREAM)
	$DetailCard/HBox/RightCol/NextBtn.pressed.connect(func(): get_tree().change_scene_to_file("res://src/ui/CarSelect.tscn"))

	_build_loc_tabs()
	_build_season_buttons()
	_build_laps_buttons()
	_build_dir_buttons()
	_build_weather_buttons()
	_rebuild_stage_list()
	_refresh_preview()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_tree().change_scene_to_file("res://src/ui/HomeScreen.tscn")
	elif event.is_action_pressed("shift_down"):
		_cycle_location(-1)
	elif event.is_action_pressed("shift_up"):
		_cycle_location(1)


func _cycle_location(step: int) -> void:
	var idx := GameState.LOCATION_ORDER.find(GameState.selected_location)
	idx = (idx + step + GameState.LOCATION_ORDER.size()) % GameState.LOCATION_ORDER.size()
	GameState.selected_location = GameState.LOCATION_ORDER[idx]
	var list: Array = GameState.tracks_by_location.get(GameState.selected_location, [])
	if list.size() > 0:
		GameState.selected_stage_slug = list[0]["stage_slug"]
	_rebuild_stage_list()
	_refresh_preview()
	_update_tab_styles()


func _process(delta: float) -> void:
	_orbit_t += delta * 0.14
	preview_cam.position = Vector3(cos(_orbit_t) * 1150.0, 680.0, sin(_orbit_t) * 1150.0)
	preview_cam.look_at(Vector3(0.0, 12.0, 0.0), Vector3.UP)


func _build_loc_tabs() -> void:
	for c in loc_tabs.get_children():
		c.queue_free()
	for loc in GameState.LOCATION_ORDER:
		var btn := Button.new()
		btn.text = loc
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 44)

		# Colored flag bar along bottom edge
		var bar := ColorRect.new()
		bar.color = LOC_FLAGS.get(loc, RallyTheme.GOLD)
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
		bar.offset_top = -4.0
		btn.add_child(bar)

		btn.pressed.connect(func():
			GameState.selected_location = loc
			var list: Array = GameState.tracks_by_location.get(loc, [])
			if list.size() > 0:
				var idx := list.size() - 1 if GameState.game_mode == "free_roam" else 0
				GameState.selected_stage_slug = list[idx]["stage_slug"]
			_rebuild_stage_list()
			_refresh_preview()
			_update_tab_styles()
		)
		loc_tabs.add_child(btn)
	_update_tab_styles()


func _update_tab_styles() -> void:
	var btns := loc_tabs.get_children()
	for i in range(btns.size()):
		var b := btns[i] as Button
		var loc: String = GameState.LOCATION_ORDER[i]
		var active: bool = (loc == GameState.selected_location)
		RallyTheme.style_pill(b, active, RallyTheme.CREAM if active else Color(1, 1, 1, 0.12), 10, 10)


func _rebuild_stage_list(focus_stage: bool = true) -> void:
	for c in stage_list.get_children():
		c.queue_free()
	var list: Array = GameState.tracks_by_location.get(GameState.selected_location, [])
	for t in list:
		var slug: String = t["stage_slug"]
		var title: String = t["stage_name"]
		var rtype: String = t.get("road_type", "gravel").replace("_", " ")
		var lap_km := GameState.get_selected_stage_distance_km(t)
		var key := "%s/%s/%s/%dparts" % [GameState.selected_location, slug, GameState.selected_season, GameState.selected_laps]
		var best: float = float(GameState.best_times.get(key, -1.0))

		var btn := Button.new()
		btn.custom_minimum_size = Vector2(0, 62)
		btn.text = ""

		var row := HBoxContainer.new()
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.set_anchors_preset(Control.PRESET_FULL_RECT)
		row.offset_left = 18
		row.offset_right = -18
		btn.add_child(row)

		var name_lbl := Label.new()
		name_lbl.text = title.to_lower()
		name_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		name_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		name_lbl.add_theme_font_size_override("font_size", 19)
		name_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(name_lbl)

		var meta_lbl := Label.new()
		meta_lbl.add_theme_font_override("font", RallyTheme.get_mono_font())
		meta_lbl.text = ("best %s" % GameState.format_time(best)) if best > 0.0 else ("%.1f km  •  %s" % [lap_km, rtype])
		meta_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		meta_lbl.add_theme_font_size_override("font_size", 13)
		meta_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(meta_lbl)

		btn.pressed.connect(func():
			GameState.selected_stage_slug = slug
			_refresh_preview()
			_highlight_stage_list()
		)
		btn.set_meta("slug", slug)
		btn.set_meta("name_lbl", name_lbl)
		btn.set_meta("meta_lbl", meta_lbl)
		btn.set_meta("has_best", best > 0.0)
		stage_list.add_child(btn)
	_highlight_stage_list()
	if focus_stage and stage_list.get_child_count() > 0:
		(stage_list.get_child(0) as Control).grab_focus()


func _highlight_stage_list() -> void:
	for b in stage_list.get_children():
		var active: bool = (str(b.get_meta("slug")) == GameState.selected_stage_slug)
		RallyTheme.style_cream_card_btn(b as Button, active)
		var nl := b.get_meta("name_lbl") as Label
		var ml := b.get_meta("meta_lbl") as Label
		var has_best := bool(b.get_meta("has_best"))
		if nl:
			nl.add_theme_color_override("font_color", RallyTheme.DARK_INK if active else RallyTheme.CREAM)
		if ml:
			var col := Color(0.25, 0.28, 0.32) if active else (RallyTheme.GOLD if has_best else Color(0.97, 0.95, 0.91, 0.65))
			ml.add_theme_color_override("font_color", col)


func _build_season_buttons() -> void:
	for s in GameState.SEASONS:
		var btn := Button.new()
		btn.text = s
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 48)

		var top_bar := ColorRect.new()
		top_bar.color = SEASON_COLORS.get(s, RallyTheme.GOLD)
		top_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
		top_bar.offset_bottom = 4.0
		btn.add_child(top_bar)

		btn.pressed.connect(func():
			GameState.selected_season = s
			_refresh_preview()
			_rebuild_stage_list(false)
			_highlight_season_row()
		)
		btn.set_meta("val", s)
		season_row.add_child(btn)
	_highlight_season_row()


func _highlight_season_row() -> void:
	for b in season_row.get_children():
		var val := str(b.get_meta("val"))
		var active: bool = (val == GameState.selected_season)
		RallyTheme.style_pill(b as Button, active, RallyTheme.CREAM, 12, 10)


func _build_laps_buttons() -> void:
	for n_parts in GameState.LAPS_OPTIONS:
		var lbl := "%d %s" % [n_parts, "part" if n_parts == 1 else "parts"]
		var btn := Button.new()
		btn.text = lbl
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 38)
		btn.pressed.connect(func():
			GameState.selected_laps = n_parts
			_highlight_row(laps_row, lbl)
			_refresh_preview()
			_rebuild_stage_list(false)
		)
		btn.set_meta("val", lbl)
		laps_row.add_child(btn)
	var cur_lbl := "%d %s" % [GameState.selected_laps, "part" if GameState.selected_laps == 1 else "parts"]
	_highlight_row(laps_row, cur_lbl)


func _build_dir_buttons() -> void:
	for pair in [["forward", false], ["reverse (- r)", true]]:
		var lbl: String = pair[0]
		var rev: bool = pair[1]
		var btn := Button.new()
		btn.text = lbl
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 38)
		btn.pressed.connect(func():
			GameState.reverse_direction = rev
			_highlight_row(dir_row, "reverse (- r)" if rev else "forward")
		)
		btn.set_meta("val", lbl)
		dir_row.add_child(btn)
	_highlight_row(dir_row, "reverse (- r)" if GameState.reverse_direction else "forward")


func _build_weather_buttons() -> void:
	for w in GameState.WEATHERS:
		var btn := Button.new()
		btn.text = w
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 38)
		btn.pressed.connect(func():
			GameState.selected_weather = w
			_highlight_row(weather_row, GameState.selected_weather)
		)
		btn.set_meta("val", w)
		weather_row.add_child(btn)
	_highlight_row(weather_row, GameState.selected_weather)


func _highlight_row(row: HBoxContainer, active_val: String) -> void:
	for b in row.get_children():
		var active: bool = (str(b.get_meta("val")) == active_val)
		RallyTheme.style_pill(b as Button, active, RallyTheme.GOLD, 10, 8)


func _refresh_preview() -> void:
	if _preview_model:
		_preview_model.queue_free()
		_preview_model = null

	var t := GameState.get_selected_track()
	preview_tag.text = "%s / %s — %s" % [
		str(t.get("location", "finland")).to_lower(),
		str(t.get("stage_name", "noormarkku")).to_lower(),
		GameState.selected_season
	]
	var glb_path := GameState.get_track_glb_path()
	_preview_model = GameState.load_glb_scene(glb_path)
	preview_root.add_child(_preview_model)

	var env := preview_env.environment
	if env:
		match GameState.selected_season:
			"spring": env.background_color = Color(0.78, 0.88, 0.96)
			"summer": env.background_color = Color(0.74, 0.84, 0.92)
			"autumn": env.background_color = Color(0.92, 0.82, 0.72)
			"winter": env.background_color = Color(0.80, 0.87, 0.95)

	_minimap_pts.clear()
	_elev_vals.clear()
	var wps := GameState.get_stage_waypoints(GameState.selected_location, GameState.selected_stage_slug)
	if wps.size() >= 2:
		var min_x := 1e9
		var max_x := -1e9
		var min_z := 1e9
		var max_z := -1e9
		var min_y := 1e9
		var max_y := -1e9
		for p in wps:
			min_x = minf(min_x, p.x)
			max_x = maxf(max_x, p.x)
			min_z = minf(min_z, p.z)
			max_z = maxf(max_z, p.z)
			min_y = minf(min_y, p.y)
			max_y = maxf(max_y, p.y)
		var dx_span := maxf(1.0, max_x - min_x)
		var dz_span := maxf(1.0, max_z - min_z)
		var y_span := maxf(1.0, max_y - min_y)
		var mm_w := maxf(140.0, minimap_ctrl.size.x)
		var mm_h := maxf(104.0, minimap_ctrl.size.y)
		var draw_scale := minf((mm_w - 28.0) / dx_span, (mm_h - 22.0) / dz_span)
		var ox := (mm_w - dx_span * draw_scale) * 0.5
		var oy := (mm_h - dz_span * draw_scale) * 0.5
		var mm_step := maxi(1, wps.size() / 240)
		for idx_w in range(0, wps.size(), mm_step):
			var p := wps[idx_w]
			_minimap_pts.append(Vector2(ox + (p.x - min_x) * draw_scale, oy + (p.z - min_z) * draw_scale))
		for p in wps:
			_elev_vals.append((p.y - min_y) / y_span)

		var rtype: String = str(t.get("road_type", "gravel")).replace("_", " ")
		if GameState.selected_season == "winter":
			rtype = "snow & ice"
		var is_fr := bool(t.get("is_free_roam", false))
		var full_km := float(t.get("lap_length_m", 14000.0)) / 1000.0
		var active_km := GameState.get_selected_stage_distance_km(t)
		var total_parts := int(t.get("stage_parts", 5))
		var active_parts := total_parts if is_fr else clampi(GameState.selected_laps, 1, total_parts)
		_minimap_active_end = maxi(1, mini(_minimap_pts.size() - 1, int(round(float(_minimap_pts.size() - 1) * float(active_parts) / float(total_parts)))))
		stage_info_label.text = "%.1f km (%d / %d parts)  •  full %.1f km\nelevation gain: +%.0f m" % [
			active_km, active_parts, total_parts, full_km, max_y - min_y
		]
		surface_lbl.text = "surface: %s (%s)" % [rtype, "free roam" if is_fr else "point-to-point stage"]
		match rtype:
			"tarmac": surface_fill.color = Color(0.45, 0.48, 0.54)
			"snow", "snow & ice": surface_fill.color = Color(0.82, 0.89, 0.96)
			"red dirt": surface_fill.color = Color(0.80, 0.42, 0.24)
			"mud": surface_fill.color = Color(0.48, 0.34, 0.22)
			_: surface_fill.color = Color(0.84, 0.65, 0.42)
	minimap_ctrl.queue_redraw()
	elev_ctrl.queue_redraw()


func _on_minimap_draw() -> void:
	if _minimap_pts.size() < 2:
		return
	var full_poly := PackedVector2Array(_minimap_pts)
	minimap_ctrl.draw_polyline(full_poly, Color(0.95, 0.75, 0.26, 0.28), 2.4, true)
	var end_i := clampi(_minimap_active_end, 1, _minimap_pts.size() - 1)
	var active_poly := PackedVector2Array(_minimap_pts.slice(0, end_i + 1))
	minimap_ctrl.draw_polyline(active_poly, Color(0.95, 0.75, 0.26, 1.0), 3.4, true)
	var s_pt := _minimap_pts[0]
	var f_pt := _minimap_pts[end_i]
	if GameState.reverse_direction:
		s_pt = _minimap_pts[end_i]
		f_pt = _minimap_pts[0]
	minimap_ctrl.draw_circle(s_pt, 5.5, Color(0.30, 0.88, 0.48))
	minimap_ctrl.draw_circle(f_pt, 5.5, Color(0.92, 0.26, 0.24))


func _on_elev_draw() -> void:
	if _elev_vals.size() < 4:
		return
	var w := elev_ctrl.size.x
	var h := elev_ctrl.size.y
	elev_ctrl.draw_rect(Rect2(0, 0, w, h), Color(1, 1, 1, 0.05), true)
	var step := maxi(1, _elev_vals.size() / 48)
	var pts := PackedVector2Array()
	var n := _elev_vals.size()
	for i in range(0, n, step):
		var x := (float(i) / float(n - 1)) * w
		var y := h - 6.0 - _elev_vals[i] * (h - 12.0)
		pts.append(Vector2(x, y))
	for i in range(pts.size() - 1):
		elev_ctrl.draw_line(pts[i], pts[i + 1], Color(0.30, 0.88, 0.48, 0.9), 2.5, true)
