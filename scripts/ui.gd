class_name UI extends CanvasLayer
signal note_closed
signal code_done(v: String)
signal menu(id: String)
var fade := ColorRect.new()
var sub := Label.new()
var obj := Label.new()
var prompt := Label.new()
var dot := Label.new()
var panel: Control
var title: Control
var pause: Control
var sub_t := 0.0
var typed := ""
var note_open := false
var code_open := false
var opened_at := 0
static var f_ui: SystemFont
static var f_old: SystemFont

static func font_ui() -> SystemFont:
	if not f_ui: f_ui = SystemFont.new(); f_ui.font_names = PackedStringArray(["Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans CJK KR", "sans-serif"]); f_ui.font_weight = 600
	return f_ui
static func font_old() -> SystemFont:
	if not f_old: f_old = SystemFont.new(); f_old.font_names = PackedStringArray(["Batang", "AppleMyungjo", "Noto Serif CJK KR", "serif"])
	return f_old

static func font_blood() -> SystemFont:
	var f := SystemFont.new(); f.font_names = PackedStringArray(["Gungsuh", "Batang", "serif"]); f.font_weight = 700; return f

func _style(l: Label, size: int, col: Color, f: Font = null) -> Label:
	l.add_theme_font_override("font", f if f else font_ui()); l.add_theme_font_size_override("font_size", size); l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9)); l.add_theme_constant_override("shadow_offset_x", 2); l.add_theme_constant_override("shadow_offset_y", 2); l.mouse_filter = Control.MOUSE_FILTER_IGNORE; return l

func _anchor(c: Control, l: float, t: float, r: float, b: float) -> void: c.anchor_left = l; c.anchor_top = t; c.anchor_right = r; c.anchor_bottom = b; c.offset_left = 0; c.offset_top = 0; c.offset_right = 0; c.offset_bottom = 0

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	add_child(_style(dot, 20, Color(1, 1, 1, 0.35))); dot.text = "·"; _anchor(dot, 0.4, 0.45, 0.6, 0.55); dot.horizontal_alignment = 1; dot.vertical_alignment = 1
	add_child(_style(obj, 19, Color(0.85, 0.82, 0.7, 0.85))); _anchor(obj, 0.03, 0.035, 0.7, 0.1)
	add_child(_style(prompt, 22, Color(1, 0.95, 0.8))); _anchor(prompt, 0.2, 0.71, 0.8, 0.77); prompt.horizontal_alignment = 1
	fade.color = Color.BLACK; fade.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(fade); _anchor(fade, 0, 0, 1, 1)
	add_child(_style(sub, 26, Color(0.94, 0.92, 0.86))); _anchor(sub, 0.12, 0.78, 0.88, 0.93); sub.horizontal_alignment = 1; sub.vertical_alignment = 1; sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

func say(t: String, s := 3.5) -> void: sub.text = t; sub_t = s
func _process(dt: float) -> void:
	if sub_t > 0 and not get_tree().paused:
		sub_t -= dt
		if sub_t <= 0: sub.text = ""

func _btn(t: String, id: String) -> Button:
	var b := Button.new(); b.text = t; b.flat = true; b.alignment = HORIZONTAL_ALIGNMENT_LEFT; b.add_theme_font_override("font", font_ui()); b.add_theme_font_size_override("font_size", 25)
	b.add_theme_color_override("font_color", Color(0.86, 0.83, 0.72)); b.add_theme_color_override("font_hover_color", Color(0.95, 0.25, 0.18)); b.add_theme_color_override("font_focus_color", Color(0.95, 0.25, 0.18))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new()); b.pressed.connect(func() -> void: menu.emit(id)); return b

func show_title(has_save: bool) -> void:
	hide_all(); title = Control.new(); title.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(title); _anchor(title, 0, 0, 1, 1)
	var t := _style(Label.new(), 76, Color(0.88, 0.85, 0.74), font_old()); t.text = "어젯밤의 다리"; title.add_child(t); _anchor(t, 0.06, 0.1, 0.95, 0.24)
	var v := VBoxContainer.new(); title.add_child(v); _anchor(v, 0.055, 0.64, 0.5, 0.95); v.add_theme_constant_override("separation", 4)
	if has_save: v.add_child(_btn("이어하기", "continue"))
	v.add_child(_btn("처음부터" if has_save else "시작하기", "new")); v.add_child(_btn("종료", "quit"))
	var h := _style(Label.new(), 16, Color(0.7, 0.68, 0.6, 0.8)); h.text = "WASD 이동   Shift 달리기   마우스 시선\nE 조사   F 손전등   Esc 메뉴"; title.add_child(h); _anchor(h, 0.064, 0.245, 0.9, 0.33)
	(v.get_child(0) as Button).grab_focus()

func show_pause(on: bool, sens := 0.0022, cb := Callable()) -> void:
	if pause: pause.queue_free(); pause = null
	if not on: return
	pause = ColorRect.new(); pause.color = Color(0, 0, 0, 0.78); add_child(pause); _anchor(pause, 0, 0, 1, 1)
	var v := VBoxContainer.new(); pause.add_child(v); _anchor(v, 0.36, 0.3, 0.7, 0.8); v.add_theme_constant_override("separation", 8)
	v.add_child(_btn("계속하기", "resume")); v.add_child(_btn("마지막으로 깨어난 곳에서", "continue")); v.add_child(_btn("타이틀로", "title"))
	var l := _style(Label.new(), 18, Color(0.8, 0.78, 0.7)); l.text = "마우스 감도"; v.add_child(l)
	var s := HSlider.new(); s.min_value = 0.0006; s.max_value = 0.006; s.step = 0.0001; s.value = sens; s.custom_minimum_size.y = 32; s.value_changed.connect(cb); v.add_child(s)
	(v.get_child(0) as Button).grab_focus()

