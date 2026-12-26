extends Node3D
## Playable closed-circuit rally race: loads selected seasonal .glb track + colliders,
## manages multi-lap progression, weather/lighting, car, chase camera, and HUD.

@onready var world_env: WorldEnvironment = $WorldEnvironment
@onready var sun_light: DirectionalLight3D = $SunLight
@onready var hud: RaceHUD = $RaceHUD
@onready var camera: RallyCamera = $RallyCamera

var _track_root: Node3D
var _car: RallyCar
var _waypoints: Array[Vector3] = []
var _part_gate_indices: Array[int] = []
var _active_checkpoints: Array = []
var _cp_flag_nodes: Array = [] # Array of {"left": MeshInstance3D, "right": MeshInstance3D, "banner": MeshInstance3D}
var _next_cp_idx: int = 0
var _active_end_idx: int = 0
var _is_free_roam: bool = false
var _road_surface: String = "gravel"
var _lap_length_m: float = 14000.0

var _countdown: float = 3.2
var _race_running: bool = false
var _finished: bool = false
var _paused: bool = false
var _elapsed: float = 0.0
var _lap_elapsed: float = 0.0
var _best_lap: float = -1.0
var _current_lap: int = 1
var _total_laps: int = 3

var _closest_idx: int = 0
var _lap_furthest_idx: int = 0
var _passed_halfway: bool = false
var _next_sector: int = 1
var _best_time: float = -1.0
var _rain_particles: CPUParticles3D

var _mat_cp_active: StandardMaterial3D
var _mat_cp_upcoming: StandardMaterial3D
var _mat_cp_passed: StandardMaterial3D
var _mat_cp_pole: StandardMaterial3D

# Auto-correct off-track & missed-checkpoint timer (3s return window -> +2s penalty)
const OFF_TRACK_TRIGGER_DIST := 16.0
const OFF_TRACK_RETURN_DIST := 11.0
const OFF_TRACK_GRACE_SEC := 3.0
const OFF_TRACK_PENALTY_SEC := 2.0
var _off_track_active: bool = false
var _off_track_timer: float = 0.0
var _off_track_reason: String = "offtrack"
var _penalties_sec: float = 0.0


func _ready() -> void:
	GameState.reset_touch_inputs()
	_load_track()
	_setup_weather_and_lighting()
	_spawn_car()

	var t := GameState.get_selected_track()
	var c := GameState.get_selected_car()
	_total_laps = 5 if _is_free_roam else clampi(GameState.selected_laps, 1, 5)
	_lap_length_m = float(t.get("lap_length_m", 14000.0))

	var stage_key := "%s/%s/%s/%dparts" % [GameState.selected_location, GameState.selected_stage_slug, GameState.selected_season, _total_laps]
	_best_time = float(GameState.best_times.get(stage_key, -1.0))

	hud.configure_stage(
		"%s / %s" % [t.get("location", "finland"), t.get("stage_name", "noormarkku")],
		GameState.selected_season,
		c.get("name", "das hammer v2"),
		GameState.GROUP_LABELS.get(c.get("group", "group_b"), "group b"),
		_best_time,
		_is_free_roam,
		_total_laps
	)

	hud.resume_requested.connect(_toggle_pause)
	hud.restart_requested.connect(_restart_stage)
	hud.change_car_requested.connect(_go_to_car_select)
	hud.change_track_requested.connect(_go_to_stage_select)
	hud.quit_to_menu_requested.connect(_go_to_home)
	hud.reset_requested.connect(func():
		if _race_running and not _paused and not _finished:
			_reset_car_to_road()
	)
	hud.camera_requested.connect(func():
		if not _paused and not _finished:
			hud.show_toast("cam: " + camera.cycle_mode())
	)

	_car.telemetry_updated.connect(_on_car_telemetry)
	AudioEngine.start_race_audio()

	if _is_free_roam:
		_countdown = 0.0
		_race_running = true
		_car.input_enabled = true
		hud.set_countdown("", false)
	else:
		_car.input_enabled = false


func _exit_tree() -> void:
	GameState.reset_touch_inputs()
	AudioEngine.stop_race_audio()


