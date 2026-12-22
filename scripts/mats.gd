class_name Mats
## 텍스처 이름 → 공유 재질. 블렌더 모델의 재질 이름도 같은 규칙을 따른다.
static var cache := {}
const CUTOUT := ["tree", "blood", "scrape", "moon", "w_hair", "handprint", "bloodtrail", "papers"]
const WET := {"w_face": 0.3, "w_maw": 0.25, "w_teeth": 0.3, "gore": 0.3, "blood": 0.3, "water": 0.25}
const GLOW := {"lamp": 1.6, "moon": 1.0}

static func of(n: String) -> StandardMaterial3D:
	if cache.has(n): return cache[n]
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://textures/%s.png" % n)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.roughness = 1.0
	m.metallic_specular = 0.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if n.begins_with("w_"): # 귀신은 매끈한 고해상도 텍스처
		m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	if n in WET:
		m.roughness = WET[n]; m.metallic_specular = 0.6
	if n == "w_face":
		m.normal_enabled = true; m.normal_texture = load("res://textures/w_nrm.png"); m.normal_scale = 0.6
	if n == "w_void":
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.albedo_color = Color.BLACK; m.disable_fog = true
	if n in CUTOUT:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = 0.5
	if GLOW.has(n):
		m.emission_enabled = true
		m.emission_texture = m.albedo_texture
		m.emission_energy_multiplier = GLOW[n]
	if n == "moon": m.disable_fog = true
	cache[n] = m
	return m

static func model(n: String) -> Node3D:
	var s: Node3D = load("res://models/%s.glb" % n).instantiate()
	for mi: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			mi.set_surface_override_material(i, of(src.resource_name if src else "metal"))
	return s
