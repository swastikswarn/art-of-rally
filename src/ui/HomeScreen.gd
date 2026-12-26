extends Node3D
## Redesigned art-of-rally Main Menu with live prop-rich Finland diorama, career card, and frosted options.

@onready var world_3d: Node3D = $Backdrop3D
@onready var cam: Camera3D = $Backdrop3D/Cam
@onready var daily_label: Label = $UI/InfoStack/DailyCard/VBox/ValLabel
@onready var profile_label: Label = $UI/InfoStack/ProfileCard/VBox/ProfileVal
@onready var stats_label: Label = $UI/FooterLabel
@onready var options_panel: PanelContainer = $UI/OptionsPanel

var _orbit_t: float = 0.25
var _car_pos: Vector3 = Vector3.ZERO


func _ready() -> void:
	RallyTheme.apply_to($UI)
	options_panel.visible = false
	_load_live_diorama()
	_setup_buttons()
	_refresh_options_ui()

	var unlocked_cnt := 0
	for c in GameState.cars:
		if GameState.is_car_unlocked(c["slug"]):
			unlocked_cnt += 1

	daily_label.text = "finland / noormarkku • autumn"
	profile_label.text = "%d / %d cars unlocked  •  %d stages  •  %.1f km" % [
		unlocked_cnt, GameState.cars.size(), GameState.completed_stages, GameState.total_km
	]
	stats_label.text = "golden era edition  •  66 vehicles  •  56 open stages (5 parts)"
	$UI/MenuPanel/MenuVBox/CareerBtn.grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("camera_toggle") or event.is_action_pressed("photo_mode"):
		options_panel.visible = not options_panel.visible
		if options_panel.visible:
			$UI/OptionsPanel/VBox/GearboxBtn.grab_focus()
		else:
			$UI/MenuPanel/MenuVBox/OptionsBtn.grab_focus()
	elif event.is_action_pressed("ui_cancel") and options_panel.visible:
		options_panel.visible = false
		$UI/MenuPanel/MenuVBox/OptionsBtn.grab_focus()


func _load_live_diorama() -> void:
	var track_node := GameState.load_glb_scene("res://assets/custom/tracks/finland/noormarkku/noormarkku_autumn.glb")
	world_3d.add_child(track_node)

	var car_node := GameState.load_glb_scene("res://assets/custom/cars/group_b/das_hammer_v2.glb")
	var wps := GameState.get_stage_waypoints("finland", "noormarkku")
	if wps.size() > 6:
		var p0 := wps[0]
		_clear_paddock_trees(track_node, p0)
		_car_pos = wps[2]
		var fwd := (wps[5] - _car_pos)
		fwd.y = 0
		car_node.position = _car_pos + Vector3(0, 0.05, 0)
		if fwd.length() > 0.01:
			car_node.rotation.y = atan2(-fwd.x, -fwd.z) + deg_to_rad(14.0)
	world_3d.add_child(car_node)


func _clear_paddock_trees(node: Node, p0: Vector3) -> void:
	for ch in node.get_children():
		if ch is Node3D and (ch.name.begins_with("Tree_") or ch.name.begins_with("BushT_")):
			if Vector2(ch.position.x - p0.x, ch.position.z - p0.z).length() < 14.5:
				ch.queue_free()
				continue
		_clear_paddock_trees(ch, p0)


func _process(delta: float) -> void:
	_orbit_t += delta * 0.12
	var off := Vector3(cos(_orbit_t) * 16.5, 6.4, sin(_orbit_t) * 16.5)
	cam.global_position = _car_pos + off
	cam.look_at(_car_pos + Vector3(-3.2, 0.8, 0.0), Vector3.UP)