func _load_track() -> void:
	var track_info := GameState.get_selected_track()
	_is_free_roam = bool(track_info.get("is_free_roam", false))
	_road_surface = "snow" if GameState.selected_season == "winter" else str(track_info.get("road_type", "gravel"))

	var glb_path := GameState.get_track_glb_path()
	_track_root = GameState.load_glb_scene(glb_path)
	_track_root.name = "TrackStage"
	add_child(_track_root)

	_waypoints = GameState.get_stage_waypoints(GameState.selected_location, GameState.selected_stage_slug)
	var n := _waypoints.size()
	var raw_gates := GameState.get_stage_part_gate_indices(GameState.selected_location, GameState.selected_stage_slug)
	if raw_gates.size() < 6 and n >= 6:
		raw_gates = [0, int(n * 0.2), int(n * 0.4), int(n * 0.6), int(n * 0.8), n - 1]
	var raw_cps := GameState.get_stage_checkpoints(GameState.selected_location, GameState.selected_stage_slug)

	_part_gate_indices.clear()
	_active_checkpoints.clear()
	var mapped_cps := []
	if GameState.reverse_direction and n > 1:
		_waypoints.reverse()
		for k in range(raw_gates.size() - 1, -1, -1):
			_part_gate_indices.append(n - 1 - clampi(raw_gates[k], 0, n - 1))
		for k in range(raw_cps.size() - 1, -1, -1):
			var c_dict: Dictionary = raw_cps[k]
			var orig_i := int(c_dict.get("idx", 0))
			var d_arr: Array = c_dict.get("dir", [1.0, 0.0])
			mapped_cps.append({
				"idx": n - 1 - orig_i,
				"pos": Vector3(float(c_dict["pos"][0]), float(c_dict["pos"][1]), float(c_dict["pos"][2])),
				"dir": Vector2(-float(d_arr[0]), -float(d_arr[1])).normalized(),
				"half_w": float(c_dict.get("half_w", 5.2)),
				"left_pos": Vector3(float(c_dict["right_pos"][0]), float(c_dict["right_pos"][1]), float(c_dict["right_pos"][2])),
				"right_pos": Vector3(float(c_dict["left_pos"][0]), float(c_dict["left_pos"][1]), float(c_dict["left_pos"][2])),
			})
	else:
		_part_gate_indices = raw_gates.duplicate()
		for item in raw_cps:
			var c_dict: Dictionary = item
			var d_arr: Array = c_dict.get("dir", [1.0, 0.0])
			mapped_cps.append({
				"idx": int(c_dict.get("idx", 0)),
				"pos": Vector3(float(c_dict["pos"][0]), float(c_dict["pos"][1]), float(c_dict["pos"][2])),
				"dir": Vector2(float(d_arr[0]), float(d_arr[1])).normalized(),
				"half_w": float(c_dict.get("half_w", 5.2)),
				"left_pos": Vector3(float(c_dict["left_pos"][0]), float(c_dict["left_pos"][1]), float(c_dict["left_pos"][2])),
				"right_pos": Vector3(float(c_dict["right_pos"][0]), float(c_dict["right_pos"][1]), float(c_dict["right_pos"][2])),
			})

	var sel_parts := 5 if _is_free_roam else clampi(GameState.selected_laps, 1, maxi(1, _part_gate_indices.size() - 1))
	_active_end_idx = (n - 1) if (_part_gate_indices.is_empty() or _is_free_roam) else _part_gate_indices[sel_parts]
	for cp in mapped_cps:
		var ci := int(cp["idx"])
		if ci > 2 and ci <= _active_end_idx:
			_active_checkpoints.append(cp)

	_clear_paddock_trees(_track_root)
	_attach_colliders(_track_root)
	_spawn_checkpoint_flags()


