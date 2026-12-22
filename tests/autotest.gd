extends Node
## 실행: godot --path . --fixed-fps 60 -- --test=a   (a 배수로 / b 영안실 / c 꿈에서 잡힘 / d 영안실에서 잡힘)
var g: Node
var which := ""
var fails := 0
var t0 := 0

func _ready() -> void: _go()
func tick() -> void: await get_tree().physics_frame
func ok(c: bool, m: String) -> void:
	print(("PASS " if c else "FAIL ") + m)
	if not c: fails += 1
func until(f: Callable, s: float, m: String) -> bool:
	for i in int(s * 60):
		if f.call(): return true
		await tick()
	ok(false, "timeout: %s (phase=%s pos=%s)" % [m, g.phase, g.player.global_position]); return false
func ctl(p: String, s := 25.0) -> void: await until(func() -> bool: return g.phase == p and g.player.control, s, "control in " + p)
func shot(n: String) -> void:
	if DisplayServer.get_name() == "headless": return
	for i in 4: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var dir := OS.get_environment("SHOT_DIR"); get_viewport().get_texture().get_image().save_png("%s/%s_%s.png" % [dir, which, n])
func go(x: float, z: float, run := false, look := true) -> void:
	var p: Player = g.player; var last := p.global_position; var stuck := 0; var ph: String = g.phase
	for i in 1500:
		if g.phase != ph or not p.control: p.auto_dir = Vector3.ZERO; return
		var d := Vector3(x, p.global_position.y, z) - p.global_position
		if d.length() < 0.35: p.auto_dir = Vector3.ZERO; return
		p.auto_dir = d.normalized(); p.auto_run = run
		if look: p.yaw = lerp_angle(p.yaw, atan2(-d.x, -d.z), 0.15); p.pitch = lerpf(p.pitch, -0.05, 0.1)
		stuck = stuck + 1 if p.global_position.distance_to(last) < 0.008 else 0; last = p.global_position
		if stuck > 60: ok(false, "stuck at %s going to (%s,%s)" % [p.global_position, x, z]); p.auto_dir = Vector3.ZERO; return
		await tick()
func act(text: String, at: Vector3) -> void:
	g.player.look_at_point(at)
	for i in 4: await get_tree().process_frame
	var l: String = g.ui.prompt.text
	ok(l.contains(text), "prompt '%s' (got '%s')" % [text, l])
	if l.contains(text): g.use()
	await tick()
func close(n := "") -> void:
	await until(func() -> bool: return g.ui.note_open, 3, "note")
	if n: await shot(n)
	g.ui.close_panel(); g.ui.note_closed.emit(); await tick()

func _go() -> void:
	t0 = Time.get_ticks_msec(); await tick(); await tick(); await shot("00_title")
	if which == "e": await inputs(); await done(); return
	g.ui.menu.emit("new"); await ctl("dream"); await shot("01_wake")
	if which == "c":
		await go(29, 90); await go(29, 84); await go(29.6, 76.5); await until(func() -> bool: return g.phase == "caught", 40, "caught"); await until(func() -> bool: return g.red > 0.2, 1, "red"); await shot("02_caught")
		await ctl("day"); ok(g.S.marked and not g.S.fell, "caught -> wake with mark"); await done(); return
	await go(29, 90); await go(29, 84); await go(29.6, 78); await go(29.3, 72.5); g.player.yaw = PI; await shot("02_ghost"); ok(g.ghost.visible and g.ghost.mode == "chase", "chase started")
	if which != "d": await go(30, 71); await go(33, 71); await go(39.6, 71); await shot("03_code"); ok(g.S.saw_code, "code seen"); await go(33, 71); await go(30, 71)
	await go(29.4, 68, true); await go(29, 58.9, true); await act("현관문", Vector3(29, 1.2, 57)); await go(29, 51, true); await shot("04_path"); await go(29, 41.5, true); await go(29, 37, true); g.player.yaw = PI
	await shot("05_bridge_back"); await go(29, 28, true); await until(func() -> bool: return g.phase == "fall", 5, "fall"); await g.wait(1.6); await shot("06_falling")
	await ctl("day"); ok(g.S.fell, "fell -> woke"); await shot("07_day")
	if which == "a": await route_a()
	else: await route_b()
	if which == "d": await done(); return
	await far()
	await done()

func key(k: Key, on: bool) -> void: var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = on; Input.parse_input_event(e); await tick(); await tick()
func inputs() -> void: # 실제 입력 이벤트로 조작 확인
	await key(KEY_ENTER, true); await key(KEY_ENTER, false); await ctl("dream"); var p: Player = g.player; var z := p.global_position
	await key(KEY_W, true); await g.wait(0.6); await key(KEY_W, false); ok(p.global_position.distance_to(z) > 0.8, "W moves")
	await key(KEY_F, true); await key(KEY_F, false); ok(not p.flash_on, "F flashlight"); await key(KEY_ESCAPE, true); await key(KEY_ESCAPE, false); ok(get_tree().paused and g.ui.pause != null, "Esc pauses")
	g.ui.menu.emit("resume"); await tick(); ok(not get_tree().paused, "resume")
	p.force_look = true; var y := p.yaw; var m := InputEventMouseMotion.new(); m.relative = Vector2(120, 0); Input.parse_input_event(m); await tick(); await tick()
	ok(p.yaw < y - 0.1, "mouse look"); p.force_look = false
	p.place(Vector3(19.9, 0, 72.6), 0); g.F.chase = true; p.look_at_point(Vector3(19.6, 0.9, 71.6)); await tick(); await tick(); await key(KEY_E, true); await key(KEY_E, false); ok(g.ui.note_open, "E opens note"); await get_tree().create_timer(20).timeout
	while Time.get_ticks_msec() - g.ui.opened_at < 300: await tick()
	await key(KEY_E, true); await key(KEY_E, false); ok(not g.ui.note_open and p.control, "E closes note")
