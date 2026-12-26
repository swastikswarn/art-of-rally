class_name RaceHUD
extends CanvasLayer
## Minimalist art-of-rally HUD: vertical stage progress bar, split timer, circular arc tachometer, countdown, pause, and results/unlock modal.

signal resume_requested
signal restart_requested
signal change_car_requested
signal change_track_requested
signal quit_to_menu_requested
signal reset_requested
signal camera_requested

@onready var root_ctrl: Control = $Root
@onready var progress_fill: ColorRect = $Root/TopLeft/ProgressTrack/ProgressFill
@onready var progress_dot: ColorRect = $Root/TopLeft/ProgressTrack/ProgressDot
@onready var stage_label: Label = $Root/TopLeft/TimerBox/StageLabel
@onready var time_label: Label = $Root/TopLeft/TimerBox/TimeLabel
@onready var delta_label: Label = $Root/TopLeft/TimerBox/DeltaLabel
@onready var sector_label: Label = $Root/TopLeft/TimerBox/SectorLabel

@onready var car_label: Label = $Root/TopRight/CarLabel
@onready var status_label: Label = $Root/TopRight/StatusLabel
@onready var bottom_left_label: Label = $Root/BottomLeft/InfoLabel
@onready var tach_control: Control = $Root/TachWidget
@onready var gear_label: Label = $Root/TachWidget/GearLabel
@onready var speed_label: Label = $Root/TachWidget/SpeedLabel

@onready var countdown_label: Label = $Root/CountdownLabel
@onready var off_track_panel: PanelContainer = $Root/OffTrackPanel
@onready var off_track_label: Label = $Root/OffTrackPanel/OffTrackLabel
@onready var photo_hint: Label = $Root/PhotoHint
@onready var pause_panel: PanelContainer = $Root/PausePanel
@onready var finish_panel: PanelContainer = $Root/FinishPanel
@onready var finish_time_label: Label = $Root/FinishPanel/VBox/TimeValue
@onready var finish_best_label: Label = $Root/FinishPanel/VBox/BestValue
@onready var unlock_box: PanelContainer = $Root/FinishPanel/VBox/UnlockBox
@onready var unlock_name_label: Label = $Root/FinishPanel/VBox/UnlockBox/UnlockVBox/UnlockName

var _rpm_norm: float = 0.18
var _hud_hidden_for_photo: bool = false
var _touch_mode: bool = false
var _touch_layer: Control = null
var _touch_top_bar: HBoxContainer = null
var _touch_fingers: Dictionary = {} # finger_id -> Vector2 in Root canvas coords
const RECT_STEER_L := Rect2(46.0, 800.0, 190.0, 220.0)
const RECT_STEER_R := Rect2(250.0, 800.0, 190.0, 220.0)
const RECT_BRAKE := Rect2(1420.0, 820.0, 195.0, 200.0)
const RECT_GAS := Rect2(1645.0, 760.0, 225.0, 260.0)
const RECT_DRIFT := Rect2(1420.0, 678.0, 195.0, 118.0)


func _ready() -> void:
	RallyTheme.apply_to(self)
	var mono := RallyTheme.get_mono_font()
	time_label.add_theme_font_override("font", mono)
	delta_label.add_theme_font_override("font", mono)
	gear_label.add_theme_font_override("font", mono)
	speed_label.add_theme_font_override("font", mono)
	finish_time_label.add_theme_font_override("font", mono)
	finish_best_label.add_theme_font_override("font", mono)
	pause_panel.visible = false
	finish_panel.visible = false
	off_track_panel.visible = false
	photo_hint.visible = false
	delta_label.visible = false
	tach_control.draw.connect(_on_tach_draw)
	_wire_buttons()
	_setup_touch_controls()