func _spawn_checkpoint_flags() -> void:
	for entry in _cp_flag_nodes:
		for k in ["left", "right"]:
			if entry.has(k) and is_instance_valid(entry[k]):
				entry[k].queue_free()
	_cp_flag_nodes.clear()
	if _active_checkpoints.is_empty():
		return

	_mat_cp_active = StandardMaterial3D.new()
	_mat_cp_active.albedo_color = Color(0.98, 0.45, 0.12)
	_mat_cp_active.emission_enabled = true
	_mat_cp_active.emission = Color(0.96, 0.42, 0.08)
	_mat_cp_active.emission_energy_multiplier = 0.65

	_mat_cp_upcoming = StandardMaterial3D.new()
	_mat_cp_upcoming.albedo_color = Color(0.18, 0.72, 0.94)
	_mat_cp_upcoming.emission_enabled = true
	_mat_cp_upcoming.emission = Color(0.14, 0.56, 0.78)
	_mat_cp_upcoming.emission_energy_multiplier = 0.25

	_mat_cp_passed = StandardMaterial3D.new()
	_mat_cp_passed.albedo_color = Color(0.45, 0.48, 0.52, 0.65)
	_mat_cp_passed.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA

	_mat_cp_pole = StandardMaterial3D.new()
	_mat_cp_pole.albedo_color = Color(0.96, 0.95, 0.92)

	var pole_mesh := CylinderMesh.new()
	pole_mesh.top_radius = 0.08
	pole_mesh.bottom_radius = 0.09
	pole_mesh.height = 3.2
	pole_mesh.radial_segments = 6

	var flag_mesh := BoxMesh.new()
	flag_mesh.size = Vector3(1.15, 0.75, 0.08)

	var holder := Node3D.new()
	holder.name = "CheckpointFlags"
	add_child(holder)

	for i in range(_active_checkpoints.size()):
		var cp: Dictionary = _active_checkpoints[i]
		var dir2: Vector2 = cp["dir"]
		var yaw := atan2(dir2.x, dir2.y)
		var pair := {}
		for side_k in ["left", "right"]:
			var base_pos: Vector3 = cp[side_k + "_pos"]
			var root_f := Node3D.new()
			root_f.position = base_pos
			root_f.rotation.y = yaw
			holder.add_child(root_f)

			var pm := MeshInstance3D.new()
			pm.mesh = pole_mesh
			pm.position = Vector3(0.0, 1.55, 0.0)
			pm.material_override = _mat_cp_pole
			root_f.add_child(pm)

			var fm := MeshInstance3D.new()
			fm.mesh = flag_mesh
			var inward := 0.58 if side_k == "left" else -0.58
			fm.position = Vector3(inward, 2.75, 0.0)
			root_f.add_child(fm)
			pair[side_k] = root_f
			pair[side_k + "_flag"] = fm
		_cp_flag_nodes.append(pair)
	_refresh_checkpoint_visuals()


func _refresh_checkpoint_visuals() -> void:
	for i in range(_cp_flag_nodes.size()):
		var entry: Dictionary = _cp_flag_nodes[i]
		var mat: StandardMaterial3D = _mat_cp_passed if i < _next_cp_idx else (_mat_cp_active if i == _next_cp_idx else _mat_cp_upcoming)
		var sc := 1.28 if i == _next_cp_idx else 1.0
		for side_k in ["left", "right"]:
			var rf := entry.get(side_k) as Node3D
			var fm := entry.get(side_k + "_flag") as MeshInstance3D
			if rf:
				rf.scale = Vector3(sc, sc, sc)
			if fm:
				fm.material_override = mat


func _clear_paddock_trees(node: Node) -> void:
	if _waypoints.is_empty():
		return
	var p0 := _waypoints[0]
	for ch in node.get_children():
		if ch is Node3D and (ch.name.begins_with("Tree_") or ch.name.begins_with("BushT_")):
			var d := Vector2(ch.position.x - p0.x, ch.position.z - p0.z).length()
			if d < 14.5:
				ch.queue_free()
				continue
		_clear_paddock_trees(ch)


