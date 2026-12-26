extends Control
## Car Selection & Unlocking screen: all 66 vehicles across 7 classes with live 3D rotating turntable and livery swatches.

@onready var crumb_label: Label = $Header/CrumbLabel
@onready var unlock_all_btn: Button = $Header/UnlockAllBtn
@onready var group_tabs: HBoxContainer = $GroupTabs
@onready var car_world: Node3D = $MainRow/TurntableBox/SubViewport/CarWorld
@onready var car_title: Label = $MainRow/SpecPanel/VBox/CarTitle
@onready var car_real: Label = $MainRow/SpecPanel/VBox/CarReal
@onready var car_stats_label: Label = $MainRow/SpecPanel/VBox/StatsLabel
@onready var bar_power: ColorRect = $MainRow/SpecPanel/VBox/BarsBox/PowerRow/BarBg/Fill
@onready var bar_speed: ColorRect = $MainRow/SpecPanel/VBox/BarsBox/SpeedRow/BarBg/Fill
@onready var bar_grip: ColorRect = $MainRow/SpecPanel/VBox/BarsBox/GripRow/BarBg/Fill
@onready var lock_label: Label = $MainRow/SpecPanel/VBox/LockLabel
@onready var livery_row: HBoxContainer = $MainRow/SpecPanel/VBox/LiveryRow
@onready var start_btn: Button = $MainRow/SpecPanel/VBox/StartBtn
@onready var car_grid: HBoxContainer = $CarouselScroll/CarStrip

var _car_model: Node3D
var _spin: float = 0.4


func _ready() -> void:
	RallyTheme.apply_to(self)
	RallyTheme.apply_twilight_backdrop($Bg)
	car_stats_label.add_theme_font_override("font", RallyTheme.get_mono_font())
	var t := GameState.get_selected_track()
	crumb_label.text = "%s / %s (%s)  /  select car" % [
		str(t.get("location", "finland")).to_lower(),
		str(t.get("stage_name", "noormarkku")).to_lower(),
		GameState.selected_season
	]
	$Header/BackBtn.pressed.connect(func(): get_tree().change_scene_to_file("res://src/ui/StageSelect.tscn"))
	RallyTheme.style_pill($Header/BackBtn, false, RallyTheme.CREAM, 16, 8)
	unlock_all_btn.pressed.connect(_on_toggle_unlock_all)
	start_btn.pressed.connect(_on_start_race)

	_refresh_unlock_btn()
	_build_group_tabs()
	_build_livery_swatches()
	_rebuild_car_strip()
	_refresh_car_preview()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_tree().change_scene_to_file("res://src/ui/StageSelect.tscn")
	elif event.is_action_pressed("shift_down"):
		_cycle_group(-1)
	elif event.is_action_pressed("shift_up"):
		_cycle_group(1)
	elif event.is_action_pressed("reset_car"):
		_on_toggle_unlock_all()


func _cycle_group(step: int) -> void:
	var idx := GameState.GROUP_ORDER.find(GameState.selected_group)
	idx = (idx + step + GameState.GROUP_ORDER.size()) % GameState.GROUP_ORDER.size()
	GameState.selected_group = GameState.GROUP_ORDER[idx]
	var list: Array = GameState.cars_by_group.get(GameState.selected_group, [])
	if list.size() > 0:
		GameState.selected_car_slug = list[0]["slug"]
	_build_group_tabs()
	_rebuild_car_strip()
	_refresh_car_preview()


func _process(delta: float) -> void:
	if _car_model:
		_spin += delta * 0.55
		_car_model.rotation.y = _spin


func _on_toggle_unlock_all() -> void:
	GameState.unlock_all_cars = not GameState.unlock_all_cars
	GameState.save_progress()
	_refresh_unlock_btn()
	_build_group_tabs()
	_rebuild_car_strip()
	_refresh_car_preview()


func _refresh_unlock_btn() -> void:
	unlock_all_btn.text = "unlock all 66: %s" % ("on" if GameState.unlock_all_cars else "off")
	RallyTheme.style_pill(unlock_all_btn, GameState.unlock_all_cars, RallyTheme.GOLD, 16, 8)


func _build_group_tabs() -> void:
	for c in group_tabs.get_children():
		c.queue_free()
	for g in GameState.GROUP_ORDER:
		var list: Array = GameState.cars_by_group.get(g, [])
		var unlocked_cnt := 0
		for car in list:
			if GameState.is_car_unlocked(car["slug"]):
				unlocked_cnt += 1
		var btn := Button.new()
		btn.text = GameState.GROUP_LABELS[g]
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 40)
		btn.pressed.connect(func():
			GameState.selected_group = g
			if list.size() > 0:
				GameState.selected_car_slug = list[0]["slug"]
			_build_group_tabs()
			_rebuild_car_strip()
			_refresh_car_preview()
		)
		RallyTheme.style_pill(btn, g == GameState.selected_group, RallyTheme.CREAM, 12, 8)
		group_tabs.add_child(btn)


