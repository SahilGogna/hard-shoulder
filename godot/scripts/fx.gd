class_name Fx
extends Node3D
## Sparks, dust, spray, broken bits, rubber on the road, light flashes.  All of it is small solid geometry.

class Pool:
	var mm := MultiMesh.new()
	var node := MultiMeshInstance3D.new()
	var next := 0
	func _init(parent: Node3D, mesh: Mesh, mat: Material, count: int, prio := 0) -> void:
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = mesh
		mm.instance_count = count
		var off := Transform3D(Vector3.ZERO, Vector3.ZERO, Vector3(-99, 0.01, 0), Vector3.ZERO)
		for i in count:
			mm.set_instance_transform(i, off)
		node.multimesh = mm
		if mat is ShaderMaterial:
			mat.render_priority = prio
		node.material_override = mat
		node.custom_aabb = AABB(Vector3(-20000, -2000, -20000), Vector3(40000, 4000, 40000))
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(node)
	func add(o: Vector3, u: Vector3, born: float, life: float, size: float, ground: float, pull: float, col: Color) -> void:
		mm.set_instance_transform(next, Transform3D(o, u, Vector3(born, life, size), Vector3(randf(), ground, pull)))
		mm.set_instance_color(next, col)
		next = (next + 1) % mm.instance_count

var sp: Pool
var pf: Pool
var db: Pool
var sk: MultiMesh
var sk_next := 0
var now := 0.0
var blob_mat: ShaderMaterial
var flash := Vector4.ZERO
var flash_decay := 8.0
var floor_y := 0.0
var budget := 1.0
var _blob: ArrayMesh

func _init() -> void:
	blob_mat = Mats.make("blob")
	blob_mat.render_priority = -10

func _ready() -> void:
	sp = Pool.new(self, _needle(), Mats.make("spark"), 420, 6)
	pf = Pool.new(self, _ball(), Mats.make("puff"), 240, 4)
	db = Pool.new(self, _shard(), Mats.make("debris"), 260)
	sk = MultiMesh.new()
	sk.transform_format = MultiMesh.TRANSFORM_3D
	sk.use_colors = true
	sk.mesh = _strip()
	sk.instance_count = 460
	for i in sk.instance_count:
		sk.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * 0.0001), Vector3(0, -500, 0)))
	var n := MultiMeshInstance3D.new()
	n.multimesh = sk
	var m := Mats.make("skid")
	m.render_priority = -15
	n.material_override = m
	n.custom_aabb = AABB(Vector3(-20000, -2000, -20000), Vector3(40000, 4000, 40000))
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)

func tick(dt: float, t: float) -> void:
	now = t
	flash.w = maxf(0.0, flash.w - flash.w * flash_decay * dt - 0.02 * dt)
	if flash.w < 0.02:
		flash.w = 0.0
	Mats.g(&"g_flash", flash)

func _r(k: float) -> Vector3:
	return Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5) * 2.0 * k

func light(p: Vector3, col: Vector3, power: float, decay := 8.0) -> void:
	flash = Vector4(p.x, p.y, p.z, power)
	flash_decay = decay
	Mats.g(&"g_flash_col", col)

func sparks(p: Vector3, u: Vector3, n: int, size := 1.0, wide := 3.0, col := Color(1, 1, 1, 1)) -> void:
	for i in maxi(1, int(n * budget)):
		sp.add(p + _r(0.06), u + _r(wide) + Vector3(0, randf() * wide * 0.8, 0), now - randf() * 0.02, 0.25 + randf() * 0.55, 0.6 + size * randf(), floor_y, 15.0, col)

func dust(p: Vector3, u: Vector3, n: int, size: float, col: Color, life := 1.1, rise := -0.25) -> void:
	for i in maxi(1, int(n * budget)):
		pf.add(p + _r(size * 0.35), u + _r(1.1) + Vector3(0, 0.6, 0), now, life * (0.6 + randf() * 0.7), size * (0.6 + randf() * 0.8), floor_y, rise, col)

func bits(p: Vector3, u: Vector3, n: int, size: float, col: Color, wide := 4.0, life := 1.7) -> void:
	for i in maxi(1, int(n * budget)):
		db.add(p + _r(0.2), u + _r(wide) + Vector3(0, randf() * wide * 0.9, 0), now, life * (0.6 + randf() * 0.8), size * (0.4 + randf()), floor_y, 16.0, col)

func mark(p: Vector3, b: Basis, length: float, width: float, a: float) -> void:
	sk.set_instance_transform(sk_next, Transform3D(Basis(b.x * width, b.y, b.z * length), p + b.y * 0.012))
	sk.set_instance_color(sk_next, Color(0, 0, 0, a))
	sk_next = (sk_next + 1) % sk.instance_count

## The crack of a fist or a bat landing.
func smack(p: Vector3, dir: Vector3, power: float, metal: bool) -> void:
	sparks(p, dir * 3.0, int(7 + power * 12), 1.1, 3.5 + power * 3.0, Color(1, 0.95, 0.85, 1) if not metal else Color(1, 0.9, 0.7, 1))
	dust(p, dir * 2.0, 3, 0.18 + power * 0.10, Color(0.92, 0.88, 0.80, 0.55), 0.35, 0.0)
	light(p, Vector3(1.0, 0.85, 0.6), 1.2 + power * 1.6, 14.0)

