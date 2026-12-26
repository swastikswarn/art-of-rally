extends Node
## Central game state, manifests loader, progression/unlocks, and race setup.

const CARS_MANIFEST_PATH := "res://assets/custom/cars/cars_manifest.json"
const TRACKS_MANIFEST_PATH := "res://assets/custom/tracks/tracks_manifest.json"
const WAYPOINTS_PATH := "res://assets/custom/tracks/stage_waypoints.json"
const SAVE_PATH := "user://art_of_rally_save.json"

const GROUP_ORDER := ["group_2", "group_3", "group_4", "group_b", "group_s", "group_a", "bonus"]
const GROUP_LABELS := {
	"group_2": "group 2",
	"group_3": "group 3",
	"group_4": "group 4",
	"group_b": "group b",
	"group_s": "group s",
	"group_a": "group a",
	"bonus": "bonus",
}

const LOCATION_ORDER := ["finland", "sardinia", "norway", "germany", "japan", "kenya", "indonesia", "australia"]
const SEASONS := ["spring", "summer", "autumn", "winter"]
const WEATHERS := ["morning", "sunset", "fog", "rain", "night"]
const LAPS_OPTIONS := [1, 2, 3, 4, 5]

const LIVERY_SWATCHES := [
	{"name": "default", "color": Color(1, 1, 1, 0)}, # 0 alpha = keep original car livery
	{"name": "crimson", "color": Color(0.84, 0.16, 0.14, 1)},
	{"name": "rally blue", "color": Color(0.08, 0.28, 0.72, 1)},
	{"name": "ochre gold", "color": Color(0.92, 0.70, 0.12, 1)},
	{"name": "racing green", "color": Color(0.08, 0.44, 0.24, 1)},
	{"name": "midnight", "color": Color(0.14, 0.16, 0.19, 1)},
]

var cars: Array = []
var cars_by_group: Dictionary = {}
var tracks: Array = []
var tracks_by_location: Dictionary = {}
var waypoints_map: Dictionary = {}

# Current race configuration
var game_mode: String = "custom_rally" # career | time_attack | custom_rally | free_roam | daily_event
var selected_location: String = "finland"
var selected_stage_slug: String = "noormarkku"
var selected_season: String = "autumn"
var selected_weather: String = "sunset"
var selected_laps: int = 3
var reverse_direction: bool = false
var selected_group: String = "group_b"
var selected_car_slug: String = "das_hammer_v2"
var selected_livery_idx: int = 0

# Player settings & save state
var automatic_gearbox: bool = true
var abs_enabled: bool = false
var tc_enabled: bool = false
var master_volume: float = 0.75
var unlock_all_cars: bool = false

var unlocked_cars: Dictionary = {}
var best_times: Dictionary = {}
var completed_stages: int = 0
var total_km: float = 0.0
var career_era_index: int = 0
var newly_unlocked_car: Dictionary = {}

# Multi-touch virtual driving state (for iOS / touchscreens)
var touch_throttle: float = 0.0
var touch_brake: float = 0.0
var touch_steer: float = 0.0 # +1.0 = left, -1.0 = right
var touch_handbrake: bool = false


func reset_touch_inputs() -> void:
	touch_throttle = 0.0
	touch_brake = 0.0
	touch_steer = 0.0
	touch_handbrake = false


func _ready() -> void:
	_ensure_controller_ui_bindings()
	_load_manifests()
	_load_save()
	_ensure_starter_unlocks()


func _ensure_controller_ui_bindings() -> void:
	# Godot's built-in ui_accept / ui_cancel do not bind Xbox A / B by default.
	# Ensure controller A confirms UI and controller B cancels/goes back everywhere.
	var joy_a := InputEventJoypadButton.new()
	joy_a.button_index = JOY_BUTTON_A
	if not InputMap.action_has_event("ui_accept", joy_a):
		InputMap.action_add_event("ui_accept", joy_a)

	var joy_b := InputEventJoypadButton.new()
	joy_b.button_index = JOY_BUTTON_B
	if not InputMap.action_has_event("ui_cancel", joy_b):
		InputMap.action_add_event("ui_cancel", joy_b)

	# Ensure pause also handles B when paused via RaceScene, and keyboard A physical key works across layouts.
	var key_a := InputEventKey.new()
	key_a.physical_keycode = KEY_A
	if InputMap.has_action("steer_left") and not InputMap.action_has_event("steer_left", key_a):
		InputMap.action_add_event("steer_left", key_a)