func _attach_colliders(node: Node) -> void:
	if node is MeshInstance3D and node.mesh != null:
		var mi := node as MeshInstance3D
		var n := mi.name
		var is_road := n.ends_with("_Road")
		var is_terrain := n.ends_with("_Terrain") or n.ends_with("_Verge")

		if is_road or is_terrain:
			var body := StaticBody3D.new()
			body.collision_layer = 1
			body.set_meta("surface", _road_surface if is_road else "offroad")
			var col := CollisionShape3D.new()
			col.shape = mi.mesh.create_trimesh_shape()
			body.add_child(col)
			mi.add_child(body)
		elif "Guardrail" in n:
			var body := StaticBody3D.new()
			body.collision_layer = 1
			body.set_meta("surface", "offroad")
			var pmat := PhysicsMaterial.new()
			pmat.friction = 0.0
			pmat.bounce = 0.0
			body.physics_material_override = pmat
			var col := CollisionShape3D.new()
			col.shape = mi.mesh.create_trimesh_shape()
			body.add_child(col)
			mi.add_child(body)
		elif n.begins_with("RoadBush_") or n.begins_with("BushT_") or n.begins_with("Wildflower_") or n.begins_with("Flag_") or n.ends_with("_Water") or n.begins_with("ArchTop") or n.begins_with("ArchTrim") or n.begins_with("TP_Top"):
			# Soft bushes, wildflowers, flags, water, and overhead arch beams are pass-through
			pass
		elif n.begins_with("Barrier_") or n.begins_with("Fence_") or n.begins_with("CP_") or n.begins_with("Hinkelstein_") or n.begins_with("Lantern_") or n.begins_with("StoneWall_"):
			# Soft breakaway props: freeze until car touches Area3D, then fly aside cleanly with zero rigid impact spike on the car!
			var aabb: AABB = mi.mesh.get_aabb()
			var sz: Vector3 = aabb.size
			if sz.length() > 0.05:
				var parent_n := mi.get_parent()
				var rb := RigidBody3D.new()
				rb.name = n + "_Knock"
				rb.mass = 0.015
				rb.linear_damp = 0.8
				rb.angular_damp = 1.0
				rb.collision_layer = 2
				rb.collision_mask = 1
				rb.freeze = true
				var pmat_k := PhysicsMaterial.new()
				pmat_k.friction = 0.1
				pmat_k.bounce = 0.25
				rb.physics_material_override = pmat_k
				rb.transform = mi.transform

				var col := CollisionShape3D.new()
				var box := BoxShape3D.new()
				box.size = Vector3(maxf(sz.x, 0.30), maxf(sz.y, 0.50), maxf(sz.z, 0.30))
				col.shape = box
				col.position = aabb.get_center()
				rb.add_child(col)

				var area := Area3D.new()
				area.collision_layer = 0
				area.collision_mask = 1
				var acol := CollisionShape3D.new()
				var abox := BoxShape3D.new()
				abox.size = box.size + Vector3(0.18, 0.18, 0.18)
				acol.shape = abox
				acol.position = aabb.get_center()
				area.add_child(acol)
				var is_heavy := n.begins_with("Hinkelstein_") or n.begins_with("StoneWall_")
				area.body_entered.connect(_on_knock_prop_hit.bind(rb, area, is_heavy))
				rb.add_child(area)

				parent_n.add_child(rb)
				if n.begins_with("CP_") and parent_n.name.begins_with("Chevron_"):
					# Reparent whole chevron sign (post + boards) so the sign knocks down together
					for sib in parent_n.get_children():
						if sib is MeshInstance3D:
							sib.transform = rb.transform.affine_inverse() * (sib as Node3D).transform
							sib.reparent(rb, false)
				else:
					mi.transform = Transform3D.IDENTITY
					mi.reparent(rb, false)
				return
		elif n.begins_with("Tree_"):
			# Hard solid trunk collider (trees are hard obstacles, placed further from road)
			var body := StaticBody3D.new()
			body.collision_layer = 1
			body.set_meta("surface", "offroad")
			var pmat := PhysicsMaterial.new()
			pmat.friction = 0.06
			pmat.bounce = 0.08
			body.physics_material_override = pmat
			var col := CollisionShape3D.new()
			var cyl := CylinderShape3D.new()
			cyl.radius = 0.45
			cyl.height = 5.0
			col.shape = cyl
			col.position = Vector3(0.0, 2.5, 0.0)
			body.add_child(col)
			mi.add_child(body)
		elif n.begins_with("Rock_"):
			# Hard solid rock collider
			var aabb_r: AABB = mi.mesh.get_aabb()
			var sz_r: Vector3 = aabb_r.size
			if sz_r.length() > 0.05:
				var body := StaticBody3D.new()
				body.collision_layer = 1
				body.set_meta("surface", "offroad")
				var pmat := PhysicsMaterial.new()
				pmat.friction = 0.04
				pmat.bounce = 0.08
				body.physics_material_override = pmat
				var col := CollisionShape3D.new()
				var box := BoxShape3D.new()
				box.size = Vector3(maxf(sz_r.x, 0.5), maxf(sz_r.y, 0.6), maxf(sz_r.z, 0.5))
				col.shape = box
				col.position = aabb_r.get_center()
				body.add_child(col)
				mi.add_child(body)
		elif not n.begins_with("CB_") and not n.begins_with("CS_") and not n.begins_with("StartCrowd") and not n.begins_with("CornerCrowd"):
			# Smooth glancing solid colliders for stone walls, cabins, tents, and arch posts
			var aabb: AABB = mi.mesh.get_aabb()
			var sz: Vector3 = aabb.size
			if sz.length() > 0.05:
				var body := StaticBody3D.new()
				body.collision_layer = 1
				body.set_meta("surface", "offroad")
				var pmat := PhysicsMaterial.new()
				pmat.friction = 0.0
				pmat.bounce = 0.0
				body.physics_material_override = pmat
				var col := CollisionShape3D.new()
				var box := BoxShape3D.new()
				box.size = Vector3(maxf(sz.x, 0.40), maxf(sz.y, 0.60), maxf(sz.z, 0.40))
				col.shape = box
				col.position = aabb.get_center()
				body.add_child(col)
				mi.add_child(body)

	# Iterate over snapshot of children because reparent mutates tree
	var children := node.get_children()
	for ch in children:
		_attach_colliders(ch)