func _wire_buttons() -> void:
	for pb in [$Root/PausePanel/VBox/ResumeBtn, $Root/PausePanel/VBox/RestartBtn, $Root/PausePanel/VBox/CarBtn, $Root/PausePanel/VBox/TrackBtn, $Root/PausePanel/VBox/QuitBtn]:
		RallyTheme.style_pill(pb, pb.name == "ResumeBtn", RallyTheme.CREAM, 16, 10)
	RallyTheme.style_cta($Root/FinishPanel/VBox/BtnRow/RetryBtn, RallyTheme.EMERALD, RallyTheme.DARK_INK)
	RallyTheme.style_pill($Root/FinishPanel/VBox/BtnRow/NextCarBtn, false, RallyTheme.CREAM, 16, 10)
	RallyTheme.style_pill($Root/FinishPanel/VBox/BtnRow/MenuBtn, false, RallyTheme.CREAM, 16, 10)
	$Root/PausePanel/VBox/ResumeBtn.pressed.connect(func(): resume_requested.emit())
	$Root/PausePanel/VBox/RestartBtn.pressed.connect(func(): restart_requested.emit())
	$Root/PausePanel/VBox/CarBtn.pressed.connect(func(): change_car_requested.emit())
	$Root/PausePanel/VBox/TrackBtn.pressed.connect(func(): change_track_requested.emit())
	$Root/PausePanel/VBox/QuitBtn.pressed.connect(func(): quit_to_menu_requested.emit())

	$Root/FinishPanel/VBox/BtnRow/RetryBtn.pressed.connect(func(): restart_requested.emit())
	$Root/FinishPanel/VBox/BtnRow/NextCarBtn.pressed.connect(func(): change_car_requested.emit())
	$Root/FinishPanel/VBox/BtnRow/MenuBtn.pressed.connect(func(): quit_to_menu_requested.emit())


func configure_stage(track_name: String, season: String, car_name: String, group_label: String, best_sec: float, is_free_roam: bool, total_parts: int = 3) -> void:
	stage_label.text = "%s • %s" % [track_name.to_lower(), season]
	car_label.text = "%s • %s" % [car_name.to_lower(), group_label.to_lower()]
	if is_free_roam:
		status_label.text = "free roam — p photo mode"
	elif best_sec > 0.0:
		status_label.text = "%d / 5 parts • best %s" % [total_parts, GameState.format_time(best_sec)]
	else:
		status_label.text = "%d / 5 parts • point-to-point stage" % total_parts


func update_telemetry(speed_kmh: float, rpm_norm: float, gear: int, surface: String) -> void:
	_rpm_norm = rpm_norm
	gear_label.text = "R" if gear == 0 else str(gear)
	speed_label.text = "%d" % int(round(speed_kmh))
	var gearbox_str := "auto" if GameState.automatic_gearbox else "manual"
	if _touch_mode:
		bottom_left_label.text = "surface: %s  •  %s" % [surface, gearbox_str]
	else:
		bottom_left_label.text = "surface: %s  •  %s  •  r/x reset  •  c/y cam  •  space/a drift" % [surface, gearbox_str]
	tach_control.queue_redraw()


func update_progress(total_elapsed: float, part_elapsed: float, progress_01: float, _sector: int, current_part: int, total_parts: int, best_part: float) -> void:
	time_label.text = GameState.format_time(total_elapsed)
	var pct := clampf(progress_01, 0.0, 1.0)
	var track_h := 240.0
	progress_fill.size.y = track_h * pct
	progress_fill.position.y = track_h * (1.0 - pct)
	progress_dot.position.y = track_h * (1.0 - pct) - 6.0
	delta_label.visible = true
	delta_label.add_theme_color_override("font_color", Color(0.95, 0.75, 0.26))
	delta_label.text = "part %d / %d  (%s)" % [current_part, total_parts, GameState.format_time(part_elapsed)]
	var bl := " • best split %s" % GameState.format_time(best_part) if best_part > 0.0 else ""
	sector_label.text = "stage %d%%  •  next gate %d/%d%s" % [int(round(pct * 100.0)), current_part, total_parts, bl]


func set_countdown(text: String, show_text: bool) -> void:
	countdown_label.visible = show_text
	countdown_label.text = text


func show_toast(msg: String) -> void:
	status_label.text = msg.to_lower()


func show_off_track_warning(seconds_left: float, reason: String = "off track — return to road") -> void:
	off_track_panel.visible = true
	off_track_label.text = "%s  %.1fs  (+2s penalty)" % [reason, maxf(0.0, seconds_left)]


func hide_off_track_warning() -> void:
	off_track_panel.visible = false


