extends Node
## 챕터 1 진행: 꿈(추격→추락) → 기상 → 두 갈래 길 → 발전기 → 취침 → 두 번째 꿈
var SAVE := "user://save.json"
var testing := false
const ROWS := 300 # 세로 해상도. 낮출수록 픽셀이 커진다
var level: Level
var player: Player
var ghost: Ghost
var ui: UI
var vp := SubViewport.new()
var view := TextureRect.new()
var post := ShaderMaterial.new()
var env := Environment.new()
var sun := DirectionalLight3D.new()
var sky := MeshInstance3D.new()
var items: Array[Dictionary] = []
var phase := "title"
var run := 0        # 장면이 바뀌면 증가. 이전 연출 코루틴을 끊는다
var S := {}         # 저장되는 상태
var F := {}         # 이번 시도의 상태
var focus := {}
var heart := 0.0
var red := 0.0
var chase_t := 0.0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--test="): testing = true; SAVE = "user://%s.json" % a.substr(2).replace("=", "_")
	randomize(); _inputs()
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; vp.audio_listener_enable_3d = false; vp.positional_shadow_atlas_size = 4096; add_child(vp)
	var cl := CanvasLayer.new(); cl.layer = -1; add_child(cl); cl.add_child(view)
	view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; view.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; view.texture = vp.get_texture(); view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	post.shader = load("res://shaders/post.gdshader"); view.material = post
	get_window().size_changed.connect(_resize); _resize()
	env.background_mode = Environment.BG_COLOR; env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.fog_enabled = true; env.fog_mode = Environment.FOG_MODE_EXPONENTIAL; env.fog_sky_affect = 0
	var we := WorldEnvironment.new(); we.environment = env; vp.add_child(we)
	sun.rotation = Vector3(-0.9, 0.7, 0); sun.shadow_enabled = true; sun.light_specular = 0; sun.directional_shadow_max_distance = 40; vp.add_child(sun)
	var sm := SphereMesh.new(); sm.radius = 130; sm.height = 260; sky.mesh = sm; sky.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; vp.add_child(sky)
	var mt := StandardMaterial3D.new(); mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mt.albedo_color = Color.BLACK; mt.cull_mode = BaseMaterial3D.CULL_DISABLED; sky.material_override = mt
	add_child(Sfx.new()); level = Level.new(); vp.add_child(level); player = Player.new(); vp.add_child(player)
	ghost = Ghost.new(); ghost.level = level; ghost.player = player; vp.add_child(ghost); ghost.setup("ghost"); ghost.caught.connect(_caught); ghost.scraped.connect(func() -> void: Sfx.play("scrape", clampf(5.0 / ghost.dist(), 0.15, 1), randf_range(0.8, 1.1)))
	ui = UI.new(); add_child(ui); ui.menu.connect(_menu)
	player.stepped.connect(_step); _items(); to_title()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--test="): var t: Node = load("res://tests/autotest.gd").new(); t.g = self; t.which = a.substr(7); add_child(t)

func _resize() -> void:
	var s := get_window().size; vp.size = Vector2i(maxi(2, roundi(ROWS * float(s.x) / maxf(1, s.y))), ROWS); post.set_shader_parameter("res", Vector2(vp.size))

func _inputs() -> void:
	for a: Array in [["up", KEY_W, KEY_UP], ["down", KEY_S, KEY_DOWN], ["left", KEY_A, KEY_LEFT], ["right", KEY_D, KEY_RIGHT], ["run", KEY_SHIFT, 0], ["use", KEY_E, 0], ["flash", KEY_F, 0]]:
		InputMap.add_action(a[0])
		for k: int in [a[1], a[2]]:
			if k: var e := InputEventKey.new(); e.physical_keycode = k as Key; InputMap.action_add_event(a[0], e)
	var m := InputEventMouseButton.new(); m.button_index = MOUSE_BUTTON_LEFT; InputMap.action_add_event("use", m)

# ---------- 도구 ----------
func wait(s: float) -> void: await get_tree().create_timer(s, false).timeout
func say(t: String, s := 3.5) -> void: ui.say(t, s)
func goal(t: String) -> void: ui.obj.text = "▪ " + t if t else ""
func fade(a: float, s: float) -> void: var t := create_tween(); t.tween_property(ui.fade, "color:a", a, s); await t.finished
func move(prop: String, v: Variant, s: float) -> Tween: var t := create_tween(); t.tween_property(player, prop, v, s).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT); return t
func capture(on: bool) -> void:
	if testing: return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on else Input.MOUSE_MODE_VISIBLE