func _on_knock_prop_hit(body: Node, rb: RigidBody3D, area: Area3D, heavy: bool) -> void:
	if not (body is RallyCar):
		return
	area.set_deferred("monitoring", false)
	var car := body as RallyCar
	var push := car.linear_velocity * 1.15 + Vector3(0.0, 4.0, 0.0)
	if push.length() < 5.5:
		push = (-car.global_transform.basis.z * 6.5) + Vector3(0.0, 3.5, 0.0)
	var spin := Vector3(randf_range(-4.5, 4.5), randf_range(-6.0, 6.0), randf_range(-4.5, 4.5))
	car.linear_velocity *= (0.91 if heavy else 0.96)
	_launch_knock_prop.call_deferred(rb, push, spin)


func _launch_knock_prop(rb: RigidBody3D, vel: Vector3, ang_vel: Vector3) -> void:
	if not is_instance_valid(rb):
		return
	rb.freeze = false
	rb.linear_velocity = vel
	rb.angular_velocity = ang_vel


func _spawn_car() -> void:
	var start_pos := Vector3(0, 2.5, 0)
	var start_yaw := 0.0
	if _waypoints.size() >= 4:
		start_pos = _waypoints[1]
		var next_pos := _waypoints[3]
		var fwd := next_pos - start_pos
		fwd.y = 0.0
		if fwd.length() > 0.01:
			fwd = fwd.normalized()
			start_yaw = atan2(-fwd.x, -fwd.z)

	var dust_col := Color(0.84, 0.72, 0.52)
	if GameState.selected_season == "winter" or GameState.selected_location == "norway":
		dust_col = Color(0.92, 0.95, 0.98)
	elif GameState.selected_location in ["kenya", "australia"]:
		dust_col = Color(0.78, 0.42, 0.24)
	elif _road_surface == "tarmac":
		dust_col = Color(0.88, 0.89, 0.92)

	var swatch: Color = GameState.LIVERY_SWATCHES[clampi(GameState.selected_livery_idx, 0, GameState.LIVERY_SWATCHES.size() - 1)]["color"]
	var night_mode := GameState.selected_weather in ["night", "fog"]

	_car = RallyCar.new()
	_car.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(_car)
	_car.setup_car(GameState.get_selected_car(), dust_col, night_mode, swatch)
	_car.reset_to_pose(start_pos, start_yaw)

	camera.target_car = _car
	camera.snap_to_car()


func _setup_weather_and_lighting() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 120.0
	env.fog_depth_end = 820.0

	var weather := GameState.selected_weather
	var season := GameState.selected_season

	var sky_col := Color(0.74, 0.83, 0.91)
	var sun_col := Color(1.0, 0.88, 0.72)
	var sun_energy := 1.45
	var sun_pitch := -42.0

	if season == "autumn":
		sky_col = Color(0.90, 0.80, 0.70)
		sun_col = Color(1.0, 0.78, 0.50)
	elif season == "winter":
		sky_col = Color(0.78, 0.86, 0.94)
		sun_col = Color(0.92, 0.95, 1.0)

	match weather:
		"morning":
			sun_energy = 1.35
			sun_pitch = -34.0
		"sunset":
			sky_col = Color(0.92, 0.74, 0.62)
			sun_col = Color(1.0, 0.70, 0.40)
			sun_energy = 1.65
			sun_pitch = -24.0
		"fog":
			sky_col = Color(0.78, 0.82, 0.86)
			sun_energy = 0.85
			env.fog_depth_begin = 32.0
			env.fog_depth_end = 190.0
		"rain":
			sky_col = Color(0.46, 0.53, 0.62)
			sun_col = Color(0.78, 0.84, 0.92)
			sun_energy = 0.75
			env.fog_depth_begin = 48.0
			env.fog_depth_end = 260.0
			_spawn_rain()
		"night":
			sky_col = Color(0.08, 0.11, 0.18)
			sun_col = Color(0.48, 0.58, 0.82)
			sun_energy = 0.35
			env.fog_depth_begin = 34.0
			env.fog_depth_end = 210.0

	env.background_color = sky_col
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = sky_col
	env.ambient_light_energy = 0.45 if weather != "night" else 0.18
	env.fog_light_color = sky_col
	world_env.environment = env

	sun_light.light_color = sun_col
	sun_light.light_energy = sun_energy
	sun_light.rotation_degrees = Vector3(sun_pitch, -42.0, 0.0)


