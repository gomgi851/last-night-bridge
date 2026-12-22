class_name Sfx extends Node
static var me: Sfx
var pool: Array[AudioStreamPlayer] = []
var loops := {}
var goal := {}

func _ready() -> void:
	me = self
	for i in 12: var p := AudioStreamPlayer.new(); add_child(p); pool.append(p)
	for n in ["drone", "chase", "wind", "drip", "hum"]:
		var s: AudioStreamWAV = load("res://audio/%s.wav" % n).duplicate(); s.loop_mode = AudioStreamWAV.LOOP_FORWARD; s.loop_begin = 0; s.loop_end = int(s.get_length() * s.mix_rate)
		var p := AudioStreamPlayer.new(); p.stream = s; p.volume_db = -70; add_child(p); p.play(); loops[n] = p; goal[n] = 0.0

static func play(n: String, vol := 1.0, pitch := 1.0) -> void:
	for p in me.pool:
		if not p.playing: p.stream = load("res://audio/%s.wav" % n); p.volume_db = linear_to_db(maxf(vol, 0.001)); p.pitch_scale = pitch; p.play(); return
static func loop(n: String, v: float) -> void: me.goal[n] = v
func _process(dt: float) -> void:
	for n: String in loops: loops[n].volume_db = linear_to_db(maxf(0.0003, lerpf(db_to_linear(loops[n].volume_db), goal[n], minf(1, dt * 2.5))))