func out() -> void: await go(29, 92); await go(29, 84); await go(29.6, 78); await go(29.6, 70)
func route_a() -> void:
	await go(32, 91); await act("사물함", Vector3(33.3, 1.3, 89.8)); ok(g.F.rope, "rope"); await out(); await go(29, 58.9); await act("현관문", Vector3(29, 1.2, 57)); await go(29, 48); await shot("08_day_out")
	await go(29, 41); await act("살펴보기", Vector3(29.6, 0.9, 39.9)); await until(func() -> bool: return g.player.pitch < -0.55, 12, "look down"); await g.wait(1); await shot("09_broken"); await ctl("day")
	await act("내려가기", Vector3(29.6, 0.9, 39.9)); await g.wait(1.5); await ctl("day"); ok(Level.cell(g.player.global_position).x == 42, "in tunnel"); await shot("10_tunnel"); await go(85, 48)
	await until(func() -> bool: return g.ghost.visible, 5, "tunnel ghost"); g.player.look_at_point(g.ghost.global_position + Vector3.UP * 1.4); await g.wait(0.2); await shot("11_scare"); await until(func() -> bool: return not g.ghost.visible, 5, "ghost gone")
	await go(85, 41); await go(92, 41); await go(92, 36.6); g.player.look_at_point(Vector3(92, 0.4, 34.5)); await shot("12_corpse"); await act("시신", Vector3(92, 0.5, 35)); await close("13_note"); await go(92, 41); await go(97, 41); await go(97, 18); await act("사다리", Vector3(97, 1.3, 17)); await g.wait(1.5)
func route_b() -> void:
	await go(29, 92); await go(29, 84); await go(30.8, 81); await act("전자자물쇠", Vector3(31.9, 1.3, 81.6)); await until(func() -> bool: return g.ui.code_open, 2, "keypad"); await shot("08_keypad")
	for c: String in g.S.code: g.ui.press(c)
	await g.wait(1); ok(g.level.doors.service.open, "code opens door"); await go(33, 81); await go(39.6, 81); await act("지하로", Vector3(41.4, 1.2, 81)); await g.wait(1.5); await ctl("day"); await go(127, 57); await shot("09_morgue"); await go(127, 49.2)
	ok(g.ghost.mode == "stalk", "stalker appears")
	if which == "d":
		g.player.yaw = 0; await until(func() -> bool: return g.phase == "caught", 20, "stalk catch"); await ctl("day"); ok(Level.cell(g.player.global_position).y > 44, "back to bed"); return
	g.player.look_at_point(g.ghost.global_position + Vector3.UP * 1.4); await tick(); var z0: float = g.ghost.global_position.z; await g.wait(1); await shot("10_stalker"); ok(absf(g.ghost.global_position.z - z0) < 0.1, "frozen while watched")
	await go(122.9, 49.2)
	for q: Array in [[122.7, 51.8], [122.7, 47.4], [122.7, 43]]: await go(q[0], q[1]); await act("보관함", Vector3(121.4, 1.2, q[1]))
	await shot("11_drawers"); ok(g.F.key, "key"); await go(127, 40.5, true); await act("철문", Vector3(127, 1.2, 39)); await go(127, 22, true); await act("사다리", Vector3(127, 1.3, 21)); await g.wait(1.5)
func far() -> void:
	await ctl("far"); await shot("20_far"); await go(27, 14.7); await act("관리동", Vector3(27, 1.2, 13)); await go(27, 11); await go(27, 7.5); await go(27.4, 6); await act("퓨즈", Vector3(28.95, 0.9, 4.65)); await go(27.5, 9); await go(34, 9); await shot("21_gen"); await go(38, 9); await act("퓨즈", Vector3(39.5, 0.8, 8.8)); await go(33.6, 7); await go(33.6, 5.6); await act("배전함", Vector3(33.6, 1.5, 4.1)); await g.wait(2.2); ok(g.level.powered, "power on")
	await go(33, 9); await go(27, 9); await go(24.8, 7.5); await shot("22_office"); await go(24.8, 5.8); await act("신문", Vector3(24.8, 1.5, 4.1)); await close("23_news"); g.player.look_at_point(Vector3(27, 1.4, 11.4)); await g.wait(1); await shot("24_glimpse"); await g.wait(1.5); await act("잠들기", Vector3(23, 0.7, 5.4))
	await ctl("dream2"); await until(func() -> bool: return g.F.ready, 15, "ready"); await g.wait(2.5); await shot("25_dream2")
	for i in 3: await act("자른다", Vector3(29.8, 1.1, 24)); await g.wait(1.2)
	await g.wait(0.5); await shot("26_cut"); await until(func() -> bool: return g.phase == "end", 20, "end"); await g.wait(0.3); await shot("27_end"); g.ui.menu.emit("continue"); await ctl("day"); ok(true, "continue from save")
func done() -> void:
	print("RESULT %s fails=%d real=%.1fs" % [which, fails, (Time.get_ticks_msec() - t0) / 1000.0]); DirAccess.remove_absolute(ProjectSettings.globalize_path(g.SAVE)); get_tree().quit(1 if fails else 0)