func begin(p: String) -> int:
	run += 1; phase = p; focus = {}; player.control = false; player.auto_dir = Vector3.ZERO; player.shake = 0; player.flash_ok = 1; ghost.visible = false; ghost.mode = "stand"; red = 0; Sfx.loop("chase", 0); Sfx.loop("hum", 0); ui.hide_all(); get_tree().paused = false; return run
func date() -> String: return "%d월 %d일" % [int(S.code.left(2)), int(S.code.right(2))]

func save_game() -> void: var f := FileAccess.open(SAVE, FileAccess.WRITE); f.store_string(JSON.stringify(S))
func load_game() -> bool:
	if not FileAccess.file_exists(SAVE): return false
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
	if d is Dictionary and d.has("code"): S = d; return true
	return false

func note(h: String, b: String, dark := false) -> void: player.control = false; Sfx.play("pick"); ui.show_note(h, b, dark); await ui.note_closed; player.control = true

func _menu(id: String) -> void:
	match id:
		"new": S = {"code": "%02d%02d" % [randi_range(10, 12), randi_range(11, 29)], "fell": false, "marked": false, "saw_code": false, "wakes": 0, "routes": []}; capture(true); start_dream()
		"continue":
			if load_game(): capture(true); start_day("load")
			else: S = {}; _menu("new")
		"resume": get_tree().paused = false; ui.show_pause(false); capture(true)
		"title": to_title()
		"quit": get_tree().quit()

func _input(e: InputEvent) -> void:
	if not get_tree().paused: player.look(e)

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel") and phase not in ["title", "end"] and not get_tree().paused:
		get_tree().paused = true; capture(false); ui.show_pause(true, player.sens, func(v: float) -> void: player.sens = v)
	if not player.control: return
	if e.is_action_pressed("use"): use()
	if e.is_action_pressed("flash") and player.held == "flash": player.flash_on = not player.flash_on; Sfx.play("key", 0.5)

func use() -> void: if focus: focus.act.call()

# ---------- 상호작용 ----------
func add(p: Vector3, when: Callable, text: Variant, act: Callable, r := 2.5) -> void: items.append({"p": p, "when": when, "text": text, "act": act, "r": r})

