class_name Ghost extends Node3D
## stand 가만히 / chase 추격 / stalk 보고 있지 않을 때만 다가옴
signal caught
signal scraped
var level: Level
var player: Player
var mode := "stand"
var speed := 1.0
var walk := 0.0
var moving := false
var acc := 0.0
var parts := {}

func setup(kind: String) -> void:
	for c in get_children(): c.queue_free()
	var m := Mats.model(kind); add_child(m); parts.clear()
	for n in ["Body", "Head", "ArmL", "ArmR", "ForeL", "ForeR", "LegL", "LegR", "ShinL", "ShinR"]: parts[n] = m.find_child(n, true, false)
	if kind == "man": # 등불을 들고 있다
		var ln := Mats.model("lantern"); parts.ForeR.add_child(ln); ln.position = Vector3(0, -0.8, 0.02)
		var o := OmniLight3D.new(); o.position = Vector3(-0.35, 1.25, 0.75); o.light_color = Color(1, 0.7, 0.36); o.light_energy = 2.2; o.omni_range = 7; o.light_specular = 0; o.shadow_enabled = true; add_child(o)

func show_at(p: Vector3, m := "stand") -> void: global_position = p; mode = m; visible = true; face(player.global_position)
func face(p: Vector3) -> void: var d := p - global_position; rotation.y = atan2(d.x, d.z)
func dist() -> float: return Vector2(global_position.x - player.global_position.x, global_position.z - player.global_position.z).length()

func seen() -> bool:
	var a := player.cam.global_position; var b := global_position + Vector3.UP * 1.4
	if player.forward().dot((b - a).normalized()) < 0.72: return false
	var q := PhysicsRayQueryParameters3D.create(a, b); q.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	return hit.is_empty() or hit.position.distance_to(b) < 0.4

func _physics_process(dt: float) -> void:
	moving = false
	if not visible: return
	if mode != "stand" and player.control:
		if mode == "chase" or not seen():
			var a := Level.cell(global_position); var b := Level.cell(player.global_position); var tgt := player.global_position
			if a != b and level.astar.is_in_boundsv(a) and level.astar.is_in_boundsv(b):
				var path := level.astar.get_id_path(a, b)
				if path.size() > 2: tgt = Level.at(path[1].x, path[1].y)
			var d := tgt - global_position; d.y = 0
			if d.length() > 0.05: global_position += d.normalized() * minf(speed * dt, d.length()); rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), minf(1, dt * 8)); moving = true
			if mode == "stalk":
				acc += dt
				if acc > 0.75: acc = 0; scraped.emit()
		if dist() < 0.95: mode = "stand"; caught.emit()
	if moving: walk += speed * dt * 2.3
	pose(dt)

func pose(dt: float) -> void:
	var s := sin(walk); var k := minf(1, dt * 8); var chase := mode == "chase" and moving
	if mode == "stalk" and not moving: return # 시선에 잡히면 동작이 멈춘 채 굳는다
	var amp := 0.6 if moving else 0.0; var br := sin(Time.get_ticks_msec() * 0.0016)
	var set_x := func(n: String, v: float) -> void: if parts.get(n): parts[n].rotation.x = lerpf(parts[n].rotation.x, v, k)
	set_x.call("LegL", -s * amp); set_x.call("LegR", s * amp); set_x.call("ShinL", maxf(0, s) * amp * 1.4); set_x.call("ShinR", maxf(0, -s) * amp * 1.4)
	set_x.call("ArmL", (-1.35 + s * 0.2) if chase else s * amp * 0.7 + br * 0.02); set_x.call("ArmR", (-1.15 - s * 0.25) if chase else -s * amp * 0.7 - br * 0.02)
	set_x.call("ForeL", -0.35 if chase else -0.06); set_x.call("ForeR", -0.55 if chase else -0.06); set_x.call("Body", 0.13 if chase else 0.0)
	if parts.get("Head"): parts.Head.rotation.z = lerpf(parts.Head.rotation.z, 0.22 + br * 0.05 if mode == "stalk" else br * 0.05, k)
