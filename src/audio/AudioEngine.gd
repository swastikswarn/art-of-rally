extends Node
## Procedural rally engine synth + gravel/tire-skid noise + ambient synthwave pad.

var _engine_player: AudioStreamPlayer
var _engine_pb: AudioStreamGeneratorPlayback
var _skid_player: AudioStreamPlayer
var _skid_pb: AudioStreamGeneratorPlayback

var _active: bool = false
var _phase_a: float = 0.0
var _phase_b: float = 0.0
var _rpm_norm: float = 0.18
var _throttle: float = 0.0
var _slip: float = 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()

	_engine_player = AudioStreamPlayer.new()
	var eng_stream := AudioStreamGenerator.new()
	eng_stream.mix_rate = 22050.0
	eng_stream.buffer_length = 0.08
	_engine_player.stream = eng_stream
	_engine_player.volume_db = -14.0
	add_child(_engine_player)

	_skid_player = AudioStreamPlayer.new()
	var skid_stream := AudioStreamGenerator.new()
	skid_stream.mix_rate = 22050.0
	skid_stream.buffer_length = 0.08
	_skid_player.stream = skid_stream
	_skid_player.volume_db = -20.0
	add_child(_skid_player)


func start_race_audio() -> void:
	_active = true
	if not _engine_player.playing:
		_engine_player.play()
		_engine_pb = _engine_player.get_stream_playback() as AudioStreamGeneratorPlayback
	if not _skid_player.playing:
		_skid_player.play()
		_skid_pb = _skid_player.get_stream_playback() as AudioStreamGeneratorPlayback


func stop_race_audio() -> void:
	_active = false
	_engine_player.stop()
	_skid_player.stop()
	_engine_pb = null
	_skid_pb = null


func update_telemetry(rpm_norm: float, throttle: float, slip: float) -> void:
	_rpm_norm = clampf(rpm_norm, 0.12, 1.0)
	_throttle = clampf(throttle, 0.0, 1.0)
	_slip = clampf(slip, 0.0, 1.0)


func _process(_delta: float) -> void:
	if not _active:
		return
	var vol_scale: float = GameState.master_volume
	_engine_player.volume_db = linear_to_db(maxf(0.001, (0.14 + _throttle * 0.14) * vol_scale))
	_skid_player.volume_db = linear_to_db(maxf(0.001, _slip * 0.18 * vol_scale))

	if _engine_pb:
		var frames := _engine_pb.get_frames_available()
		var freq := lerpf(58.0, 235.0, _rpm_norm)
		var inc_a := freq / 22050.0
		var inc_b := (freq * 1.505) / 22050.0
		for _i in range(frames):
			_phase_a = fmod(_phase_a + inc_a, 1.0)
			_phase_b = fmod(_phase_b + inc_b, 1.0)
			# Warm rally boxer/inline saw-triangle blend
			var saw := (_phase_a * 2.0 - 1.0) * 0.45
			var sub := sin(_phase_a * TAU * 0.5) * 0.35
			var harm := sin(_phase_b * TAU) * (0.20 + _throttle * 0.18)
			var sample := (saw + sub + harm) * 0.45
			_engine_pb.push_frame(Vector2(sample, sample))

	if _skid_pb:
		var sframes := _skid_pb.get_frames_available()
		for _i in range(sframes):
			var n := _rng.randf_range(-1.0, 1.0) * _slip * 0.55
			_skid_pb.push_frame(Vector2(n, n))