func _items() -> void:
	var L := level
	var any := func() -> bool: return phase in ["dream", "day"]
	var day := func() -> bool: return phase == "day"
	var dream := func() -> bool: return phase == "dream"
	# 병실
	add(Vector3(33.3, 1.3, 89.8), dream, "사물함", func() -> void: Sfx.play("locked"); say("잠겨 있다."))
	add(Vector3(33.3, 1.3, 89.8), func() -> bool: return phase == "day" and not F.rope, "308호 사물함 열기", func() -> void:
		F.rope = true; Sfx.play("door"); say("내 사물함이다. 침대 시트를 찢어 엮은 밧줄. 이걸 내가… 언제 만들었지?", 5); var r := run; await wait(5.2)
		if r == run: say("옆에는 빈 칼집이 있다. 칼은 없다.", 4))
	add(Vector3(27.3, 0.7, 95.2), day, "다시 잠들기 (어젯밤 꿈으로)", func() -> void: var r := begin("sleep"); await fade(1, 1.2); if r == run: start_dream())
	add(Vector3(19.6, 0.9, 71.6), any, "간호 일지 읽기", func() -> void: note("간호 일지", "307호와 308호를 같은 방에 두지 말 것.\n\n두 환자 모두 밤마다 다리 꿈을 꾼다고 한다. 307호는 꿈에서 다리를 건넜다고 하고, 308호는 꿈에서 다리가 끊어졌다고 한다.\n\n307호는 요즘 308호를 보면 자꾸 같은 말을 한다.\n\n“건너지 마.”"))
	add(Vector3(41.8, 1.4, 71), dream, "벽의 글씨", func() -> void: S.saw_code = true; say("피로 쓴 숫자다. %s." % S.code, 4))
	add(Vector3(41.8, 1.4, 71), day, "벽의 긁힌 자국", func() -> void: say("꿈에서는 여기에 숫자가 있었다. 누군가 긁어냈다." if S.saw_code else "누군가 뭔가를 긁어냈다. 읽을 수 없다.", 4))
	# 현관, 전자자물쇠
	add(L.at(14, 28, 1.2), func() -> bool: return any.call() and not L.doors.front.open, "현관문 열기", func() -> void: Sfx.play("door"); L.set_door("front", true))
	add(Vector3(31.9, 1.3, 81.6), func() -> bool: return any.call() and not L.doors.service.open, "전자자물쇠", func() -> void:
		if phase == "dream": Sfx.play("bad"); say("화면이 꺼져 있다."); return
		player.control = false; capture(false); ui.show_code(); var v: String = await ui.code_done; capture(true); player.control = true
		if v == S.code: Sfx.play("good"); L.set_door("service", true); say("열렸다. 꿈에서 본 숫자가, 진짜였다." if S.saw_code else "열렸다.", 4)
		elif v: Sfx.play("bad"); say("틀렸다. 네 자리 숫자… 꿈에서 본 적이 있을지도 모른다." if not S.saw_code else "틀렸다. 벽에 적혀 있던 숫자를 떠올리자.", 4))
	add(Vector3(41.4, 1.2, 81), day, "지하로 내려가기", func() -> void: go_morgue(), 2.4)
	# 끊어진 다리
	add(Vector3(29.6, 0.9, 39.9), day, func() -> String: return "끊어진 다리 살펴보기" if not F.bridge else ("밧줄을 묶고 내려가기" if F.rope else "아래로 내려갈 방법"), _bridge_act, 2.6)
	# 배수로
	add(Vector3(92, 0.5, 35), day, "웅크린 시신", func() -> void:
		await note("307호", "나와 같은 노란 환자복. 이름표는 307호.\n\n품속에 젖은 쪽지가 있다.\n\n“같이 나가기로 했다. 먼저 건너면, 저쪽에서 다리를 잡아 주기로 했다.\n\n308호는 좋은 친구다.”"); F.clue = true)
	add(L.at(48, 8, 1.3), day, "사다리 오르기", func() -> void: go_far("배수로"), 2.4)
	# 영안실
	for i in 3:
		add(Vector3(121.4, 1.2, 43 + i * 4.4), func() -> bool: return phase == "day" and not F.drawers.has(i), "시신 보관함 열기", func() -> void: _drawer(i))
	add(L.at(63, 19, 1.2), func() -> bool: return phase == "day" and not L.doors.morgue.open, "철문", func() -> void:
		if F.key: Sfx.play("door"); L.set_door("morgue", true)
		else: Sfx.play("locked"); say("잠겨 있다. 열쇠가 필요하다. 보관함 어딘가에…"), 2.4)
	add(L.at(63, 10, 1.3), day, "사다리 오르기", func() -> void: go_far("지하 영안실"), 2.4)
	# 관리동
	add(L.at(13, 6, 1.2), func() -> bool: return phase == "far" and not L.doors.office.open, "관리동 문 열기", func() -> void: Sfx.play("door"); L.set_door("office", true); goal("발전기를 켜자"))
	var far := func() -> bool: return phase == "far"
	add(Vector3(28.95, 0.9, 4.65), func() -> bool: return phase == "far" and L.fuse_a.visible, "퓨즈 줍기", func() -> void: _fuse(L.fuse_a))
	add(Vector3(39.5, 0.8, 8.8), func() -> bool: return phase == "far" and L.fuse_b.visible, "퓨즈 줍기", func() -> void: _fuse(L.fuse_b))
	add(Vector3(33.6, 1.5, 4.1), func() -> bool: return phase == "far" and not L.powered, "배전함", _power)
	add(Vector3(24.8, 1.5, 4.1), far, "신문 기사 읽기", _news)
	add(Vector3(23, 0.7, 5.4), far, "잠들기", func() -> void:
		if not L.powered: say("아직 낮이다. 잠이 오지 않는다.")
		elif not F.news: say("벽에 뭔가 붙어 있다. 저것부터 보자.")
		else: start_dream2())
	# 두 번째 꿈
	add(Vector3(29.8, 1.1, 24.0), func() -> bool: return phase == "dream2" and F.ready and F.cuts < 3, "밧줄을 자른다", _cut, 3.0)