func _setup_buttons() -> void:
	$UI/MenuPanel/MenuVBox/CareerBtn.pressed.connect(func():
		GameState.game_mode = "career"
		GameState.selected_location = "finland"
		GameState.selected_stage_slug = "noormarkku"
		get_tree().change_scene_to_file("res://src/ui/StageSelect.tscn")
	)
	$UI/MenuPanel/MenuVBox/TimeAttackBtn.pressed.connect(func():
		GameState.game_mode = "time_attack"
		get_tree().change_scene_to_file("res://src/ui/StageSelect.tscn")
	)
	$UI/MenuPanel/MenuVBox/CustomRallyBtn.pressed.connect(func():
		GameState.game_mode = "custom_rally"
		get_tree().change_scene_to_file("res://src/ui/StageSelect.tscn")
	)
	$UI/MenuPanel/MenuVBox/FreeRoamBtn.pressed.connect(func():
		GameState.game_mode = "free_roam"
		var list: Array = GameState.tracks_by_location.get(GameState.selected_location, [])
		if list.size() > 0:
			GameState.selected_stage_slug = list[-1]["stage_slug"]
		get_tree().change_scene_to_file("res://src/ui/StageSelect.tscn")
	)
	$UI/MenuPanel/MenuVBox/DailyBtn.pressed.connect(func():
		GameState.game_mode = "daily_event"
		GameState.selected_location = "finland"
		GameState.selected_stage_slug = "noormarkku"
		GameState.selected_season = "autumn"
		GameState.selected_weather = "sunset"
		GameState.selected_laps = 3
		GameState.selected_group = "group_b"
		GameState.selected_car_slug = "das_hammer_v2"
		get_tree().change_scene_to_file("res://src/race/RaceScene.tscn")
	)
	$UI/MenuPanel/MenuVBox/GarageBtn.pressed.connect(func():
		get_tree().change_scene_to_file("res://src/ui/CarSelect.tscn")
	)
	$UI/MenuPanel/MenuVBox/OptionsBtn.pressed.connect(func():
		options_panel.visible = not options_panel.visible
		if options_panel.visible:
			$UI/OptionsPanel/VBox/GearboxBtn.grab_focus()
	)
	$UI/MenuPanel/MenuVBox/QuitBtn.pressed.connect(func():
		get_tree().quit()
	)

	for opt_btn in [$UI/OptionsPanel/VBox/GearboxBtn, $UI/OptionsPanel/VBox/TcBtn, $UI/OptionsPanel/VBox/UnlockBtn, $UI/OptionsPanel/VBox/CloseOptBtn]:
		RallyTheme.style_pill(opt_btn, false, RallyTheme.GOLD, 16, 11)

	$UI/OptionsPanel/VBox/GearboxBtn.pressed.connect(func():
		GameState.automatic_gearbox = not GameState.automatic_gearbox
		GameState.save_progress()
		_refresh_options_ui()
	)
	$UI/OptionsPanel/VBox/TcBtn.pressed.connect(func():
		GameState.tc_enabled = not GameState.tc_enabled
		GameState.save_progress()
		_refresh_options_ui()
	)
	$UI/OptionsPanel/VBox/UnlockBtn.pressed.connect(func():
		GameState.unlock_all_cars = not GameState.unlock_all_cars
		GameState.save_progress()
		_refresh_options_ui()
	)
	$UI/OptionsPanel/VBox/CloseOptBtn.pressed.connect(func():
		options_panel.visible = false
		$UI/MenuPanel/MenuVBox/OptionsBtn.grab_focus()
	)


func _refresh_options_ui() -> void:
	$UI/OptionsPanel/VBox/GearboxBtn.text = "transmission: %s" % ("automatic" if GameState.automatic_gearbox else "manual (q/e or lb/rb)")
	$UI/OptionsPanel/VBox/TcBtn.text = "traction control: %s" % ("on" if GameState.tc_enabled else "off")
	$UI/OptionsPanel/VBox/UnlockBtn.text = "unlock all 66 cars: %s" % ("on (free play)" if GameState.unlock_all_cars else "off (career)")
