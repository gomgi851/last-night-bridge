class_name Level extends Node3D
## 챕터 1 맵. 한 칸 = 2m. 방 배치는 LAYOUT, 소품은 _props()에서 바꾼다.
const C := 2.0
const H := {".": 3.2, "m": 3.2, "s": 2.4, "D": 2.3, ",": 5.0, "g": 0.0, "b": 0.0}
# [왼쪽 x, 위 z, 오른쪽 x, 아래 z, 종류]  . 실내  , 야외  s 터널  m 영안실  g 협곡  b 다리  D 문
const LAYOUT := [
	[11, 2, 14, 5, "."], [15, 4, 15, 4, "D"], [16, 2, 19, 5, "."], [13, 6, 13, 6, "D"],
	[8, 7, 20, 11, ","], [6, 12, 22, 19, "g"], [14, 12, 14, 19, "b"], [10, 20, 18, 27, ","],
	[14, 28, 14, 28, "D"], [11, 29, 17, 32, "."], [14, 33, 14, 33, "D"], [14, 34, 15, 42, "."],
	[13, 36, 13, 36, "D"], [9, 35, 12, 38, "."], [16, 35, 16, 35, "D"], [17, 34, 20, 36, "."],
	[16, 40, 16, 40, "D"], [17, 39, 20, 41, "s"], [14, 43, 14, 43, "D"], [11, 44, 16, 48, "."],
	[42, 20, 42, 30, "s"], [42, 20, 48, 20, "s"], [48, 8, 48, 20, "s"], [45, 17, 46, 19, "s"],
	[60, 20, 67, 27, "m"], [63, 28, 63, 30, "s"], [63, 19, 63, 19, "D"], [63, 10, 63, 18, "s"],
]
var cells := {}
var doors := {}
var lights: Array[Dictionary] = []
var planks: Array[Node3D] = []
var dream_only: Array[Node3D] = []  # 꿈에서만 존재
var day_only: Array[Node3D] = []    # 현실에서만 존재
var bridge: Node3D
var broken: Node3D
var barrier: Node3D
var code_label: Label3D
var rope: Node3D
var fuse_a: Node3D
var fuse_b: Node3D
var lever: Node3D
var drawers: Array[Node3D] = []
var corpse: Node3D
var astar := AStarGrid2D.new()
var world := "dream"
var powered := false
var blackout := false
var clock := 0.0
var glows: Array[Dictionary] = []  # 형광등 불빛과 켜지는 조건

static func at(x: float, z: float, y := 0.0) -> Vector3: return Vector3((x + 0.5) * C, y, (z + 0.5) * C)
static func cell(p: Vector3) -> Vector2i: return Vector2i(floori(p.x / C), floori(p.z / C))
func kind(p: Vector3) -> String: return cells.get(cell(p), "#")

func _ready() -> void:
	for r: Array in LAYOUT:
		for x in range(r[0], r[2] + 1):
			for z in range(r[1], r[3] + 1): cells[Vector2i(x, z)] = r[4]
	_shell(); _bridge(); _doors(); _props(); _lights()
	astar.region = Rect2i(0, 0, 72, 52); astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER; astar.update()
	for x in 72:
		for z in 52: astar.set_point_solid(Vector2i(x, z), cells.get(Vector2i(x, z), "#") in ["#", "g"])