func _spawn_rain() -> void:
	_rain_particles = CPUParticles3D.new()
	_rain_particles.process_mode = Node.PROCESS_MODE_PAUSABLE
	_rain_particles.amount = 260
	_rain_particles.lifetime = 0.9
	_rain_particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_rain_particles.emission_box_extents = Vector3(26.0, 1.0, 26.0)
	_rain_particles.direction = Vector3(-0.15, -1.0, 0.0)
	_rain_particles.spread = 4.0
	_rain_particles.initial_velocity_min = 24.0
	_rain_particles.initial_velocity_max = 30.0
	var box := BoxMesh.new()
	box.size = Vector3(0.03, 0.75, 0.03)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.78, 0.86, 0.96, 0.55)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	box.material = mat
	_rain_particles.mesh = box
	add_child(_rain_particles)


func _process(delta: float) -> void:
	if _rain_particles and _car:
		_rain_particles.global_position = _car.global_position + Vector3(0, 18.0, 0)

	if not _finished and (Input.is_action_just_pressed("pause") or (_paused and Input.is_action_just_pressed("ui_cancel"))):
		_toggle_pause()

	if _paused or _finished:
		return

	if Input.is_action_just_pressed("camera_toggle"):
		hud.show_toast("cam: " + camera.cycle_mode())

	if Input.is_action_just_pressed("photo_mode"):
		var pm := camera.toggle_photo_mode()
		_car.input_enabled = not pm and _race_running
		hud.set_photo_mode(pm)

	if Input.is_action_just_pressed("reset_car") and _race_running:
		_reset_car_to_road()

	if not _race_running:
		_countdown -= delta
		if _countdown > 2.2:
			hud.set_countdown("3", true)
		elif _countdown > 1.2:
			hud.set_countdown("2", true)
		elif _countdown > 0.2:
			hud.set_countdown("1", true)
		elif _countdown > -0.6:
			hud.set_countdown("GO!", true)
			_car.input_enabled = true
			if _countdown <= 0.0:
				_race_running = true
		else:
			_race_running = true
			_car.input_enabled = true
			hud.set_countdown("", false)
		return

	if _countdown > -0.7:
		_countdown -= delta
		if _countdown <= -0.7:
			hud.set_countdown("", false)

	_elapsed += delta
	_lap_elapsed += delta
	_update_circuit_progress()
	_update_off_track_autocorrect(delta)


func _find_nearest_point_on_track(car_pos: Vector3) -> Dictionary:
	## Fast 2-pass exact projection across the open stage spline (coarse stride-3 + clamped fine window).
	var n := _waypoints.size()
	if n < 2:
		return {"point": car_pos, "dir": Vector3(0, 0, -1), "dist": 0.0, "idx": 0}
	var best_coarse_d2 := 1e18
	var best_coarse_i := 0
	for i in range(0, n, 3):
		var wp := _waypoints[i]
		var cdx := car_pos.x - wp.x
		var cdz := car_pos.z - wp.z
		var cd2 := cdx * cdx + cdz * cdz
		if cd2 < best_coarse_d2:
			best_coarse_d2 = cd2
			best_coarse_i = i

	var best_d2 := 1e18
	var best_pt := car_pos
	var best_dir := Vector3(0, 0, -1)
	var best_seg_idx := 0
	var lo_i := maxi(0, best_coarse_i - 6)
	var hi_i := mini(n - 2, best_coarse_i + 7)
	for i in range(lo_i, hi_i + 1):
		var a := _waypoints[i]
		var b := _waypoints[i + 1]
		var ab := b - a
		var ab_xz_len2 := ab.x * ab.x + ab.z * ab.z
		var t := 0.0
		if ab_xz_len2 > 1e-6:
			t = clampf(((car_pos.x - a.x) * ab.x + (car_pos.z - a.z) * ab.z) / ab_xz_len2, 0.0, 1.0)
		var proj := a.lerp(b, t)
		var dx := car_pos.x - proj.x
		var dz := car_pos.z - proj.z
		var d2 := dx * dx + dz * dz
		if d2 < best_d2:
			best_d2 = d2
			best_pt = proj
			best_dir = Vector3(ab.x, 0.0, ab.z)
			best_seg_idx = i
	if best_dir.length() > 0.01:
		best_dir = best_dir.normalized()
	else:
		best_dir = Vector3(0, 0, -1)
	return {"point": best_pt, "dir": best_dir, "dist": sqrt(best_d2), "idx": best_seg_idx}


