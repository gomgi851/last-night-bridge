class_name Player extends CharacterBody3D
signal stepped
const WALK := 2.7
const RUN := 4.8
var yaw := 0.0
var pitch := 0.0
var roll := 0.0
var eye := 1.6
var control := false
var sens := 0.0022
var shake := 0.0
var bob := 0.0
var cam := Camera3D.new()
var spot := SpotLight3D.new()
var fill := OmniLight3D.new()
var hand := Node3D.new()
var flash_on := true
var flash_ok := 1.0            # 연출용 깜빡임 (0~1)
var auto_dir := Vector3.ZERO   # 자동 테스트용 이동 입력
var auto_run := false
var lag := Vector2.ZERO
var held := ""
var force_look := false        # 자동 테스트용: 마우스를 붙잡지 않고 시선 확인

func _ready() -> void:
	var cs := CollisionShape3D.new(); var cap := CapsuleShape3D.new(); cap.radius = 0.3; cap.height = 1.7; cs.shape = cap; cs.position.y = 0.87; add_child(cs)
	add_child(cam); cam.fov = 70; cam.near = 0.04; cam.far = 170; cam.current = true
	cam.add_child(spot); spot.position = Vector3(0.18, -0.16, 0); spot.spot_range = 24; spot.spot_angle = 31; spot.spot_angle_attenuation = 0.55; spot.spot_attenuation = 0.7
	spot.light_color = Color(1, 0.92, 0.76); spot.shadow_enabled = true; spot.light_specular = 0; spot.shadow_bias = 0.04
	cam.add_child(fill); fill.omni_range = 5; fill.light_color = Color(1, 0.94, 0.82); fill.light_specular = 0; fill.light_cull_mask = 1; spot.light_cull_mask = 1
	var hl := OmniLight3D.new(); hl.light_cull_mask = 2; hl.position = Vector3(-0.1, 0.35, 0.1); hl.omni_range = 2; hl.light_energy = 0.5; hl.light_specular = 0; cam.add_child(hl)
	cam.add_child(hand); hold("flash")

func hold(k: String) -> void:
	held = k
	for c in hand.get_children(): c.queue_free()
	if k == "": return
	var m := Mats.model("hand_" + k); hand.add_child(m); m.scale = Vector3.ONE * 0.62
	m.rotation = Vector3(0.1, 0.3, 0.05) if k == "flash" else Vector3(0.35, 0.3, 0)
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false): mi.layers = 2; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func look(e: InputEvent) -> void: # SubViewport 안에서는 입력이 오지 않아 game.gd가 전달한다
	if control and e is InputEventMouseMotion and (force_look or Input.mouse_mode == Input.MOUSE_MODE_CAPTURED):
		yaw -= e.relative.x * sens; pitch = clampf(pitch - e.relative.y * sens, -1.45, 1.45); lag += e.relative * 0.0004

func forward() -> Vector3: return -cam.global_basis.z
func place(p: Vector3, y: float, pt := 0.0) -> void: global_position = p; yaw = y; pitch = pt; roll = 0; eye = 1.6; velocity = Vector3.ZERO; _look()

func look_at_point(p: Vector3) -> void:
	var d := p - (global_position + Vector3.UP * eye); yaw = atan2(-d.x, -d.z); pitch = atan2(d.y, Vector2(d.x, d.z).length())

func _physics_process(dt: float) -> void:
	if not control: return
	var i := Input.get_vector("left", "right", "up", "down"); var run := Input.is_action_pressed("run") or auto_run
	var d := Basis(Vector3.UP, yaw) * Vector3(i.x, 0, i.y)
	if auto_dir != Vector3.ZERO: d = auto_dir
	var sp := RUN if run else WALK
	velocity.x = lerpf(velocity.x, d.x * sp, minf(1, dt * 11)); velocity.z = lerpf(velocity.z, d.z * sp, minf(1, dt * 11)); velocity.y -= 12 * dt
	move_and_slide()
	var v := Vector2(velocity.x, velocity.z).length()
	if v > 0.4 and is_on_floor():
		var o := bob; bob += v * dt * 1.75
		if floori(bob / PI) != floori(o / PI): stepped.emit()

func _look() -> void:
	rotation = Vector3.ZERO
	var s := Vector3(randf() - 0.5, randf() - 0.5, 0) * shake
	cam.position = Vector3(cos(bob) * 0.025, eye + absf(sin(bob)) * 0.045, 0) + s
	cam.rotation = Vector3(pitch, yaw, roll + cos(bob) * 0.004)

func _process(dt: float) -> void:
	_look()
	lag = lag.lerp(Vector2.ZERO, minf(1, dt * 9)); lag = lag.limit_length(0.06)
	hand.position = Vector3(0.27 - lag.x + cos(bob) * 0.008, -0.2 + lag.y - absf(sin(bob)) * 0.01, -0.5)
	var on := flash_on and held == "flash"
	spot.light_energy = 4.2 * flash_ok if on else 0.0; fill.light_energy = 0.16 * flash_ok if on else 0.03