func _shell() -> void:
	var b := Builder.new()
	var floor_of := {".": "floor", ",": "ground", "s": "water", "m": "tile", "D": "floor"}
	var wall_of := {".": "wall", "s": "concrete", "m": "tile", "D": "wall"}
	for c: Vector2i in cells:
		var k: String = cells[c]; var x := c.x * C; var z := c.y * C
		var gorge := k == "g" or k == "b"
		var uvf := Rect2(fposmod(c.x, 2) * 0.5, fposmod(c.y, 2) * 0.5, 0.5, 0.5)
		if not gorge:
			var fk: String = floor_of[k]
			if k == "s" and c.x < 30: fk = "floor"
			b.flat(fk, Vector3(x + 1, 0, z + 1), C, C, uvf)
			if k != ",": b.quad("concrete" if k == "s" else "ceil", Vector3(x, H[k], z), Vector3(x + C, H[k], z), Vector3(x + C, H[k], z + C), Vector3(x, H[k], z + C))
		for d: Vector2i in [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]:
			var nk: String = cells.get(c + d, "#")
			var lo := 0.0; var hi: float = H[k]; var mt: String = wall_of.get(k, "")
			if gorge:
				if nk == "g" or nk == "b": continue
				lo = -40.0; hi = 8.0 if nk == "#" else 0.0; mt = "rock"
			elif k == ",":
				if nk in ["g", "b", ","]: continue
				var nz := c.y + d.y
				if nz == 28 or nz == 6: mt = "brick"
				else: mt = "forest"; hi = 8.0
				if nk == "D": lo = H.D
			elif nk != "#":
				if nk == "," or H[nk] >= hi: continue
				lo = H[nk]
			# 칸 안쪽에서 바라본 벽면
			var mid := Vector3(x + 1 + d.x, 0, z + 1 + d.y); var right := Vector3(-d.y, 0, d.x)
			var l := mid - right; var r2 := mid + right
			var u0 := (l.x + l.z) / 4.0; var u1 := (r2.x + r2.z) / 4.0
			var v0 := 1.0 - hi / 3.2; var v1 := 1.0 - lo / 3.2
			if mt in ["rock", "forest", "brick", "concrete", "tile"]:
				var q := 8.0 if mt in ["rock", "forest"] else 2.0
				v0 = -hi / q; v1 = -lo / q
				if q == 2.0: u0 *= 2.0; u1 *= 2.0
			b.quad(mt, l + Vector3.UP * lo, r2 + Vector3.UP * lo, r2 + Vector3.UP * hi, l + Vector3.UP * hi, Rect2(u0, v0, u1 - u0, v1 - v0))
		if k == "D":
			var along_z: bool = cells.get(c + Vector2i(0, 1), "#") != "#"
			for s in [-1, 1]:
				var off := Vector3(s * 0.85, 1.15, 0) if along_z else Vector3(0, 1.15, s * 0.85)
				b.box("door", Vector3(x + 1, 0, z + 1) + off, Vector3(0.3, 2.3, 2.02) if along_z else Vector3(2.02, 2.3, 0.3))
	# 절벽 아래 배수로 입구: 꿈에서 떨어질 때 보이는 불빛
	b.box("concrete", Vector3(29, -9.6, 24.2), Vector3(3.4, 0.4, 0.8)); b.box("concrete", Vector3(29, -12.4, 24.3), Vector3(3.4, 0.4, 1.0))
	for s in [-1, 1]: b.box("concrete", Vector3(29 + s * 1.5, -11, 24.2), Vector3(0.4, 2.6, 0.8))
	b.plate("lamp", Vector3(29, -11, 24.06), 2.6, 2.4, 0)
	var mi := b.build(); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	add_child(mi); mi.add_child(Builder.body_from(mi.mesh))
	# 협곡 가장자리 울타리(다리 폭만 비움)
	for z in [24.0, 40.0]:
		add_child(Builder.box_body(Vector3(16, 4, 0.2), Vector3(20, 2, z))); add_child(Builder.box_body(Vector3(16, 4, 0.2), Vector3(38, 2, z)))
	for x in [27.95, 30.05]: add_child(Builder.box_body(Vector3(0.1, 4, 16), Vector3(x, 2, 32)))
	var f := Builder.new()
	for z in [24.3, 39.7]:
		for i in 7:
			for s in [-1, 1]:
				var fx: float = 29 + s * (2.2 + i * 1.7)
				f.box("wood", Vector3(fx, 0.5, z + (0.4 if z > 30 else -0.4)), Vector3(0.12, 1.0, 0.12))
				if i < 6 and (i + s) % 3 != 0: f.box("wood", Vector3(fx + s * 0.85, 0.75, z + (0.4 if z > 30 else -0.4)), Vector3(1.7, 0.1, 0.05), Basis(Vector3.BACK, 0.05 * (i % 3 - 1)))
	add_child(f.build())

