class_name RallyCamera
extends Camera3D
## Dynamic rally camera that defaults to following smoothly behind the back of the car,
## locked to physics ticks + interpolation so there is zero car ghosting/jitter.

enum Mode { CHASE_BACK, ISOMETRIC, TOP_DOWN, PHOTO_MODE }

var target_car: Node3D
var mode: int = Mode.CHASE_BACK
var _smooth_pos: Vector3 = Vector3.ZERO
var _smooth_look: Vector3 = Vector3.ZERO
var _smooth_yaw_dir: Vector3 = Vector3(0, 0, -1)
var _photo_yaw: float = 0.6
var _photo_pitch: float = 0.42
var _photo_dist: float = 11.0


func snap_to_car() -> void:
	if not target_car:
		return
	var fwd := -target_car.global_transform.basis.z
	fwd.y = 0.0
	if fwd.length() > 0.01:
		_smooth_yaw_dir = fwd.normalized()
	_smooth_look = target_car.global_position + _smooth_yaw_dir * 4.5 + Vector3(0, 0.8, 0)
	_smooth_pos = target_car.global_position - _smooth_yaw_dir * 9.5 + Vector3(0, 4.8, 0)
	global_position = _smooth_pos
	look_at(_smooth_look, Vector3.UP)


func cycle_mode() -> String:
	mode = (mode + 1) % 3
	match mode:
		Mode.CHASE_BACK: return "chase (behind car)"
		Mode.ISOMETRIC: return "isometric"
		Mode.TOP_DOWN: return "broadcast top-down"
	return "chase (behind car)"


func toggle_photo_mode() -> bool:
	if mode == Mode.PHOTO_MODE:
		mode = Mode.CHASE_BACK
		return false
	mode = Mode.PHOTO_MODE
	return true


func _physics_process(delta: float) -> void:
	if not target_car:
		return

	if mode == Mode.PHOTO_MODE:
		var lr := Input.get_action_strength("steer_right") - Input.get_action_strength("steer_left")
		var ud := Input.get_action_strength("throttle") - Input.get_action_strength("brake")
		_photo_yaw += lr * delta * 1.8
		_photo_dist = clampf(_photo_dist - ud * delta * 8.0, 5.0, 28.0)
		var off := Vector3(
			cos(_photo_yaw) * cos(_photo_pitch),
			sin(_photo_pitch),
			sin(_photo_yaw) * cos(_photo_pitch)
		) * _photo_dist
		global_position = global_position.lerp(target_car.global_position + off, delta * 8.0)
		look_at(target_car.global_position + Vector3(0, 0.6, 0), Vector3.UP)
		return

	var car_pos := target_car.global_position
	var vel := Vector3.ZERO
	if target_car is RigidBody3D:
		vel = (target_car as RigidBody3D).linear_velocity

	var desired_pos := Vector3.ZERO
	var desired_look := car_pos

	if mode == Mode.CHASE_BACK:
		# Follow smoothly behind the BACK of the car!
		var car_fwd := -target_car.global_transform.basis.z
		car_fwd.y = 0.0
		if car_fwd.length() > 0.01:
			car_fwd = car_fwd.normalized()

		# Blend car forward with velocity direction slightly when moving forward so drift slides feel awesome
		var chase_dir := car_fwd
		var flat_vel := Vector3(vel.x, 0.0, vel.z)
		if flat_vel.length() > 6.0 and flat_vel.dot(car_fwd) > 2.0:
			chase_dir = car_fwd.lerp(flat_vel.normalized(), 0.28).normalized()

		_smooth_yaw_dir = _smooth_yaw_dir.lerp(chase_dir, clampf(delta * 5.2, 0.0, 1.0)).normalized()
		var speed_pull := clampf(vel.length() * 0.08, 0.0, 2.2)
		desired_pos = car_pos - _smooth_yaw_dir * (9.2 + speed_pull) + Vector3(0.0, 4.4 + speed_pull * 0.35, 0.0)
		desired_look = car_pos + _smooth_yaw_dir * 5.2 + Vector3(0.0, 0.95, 0.0)

		_smooth_pos = _smooth_pos.lerp(desired_pos, clampf(delta * 10.5, 0.0, 1.0))
		_smooth_look = _smooth_look.lerp(desired_look, clampf(delta * 12.0, 0.0, 1.0))
	elif mode == Mode.ISOMETRIC:
		var lead := Vector3(vel.x, 0.0, vel.z) * 0.25
		if lead.length() > 10.0:
			lead = lead.normalized() * 10.0
		desired_look = car_pos + lead + Vector3(0.0, 0.5, 0.0)
		var sz := clampf(vel.length() * 0.22, 0.0, 6.0)
		desired_pos = desired_look + Vector3(-15.5, 19.0 + sz * 0.5, 17.5)
		_smooth_pos = _smooth_pos.lerp(desired_pos, clampf(delta * 8.0, 0.0, 1.0))
		_smooth_look = _smooth_look.lerp(desired_look, clampf(delta * 9.0, 0.0, 1.0))
	else:
		desired_look = car_pos + Vector3(0.0, 0.5, 0.0)
		desired_pos = desired_look + Vector3(-3.0, 32.0, 10.0)
		_smooth_pos = _smooth_pos.lerp(desired_pos, clampf(delta * 8.0, 0.0, 1.0))
		_smooth_look = _smooth_look.lerp(desired_look, clampf(delta * 9.0, 0.0, 1.0))

	global_position = _smooth_pos
	look_at(_smooth_look, Vector3.UP)