func _update_off_track_autocorrect(delta: float) -> void:
	if _waypoints.size() < 4 or not _car:
		return
	var n := _waypoints.size()
	var info := _find_nearest_point_on_track(_car.global_position)
	var dist: float = float(info["dist"])
	var info_idx: int = int(info["idx"])

	var missed_cp := false
	var cp_just_cleared := false
	if _next_cp_idx < _active_checkpoints.size():
		var cp: Dictionary = _active_checkpoints[_next_cp_idx]
		var cp_pos: Vector3 = cp["pos"]
		var cp_dir: Vector2 = cp["dir"]
		var right_2d := Vector2(-cp_dir.y, cp_dir.x)
		var rel := Vector2(_car.global_position.x - cp_pos.x, _car.global_position.z - cp_pos.z)
		var fwd_d := rel.dot(cp_dir)
		var lat_d := absf(rel.dot(right_2d))
		var cp_idx := int(cp["idx"])
		var half_gate := float(cp.get("half_w", 5.2))

		if fwd_d >= -3.5 and fwd_d <= 18.0 and lat_d <= half_gate:
			_next_cp_idx += 1
			cp_just_cleared = true
			_refresh_checkpoint_visuals()
			if _next_cp_idx == _active_checkpoints.size() and not _is_free_roam:
				_finish_race()
				return
		else:
			if (_closest_idx > cp_idx + 3) or (info_idx > cp_idx + 4 and dist < 24.0) or (fwd_d > 14.0 and lat_d > half_gate):
				missed_cp = true

	var far_off_track := dist > OFF_TRACK_TRIGGER_DIST
	if cp_just_cleared and _off_track_active and _off_track_reason == "missed" and not far_off_track:
		_off_track_active = false
		_off_track_timer = 0.0
		hud.hide_off_track_warning()

	if not _off_track_active:
		if missed_cp or far_off_track:
			_off_track_active = true
			_off_track_timer = OFF_TRACK_GRACE_SEC
			_off_track_reason = "missed" if missed_cp else "offtrack"
			var reason_str := "missed checkpoint — go through gate" if missed_cp else "off track — return to road"
			hud.show_off_track_warning(_off_track_timer, reason_str)
	else:
		if missed_cp:
			_off_track_reason = "missed"
		var resolved := (not missed_cp) and (dist <= OFF_TRACK_RETURN_DIST) and (_off_track_reason != "missed" or cp_just_cleared)
		if resolved:
			_off_track_active = false
			_off_track_timer = 0.0
			hud.hide_off_track_warning()
			return

		_off_track_timer -= delta
		if _off_track_timer > 0.0:
			var reason_str := "missed checkpoint — go through gate" if _off_track_reason == "missed" else "off track — return to road"
			hud.show_off_track_warning(_off_track_timer, reason_str)
		else:
			_off_track_active = false
			_off_track_timer = 0.0
			hud.hide_off_track_warning()

			if _off_track_reason == "missed" and _next_cp_idx < _active_checkpoints.size():
				var cp_reset: Dictionary = _active_checkpoints[_next_cp_idx]
				var cp_idx := int(cp_reset["idx"])
				var behind_i := clampi(cp_idx - 2, 0, n - 2)
				var pt := _waypoints[behind_i]
				var fwd_v := _waypoints[mini(n - 1, behind_i + 2)] - pt
				fwd_v.y = 0.0
				var fwd := fwd_v.normalized() if fwd_v.length() > 0.01 else Vector3(0, 0, -1)
				_car.reset_to_pose(pt, atan2(-fwd.x, -fwd.z))
				_closest_idx = behind_i
				camera.snap_to_car()
				_elapsed += OFF_TRACK_PENALTY_SEC
				_lap_elapsed += OFF_TRACK_PENALTY_SEC
				_penalties_sec += OFF_TRACK_PENALTY_SEC
				hud.show_toast("reset behind missed checkpoint  (+2.0s penalty)")
			else:
				var pt: Vector3 = info["point"]
				var fwd: Vector3 = info["dir"]
				_car.reset_to_pose(pt, atan2(-fwd.x, -fwd.z))
				_closest_idx = info_idx
				camera.snap_to_car()
				_elapsed += OFF_TRACK_PENALTY_SEC
				_lap_elapsed += OFF_TRACK_PENALTY_SEC
				_penalties_sec += OFF_TRACK_PENALTY_SEC
				hud.show_toast("auto-corrected to track  (+2.0s penalty)")