func set_photo_mode(enabled: bool) -> void:
	_hud_hidden_for_photo = enabled
	$Root/TopLeft.visible = not enabled
	$Root/TopRight.visible = not enabled
	$Root/BottomLeft.visible = not enabled
	$Root/TachWidget.visible = not enabled
	if _touch_layer:
		_touch_layer.visible = not enabled
	if _touch_top_bar:
		_touch_top_bar.visible = not enabled
	photo_hint.visible = enabled


func set_paused(paused: bool) -> void:
	pause_panel.visible = paused
	if _touch_layer:
		_touch_layer.visible = not paused and not finish_panel.visible
	if _touch_top_bar:
		_touch_top_bar.visible = not paused and not finish_panel.visible
	if paused:
		$Root/PausePanel/VBox/ResumeBtn.grab_focus()


func show_finish(time_sec: float, best_sec: float, best_lap: float, unlocked_car: Dictionary) -> void:
	finish_panel.visible = true
	if _touch_layer:
		_touch_layer.visible = false
	if _touch_top_bar:
		_touch_top_bar.visible = false
	finish_time_label.text = GameState.format_time(time_sec)
	finish_best_label.text = "best total: %s  •  best lap: %s" % [GameState.format_time(best_sec), GameState.format_time(best_lap)]
	if not unlocked_car.is_empty():
		unlock_box.visible = true
		unlock_name_label.text = "%s (%s)" % [str(unlocked_car.get("name", "")), GameState.GROUP_LABELS.get(unlocked_car.get("group", ""), "")]
	else:
		unlock_box.visible = false
	$Root/FinishPanel/VBox/BtnRow/RetryBtn.grab_focus()


func _on_tach_draw() -> void:
	var c := Vector2(110.0, 110.0)
	var r := 84.0
	var start_ang := deg_to_rad(150.0)
	var sweep := deg_to_rad(240.0)

	# Translucent backdrop disc
	tach_control.draw_circle(c, 96.0, Color(0.07, 0.09, 0.11, 0.48))
	# Background arc
	tach_control.draw_arc(c, r, start_ang, start_ang + sweep, 48, Color(1, 1, 1, 0.20), 10.0, true)
	# Active RPM sweep
	var active_end := start_ang + sweep * clampf(_rpm_norm, 0.05, 1.0)
	var col := Color(0.98, 0.96, 0.92, 0.95) if _rpm_norm < 0.85 else Color(0.92, 0.28, 0.24, 1.0)
	tach_control.draw_arc(c, r, start_ang, active_end, 48, col, 10.0, true)
	# Redline zone tick
	tach_control.draw_arc(c, r, start_ang + sweep * 0.85, start_ang + sweep, 16, Color(0.92, 0.28, 0.24, 0.85), 10.0, true)


func _setup_touch_controls() -> void:
	_touch_mode = OS.has_feature("ios") or OS.has_feature("android") or DisplayServer.is_touchscreen_available()
	if not _touch_mode:
		return

	# Center tachometer at bottom-center so left/right thumb controls stay spacious
	tach_control.anchor_left = 0.5
	tach_control.anchor_top = 1.0
	tach_control.anchor_right = 0.5
	tach_control.anchor_bottom = 1.0
	tach_control.offset_left = -110.0
	tach_control.offset_top = -245.0
	tach_control.offset_right = 110.0
	tach_control.offset_bottom = -25.0
	$Root/BottomLeft.offset_top = -310.0
	$Root/BottomLeft.offset_bottom = -270.0

	_touch_layer = Control.new()
	_touch_layer.name = "TouchDriveLayer"
	_touch_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_touch_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_touch_layer.draw.connect(_on_touch_draw)
	root_ctrl.add_child(_touch_layer)
	root_ctrl.move_child(_touch_layer, 0)

	# Quick touch utility bar below TopRight status
	_touch_top_bar = HBoxContainer.new()
	_touch_top_bar.anchor_left = 1.0
	_touch_top_bar.anchor_right = 1.0
	_touch_top_bar.offset_left = -380.0
	_touch_top_bar.offset_top = 108.0
	_touch_top_bar.offset_right = -44.0
	_touch_top_bar.offset_bottom = 154.0
	_touch_top_bar.add_theme_constant_override("separation", 10)
	root_ctrl.add_child(_touch_top_bar)
	for pair in [["cam", camera_requested], ["reset", reset_requested], ["pause", resume_requested]]:
		var b := Button.new()
		b.text = pair[0]
		b.focus_mode = Control.FOCUS_NONE
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		RallyTheme.style_pill(b, false, RallyTheme.CREAM, 14, 6)
		var sig: Signal = pair[1]
		b.pressed.connect(func(): sig.emit())
		_touch_top_bar.add_child(b)


