class_name Builder
## 사각형과 상자를 재질별 메시로 묶는다.
var parts := {}

func quad(m: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3, uv := Rect2(0, 0, 1, 1)) -> void:
	# a,b = 아래 왼쪽/오른쪽, c,d = 위 오른쪽/왼쪽 (보이는 쪽 기준)
	if not parts.has(m): parts[m] = [PackedVector3Array(), PackedVector3Array(), PackedVector2Array(), PackedInt32Array()]
	var g: Array = parts[m]
	var k: int = g[0].size()
	var n := (b - a).cross(d - a).normalized()
	g[0].append_array([a, b, c, d]); g[1].append_array([n, n, n, n])
	var e := uv.end
	g[2].append_array([Vector2(uv.position.x, e.y), e, Vector2(e.x, uv.position.y), uv.position])
	g[3].append_array([k, k + 2, k + 1, k, k + 3, k + 2]) # 고도는 시계 방향이 앞면

func box(m: String, c: Vector3, s: Vector3, basis := Basis(), fit := false) -> void:
	var p := func(x: int, y: int, z: int) -> Vector3: return c + basis * (Vector3(x, y, z) * s * 0.5)
	var r := func(u: float, v: float) -> Rect2: return Rect2(0, 0, 1, 1) if fit else Rect2(0, 0, u * 0.5, v * 0.5)
	quad(m, p.call(-1,-1,1), p.call(1,-1,1), p.call(1,1,1), p.call(-1,1,1), r.call(s.x, s.y))
	quad(m, p.call(1,-1,-1), p.call(-1,-1,-1), p.call(-1,1,-1), p.call(1,1,-1), r.call(s.x, s.y))
	quad(m, p.call(1,-1,1), p.call(1,-1,-1), p.call(1,1,-1), p.call(1,1,1), r.call(s.z, s.y))
	quad(m, p.call(-1,-1,-1), p.call(-1,-1,1), p.call(-1,1,1), p.call(-1,1,-1), r.call(s.z, s.y))
	quad(m, p.call(-1,1,1), p.call(1,1,1), p.call(1,1,-1), p.call(-1,1,-1), r.call(s.x, s.z))
	quad(m, p.call(-1,-1,-1), p.call(1,-1,-1), p.call(1,-1,1), p.call(-1,-1,1), r.call(s.x, s.z))

## yaw 방향을 바라보는 벽 장식 판
func plate(m: String, c: Vector3, w: float, h: float, yaw: float) -> void:
	var r := Vector3(cos(yaw), 0, -sin(yaw)) * w * 0.5
	var u := Vector3.UP * h * 0.5
	quad(m, c - r - u, c + r - u, c + r + u, c - r + u)

func flat(m: String, c: Vector3, w: float, d: float, uv := Rect2(0, 0, 1, 1)) -> void:
	var x := Vector3(w * 0.5, 0, 0); var z := Vector3(0, 0, d * 0.5)
	quad(m, c - x + z, c + x + z, c + x - z, c - x - z, uv)

func build() -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	for m: String in parts:
		var g: Array = parts[m]
		var a := []; a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = g[0]; a[Mesh.ARRAY_NORMAL] = g[1]; a[Mesh.ARRAY_TEX_UV] = g[2]; a[Mesh.ARRAY_INDEX] = g[3]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		mesh.surface_set_material(mesh.get_surface_count() - 1, Mats.of(m))
	var mi := MeshInstance3D.new(); mi.mesh = mesh
	return mi

static func body_from(mesh: Mesh) -> StaticBody3D:
	var sh := ConcavePolygonShape3D.new(); sh.set_faces(mesh.get_faces()); sh.backface_collision = true
	var cs := CollisionShape3D.new(); cs.shape = sh
	var b := StaticBody3D.new(); b.add_child(cs); return b

static func box_body(size: Vector3, at: Vector3) -> StaticBody3D:
	var sh := BoxShape3D.new(); sh.size = size
	var cs := CollisionShape3D.new(); cs.shape = sh; cs.position = at
	var b := StaticBody3D.new(); b.add_child(cs); return b