func _bridge() -> void:
	var st := Builder.new()
	for z in [23.8, 40.2]:
		for x in [28.05, 29.95]: st.box("wood", Vector3(x, 0.75, z), Vector3(0.2, 1.7, 0.2))
	add_child(st.build())
	bridge = Node3D.new(); add_child(bridge)
	for i in 34:
		var p := Builder.new(); p.box("wood", Vector3.ZERO, Vector3(1.75 + 0.12 * (i % 3), 0.07, 0.4), Basis(Vector3.UP, 0.03 * (i % 4 - 1.5)))
		var n := p.build(); n.position = Vector3(29, -0.05, 24.24 + i * 0.47); bridge.add_child(n); planks.append(n)
	var r := Builder.new()
	for x in [28.05, 29.95]:
		for i in 8:
			var za := 24.0 + i * 2; var ya := 1.4 - 0.45 * sin(PI * i / 8.0); var yb := 1.4 - 0.45 * sin(PI * (i + 1) / 8.0)
			r.box("sheet", Vector3(x, (ya + yb) / 2, za + 1), Vector3(0.05, 0.05, 2.04), Basis(Vector3.RIGHT, atan2(ya - yb, 2.0)))
			r.box("sheet", Vector3(x, ya / 2, za), Vector3(0.03, ya, 0.03))
	var ropes := r.build(); ropes.name = "Ropes"; bridge.add_child(ropes)
	bridge.add_child(Builder.box_body(Vector3(2.2, 0.2, 16.2), Vector3(29, -0.1, 32)))
	broken = Node3D.new(); add_child(broken)
	var k := Builder.new()
	for i in 3: k.box("wood", Vector3(29, -0.05, 39.8 - i * 0.5), Vector3(1.8, 0.07, 0.4), Basis(Vector3.BACK, 0.07 * i))
	for i in 7: k.box("wood", Vector3(29.1, -0.8 - i * 0.55, 38.2 - i * 0.05), Vector3(1.7, 0.4, 0.07), Basis(Vector3.BACK, 0.12 * sin(i * 2.0)))
	for i in 5: k.box("wood", Vector3(28.9, -0.5 - i * 0.6, 24.25), Vector3(1.7, 0.4, 0.07), Basis(Vector3.BACK, 0.14 * cos(i * 3.0)))
	for x in [28.05, 29.95]:
		k.box("sheet", Vector3(x, 1.2, 39.85), Vector3(0.05, 0.05, 0.6), Basis(Vector3.RIGHT, 0.5)); k.box("sheet", Vector3(x, -2.0, 38.15), Vector3(0.05, 5, 0.05))
	broken.add_child(k.build())
	rope = Node3D.new(); add_child(rope)
	var q := Builder.new(); q.box("sheet", Vector3(29.95, 0.5, 39.95), Vector3(0.3, 0.14, 0.3)); q.box("sheet", Vector3(30.0, 0.2, 39.5), Vector3(0.08, 0.08, 1.1), Basis(Vector3.RIGHT, -0.5)); q.box("sheet", Vector3(30.0, -6, 38.95), Vector3(0.08, 12, 0.08))
	rope.add_child(q.build())
	barrier = Node3D.new(); add_child(barrier)
	for z in [23.9, 40.0]: barrier.add_child(Builder.box_body(Vector3(2.2, 4, 0.2), Vector3(29, 2, z)))

func _doors() -> void:
	_door("front", "door", at(14, 28), true); _door("service", "steel_door", at(16, 40), false)
	_door("office", "door", at(13, 6), true); _door("morgue", "steel_door", at(63, 19), true)

func _door(id: String, mdl: String, p: Vector3, along_z: bool) -> void:
	var piv := Node3D.new(); add_child(piv)
	piv.position = p + (Vector3(-0.7, 0, 0) if along_z else Vector3(0, 0, 0.7)); piv.rotation.y = 0.0 if along_z else PI / 2
	piv.add_child(Mats.model(mdl))
	var body := Builder.box_body(Vector3(1.4, 2.3, 0.12), Vector3(0.7, 1.15, 0)); piv.add_child(body)
	doors[id] = {"piv": piv, "body": body, "base": piv.rotation.y, "open": false}