func _input(event: InputEvent) -> void:
	if not _touch_mode or _touch_layer == null or not _touch_layer.visible:
		return
	if event is InputEventScreenTouch:
		var ev := event as InputEventScreenTouch
		if ev.pressed:
			var p := _to_root_pos(ev.position)
			if _hits_any_drive_pad(p):
				_touch_fingers[ev.index] = p
		else:
			_touch_fingers.erase(ev.index)
		_recompute_touch_axes()
	elif event is InputEventScreenDrag:
		var evd := event as InputEventScreenDrag
		if _touch_fingers.has(evd.index):
			_touch_fingers[evd.index] = _to_root_pos(evd.position)
			_recompute_touch_axes()


func _to_root_pos(screen_pos: Vector2) -> Vector2:
	return root_ctrl.get_global_transform_with_canvas().affine_inverse() * screen_pos


func _hits_any_drive_pad(p: Vector2) -> bool:
	return RECT_STEER_L.grow(28.0).has_point(p) or RECT_STEER_R.grow(28.0).has_point(p) or RECT_BRAKE.grow(24.0).has_point(p) or RECT_GAS.grow(24.0).has_point(p) or RECT_DRIFT.grow(24.0).has_point(p)


func _recompute_touch_axes() -> void:
	var steer := 0.0
	var gas := 0.0
	var brk := 0.0
	var hb := false
	for fid in _touch_fingers:
		var p: Vector2 = _touch_fingers[fid]
		if RECT_STEER_L.grow(28.0).has_point(p) and p.x < RECT_STEER_R.position.x:
			steer = 1.0
		elif RECT_STEER_R.grow(28.0).has_point(p) and p.x >= RECT_STEER_L.end.x - 10.0:
			steer = -1.0
		if RECT_GAS.grow(24.0).has_point(p):
			gas = 1.0
		if RECT_BRAKE.grow(24.0).has_point(p):
			brk = 1.0
		if RECT_DRIFT.grow(24.0).has_point(p):
			hb = true
	GameState.touch_steer = steer
	GameState.touch_throttle = gas
	GameState.touch_brake = brk
	GameState.touch_handbrake = hb
	_touch_layer.queue_redraw()


func _on_touch_draw() -> void:
	if _touch_layer == null:
		return
	var steer := GameState.touch_steer
	var gas := GameState.touch_throttle > 0.5
	var brk := GameState.touch_brake > 0.5
	var hb := GameState.touch_handbrake
	_draw_pad(RECT_STEER_L, "<", steer > 0.5, Color(0.97, 0.95, 0.91))
	_draw_pad(RECT_STEER_R, ">", steer < -0.5, Color(0.97, 0.95, 0.91))
	_draw_pad(RECT_BRAKE, "brk", brk, Color(0.90, 0.30, 0.25))
	_draw_pad(RECT_GAS, "gas", gas, Color(0.32, 0.85, 0.48))
	_draw_pad(RECT_DRIFT, "drift", hb, Color(0.95, 0.75, 0.26))


func _draw_pad(rect: Rect2, txt: String, active: bool, accent: Color) -> void:
	var bg := Color(accent.r, accent.g, accent.b, 0.42) if active else Color(0.08, 0.10, 0.13, 0.46)
	var border := Color(accent.r, accent.g, accent.b, 0.92 if active else 0.45)
	_touch_layer.draw_rect(rect, bg, true)
	_touch_layer.draw_rect(rect, border, false, 3.0)
	var font := ThemeDB.fallback_font
	if font:
		var fsize := 28
		var tsize := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_CENTER, -1, fsize)
		var pos := rect.get_center() + Vector2(-tsize.x * 0.5, fsize * 0.35)
		_touch_layer.draw_string(font, pos, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, Color(0.98, 0.97, 0.94, 0.95))