func blast(p: Vector3, u: Vector3, power: float, col: Color) -> void:
	sparks(p, u * 0.5 + Vector3(0, 2, 0), int(26 * power), 1.6, 8.0)
	dust(p, u * 0.35, int(9 * power), 0.75, Color(0.62, 0.58, 0.54, 0.75), 1.5)
	bits(p, u * 0.55, int(16 * power), 0.10, col, 6.0)
	bits(p, u * 0.55, int(10 * power), 0.06, Color(0.75, 0.80, 0.82, 0.9), 7.0)
	light(p + Vector3(0, 0.6, 0), Vector3(1.0, 0.72, 0.42), 4.0 * power, 9.0)

# ------------------------------------------------------------------ little solids
func _mesh(v: PackedVector3Array, ix: PackedInt32Array, n := PackedVector3Array(), c := PackedColorArray(), uv := PackedVector2Array()) -> ArrayMesh:
	var m := ArrayMesh.new()
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_INDEX] = ix
	if n.size() > 0:
		a[Mesh.ARRAY_NORMAL] = n
	if c.size() > 0:
		a[Mesh.ARRAY_COLOR] = c
	if uv.size() > 0:
		a[Mesh.ARRAY_TEX_UV] = uv
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m

func _needle() -> ArrayMesh:
	return _mesh(PackedVector3Array([Vector3(1, 0, 0), Vector3(-0.5, 0, 0.87), Vector3(-0.5, 0, -0.87), Vector3(0, 0.5, 0), Vector3(0, -0.5, 0)]),
		PackedInt32Array([0, 1, 3, 1, 2, 3, 2, 0, 3, 1, 0, 4, 2, 1, 4, 0, 2, 4]))

func _ball() -> Mesh:
	var s := SphereMesh.new()
	s.radius = 1.0
	s.height = 2.0
	s.radial_segments = 14
	s.rings = 8
	return s

func _shard() -> ArrayMesh:
	var b := BoxMesh.new()
	b.size = Vector3.ONE
	var m := ArrayMesh.new()
	var a := b.get_mesh_arrays()
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	for i in v.size():
		var p := v[i]
		if p.y > 0.0:
			p *= Vector3(0.45, 1.0, 0.7)
		v[i] = p
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = null
	a[Mesh.ARRAY_TANGENT] = null
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m

func _strip() -> ArrayMesh:
	return _mesh(PackedVector3Array([Vector3(-0.5, 0, 0.55), Vector3(0.5, 0, 0.55), Vector3(0.5, 0, -0.55), Vector3(-0.5, 0, -0.55)]), PackedInt32Array([0, 2, 1, 0, 3, 2]),
		PackedVector3Array(), PackedColorArray(), PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]))

## A soft oval of darkness, 2 m across before scaling.
func blob_mesh() -> ArrayMesh:
	if _blob:
		return _blob
	var v := PackedVector3Array([Vector3.ZERO])
	var c := PackedColorArray([Color(0, 0, 0, 1)])
	var ix := PackedInt32Array()
	var seg := 20
	for r in [0.35, 0.65, 0.85, 1.0]:
		for k in seg:
			var a := TAU * k / seg
			v.append(Vector3(cos(a) * r, 0, sin(a) * r))
			c.append(Color(0, 0, 0, {0.35: 0.92, 0.65: 0.58, 0.85: 0.22, 1.0: 0.0}[r]))
	for k in seg:
		ix.append_array([0, 1 + k, 1 + (k + 1) % seg])
	for r in 3:
		for k in seg:
			var a := 1 + r * seg + k
			var b := 1 + r * seg + (k + 1) % seg
			ix.append_array([a, a + seg, b, b, a + seg, b + seg])
	_blob = _mesh(v, ix, PackedVector3Array(), c)
	return _blob

## Pool of headlight on tarmac: starts at the lamp and widens away along -Z.
static func beam_mesh(length: float, half: float) -> ArrayMesh:
	var v := PackedVector3Array()
	var c := PackedColorArray()
	var ix := PackedInt32Array()
	var rows := 10
	var cols := 9
	for i in rows:
		var t := float(i) / (rows - 1)
		for j in cols:
			var u := float(j) / (cols - 1) * 2.0 - 1.0
			v.append(Vector3(u * lerpf(0.8, half, t), 0, -t * length))
			c.append(Color(1, 1, 1, (1.0 - absf(u)) * smoothstep(0.0, 0.18, t) * (1.0 - t)))
	for i in rows - 1:
		for j in cols - 1:
			var a := i * cols + j
			ix.append_array([a, a + cols, a + 1, a + 1, a + cols, a + cols + 1])
	var m := ArrayMesh.new()
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_INDEX] = ix
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m

## Cone along +Z, one long, for flames.
## Eight squashed balls on a line, big to small: exhaust flame.
static func flame_mesh(r := 0.12) -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var ix := PackedInt32Array()
	var seg := 12
	var rows := 7
	for q in 8:
		var t := q / 7.0
		var rad := r * (0.62 + 1.5 * t * (1.0 - t)) * (1.0 - t * 0.72)
		var b := v.size()
		for i in rows:
			var e := PI * i / (rows - 1)
			for k in seg:
				var a := TAU * k / seg
				var d := Vector3(cos(a) * sin(e), sin(a) * sin(e), cos(e))
				v.append(d * Vector3(rad, rad, rad * 1.9))
				n.append(d)
				uv.append(Vector2(t, q * 3.7))
		for i in rows - 1:
			for k in seg:
				var c := b + i * seg + k
				var f := b + i * seg + (k + 1) % seg
				ix.append_array([c, f, c + seg, f, f + seg, c + seg])
	var m := ArrayMesh.new()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = n
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_INDEX] = ix
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m