func _process(dt: float) -> void:
	focus = {}
	if player.control and not get_tree().paused:
		var best := 0.72; var o := player.cam.global_position; var f := player.forward()
		for it in items:
			if not it.when.call(): continue
			var d: Vector3 = it.p - o; var hd := Vector2(d.x, d.z).length()
			if hd > it.r or absf(d.y) > 2.5: continue
			var k := f.dot(d.normalized())
			if k > best: best = k; focus = it
	ui.prompt.text = ("E   " + (focus.text.call() if focus.text is Callable else focus.text)) if focus else ""; ui.dot.visible = player.control
	_ambience(dt)
	if player.control:
		if phase == "dream": _tick_dream(dt)
		elif phase == "day": _tick_day()

func _ambience(dt: float) -> void:
	var k := level.kind(player.global_position); var out := k in [",", "g", "b"]; var night := phase == "far" and level.powered
	var amb: Color; var fog: Color; var den: float; var s := 0.0; var a := 1.0
	if level.world == "dream":
		amb = Color(0.11, 0.135, 0.22) if out else Color(0.05, 0.055, 0.06); fog = Color(0.02, 0.027, 0.05) if out else Color(0.002, 0.003, 0.004); den = 0.035 if out else 0.05; s = 0.3
	elif night: amb = Color(0.06, 0.07, 0.1); fog = Color(0.008, 0.01, 0.018); den = 0.04
	else: amb = Color(0.4, 0.44, 0.47) if out else Color(0.085, 0.095, 0.1); fog = Color(0.36, 0.4, 0.42) if out else Color(0.02, 0.023, 0.025); den = 0.045 if out else 0.03; s = 0.55
	if phase in ["day", "far"] and k in ["s", "m"]: amb = Color(0.035, 0.045, 0.05); fog = Color(0.002, 0.003, 0.003); den = 0.05
	a = minf(1, dt * 3.5) if player.control else 1.0
	env.ambient_light_color = env.ambient_light_color.lerp(amb, a); env.ambient_light_energy = 1.0
	env.fog_light_color = env.fog_light_color.lerp(fog, a); env.background_color = env.fog_light_color; env.fog_density = lerpf(env.fog_density, den, a)
	sky.global_position = player.global_position; sun.visible = s > 0 and out; sun.light_energy = s; sun.light_color = Color(0.55, 0.65, 1) if level.world == "dream" else Color(0.85, 0.92, 1)
	Sfx.loop("wind", 0.55 if out else 0.1); Sfx.loop("drone", 0.0 if phase == "end" else (0.5 if level.world == "dream" or k in ["s", "m"] else 0.22)); Sfx.loop("drip", 0.6 if k in ["s", "m"] else 0.0)
	var near := 0.0
	if ghost.visible and ghost.mode != "stand": near = clampf(1.0 - ghost.dist() / 14.0, 0, 1); heart -= dt; if heart < 0: heart = lerpf(1.2, 0.5, near); Sfx.play("heart", 0.3 + near * 0.7)
	red = move_toward(red, 0, dt * 0.8)
	post.set_shader_parameter("red", maxf(red, maxf(0, near - 0.55) * 0.5)); post.set_shader_parameter("sat", 0.6 if level.world == "day" else 1.0)

func _step() -> void:
	var k := level.kind(player.global_position); Sfx.play("step_out" if k == "," else "step_wet" if k == "s" and player.global_position.x > 60 else "step_wood" if k == "b" else "step", 0.7, randf_range(0.9, 1.1))

# ---------- 장면 ----------
func to_title() -> void:
	begin("title"); capture(false); level.powered = false; level.set_world("dream", true); player.hold("flash"); player.flash_on = true
	player.place(Vector3(29.7, 0, 96.2), 0.12, -0.12); ghost.setup("ghost"); ghost.show_at(Vector3(29, 0, 87.4)); ui.fade.color.a = 0
	ui.show_title(FileAccess.file_exists(SAVE))

func _reset() -> void:
	F = {"rope": false, "bridge": false, "drawers": [], "key": false, "clue": false, "fuses": 0, "news": false, "cuts": 0, "ready": false, "chase": false, "stalk": false, "tunnel": false, "voice": false}
	for d: String in level.doors: level.set_door(d, false, true)
	level.powered = false; level.rope.visible = false; level.fuse_a.visible = true; level.fuse_b.visible = true; level.lever.rotation.x = 0.0; level.code_label.text = S.code
	for d in level.drawers: d.position.z = 0
	player.hold("flash"); player.flash_on = true