func _update_circuit_progress() -> void:
	var n := _waypoints.size()
	if n < 8 or not _car:
		return

	# Open point-to-point nearest waypoint progression (no Start-to-Finish wrap!)
	var car_p := _car.global_position
	var best_i := _closest_idx
	var best_d2 := 1e18
	var lo_w := maxi(0, _closest_idx - 10)
	var hi_w := mini(n - 1, _closest_idx + 18)
	for idx in range(lo_w, hi_w + 1):
		var d2 := car_p.distance_squared_to(_waypoints[idx])
		if d2 < best_d2:
			best_d2 = d2
			best_i = idx

	_closest_idx = best_i
	var denom := maxi(1, _active_end_idx)
	var pct := clampf(float(_closest_idx) / float(denom), 0.0, 1.0)

	# Advance Stage Part splits when driving through intermediate Part Gates (Gate 1..4)
	if _current_lap < _total_laps and _current_lap < _part_gate_indices.size():
		var gate_idx := _part_gate_indices[_current_lap]
		if _closest_idx >= gate_idx - 1:
			if _best_lap < 0.0 or _lap_elapsed < _best_lap:
				_best_lap = _lap_elapsed
			hud.show_toast("part %d / %d gate — %s" % [_current_lap, _total_laps, GameState.format_time(_lap_elapsed)])
			_current_lap += 1
			_lap_elapsed = 0.0

	if not _is_free_roam and _closest_idx >= _active_end_idx - 1 and _next_cp_idx >= maxi(0, _active_checkpoints.size() - 1):
		if _best_lap < 0.0 or _lap_elapsed < _best_lap:
			_best_lap = _lap_elapsed
		_finish_race()
		return

	hud.update_progress(_elapsed, _lap_elapsed, pct, _current_lap, _current_lap, _total_laps, _best_lap)


func _finish_race() -> void:
	_finished = true
	_car.input_enabled = false
	AudioEngine.stop_race_audio()

	var total_km := GameState.get_selected_stage_distance_km(GameState.get_selected_track())
	var stage_key := "%s/%s/%s/%dparts" % [GameState.selected_location, GameState.selected_stage_slug, GameState.selected_season, _total_laps]
	var unlocked := GameState.record_stage_finish(stage_key, _elapsed, total_km)
	var best := float(GameState.best_times.get(stage_key, _elapsed))
	hud.show_finish(_elapsed, best, _best_lap, unlocked)


func _reset_car_to_road() -> void:
	if _waypoints.size() < 2 or not _car:
		return
	var info := _find_nearest_point_on_track(_car.global_position)
	var p: Vector3 = info["point"]
	var fwd: Vector3 = info["dir"]
	var yaw := atan2(-fwd.x, -fwd.z)
	_car.reset_to_pose(p, yaw)
	_closest_idx = int(info["idx"])
	_off_track_active = false
	_off_track_timer = 0.0
	hud.hide_off_track_warning()


func _on_car_telemetry(spd: float, rpm: float, gear: int, _slip: float, surf: String) -> void:
	hud.update_telemetry(spd, rpm, gear, surf)


func _toggle_pause() -> void:
	_paused = not _paused
	GameState.reset_touch_inputs()
	get_tree().paused = _paused
	hud.set_paused(_paused)


func _restart_stage() -> void:
	get_tree().paused = false
	get_tree().reload_current_scene()


func _go_to_car_select() -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file("res://src/ui/CarSelect.tscn")


func _go_to_stage_select() -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file("res://src/ui/StageSelect.tscn")


func _go_to_home() -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file("res://src/ui/HomeScreen.tscn")
