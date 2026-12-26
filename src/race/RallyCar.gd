class_name RallyCar
extends RigidBody3D
## 4-wheel raycast suspension + Scandinavian-flick drift physics for art of rally vehicles.

signal telemetry_updated(speed_kmh: float, rpm_norm: float, gear: int, slip: float, surface: String)

var car_spec: Dictionary = {}
var car_stats: Dictionary = {}

var _visual_root: Node3D
var _wheel_nodes: Array[Node3D] = []
var _wheel_rays: Array[RayCast3D] = []
var _wheel_rest_pos: Array[Vector3] = []
var _wheel_is_front: Array[bool] = []
var _wheel_spin: float = 0.0
var _steer_visual: float = 0.0

var _dust_left: CPUParticles3D
var _dust_right: CPUParticles3D
var _headlights: Array[SpotLight3D] = []

# Runtime driving state
var speed_kmh: float = 0.0
var rpm_norm: float = 0.18
var current_gear: int = 1 # 0 = R, 1..5 = forward
var current_slip: float = 0.0
var current_surface: String = "road"
var grounded_wheels: int = 0
var input_enabled: bool = true

var _prev_compression: Array[float] = [0.0, 0.0, 0.0, 0.0]
var _current_steer: float = 0.0
var _chassis_tilt_x: float = 0.0
var _chassis_tilt_z: float = 0.0

# Physics tuning
const SUSPENSION_REST := 0.42
const SUSPENSION_TRAVEL := 0.30
const SPRING_K := 36.0
const DAMPER_K := 5.6
const GEAR_RATIOS := [3.4, 3.0, 2.05, 1.48, 1.12, 0.88]


func setup_car(spec: Dictionary, dust_color: Color, night_lights: bool, livery_color: Color) -> void:
	car_spec = spec
	car_stats = GameState.get_car_stats(spec)
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON

	mass = 1.0
	collision_layer = 1
	collision_mask = 1
	gravity_scale = 1.35
	linear_damp = 0.08
	angular_damp = 2.6
	can_sleep = false
	continuous_cd = true
	var pmat := PhysicsMaterial.new()
	pmat.friction = 0.02
	pmat.bounce = 0.03
	physics_material_override = pmat
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3(0.0, -0.34, 0.0)

	# Collider box sized cleanly above max suspension bump so landings don't slam rigid hull
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.56, 0.76, 3.45)
	col.shape = box
	col.position = Vector3(0.0, 0.69, 0.0)
	add_child(col)

	# Load the Blender-exported GLB model
	_visual_root = GameState.load_glb_scene("res://" + str(spec.get("glb", "")))
	_visual_root.name = "VisualRoot"
	add_child(_visual_root)

	if livery_color.a > 0.05:
		_apply_livery_tint(_visual_root, livery_color)

	_discover_wheels()
	_setup_suspension_rays()
	_setup_dust_particles(dust_color)
	_setup_headlights(night_lights)


func _apply_livery_tint(node: Node, tint: Color) -> void:
	for child in node.get_children():
		if child is MeshInstance3D:
			var n_low := child.name.to_lower()
			if "body" in n_low or "roof" in n_low or "flare" in n_low or "wing" in n_low or "cab" in n_low:
				for s in range(child.get_surface_override_material_count()):
					var orig: Material = child.get_active_material(s)
					if orig is StandardMaterial3D:
						var dup := orig.duplicate() as StandardMaterial3D
						dup.albedo_color = tint
						child.set_surface_override_material(s, dup)
		_apply_livery_tint(child, tint)


func _discover_wheels() -> void:
	_wheel_nodes.clear()
	_wheel_rest_pos.clear()
	_wheel_is_front.clear()

	var found: Array[Node3D] = []
	_collect_wheel_nodes(_visual_root, found)

	# Sort into front-left, front-right, rear-left, rear-right (or fallback positions)
	if found.size() >= 3:
		for w in found:
			if _wheel_nodes.size() >= 4:
				break
			_wheel_nodes.append(w)
			_wheel_rest_pos.append(w.position)
			_wheel_is_front.append(w.position.z < 0.0) # In Godot, -Z is forward
	else:
		# Fallback virtual wheels if model has none
		var defaults := [
			Vector3(-0.82, 0.30, -1.15),
			Vector3(0.82, 0.30, -1.15),
			Vector3(-0.82, 0.30, 1.15),
			Vector3(0.82, 0.30, 1.15),
		]
		for i in range(4):
			var dummy := Node3D.new()
			dummy.position = defaults[i]
			_visual_root.add_child(dummy)
			_wheel_nodes.append(dummy)
			_wheel_rest_pos.append(defaults[i])
			_wheel_is_front.append(i < 2)