func set_door(id: String, open: bool, snap := false) -> void:
	var d: Dictionary = doors[id]; d.open = open
	for s in d.body.get_children(): s.set_deferred("disabled", open)
	var a: float = d.base + (1.75 if open else 0.0)
	if snap: d.piv.rotation.y = a
	else: create_tween().tween_property(d.piv, "rotation:y", a, 0.7).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)

func prop(n: String, p: Vector3, ry := 0.0, col := Vector3.ZERO) -> Node3D:
	var s := Mats.model(n); add_child(s); s.position = p; s.rotation.y = ry
	if col != Vector3.ZERO: s.add_child(Builder.box_body(col, Vector3(0, col.y / 2, 0)))
	return s

func label(text: String, p: Vector3, ry: float, size: int, col: Color) -> Label3D:
	var l := Label3D.new(); l.text = text; l.font = UI.font_ui(); l.font_size = size; l.pixel_size = 0.005; l.outline_size = 0
	l.modulate = col; l.shaded = true; l.position = p; l.rotation.y = ry; l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST; l.alpha_cut = Label3D.ALPHA_CUT_DISCARD; add_child(l); return l

func _props() -> void:
	# 병실 308 (x 22~34, z 88~98)
	prop("bed", Vector3(27.3, 0, 95.4), 0, Vector3(1, 1.2, 2.1)); prop("bed", Vector3(23.4, 0, 95.4), 0, Vector3(1, 1.2, 2.1))
	prop("screen", Vector3(25.3, 0, 94.8), PI / 2, Vector3(3, 1.9, 0.4)); prop("screen", Vector3(24.6, 0, 91.2), PI / 2 + 0.25, Vector3(3, 1.9, 0.4))
	prop("cart", Vector3(26.3, 0, 88.6), 0, Vector3(1.1, 1, 0.6)); prop("wheelchair", Vector3(32.6, 0, 96.6), -2.4, Vector3(0.7, 1, 0.8))
	for i in 5: prop("locker", Vector3(33.7, 0, 89.3 + i * 0.52), -PI / 2, Vector3(0.52, 2, 0.5))
	_lamp(Vector3(29.2, 2.7, 90.5), 0.06, func() -> bool: return false)
	# 복도, 로비, 간호사실, 기록실
	prop("gurney", Vector3(31.2, 0, 76.5), 0.08, Vector3(0.75, 1, 2)); prop("wheelchair", Vector3(28.8, 0, 70.4), 2.2, Vector3(0.7, 1, 0.8))
	_lamp(Vector3(30, 2.7, 72), PI / 2, func() -> bool: return true); _lamp(Vector3(30, 2.7, 81), PI / 2, func() -> bool: return world == "dream")
	for p: Vector3 in [Vector3(29, 2.7, 62), Vector3(21, 2.7, 74), Vector3(37, 2.7, 71)]: _lamp(p, PI / 2, func() -> bool: return false)
	for i in 3: prop("chair", Vector3(23 + i * 0.7, 0, 65.4), PI, Vector3(0.45, 1, 0.45))
	prop("desk", Vector3(33.6, 0, 60.2), -PI / 2, Vector3(1.5, 0.8, 0.7)); prop("shelf", Vector3(24, 0, 58.5), 0, Vector3(1.3, 1.9, 0.5))
	prop("desk", Vector3(19.4, 0, 71.6), PI / 2, Vector3(1.5, 0.8, 0.7)); prop("chair", Vector3(20.5, 0, 71.9), -PI / 2 - 0.4); prop("shelf", Vector3(21.5, 0, 77.4), PI, Vector3(1.3, 1.9, 0.5))
	for i in 3: prop("shelf", Vector3(35.5 + i * 1.5, 0, 73.5), PI, Vector3(1.3, 1.9, 0.5))
	prop("shelf", Vector3(35.2, 0, 82.8 + 0.4), PI, Vector3(1.3, 1.9, 0.5)); prop("ladder", Vector3(41.7, -0.6, 81), -PI / 2)
	# 배수로
	corpse = Mats.model("ghost"); add_child(corpse); corpse.position = Vector3(92, -0.78, 34.5); corpse.rotation.y = 0.0
	for n in [["Head", Vector3(0.6, 0.3, 0.25)], ["ArmL", Vector3(-0.2, 0, 0.15)], ["ArmR", Vector3(-0.3, 0, -0.2)], ["LegL", Vector3(-2.2, 0.2, 0)], ["LegR", Vector3(-1.5, -0.35, 0)], ["ShinL", Vector3(1.75, 0, 0)], ["Body", Vector3(-0.1, 0, 0.14)]]: corpse.find_child(n[0], true, false).rotation = n[1]
	prop("ladder", at(48, 8, -0.4) + Vector3(0, 0, -0.9)); prop("wheelchair", Vector3(90.8, -0.05, 35.6), 0.7, Vector3(0.7, 1, 0.8))
	# 영안실 (x 120~136, z 40~56)
	for i in 5:
		var u := prop("morgue", Vector3(121.0, 0, 43 + i * 2.2), PI / 2, Vector3.ZERO); u.add_child(Builder.box_body(Vector3(0.96, 2.4, 1), Vector3(0, 1.2, -0.5)))
		if i % 2 == 0: drawers.append(u.find_child("Drawer1", true, false))
	for p: Vector3 in [Vector3(125, 0, 45), Vector3(129.5, 0, 48.5), Vector3(125.2, 0, 51.5), Vector3(133, 0, 44)]: prop("gurney", p, 0.2 * (int(p.x) % 3), Vector3(0.75, 1, 2))
	prop("shelf", Vector3(135.6, 0, 50), -PI / 2, Vector3(1.3, 1.9, 0.5)); _lamp(Vector3(127, 2.7, 48), 0.0, func() -> bool: return true); prop("ladder", at(63, 10, -0.4) + Vector3(0, 0, -0.9))
	# 건너편 관리동
	prop("bed", Vector3(23, 0, 5.3), 0, Vector3(1, 1.2, 2.1)); prop("desk", Vector3(28.7, 0, 4.6), 0, Vector3(1.5, 0.8, 0.7)); prop("chair", Vector3(28.5, 0, 5.5), PI)
	prop("locker", Vector3(22.3, 0, 9.5), PI / 2, Vector3(0.52, 2, 0.5)); prop("generator", Vector3(36, 0, 5), 0, Vector3(2.1, 1.8, 1)); prop("shelf", Vector3(39.6, 0, 9), -PI / 2, Vector3(1.3, 1.9, 0.5))
	var fb := prop("fusebox", Vector3(33.6, 1.5, 4.0), 0); lever = fb.find_child("Lever", true, false)
	fuse_a = prop("fuse", Vector3(28.95, 0.77, 4.65), 0.5); fuse_b = prop("fuse", Vector3(39.5, 0.72, 8.8), 1.3)
	for p: Vector3 in [Vector3(26, 2.7, 8), Vector3(36, 2.7, 8)]: _lamp(p, 0.0, func() -> bool: return powered)
	# 나무
	var r := RandomNumberGenerator.new(); r.seed = 5
	for i in 30:
		var south := i < 16; var x := r.randf_range(20.5, 37.5) if south else r.randf_range(16.5, 41.5); var z := r.randf_range(42, 54) if south else r.randf_range(15.5, 22.5)
		if absf(x - 29) < 2.6 or (not south and absf(x - 27) < 3) or (not south and absf(x - 21) < 1.6) or (not south and absf(x - 37) < 1.6): continue
		var t := prop("tree", Vector3(x, 0, z), r.randf() * 3); t.scale = Vector3.ONE * r.randf_range(0.8, 1.35); t.add_child(Builder.box_body(Vector3(0.3, 3, 0.3), Vector3(0, 1.5, 0)))
	# 벽 장식
	var d := Builder.new()
	for p: Vector3 in [Vector3(28.3, 0.012, 91), Vector3(29.2, 0.013, 92.6), Vector3(30.6, 0.012, 91.6), Vector3(29.5, 0.014, 89.4), Vector3(30, 0.012, 78), Vector3(29.4, 0.013, 74.5), Vector3(29.6, 0.012, 63), Vector3(128, 0.012, 50), Vector3(127, 0.013, 43)]: d.flat("blood", p, 1.1, 0.9)
	for p: Array in [[Vector3(22.02, 1.8, 90), PI / 2], [Vector3(22.02, 1.8, 95.5), PI / 2], [Vector3(24.5, 1.9, 58.02), 0.0], [Vector3(33, 1.9, 58.02), 0.0], [Vector3(24, 2, 55.98), PI], [Vector3(34, 2, 55.98), PI], [Vector3(23, 1.8, 14.02), 0.0], [Vector3(35, 1.8, 14.02), 0.0]]: d.plate("window", p[0], 1.3, 1.6, p[1])
	d.plate("keypad", Vector3(31.97, 1.35, 82.6), 0.3, 0.42, -PI / 2); d.plate("panel", Vector3(30.7, 1.5, 88.03), 0.4, 0.6, 0)
	d.plate("news", Vector3(24.8, 1.6, 4.03), 0.7, 0.85, 0); d.plate("news", Vector3(25.7, 1.5, 4.03), 0.4, 0.5, 0); d.plate("news", Vector3(22.03, 1.5, 7.5), 0.4, 0.5, PI / 2)
	d.plate("news", Vector3(18.03, 1.6, 74.5), 0.5, 0.6, PI / 2)
	add_child(d.build())
	label("308", Vector3(27.4, 1.9, 85.97), PI, 90, Color(0.75, 0.72, 0.6)); label("비상구", Vector3(29, 2.7, 58.05), 0, 60, Color(0.3, 1, 0.5)).shaded = false
	label("영안실", Vector3(127, 2.75, 56 - 0.03), PI, 70, Color(0.2, 0.25, 0.23)); label("기록실", Vector3(31.97, 1.7, 73), -PI / 2, 40, Color(0.12, 0.1, 0.08)); label("지하 연결통로", Vector3(31.97, 1.85, 82.6), -PI / 2, 30, Color(0.12, 0.1, 0.08))
	code_label = label("0000", Vector3(41.95, 1.5, 71), -PI / 2, 190, Color(0.55, 0.02, 0.02)); code_label.font = UI.font_blood(); dream_only.append(code_label)
	dream_only.append(label("그날을  잊지 마", Vector3(41.95, 0.8, 71), -PI / 2, 60, Color(0.5, 0.02, 0.02)))
	var s := Builder.new(); s.plate("scrape", Vector3(41.95, 1.45, 71), 2.6, 1.6, -PI / 2); var sn := s.build(); add_child(sn); day_only.append(sn)
	var mo := Builder.new(); mo.plate("moon", Vector3(46, 40, -40), 11, 11, 0); var mn := mo.build(); add_child(mn); dream_only.append(mn)
	for p: Vector3 in [Vector3(27.6, 1.0, 40.4), Vector3(30.4, 1.0, 23.5)]: var ln := prop("lantern", p); dream_only.append(ln)