func _load_manifests() -> void:
	var cf := FileAccess.open(CARS_MANIFEST_PATH, FileAccess.READ)
	if cf:
		var parsed = JSON.parse_string(cf.get_as_text())
		if parsed is Array:
			cars = parsed
	for g in GROUP_ORDER:
		cars_by_group[g] = []
	for c in cars:
		var g: String = c.get("group", "group_2")
		if not cars_by_group.has(g):
			cars_by_group[g] = []
		cars_by_group[g].append(c)

	var tf := FileAccess.open(TRACKS_MANIFEST_PATH, FileAccess.READ)
	if tf:
		var parsed_t = JSON.parse_string(tf.get_as_text())
		if parsed_t is Array:
			tracks = parsed_t
	for l in LOCATION_ORDER:
		tracks_by_location[l] = []
	for t in tracks:
		var l: String = t.get("location_slug", "finland")
		if not tracks_by_location.has(l):
			tracks_by_location[l] = []
		tracks_by_location[l].append(t)

	var wf := FileAccess.open(WAYPOINTS_PATH, FileAccess.READ)
	if wf:
		var parsed_w = JSON.parse_string(wf.get_as_text())
		if parsed_w is Dictionary:
			waypoints_map = parsed_w


func get_stage_waypoints(loc: String, slug: String) -> Array[Vector3]:
	var out: Array[Vector3] = []
	var key := "%s/%s" % [loc, slug]
	var entry: Dictionary = waypoints_map.get(key, {})
	for arr in entry.get("points", []):
		if arr is Array and arr.size() >= 3:
			out.append(Vector3(float(arr[0]), float(arr[1]), float(arr[2])))
	return out


func get_stage_part_gate_indices(loc: String, slug: String) -> Array[int]:
	var out: Array[int] = []
	var key := "%s/%s" % [loc, slug]
	var entry: Dictionary = waypoints_map.get(key, {})
	for v in entry.get("part_gate_indices", []):
		out.append(int(v))
	return out


func get_stage_checkpoints(loc: String, slug: String) -> Array:
	var key := "%s/%s" % [loc, slug]
	var entry: Dictionary = waypoints_map.get(key, {})
	var cps = entry.get("checkpoints", [])
	return cps if cps is Array else []


func get_selected_stage_distance_km(track_dict: Dictionary) -> float:
	var full_km := float(track_dict.get("lap_length_m", 14000.0)) / 1000.0
	if bool(track_dict.get("is_free_roam", false)):
		return full_km
	var total_parts := maxf(1.0, float(track_dict.get("stage_parts", 5)))
	var chosen := clampf(float(selected_laps), 1.0, total_parts)
	return full_km * (chosen / total_parts)


func _ensure_starter_unlocks() -> void:
	# Starter pack: unlock first 2 cars of every class + das_hammer_v2 & the_fujin so players have immediate variety,
	# while locking later cars behind progression (unless unlock_all_cars is enabled).
	for g in GROUP_ORDER:
		var list: Array = cars_by_group.get(g, [])
		for i in range(min(2, list.size())):
			unlocked_cars[list[i]["slug"]] = true
	unlocked_cars["das_hammer_v2"] = true
	unlocked_cars["the_fujin"] = true
	unlocked_cars["la_wedge"] = true


func is_car_unlocked(slug: String) -> bool:
	return unlock_all_cars or unlocked_cars.get(slug, false)


func get_unlock_requirement(car_dict: Dictionary) -> String:
	var g: String = car_dict.get("group", "group_2")
	match g:
		"group_2": return "complete 1 rally stage"
		"group_3": return "complete 2 rally stages"
		"group_4": return "finish 3 stages"
		"group_b": return "complete 4 stages or drive 10 km"
		"group_s": return "complete 6 stages"
		"group_a": return "complete 8 stages"
		_: return "complete 10 stages or free roam"


func record_stage_finish(stage_key: String, time_sec: float, distance_km: float) -> Dictionary:
	completed_stages += 1
	total_km += distance_km

	var prev_best: float = best_times.get(stage_key, -1.0)
	if prev_best < 0.0 or time_sec < prev_best:
		best_times[stage_key] = time_sec

	# Unlock next locked car in current group or overall progression
	var unlocked_now: Dictionary = {}
	var group_list: Array = cars_by_group.get(selected_group, [])
	for c in group_list:
		if not unlocked_cars.get(c["slug"], false):
			unlocked_cars[c["slug"]] = true
			unlocked_now = c
			break
	if unlocked_now.is_empty():
		for c in cars:
			if not unlocked_cars.get(c["slug"], false):
				unlocked_cars[c["slug"]] = true
				unlocked_now = c
				break

	newly_unlocked_car = unlocked_now
	save_progress()
	return unlocked_now


func get_car_by_slug(slug: String) -> Dictionary:
	for c in cars:
		if c["slug"] == slug:
			return c
	return cars[0] if cars.size() > 0 else {}