func _collect_wheel_nodes(node: Node, out: Array[Node3D]) -> void:
	if node is Node3D and node.name.begins_with("Wheel_"):
		out.append(node)
	for c in node.get_children():
		_collect_wheel_nodes(c, out)


func _setup_suspension_rays() -> void:
	_wheel_rays.clear()
	_prev_compression.clear()
	for i in range(_wheel_nodes.size()):
		var rp := _wheel_rest_pos[i]
		var ray := RayCast3D.new()
		ray.position = Vector3(rp.x, rp.y + 0.35, rp.z)
		ray.target_position = Vector3(0.0, -(SUSPENSION_REST + SUSPENSION_TRAVEL), 0.0)
		ray.enabled = true
		ray.collision_mask = 1
		add_child(ray)
		_wheel_rays.append(ray)
		_prev_compression.append(0.0)


func _setup_dust_particles(dust_color: Color) -> void:
	for idx in range(2):
		var p := CPUParticles3D.new()
		p.amount = 18
		p.lifetime = 0.45
		p.explosiveness = 0.0
		p.emitting = false
		p.local_coords = false
		p.position = Vector3(-0.72 if idx == 0 else 0.72, 0.14, 1.85)

		var sphere := SphereMesh.new()
		sphere.radius = 0.16
		sphere.height = 0.32
		sphere.radial_segments = 6
		sphere.rings = 4
		var mat := StandardMaterial3D.new()
		mat.albedo_color = dust_color
		mat.roughness = 0.95
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.albedo_color.a = 0.45
		sphere.material = mat
		p.mesh = sphere

		p.direction = Vector3(0, 0.4, 1.0)
		p.spread = 24.0
		p.initial_velocity_min = 1.4
		p.initial_velocity_max = 3.0
		p.gravity = Vector3(0, 0.8, 0)
		p.scale_amount_min = 0.5
		p.scale_amount_max = 1.2
		add_child(p)
		if idx == 0:
			_dust_left = p
		else:
			_dust_right = p


func _setup_headlights(enabled: bool) -> void:
	_headlights.clear()
	for sx in [-0.58, 0.58]:
		var sp := SpotLight3D.new()
		sp.position = Vector3(sx, 0.62, -1.85)
		sp.light_energy = 7.5 if enabled else 0.0
		sp.light_color = Color(1.0, 0.95, 0.80)
		sp.spot_range = 42.0
		sp.spot_angle = 36.0
		sp.shadow_enabled = false
		add_child(sp)
		_headlights.append(sp)