func show_note(head: String, body: String, dark := false) -> void:
	_panel(Color(0.72, 0.68, 0.55) if not dark else Color(0.05, 0.05, 0.05), Vector2(560, 560)); note_open = true; opened_at = Time.get_ticks_msec()
	var ink := Color(0.13, 0.1, 0.08) if not dark else Color(0.85, 0.82, 0.74)
	for q in [[head, 28, 0.07, 0.17], [body, 20, 0.2, 0.88], ["E  닫기", 16, 0.91, 0.97]]:
		var l := Label.new(); l.text = q[0]; l.add_theme_font_override("font", font_old() if q[1] != 16 else font_ui()); l.add_theme_font_size_override("font_size", q[1]); l.add_theme_color_override("font_color", ink); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if q[1] == 20: l.add_theme_constant_override("line_spacing", 9)
		panel.get_child(0).add_child(l); _anchor(l, 0.09, q[2], 0.91, q[3])

func _panel(col: Color, size: Vector2) -> void:
	panel = ColorRect.new(); panel.color = Color(0, 0, 0, 0.6); add_child(panel); _anchor(panel, 0, 0, 1, 1)
	var c := ColorRect.new(); c.color = col; panel.add_child(c); c.anchor_left = 0.5; c.anchor_right = 0.5; c.anchor_top = 0.5; c.anchor_bottom = 0.5
	c.offset_left = -size.x / 2; c.offset_right = size.x / 2; c.offset_top = -size.y / 2; c.offset_bottom = size.y / 2

func show_code() -> void:
	_panel(Color(0.2, 0.25, 0.22), Vector2(300, 460)); code_open = true; typed = ""; opened_at = Time.get_ticks_msec()
	var d := _style(Label.new(), 44, Color(1, 0.25, 0.18)); d.name = "Disp"; d.text = "_ _ _ _"; d.horizontal_alignment = 1; panel.get_child(0).add_child(d); _anchor(d, 0, 0.05, 1, 0.2)
	var g := GridContainer.new(); g.columns = 3; panel.get_child(0).add_child(g); _anchor(g, 0.1, 0.24, 0.9, 0.95); g.add_theme_constant_override("h_separation", 8); g.add_theme_constant_override("v_separation", 8)
	for k in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "지움", "0", "닫기"]:
		var b := Button.new(); b.text = k; b.add_theme_font_override("font", font_ui()); b.add_theme_font_size_override("font_size", 22); b.size_flags_horizontal = 3; b.size_flags_vertical = 3; b.focus_mode = Control.FOCUS_NONE; b.pressed.connect(press.bind(k)); g.add_child(b)

func press(k: String) -> void:
	if not code_open: return
	if k == "닫기": close_panel(); code_done.emit(""); return
	typed = typed.left(-1) if k == "지움" else (typed + k).left(4)
	Sfx.play("key")
	var s := ""
	for i in 4: s += (typed[i] if i < typed.length() else "_") + " "
	panel.get_child(0).get_node("Disp").text = s.strip_edges()
	if typed.length() == 4: var v := typed; close_panel(); code_done.emit(v)

func close_panel() -> void:
	if panel: panel.queue_free(); panel = null
	note_open = false; code_open = false

func _input(e: InputEvent) -> void:
	if not e.is_pressed() or e.is_echo() or Time.get_ticks_msec() - opened_at < 250: return
	if note_open and (e.is_action("use") or e.is_action("ui_cancel") or e is InputEventMouseButton): get_viewport().set_input_as_handled(); close_panel(); note_closed.emit()
	elif code_open and e is InputEventKey:
		var u: int = e.unicode
		if u >= 48 and u <= 57: press(char(u))
		elif e.keycode == KEY_BACKSPACE: press("지움")
		elif e.keycode == KEY_ESCAPE: press("닫기")
		get_viewport().set_input_as_handled()

func show_end(body: String) -> void:
	hide_all(); title = Control.new(); add_child(title); _anchor(title, 0, 0, 1, 1)
	var t := _style(Label.new(), 52, Color(0.88, 0.85, 0.74), font_old()); t.text = "챕터 1  끝"; title.add_child(t); _anchor(t, 0.12, 0.13, 0.9, 0.25)
	var b := _style(Label.new(), 21, Color(0.8, 0.77, 0.68)); b.text = body; b.add_theme_constant_override("line_spacing", 11); b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; title.add_child(b); _anchor(b, 0.12, 0.28, 0.88, 0.66)
	var v := VBoxContainer.new(); title.add_child(v); _anchor(v, 0.115, 0.7, 0.6, 0.95)
	v.add_child(_btn("그날 아침으로 돌아가 다른 길 가기", "continue")); v.add_child(_btn("타이틀로", "title"))

func hide_all() -> void:
	close_panel(); show_pause(false)
	if title: title.queue_free(); title = null
	sub.text = ""; obj.text = ""; prompt.text = ""