func start_dream() -> void:
	var r := begin("dream"); _reset(); ui.fade.color.a = 1; level.set_world("dream", true); ghost.setup("ghost"); chase_t = 0
	player.place(Vector3(28.6, 0, 95.6), 0.3, 0.5); player.eye = 0.9
	await fade(0, 1.6); if r != run: return
	move("eye", 1.6, 1.6); await move("pitch", -0.05, 1.6).finished; if r != run: return
	player.control = true; say("……몇 시지?"); goal("병동 밖으로 나가자")

func _tick_dream(dt: float) -> void:
	var c := Level.cell(player.global_position)
	if c.x == 20 or (c.x >= 18 and c.y <= 36 and c.y >= 34): S.saw_code = true
	if not F.chase:
		if c.y <= 38: F.chase = true; ghost.show_at(Vector3(29, 0, 91), "chase"); ghost.speed = 1.2; Sfx.play("bang"); Sfx.loop("chase", 0.55); say("…뒤에서, 누가 나온다."); goal("도망쳐")
		return
	chase_t += dt; ghost.speed = 4.3 if c.y <= 27 else 3.3 if c.y <= 32 else 2.6 if chase_t > 22 else 1.25
	if c.y <= 19: # 귀신은 다리에 발을 들이지 않는다
		if not F.voice: F.voice = true; ghost.show_at(Vector3(29, 0, minf(ghost.global_position.z, 46) if ghost.global_position.z > 41 else 41.0)); ghost.mode = "stand"; Sfx.play("whisper", 1.4); say("“……지 마.”", 3)
		player.shake = 0.012
	if c.y <= 15: _fall()

func _fall() -> void:
	var r := begin("fall"); S.fell = true; ghost.show_at(Vector3(29, 0, 41)); Sfx.play("crack"); player.shake = 0.05; await wait(0.55); if r != run: return
	Sfx.play("crack", 1, 0.8); level.collapse(); Sfx.play("fall"); player.shake = 0.03
	player.global_position.z = maxf(player.global_position.z, 29.5)
	move("yaw", 0.0, 0.5); move("pitch", -0.35, 0.5); move("roll", 0.5, 3.0)
	var t := create_tween(); t.tween_property(player, "global_position:y", -10.8, 1.5).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD); t.tween_property(player, "global_position:y", -13.2, 1.1); t.tween_property(player, "global_position:y", -36.0, 0.6)
	await wait(1.5); if r != run: return
	say("저 아래… 불빛?", 1.6); await wait(1.55); if r != run: return
	ui.fade.color.a = 1; Sfx.play("bang"); ui.say("", 0.01); await wait(1.7); if r != run: return
	start_day("fell")

func _caught() -> void:
	var p := phase; var r := begin("caught"); ghost.visible = true; ghost.mode = "stand"; ghost.face(player.global_position); Sfx.play("scream"); red = 1; player.shake = 0.05
	var f := ghost.global_position + (player.global_position - ghost.global_position).normalized() * 0.1; ghost.global_position = f; player.look_at_point(f + Vector3(0, 1.72, 0))
	create_tween().tween_property(player.cam, "fov", 42.0, 0.35); await wait(0.9); player.cam.fov = 70; if r != run: return
	ui.fade.color.a = 1; Sfx.play("bang"); await wait(1.5); if r != run: return
	S.marked = true; start_day("caught" if p == "dream" else "again")

func start_day(why: String) -> void:
	var r := begin("wake"); _reset(); S.wakes += 1; save_game(); ghost.setup("ghost"); level.set_world("day", false); ui.fade.color.a = 1
	player.place(Vector3(27.35, 0, 95.9), 0, 1.1); player.eye = 1.0; player.hold(""); Sfx.play("gasp", 1.5)
	await fade(0, 0.25); if r != run: return
	say("헉……!", 1.5); await wait(1.2); if r != run: return
	move("eye", 1.25, 0.9); await move("pitch", -0.1, 0.9).finished; if r != run: return
	say("아… 꿈." if why != "again" else "또… 꿈? 아니, 어디까지가 꿈이었지.", 2.6); await wait(2.4); if r != run: return
	await move("pitch", -0.9, 0.8).finished; if r != run: return
	say({"fell": "그런데 발바닥이 진흙투성이다.", "caught": "손목에 손가락 자국이 남아 있다.", "again": "손목의 자국이 더 진해졌다.", "load": "창밖이 희뿌옇다. 아침이다."}[why], 3); await wait(2.6); if r != run: return
	move("global_position", Vector3(28.7, 0, 95.4), 1.1); move("eye", 1.6, 1.1); await move("pitch", 0.0, 1.1).finished; if r != run: return
	player.hold("flash"); player.control = true; phase = "day"; goal("다리로 가 보자")