func _light(p: Vector3, col: Color, e: float, rng: float, when: Callable, flick := 0.0) -> OmniLight3D:
	var l := OmniLight3D.new(); l.position = p; l.light_color = col; l.light_energy = e; l.omni_range = rng; l.shadow_enabled = true; l.light_specular = 0.0; l.omni_attenuation = 1.2
	l.distance_fade_enabled = true; l.distance_fade_begin = 32; l.distance_fade_length = 6; add_child(l)
	lights.append({"n": l, "e": e, "when": when, "f": flick, "s": randf() * 50}); return l

func _lights() -> void:
	var dream := func() -> bool: return world == "dream"
	var day := func() -> bool: return world == "day"
	var any := func() -> bool: return true
	var pw := func() -> bool: return powered
	_light(Vector3(30, 2.5, 72), Color(0.7, 1, 0.75), 1.2, 7, any, 0.8); _light(Vector3(30, 2.5, 81), Color(0.7, 1, 0.75), 0.5, 5, dream, 1.0)
	_light(Vector3(29, 2.4, 58.8), Color(0.2, 1, 0.45), 1.3, 5, any); _light(Vector3(40.5, 2.2, 71), Color(1, 0.12, 0.08), 2.0, 6, dream, 0.3)
	_light(Vector3(28, 1.1, 40.9), Color(1, 0.62, 0.28), 2.4, 8, dream, 0.25); _light(Vector3(30.1, 1.1, 23.1), Color(1, 0.62, 0.28), 2.4, 8, dream, 0.25)
	_light(Vector3(29, -11, 25.6), Color(1, 0.75, 0.4), 5, 11, any, 0.1)
	for p: Vector3 in [Vector3(23.2, 1.9, 90), Vector3(23.2, 1.9, 95.5)]: _light(p, Color(0.72, 0.82, 0.9), 1.6, 8, day)
	for p: Vector3 in [Vector3(24.5, 1.9, 59.2), Vector3(33, 1.9, 59.2)]: _light(p, Color(0.72, 0.82, 0.9), 1.4, 7, day)
	_light(at(42, 29, 2.0), Color(1, 0.75, 0.45), 1.4, 7, any, 0.5); _light(at(48, 9, 2.0), Color(0.7, 0.85, 0.95), 1.6, 8, any)
	_light(Vector3(127, 2.5, 48), Color(0.7, 0.95, 1), 1.5, 9, any, 0.9); _light(at(63, 11, 2.0), Color(0.7, 0.85, 0.95), 1.6, 8, any)
	_light(Vector3(26, 2.5, 8), Color(1, 0.86, 0.6), 2.6, 10, pw, 0.12); _light(Vector3(36, 2.5, 8), Color(1, 0.86, 0.6), 2.6, 10, pw, 0.12)