func _build_livery_swatches() -> void:
	for i in range(GameState.LIVERY_SWATCHES.size()):
		var sw: Dictionary = GameState.LIVERY_SWATCHES[i]
		var btn := Button.new()
		btn.text = sw["name"]
		btn.custom_minimum_size = Vector2(0, 34)
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.pressed.connect(func():
			GameState.selected_livery_idx = i
			_refresh_car_preview()
			_refresh_livery_styles()
		)
		btn.set_meta("idx", i)
		livery_row.add_child(btn)
	_refresh_livery_styles()


func _refresh_livery_styles() -> void:
	for b in livery_row.get_children():
		var idx := int(b.get_meta("idx"))
		var sw_col: Color = GameState.LIVERY_SWATCHES[idx]["color"]
		var pill_col := RallyTheme.CREAM if idx == 0 else sw_col
		RallyTheme.style_pill(b as Button, idx == GameState.selected_livery_idx, pill_col, 10, 6)


func _rebuild_car_strip() -> void:
	for c in car_grid.get_children():
		c.queue_free()
	var list: Array = GameState.cars_by_group.get(GameState.selected_group, [])
	var focus_target: Control = null
	for car in list:
		var slug: String = car["slug"]
		var unlocked := GameState.is_car_unlocked(slug)
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(215, 96)
		btn.text = "%s\n%s" % [str(car["name"]), "ready" if unlocked else "locked"]
		btn.pressed.connect(func():
			GameState.selected_car_slug = slug
			_rebuild_car_strip()
			_refresh_car_preview()
		)
		RallyTheme.style_cream_card_btn(btn, slug == GameState.selected_car_slug, not unlocked)
		car_grid.add_child(btn)
		if slug == GameState.selected_car_slug:
			focus_target = btn
	if focus_target:
		focus_target.grab_focus()
	elif car_grid.get_child_count() > 0:
		(car_grid.get_child(0) as Control).grab_focus()


func _refresh_car_preview() -> void:
	if _car_model:
		_car_model.queue_free()
		_car_model = null

	var car := GameState.get_selected_car()
	var slug: String = car.get("slug", "das_hammer_v2")
	var unlocked := GameState.is_car_unlocked(slug)
	var stats := GameState.get_car_stats(car)

	car_title.text = str(car.get("name", ""))
	car_real.text = "%s  •  %s" % [GameState.GROUP_LABELS.get(car.get("group", ""), ""), str(car.get("real_counterpart", ""))]
	car_stats_label.text = "%d hp  •  %d kg  •  %s  •  %d km/h" % [
		int(stats["hp"]), int(stats["weight"]), str(stats["drive"]), int(stats["max_speed"])
	]
	bar_power.anchor_right = clampf(float(stats["hp"]) / 560.0, 0.12, 1.0)
	bar_speed.anchor_right = clampf(float(stats["max_speed"]) / 200.0, 0.25, 1.0)
	bar_grip.anchor_right = clampf(float(stats["grip"]), 0.35, 1.0)

	if unlocked:
		lock_label.text = "status: unlocked & ready"
		lock_label.modulate = Color(0.35, 0.90, 0.50)
		start_btn.disabled = false
		start_btn.text = "start stage  →"
		RallyTheme.style_cta(start_btn, RallyTheme.EMERALD, RallyTheme.DARK_INK)
	else:
		lock_label.text = "locked — %s (or press x / toggle unlock all)" % GameState.get_unlock_requirement(car)
		lock_label.modulate = Color(0.95, 0.68, 0.24)
		start_btn.disabled = true
		start_btn.text = "vehicle locked"
		RallyTheme.style_pill(start_btn, false, RallyTheme.GOLD, 16, 12)

	_car_model = GameState.load_glb_scene(GameState.get_car_glb_path(slug))
	var swatch: Color = GameState.LIVERY_SWATCHES[clampi(GameState.selected_livery_idx, 0, GameState.LIVERY_SWATCHES.size() - 1)]["color"]
	if swatch.a > 0.05:
		_tint_car(_car_model, swatch)
	if not unlocked:
		_dim_locked_car(_car_model)
	car_world.add_child(_car_model)


func _tint_car(node: Node, tint: Color) -> void:
	for ch in node.get_children():
		if ch is MeshInstance3D:
			var nl := ch.name.to_lower()
			if "body" in nl or "roof" in nl or "flare" in nl or "wing" in nl or "cab" in nl:
				for s in range(ch.get_surface_override_material_count()):
					var m: Material = ch.get_active_material(s)
					if m is StandardMaterial3D:
						var d := m.duplicate() as StandardMaterial3D
						d.albedo_color = tint
						ch.set_surface_override_material(s, d)
		_tint_car(ch, tint)


func _dim_locked_car(node: Node) -> void:
	for ch in node.get_children():
		if ch is MeshInstance3D:
			var m := StandardMaterial3D.new()
			m.albedo_color = Color(0.16, 0.17, 0.19)
			m.roughness = 0.85
			for s in range(ch.get_surface_override_material_count()):
				ch.set_surface_override_material(s, m)
		_dim_locked_car(ch)


func _on_start_race() -> void:
	get_tree().change_scene_to_file("res://src/race/RaceScene.tscn")