func _bridge_act() -> void:
	if not F.bridge:
		F.bridge = true; var r := run; player.control = false; move("pitch", 0.0, 0.4); move("yaw", 0.0, 0.6); await move("global_position", Vector3(29, 0, 39.3), 1.2).finished; if r != run: return
		say("다리가… 끊어져 있다. 꿈에서처럼." if S.fell else "다리가 끊어져 있다.", 3); await wait(2.6); if r != run: return
		say("낡아서 끊어진 게 아니다. 밧줄이 칼로 잘려 있다.", 3.5); await wait(3); if r != run: return
		await move("pitch", -0.66, 1.2).finished; if r != run: return
		say("저 불빛. 떨어질 때 봤던 그 불빛이다." if S.fell else "절벽 아래에 불빛이 보인다.", 3.5); await wait(2.8); if r != run: return
		move("pitch", 0.0, 0.8); await move("global_position", Vector3(29, 0, 41), 0.8).finished; if r != run: return
		player.control = true; goal("건너편으로 갈 다른 길을 찾자")
		return
	if not F.rope: say("내려가려면 밧줄이 필요하다. 병실에 쓸 만한 게 있을까. 아니면… 지하 연결통로.", 5); return
	level.rope.visible = true; Sfx.play("pick"); _travel(func() -> void: player.place(Level.at(42, 30), 0); goal("배수로를 지나 건너편으로"); say("꿈이 아니었으면 몰랐을 길이다."))

func _travel(f: Callable, p := "day") -> void:
	var r := begin("travel"); await fade(1, 0.8); if r != run: return
	f.call(); phase = p; await wait(0.3); await fade(0, 0.8); if r != run: return
	player.control = true

func go_morgue() -> void: _travel(func() -> void: player.place(Level.at(63, 30), 0); goal("지하를 지나 건너편으로"); Sfx.play("bang", 0.4))
func go_far(route: String) -> void:
	if not S.routes.has(route): S.routes.append(route)
	F.route = route; save_game()
	_travel(func() -> void: player.place(Level.at(10, 9) if route == "배수로" else Level.at(18, 9), -0.75 if route == "배수로" else 0.75); goal("관리동으로 들어가자"); say("건너왔다. 다리를 건너지 않고도."), "far")

func _drawer(i: int) -> void:
	F.drawers.append(i); Sfx.play("door"); create_tween().tween_property(level.drawers[i], "position:z", 0.75, 0.6)
	if F.drawers.size() == 1: say("비어 있다.")
	elif F.drawers.size() == 2: F.clue = true; say("비어 있다. 이름표만 있다. ‘307호. %s 추락. 시신 못 찾음.’" % date(), 5)
	else: F.key = true; Sfx.play("pick"); say("녹슨 열쇠가 있다. 뒤에서 뭔가 끌리는 소리가 난다.")

func _tick_day() -> void:
	var p := player.global_position; var c := Level.cell(p)
	if c.x == 42 and c.y <= 24 and not F.tunnel: F.tunnel = true; _tunnel_scare()
	if c.x >= 60 and c.y <= 25 and not F.stalk: F.stalk = true; ghost.show_at(Level.at(63, 29), "stalk"); ghost.speed = 2.3; Sfx.play("scrape"); say("뒤에 누가 있다. …보고 있으면, 움직이지 않는다.", 5)
	if F.stalk and c.x == 63 and c.y <= 13 and ghost.visible: ghost.visible = false; Sfx.play("whisper")

func _tunnel_scare() -> void:
	var r := run; Sfx.play("key"); level.blackout = true
	for i in 5:
		player.flash_ok = 0.1 if i % 2 == 0 else 0.7; await wait(0.12); if r != run: return
	player.flash_ok = 0; say("손전등이…", 1.5); await wait(1.7); if r != run: return
	ghost.show_at(Vector3(85, 0, minf(player.global_position.z - 3.2, 44.5) if player.global_position.z > 45 else 41.2)); ghost.mode = "stand"; player.flash_ok = 1; Sfx.play("scream", 0.8); red = 0.6; await wait(0.8); if r != run: return
	player.flash_ok = 0; await wait(0.7); if r != run: return
	ghost.visible = false; player.flash_ok = 1; level.blackout = false; say("…손을 뻗고 있었다. 잡으려는 게 아니라, 막으려는 것처럼.", 4.5)