func set_on(n: Node3D, on: bool) -> void:
	n.visible = on
	for s in n.find_children("*", "CollisionShape3D", true, false): s.set_deferred("disabled", not on)

## 꿈과 현실을 바꾼다. whole: 다리가 멀쩡한가
func set_world(w: String, whole: bool) -> void:
	world = w; blackout = false
	for n in dream_only: n.visible = w == "dream"
	for n in day_only: n.visible = w != "dream"
	set_on(bridge, whole); broken.visible = not whole; set_on(barrier, not whole)
	for i in planks.size(): planks[i].position = Vector3(29, -0.05, 24.24 + i * 0.47); planks[i].rotation = Vector3.ZERO
	bridge.get_node("Ropes").visible = true

func collapse() -> void:
	bridge.get_node("Ropes").visible = false
	for p in planks:
		var t := create_tween().set_parallel(); var dl := randf() * 0.5
		t.tween_property(p, "position:y", -42.0, 2.6).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD).set_delay(dl)
		t.tween_property(p, "rotation", Vector3(randf_range(-9, 9), randf_range(-4, 4), randf_range(-9, 9)), 2.6).set_delay(dl)

func _lamp(p: Vector3, ry: float, when: Callable) -> void: glows.append({"n": prop("lamp", p, ry).find_child("Glow", true, false), "when": when})

func _process(dt: float) -> void:
	clock += dt
	for g in glows: g.n.visible = g.when.call() and not blackout
	for l in lights:
		var on: bool = l.when.call() and not blackout
		var k := 1.0
		if l.f > 0.0:
			var q: float = clock * 9.0 + l.s
			var n := sin(q) * sin(q * 2.31 + 1.0) * sin(q * 0.37)
			k = 1.0 - l.f * maxf(0.0, n) * 1.6
			if l.f > 0.7 and sin(q * 0.21) > 0.93: k = 0.05
		l.n.visible = on; l.n.light_energy = l.e * maxf(k, 0.0)