func get_selected_car() -> Dictionary:
	return get_car_by_slug(selected_car_slug)


func get_selected_track() -> Dictionary:
	for t in tracks:
		if t["location_slug"] == selected_location and t["stage_slug"] == selected_stage_slug:
			return t
	return tracks[0] if tracks.size() > 0 else {}


func get_car_glb_path(slug: String) -> String:
	var c := get_car_by_slug(slug)
	return "res://" + str(c.get("glb", ""))


func get_track_glb_path() -> String:
	var t := get_selected_track()
	var seasons: Dictionary = t.get("seasons", {})
	var rel: String = seasons.get(selected_season, "")
	return "res://" + rel


func get_car_stats(car_dict: Dictionary) -> Dictionary:
	var g: String = car_dict.get("group", "group_2")
	var arch: String = car_dict.get("archetype", "classic_coupe")
	# Crisp, fast rally speeds (~120 - 185 km/h) suited for 1.2+ km circuits
	var base := {"hp": 140, "weight": 920, "drive": "rwd", "grip": 0.78, "max_speed": 142.0, "accel": 17.5}
	match g:
		"group_2": base = {"hp": 145, "weight": 860, "drive": "rwd", "grip": 0.80, "max_speed": 140.0, "accel": 17.0}
		"group_3": base = {"hp": 225, "weight": 950, "drive": "rwd", "grip": 0.82, "max_speed": 152.0, "accel": 19.0}
		"group_4": base = {"hp": 290, "weight": 990, "drive": "rwd", "grip": 0.84, "max_speed": 162.0, "accel": 21.0}
		"group_b": base = {"hp": 470, "weight": 1080, "drive": "awd", "grip": 0.92, "max_speed": 178.0, "accel": 24.5}
		"group_s": base = {"hp": 520, "weight": 1020, "drive": "awd", "grip": 0.95, "max_speed": 186.0, "accel": 26.0}
		"group_a": base = {"hp": 340, "weight": 1220, "drive": "awd", "grip": 0.96, "max_speed": 172.0, "accel": 23.0}
		"bonus":
			if arch == "dakar_truck":
				base = {"hp": 720, "weight": 8500, "drive": "awd", "grip": 0.86, "max_speed": 145.0, "accel": 17.5}
			elif arch == "log_truck":
				base = {"hp": 420, "weight": 9800, "drive": "6x6", "grip": 0.80, "max_speed": 120.0, "accel": 14.0}
			elif arch == "trike":
				base = {"hp": 42, "weight": 420, "drive": "rwd", "grip": 0.75, "max_speed": 102.0, "accel": 14.5}
			else:
				base = {"hp": 260, "weight": 1550, "drive": "awd", "grip": 0.85, "max_speed": 152.0, "accel": 19.0}
	return base


func format_time(sec: float) -> String:
	if sec < 0.0:
		return "--:--.--"
	var mins := int(sec) / 60
	var rem := sec - float(mins * 60)
	return "%02d:%05.2f" % [mins, rem]


func save_progress() -> void:
	var data := {
		"unlocked_cars": unlocked_cars,
		"best_times": best_times,
		"completed_stages": completed_stages,
		"total_km": total_km,
		"automatic_gearbox": automatic_gearbox,
		"abs_enabled": abs_enabled,
		"tc_enabled": tc_enabled,
		"unlock_all_cars": unlock_all_cars,
	}
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(data, "\t"))


func _load_save() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if not f:
		return
	var parsed = JSON.parse_string(f.get_as_text())
	if parsed is Dictionary:
		unlocked_cars = parsed.get("unlocked_cars", {})
		best_times = parsed.get("best_times", {})
		completed_stages = int(parsed.get("completed_stages", 0))
		total_km = float(parsed.get("total_km", 0.0))
		automatic_gearbox = bool(parsed.get("automatic_gearbox", true))
		abs_enabled = bool(parsed.get("abs_enabled", false))
		tc_enabled = bool(parsed.get("tc_enabled", false))
		unlock_all_cars = bool(parsed.get("unlock_all_cars", false))


func load_glb_scene(res_path: String) -> Node3D:
	# Works seamlessly both with Godot-imported resources AND raw GLB files via GLTFDocument fallback
	if ResourceLoader.exists(res_path):
		var packed := ResourceLoader.load(res_path) as PackedScene
		if packed != null:
			var inst: Node = packed.instantiate()
			if inst is Node3D:
				return inst
	var abs_path := ProjectSettings.globalize_path(res_path)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(abs_path, state)
	if err == OK:
		var root := doc.generate_scene(state)
		if root is Node3D:
			return root
	push_warning("Failed to load GLB: " + res_path)
	return Node3D.new()