func _fuse(n: Node3D) -> void: n.visible = false; F.fuses += 1; Sfx.play("pick"); say("퓨즈를 주웠다. (%d/2)" % F.fuses); if F.fuses == 2: goal("배전함에 퓨즈를 끼우자")

func _power() -> void:
	if F.fuses < 2: Sfx.play("locked"); say("퓨즈가 두 개 비어 있다. (%d/2)" % F.fuses); goal("퓨즈 두 개를 찾자"); return
	var r := run; player.control = false; create_tween().tween_property(level.lever, "rotation:x", 2.4, 0.5); Sfx.play("power"); await wait(1.6); if r != run: return
	level.powered = true; Sfx.loop("hum", 0.35); player.control = true; say("불이 들어왔다. 창밖은 어느새 밤이다.", 4); goal("경비실 벽의 신문을 확인하자")

func _news() -> void:
	if not level.powered: say("어두워서 읽을 수 없다."); return
	var r := run; await note("요양병원 환자, 다리에서 추락", "%s 밤, 병원 뒤편 흔들다리가 끊어져 307호 환자가 실종됐다.\n\n경찰은 밧줄에서 칼로 자른 흔적을 발견했다.\n\n현장에서는 같은 병실을 쓰던 308호 환자가 발견됐다. 그는 이렇게 말했다.\n\n“꿈을 꾼 것 같아요.”" % date())
	if r != run or F.news: return
	F.news = true; goal("침대에서 잠들자"); say("308호. ……내 방이다.", 4); level.blackout = true; Sfx.play("whisper", 1.3); await wait(0.5); if r != run: return
	ghost.show_at(Vector3(27, 0, 11.4)); level.blackout = false; await wait(1.3); if r != run: return
	level.blackout = true; await wait(0.35); if r != run: return
	ghost.visible = false; level.blackout = false

func start_dream2() -> void:
	var r := begin("sleep"); say("자고 싶지 않다. 그래도 자야 한다.", 2.5); await fade(1, 2.2); if r != run: return
	phase = "dream2"; level.powered = false; level.set_world("dream", true); level.set_on(level.barrier, true); F.cuts = 0; F.ready = false
	player.place(Vector3(29, 0, 22.6), PI, 0); player.hold("knife"); ghost.setup("man"); ghost.show_at(Vector3(29, 0, 36)); await wait(1); await fade(0, 2); if r != run: return
	player.control = true; say("“먼저 건너가 있어 줘서 고마워. 금방 갈게.”", 4); await wait(4); if r != run: return
	say("307호다. 웃고 있다.", 3); create_tween().tween_property(ghost, "position:z", 30.5, 5.0); await wait(3); if r != run: return
	F.ready = true; goal("……"); say("내 손에 칼이 들려 있다.", 4)

func _cut() -> void:
	F.cuts += 1; Sfx.play("crack", 0.6, 1.3); player.shake = 0.02
	if F.cuts == 1: say("“…뭐 하는 거야?”"); return
	if F.cuts == 2: say("“하지 마. 그러지 마.”"); return
	var r := begin("cutting"); ghost.visible = true; ghost.face(player.global_position); goal(""); Sfx.play("crack"); player.look_at_point(ghost.global_position + Vector3.UP * 1.3); await wait(0.7); if r != run: return
	level.collapse(); Sfx.play("fall", 0.7); var t := create_tween(); t.tween_property(ghost, "position:y", -38.0, 2.4).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD); move("global_position", Vector3(29, 0, 23.75), 0.9); move("pitch", -0.85, 1.4)
	await wait(2.3); if r != run: return
	ui.fade.color.a = 1; Sfx.play("bang"); await wait(1.6); if r != run: return
	say("다리를 끊은 건, 나였다.", 4.5); await wait(4.8); if r != run: return
	phase = "end"; capture(false); var other: String = "지하 영안실" if F.route == "배수로" else "배수로"
	ui.show_end("이번에 지나온 길:  %s\n307호의 흔적:  %s\n%s\n\n다음 이야기, 챕터 2.  꿈이 처음으로 거짓말을 한다." % [F.route, "찾음" if F.clue else "놓침", "두 갈래 길을 모두 지나왔다." if S.routes.size() > 1 else "아직 가 보지 않은 길:  " + other])