func _physics_process(delta: float) -> void:
	if _wheel_rays.is_empty():
		return

	var throttle_in := 0.0
	var brake_in := 0.0
	var steer_in := 0.0
	var handbrake := false
	if input_enabled:
		throttle_in = clampf(maxf(Input.get_action_strength("throttle"), GameState.touch_throttle), 0.0, 1.0)
		brake_in = clampf(maxf(Input.get_action_strength("brake"), GameState.touch_brake), 0.0, 1.0)
		steer_in = clampf(Input.get_axis("steer_right", "steer_left") + GameState.touch_steer, -1.0, 1.0)
		handbrake = Input.is_action_pressed("handbrake") or GameState.touch_handbrake

	var curved_steer := signf(steer_in) * pow(absf(steer_in), 1.12)
	var steer_rate := 3.5 if absf(steer_in) > 0.05 else 4.8
	_current_steer = move_toward(_current_steer, curved_steer * 0.50, delta * steer_rate)

	var fwd_dir := -global_transform.basis.z
	var right_dir := global_transform.basis.x
	var up_dir := global_transform.basis.y
	var fwd_speed := linear_velocity.dot(fwd_dir)
	var lat_speed := linear_velocity.dot(right_dir)
	speed_kmh = linear_velocity.length() * 3.6

	# Automatic / Manual shifting
	if GameState.automatic_gearbox:
		if brake_in > 0.2 and fwd_speed < 1.5:
			current_gear = 0
		elif current_gear == 0 and throttle_in > 0.1 and fwd_speed > -1.0:
			current_gear = 1
		elif current_gear > 0:
			var upshift_kmh := current_gear * 32.0
			var downshift_kmh := (current_gear - 1) * 24.0
			if speed_kmh > upshift_kmh and current_gear < 5:
				current_gear += 1
			elif speed_kmh < downshift_kmh and current_gear > 1:
				current_gear -= 1
	else:
		if Input.is_action_just_pressed("shift_up") and current_gear < 5:
			current_gear += 1
		elif Input.is_action_just_pressed("shift_down") and current_gear > 0:
			current_gear -= 1

	var max_spd_ms: float = float(car_stats.get("max_speed", 180.0)) / 3.6
	var accel_pow: float = float(car_stats.get("accel", 24.0))
	var base_grip: float = float(car_stats.get("grip", 0.85))
	var is_awd: bool = (car_stats.get("drive", "rwd") != "rwd")

	# Suspension + tire forces per wheel
	grounded_wheels = 0
	var surface_name := "offroad"
	var normal_sum := Vector3.ZERO
	var n_wheels := _wheel_rays.size()
	for i in range(n_wheels):
		var ray := _wheel_rays[i]
		var wnode := _wheel_nodes[i]
		var rest := _wheel_rest_pos[i]
		ray.force_raycast_update()

		if ray.is_colliding():
			grounded_wheels += 1
			normal_sum += ray.get_collision_normal()
			var hit_pt := ray.get_collision_point()
			var dist := ray.global_position.distance_to(hit_pt)
			var compression := clampf((SUSPENSION_REST + SUSPENSION_TRAVEL - dist) / SUSPENSION_TRAVEL, 0.0, 1.3)
			var comp_vel := (compression - _prev_compression[i]) / maxf(delta, 0.001)
			_prev_compression[i] = compression

			var spring_f := maxf(0.0, compression * SPRING_K + comp_vel * DAMPER_K) * (0.25 if n_wheels == 4 else (1.0 / float(n_wheels)))
			var offset := ray.global_position - global_position
			apply_force(up_dir * spring_f, offset)

			# Animate wheel vertical suspension compression
			wnode.position.y = lerpf(wnode.position.y, rest.y + (compression - 0.35) * 0.14, delta * 18.0)

			var collider := ray.get_collider()
			if collider and collider.has_meta("surface"):
				surface_name = str(collider.get_meta("surface"))
		else:
			_prev_compression[i] = 0.0
			wnode.position.y = lerpf(wnode.position.y, rest.y - 0.08, delta * 10.0)

		# Visual wheel steer & spin
		if _wheel_is_front[i]:
			wnode.rotation.y = _current_steer
		wnode.rotation.x -= fwd_speed * delta * 3.1

	current_surface = surface_name

	# Surface grip & drag multipliers (real rally feel!)
	var surf_grip := 1.0
	var surf_drag := 0.0
	match surface_name:
		"tarmac":
			surf_grip = 1.15
			surf_drag = 0.02
		"gravel", "dirt_dry", "red_dirt":
			surf_grip = 0.86
			surf_drag = 0.06
		"mud":
			surf_grip = 0.72
			surf_drag = 0.14
		"snow":
			surf_grip = 0.64
			surf_drag = 0.08
		_:
			# Off-road grass/terrain
			surf_grip = 0.68
			surf_drag = 0.22

	if grounded_wheels > 0:
		var drive_force := 0.0
		if current_gear == 0:
			if brake_in > 0.05:
				drive_force = -accel_pow * 0.65 * brake_in
			elif throttle_in > 0.05:
				drive_force = accel_pow * 0.6 * throttle_in
		else:
			if throttle_in > 0.05 and absf(fwd_speed) < max_spd_ms:
				var ratio: float = GEAR_RATIOS[clampi(current_gear, 1, 5)]
				var speed_factor := clampf(1.15 - (absf(fwd_speed) / max_spd_ms) * 0.65, 0.25, 1.15)
				drive_force = accel_pow * throttle_in * speed_factor * (0.85 + ratio * 0.12)
			if brake_in > 0.05:
				if fwd_speed > 1.2:
					drive_force -= accel_pow * 1.45 * brake_in
				else:
					drive_force -= accel_pow * 0.55 * brake_in
			if handbrake and absf(fwd_speed) > 1.2:
				drive_force -= signf(fwd_speed) * accel_pow * 0.50

		apply_central_force(fwd_dir * drive_force)

		# Rolling resistance & aerodynamic drag
		apply_central_force(-linear_velocity * (0.28 + surf_drag * 1.6))

		# Steering yaw torque (speed-sensitive + handbrake Scandinavian-flick snap!)
		var speed_steer_curve := clampf(absf(fwd_speed) / 6.5, 0.0, 1.0) * clampf(1.12 - absf(fwd_speed) / 65.0, 0.48, 0.98)
		var dir_sign := 1.0 if fwd_speed >= -0.5 else -1.0
		var hb_yaw_boost := 1.65 if handbrake else 1.0
		var yaw_torque := _current_steer * 12.6 * speed_steer_curve * dir_sign * hb_yaw_boost
		apply_torque(up_dir * yaw_torque)

		# Lateral tire grip (lower during handbrake or RWD throttle slide!)
		var grip_mult := base_grip * surf_grip
		if handbrake:
			grip_mult *= 0.32
		elif not is_awd and throttle_in > 0.6 and absf(lat_speed) > 2.0:
			grip_mult *= 0.74
		if GameState.tc_enabled:
			grip_mult *= 1.12

		var lateral_correction := -right_dir * lat_speed * grip_mult * 7.4
		apply_central_force(lateral_correction)

		# Prevent idle downhill sideways/forward creep when nearly stopped off throttle
		if speed_kmh < 2.5 and throttle_in < 0.05 and brake_in < 0.05:
			apply_central_force(-linear_velocity * 3.5)

		# Align car smoothly to ground slope normal so all 4 wheels stay planted on hills & cambers
		var target_up := Vector3.UP
		if normal_sum.length_squared() > 0.01:
			target_up = (normal_sum / float(grounded_wheels)).normalized().lerp(Vector3.UP, 0.22).normalized()
		var local_rot := global_transform.basis
		var tilt_axis := local_rot.y.cross(target_up)
		apply_torque(tilt_axis * 16.0)
	else:
		# Mid-air stabilization over Finland jump crests!
		var tilt_axis := global_transform.basis.y.cross(Vector3.UP)
		apply_torque(tilt_axis * 8.0)

	# Clamp pitch/roll angular velocity spikes from hard impacts so car doesn't flip wildly
	angular_velocity.x = clampf(angular_velocity.x, -3.2, 3.2)
	angular_velocity.z = clampf(angular_velocity.z, -3.2, 3.2)

	# Visual chassis body roll & pitch
	var target_roll := clampf(-lat_speed * 0.016, -0.14, 0.14)
	var target_pitch := clampf((brake_in - throttle_in) * 0.045, -0.06, 0.06)
	_chassis_tilt_z = lerpf(_chassis_tilt_z, target_roll, delta * 9.0)
	_chassis_tilt_x = lerpf(_chassis_tilt_x, target_pitch, delta * 9.0)
	_visual_root.rotation.z = _chassis_tilt_z
	_visual_root.rotation.x = _chassis_tilt_x

	# Compute slip & RPM for HUD, particles, and engine audio
	current_slip = clampf((absf(lat_speed) / 9.0) + (0.45 if (handbrake and speed_kmh > 14.0) else 0.0), 0.0, 1.0)
	if grounded_wheels == 0:
		current_slip = 0.0

	var gear_top := maxf(24.0, float(maxi(1, current_gear)) * 34.0)
	var target_rpm := clampf(0.18 + (speed_kmh / gear_top) * 0.72 + throttle_in * 0.15, 0.16, 0.98)
	rpm_norm = lerpf(rpm_norm, target_rpm, delta * 10.0)

	var emit_dust := grounded_wheels > 0 and speed_kmh > 14.0 and (current_slip > 0.28 or surface_name != "tarmac")
	_dust_left.emitting = emit_dust
	_dust_right.emitting = emit_dust

	# Subtle controller haptic rumble when drifting or running off-road
	if input_enabled and grounded_wheels > 0 and speed_kmh > 15.0:
		var weak := clampf(current_slip * 0.35, 0.0, 0.4)
		var strong := 0.25 if surface_name == "offroad" else 0.0
		if weak > 0.08 or strong > 0.0:
			Input.start_joy_vibration(0, weak, strong, 0.08)

	AudioEngine.update_telemetry(rpm_norm, throttle_in, current_slip)
	telemetry_updated.emit(speed_kmh, rpm_norm, current_gear, current_slip, current_surface)


func reset_to_pose(pos: Vector3, yaw: float) -> void:
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	global_position = pos + Vector3(0, 0.6, 0)
	global_rotation = Vector3(0, yaw, 0)
