class_name Track
extends Node3D
## A level: road data, terrain, scenery batches.  Everything in the race lives in road space (s along, d right).

const EDGE := 9.0
const LANE := 3.3
var id := ""
var head: Dictionary
var length := 0.0
var start_s := 0.0
var finish_s := 0.0
var sun_dir := Vector3.UP
var n := 0
var nr := 0
var px: PackedFloat32Array
var th: PackedFloat32Array
var bank: PackedFloat32Array
var curv: PackedFloat32Array
var grade: PackedFloat32Array
var limit: PackedFloat32Array
var kind: PackedFloat32Array
var tun: PackedFloat32Array
var sunroad: PackedFloat32Array
var lamproad: PackedFloat32Array
var ground: PackedFloat32Array
var lamps: PackedFloat32Array
var solids: PackedFloat32Array
var nsolid := 0
var nlamp := 0
var xs := 18
var mood: Dictionary
var sky_mat: ShaderMaterial
var near_shadow := {}       # chunk -> [MultiMeshInstance3D]
var cur_chunk := -99
var water: MeshInstance3D
var density := 1.0
var mirror := true
var air: MultiMeshInstance3D
var air_mat: ShaderMaterial
var air_drift := Vector3.ZERO
var air_fall := Vector3.ZERO
var _raw: PackedByteArray
var _base := 0
static var lib := {}        # prop name -> Mesh

func _arr(k: String) -> PackedFloat32Array:
	var a: Array = head.arr[k]
	return _raw.slice(_base + int(a[0]), _base + int(a[0]) + int(a[1]) * 4).to_float32_array()

static func prop_mesh(path: String) -> Mesh:
	if not lib.has(path):
		var st := path.get_slice("/", 0)
		var root: Node = load("res://models/p_%s.glb" % st).instantiate()
		for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			lib[st + "/" + String(mi.name)] = mi.mesh
		root.free()
	return lib.get(path)

func open(p_id: String) -> void:
	id = p_id
	_raw = FileAccess.get_file_as_bytes("res://tracks/%s.bin" % id)
	var hn := _raw.decode_u32(0)
	head = JSON.parse_string(_raw.slice(4, 4 + hn).get_string_from_utf8())
	_base = 4 + hn
	length = head.L
	start_s = head.start
	finish_s = head.finish
	n = int(head.n)
	nr = int(head.nr)
	xs = int(head.xs)
	sun_dir = Vector3(head.sun[0], head.sun[1], head.sun[2])
	px = _arr("pos")
	th = _arr("th")
	bank = _arr("bank")
	curv = _arr("curv")
	grade = _arr("grade")
	limit = _arr("limit")
	kind = _arr("kind")
	tun = _arr("tun")
	sunroad = _arr("sunroad")
	lamproad = _arr("lamproad")
	ground = _arr("ground")
	lamps = _arr("lamps")
	solids = _arr("solids")
	nsolid = int(head.nsolid)
	nlamp = int(head.nlamp)

func build_land() -> void:
	mood = Mood.DEF[id]
	var land: Node3D = load("res://models/t_%s.glb" % id).instantiate()
	var sn := 1.0 if id == "widow" else 0.0
	var ter := Mats.make("terrain", {sea = 1.0 if id == "saltback" else 0.0, snow = sn, strata = 1.0 if id == "kiln" else 0.25,
		grass_tip = {"saltback": Vector3(0.75, 0.62, 0.22), "kiln": Vector3(0.5, 0.35, 0.15), "mercy": Vector3.ZERO, "widow": Vector3(0.1, 0.1, 0.12)}[id]})
	var road := Mats.make("road_wet" if id == "mercy" and mirror else "road", {dust = mood.dust, dust_amt = mood.dust_amt, snow = sn, puddles = 1.0 if id == "mercy" else 0.0,
		shoulder = {"saltback": Vector3(0.150, 0.062, 0.038), "kiln": Vector3(0.150, 0.062, 0.038), "mercy": Vector3(0.095, 0.030, 0.030), "widow": Vector3(0.115, 0.052, 0.045)}[id],
		centre_col = Vector3(0.72, 0.47, 0.07)})
	var stm := Mats.make("struct")
	if id == "mercy" and mirror:
		road.render_priority = -20
	Mats.dress(land, {"terrain": ter, "road": road, "struct": stm, "vcol": stm})
	for mi: MeshInstance3D in land.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.ignore_occlusion_culling = true
		mi.visibility_range_end = {"R": 1700.0, "S": 1250.0, "T": 3400.0, "U": 1600.0}.get(String(mi.name).left(1), 0.0)
	add_child(land)

func build_sky() -> void:
	sky_mat = Mats.make("sky")
	sky_mat.render_priority = -100
	var dome := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 1.0
	sm.height = 2.0
	sm.radial_segments = 48
	sm.rings = 24
	dome.mesh = sm
	dome.material_override = sky_mat
	dome.extra_cull_margin = 16000.0
	dome.custom_aabb = AABB(Vector3(-9000, -9000, -9000), Vector3(18000, 18000, 18000))
	dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(dome)
	if head.sea:
		water = MeshInstance3D.new()
		water.mesh = _disc()
		var wm := Mats.make("water")
		if id == "mercy":
			wm.set_shader_parameter("deep", Vector3(0.004, 0.007, 0.012))
			wm.set_shader_parameter("shallow", Vector3(0.010, 0.018, 0.026))
			wm.set_shader_parameter("swell", 0.5)
		water.material_override = wm
		water.custom_aabb = AABB(Vector3(-9000, -10, -9000), Vector3(18000, 20, 18000))
		water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(water)

## Rain, snow or drifting dust, depending on the level.
func build_air(amount := 1.0) -> void:
	var cfg: Array = {
		"saltback": [140, {fall = Vector3(0.5, -0.12, 0.3), width = 0.011, len_k = 0.0025, len_min = 0.012, wobble = 0.5, col = Vector3(1.0, 0.8, 0.45), alpha = 0.55}],
		"kiln": [260, {fall = Vector3(1.8, -0.10, 0.6), width = 0.010, len_k = 0.003, len_min = 0.010, wobble = 0.6, col = Vector3(0.95, 0.62, 0.36), alpha = 0.45}],
		"mercy": [1500, {fall = Vector3(0.9, -10.5, 0.4), width = 0.0042, len_k = 0.026, len_min = 0.1, wobble = 0.0, col = Vector3(0.75, 0.82, 1.0) * 2.2, alpha = 0.34}],
		"widow": [900, {fall = Vector3(0.7, -1.7, 0.5), width = 0.013, len_k = 0.004, len_min = 0.012, wobble = 0.55, col = Vector3(1.0, 1.0, 1.0), alpha = 0.85}]}[id]
	air_mat = Mats.make("air", cfg[1])
	air_fall = cfg[1].fall
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _needle()
	mm.instance_count = int(cfg[0] * amount)
	for i in mm.instance_count:
		mm.set_instance_transform(i, Transform3D())
	air = MultiMeshInstance3D.new()
	air.multimesh = mm
	air.material_override = air_mat
	air.custom_aabb = AABB(Vector3(-20000, -20000, -20000), Vector3(40000, 40000, 40000))
	air.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(air)

## Air you can see: long streaks that tear past while you are spending nerve.
var rush: MultiMeshInstance3D
var rush_mat: ShaderMaterial
func wake(cam: Vector3, vel: Vector3, fwd: Vector3, k: float) -> void:
	if rush == null:
		rush_mat = Mats.make("air", {box = Vector3(15.0, 9.0, 46.0), fall = Vector3.ZERO, width = 0.0075, len_k = 0.034, len_min = 0.05, wobble = 0.0, clear_r = 1.5, col = Vector3(1.0, 0.95, 0.88) * 1.7, alpha = 0.0})
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = _needle()
		mm.instance_count = 110
		for i in mm.instance_count:
			mm.set_instance_transform(i, Transform3D())
		rush = MultiMeshInstance3D.new()
		rush.multimesh = mm
		rush.material_override = rush_mat
		rush.custom_aabb = AABB(Vector3(-20000, -20000, -20000), Vector3(40000, 40000, 40000))
		rush.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(rush)
	rush.visible = k > 0.02
	if rush.visible:
		rush_mat.set_shader_parameter("alpha", 0.42 * k)
		rush_mat.set_shader_parameter("centre", cam + fwd * 15.0)
		rush_mat.set_shader_parameter("axis", fwd)
		rush_mat.set_shader_parameter("cam_vel", vel)

func _needle() -> ArrayMesh:
	var v := PackedVector3Array([Vector3(1, 0, 0), Vector3(-0.5, 0, 0.87), Vector3(-0.5, 0, -0.87), Vector3(0, 0.5, 0), Vector3(0, -0.5, 0)])
	var m := ArrayMesh.new()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 3, 1, 2, 3, 2, 0, 3, 1, 0, 4, 2, 1, 4, 0, 2, 4])
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m

func move_air(cam: Vector3, vel: Vector3, fwd: Vector3, dt: float, tunnel: float) -> void:
	if air == null:
		return
	air_drift += air_fall * dt
	air_drift = Vector3(fmod(air_drift.x, 340.0), fmod(air_drift.y, 160.0), fmod(air_drift.z, 340.0))
	air_mat.set_shader_parameter("drift", air_drift)
	air_mat.set_shader_parameter("centre", cam + fwd * 11.0)
	air_mat.set_shader_parameter("cam_vel", vel)
	air.visible = tunnel < 0.5

func _disc() -> ArrayMesh:
	var v := PackedVector3Array()
	var ix := PackedInt32Array()
	var seg := 72
	var rad: Array[float] = [0.0]
	var r := 6.0
	while r < 8000.0:
		rad.append(r)
		r *= 1.17
	for q in rad:
		for k in seg:
			var a := TAU * k / seg
			v.append(Vector3(cos(a) * q, 0, sin(a) * q))
	for i in rad.size() - 1:
		for k in seg:
			var a := i * seg + k
			var b := i * seg + (k + 1) % seg
			ix.append_array([a, a + seg, b, b, a + seg, b + seg])
	var m := ArrayMesh.new()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = ix
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m

const SMALL := ["grass_a", "grass_b", "flower_a", "flower_b", "grass_dry"]
const NOSHADOW := ["grass_a", "grass_b", "flower_a", "flower_b", "grass_dry", "boat", "stack_a", "stack_b", "lift_chair", "tower_a", "tower_b", "tower_c", "tower_d"]

func build_props() -> void:
	var pm := Mats.make("prop", {glow = mood.win})
	var lm := Mats.make("leaf", {wind = mood.wind, snow = 1.0 if id == "widow" else 0.0})
	var cm := Mats.make("clear")
	var dm := Mats.make("depth")
	var table := {"vcol": pm, "leaf": lm, "clear": cm}
	var dressed := {}
	for g: Dictionary in head.groups:
		var path: String = g.m
		var nm := path.get_slice("/", 1)
		var cnt := int(g.n)
		var o := _base + int(g.o) * 4
		if density < 1.0 and (nm in SMALL or nm.begins_with("bush") or nm.begins_with("fan")):
			cnt = maxi(1, int(cnt * density))
		var buf := _raw.slice(o, o + cnt * 80).to_float32_array()
		var lo := int(g.lo)
		var parts := [[path, 0], [path + "_lo", 1]] if lo == 1 else ([[path + "_lo", 2]] if lo == 2 else [[path, 0]])
		for q in parts:
			var me := prop_mesh(q[0])
			if me == null:
				push_warning("missing prop " + q[0])
				continue
			if not dressed.has(q[0]):
				for i in me.get_surface_count():
					var sm := me.surface_get_material(i)
					me.surface_set_material(i, table.get(sm.resource_name if sm else "vcol", pm))
				dressed[q[0]] = true
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = true
			mm.use_custom_data = true
			mm.mesh = me
			mm.instance_count = cnt
			mm.buffer = buf
			var mi := MultiMeshInstance3D.new()
			mi.multimesh = mm
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var r := _range(nm)
			if lo == 1 and q[1] == 0:
				mi.visibility_range_end = r.x
			elif lo == 1:
				mi.visibility_range_begin = r.x
				mi.visibility_range_end = r.y
			else:
				mi.visibility_range_end = r.y
			add_child(mi)
			if q[1] == 0 and not nm in NOSHADOW:
				var sh := MultiMeshInstance3D.new()
				sh.multimesh = mm
				sh.material_override = dm
				sh.layers = SunShadow.LAYER
				sh.visible = false
				sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(sh)
				near_shadow.get_or_add(int(g.c), []).append(sh)
	_raw = PackedByteArray()

func _range(nm: String) -> Vector2:
	if nm in SMALL:
		return Vector2(105, 210)
	if nm.begins_with("bush") or nm in ["shrub_dry", "sage", "agave"]:
		return Vector2(125, 480)
	if nm.begins_with("pine") or nm.begins_with("cypress") or nm.begins_with("fir") or nm.begins_with("saguaro") or nm == "joshua" or nm == "citytree":
		return Vector2(165, 1500)
	if nm.begins_with("tower") or nm.begins_with("bld") or nm in ["lighthouse", "crane", "ferris", "arch_rock"] or nm.begins_with("stack"):
		return Vector2(0, 5000)
	if nm.begins_with("house") or nm.begins_with("bb_") or nm.begins_with("gantry") or nm.begins_with("arch") or nm in ["motel", "gas_station", "water_tower", "cabin", "inn", "lift_pylon", "windpump", "boat"] or nm.begins_with("hoodoo") or nm.begins_with("containers"):
		return Vector2(0, 1800)
	if nm.begins_with("fan") or nm == "crowd_barrier":
		return Vector2(0, 260)
	if nm.begins_with("rock") or nm.begins_with("rred") or nm.begins_with("srock"):
		return Vector2(0, 420)
	return Vector2(0, 650)

# ------------------------------------------------------------------ asking about the road
func _lerp1(a: PackedFloat32Array, s: float, st: float, m: int) -> float:
	var f := clampf(s / st, 0.0, m - 1.001)
	var i := int(f)
	return lerpf(a[i], a[i + 1], f - i)

func heading(s: float) -> float: return _lerp1(th, s, 2.0, n)
func curve_at(s: float) -> float: return _lerp1(curv, s, 2.0, n)
func grade_at(s: float) -> float: return _lerp1(grade, s, 2.0, n)
func bank_at(s: float) -> float: return _lerp1(bank, s, 2.0, n)
func tunnel_at(s: float) -> float: return _lerp1(tun, s, 4.0, nr)
func sun_at(s: float) -> float: return _lerp1(sunroad, s, 4.0, nr)
func lamp_at(s: float) -> float: return _lerp1(lamproad, s, 4.0, nr)

func limit_at(s: float, right: bool) -> float:
	return limit[clampi(int(s / 4.0), 0, nr - 1) * 2 + (1 if right else 0)]

func kind_at(s: float, right: bool) -> int:
	return int(kind[clampi(int(s / 4.0), 0, nr - 1) * 2 + (1 if right else 0)])

func centre(s: float) -> Vector3:
	var f := clampf(s / 2.0, 0.0, n - 1.001)
	var i := int(f)
	var t := f - i
	i *= 3
	return Vector3(lerpf(px[i], px[i + 3], t), lerpf(px[i + 1], px[i + 4], t), lerpf(px[i + 2], px[i + 5], t))

func height_at(s: float, d: float) -> float:
	var ad := absf(d)
	var e := minf(ad, EDGE)
	var y := centre(s).y - tan(bank_at(s)) * clampf(d, -EDGE, EDGE) - 0.018 * e
	if ad > EDGE:
		var x := minf(ad - EDGE, xs - 1.001)
		var f := clampf(s / 4.0, 0.0, nr - 1.001)
		var i := int(f)
		var t := f - i
		var j := int(x)
		var u := x - j
		var b := (i * 2 + (1 if d > 0.0 else 0)) * xs + j
		var c := b + 2 * xs
		y = lerpf(lerpf(ground[b], ground[b + 1], u), lerpf(ground[c], ground[c + 1], u), t)
	return y

func point(s: float, d: float, h := 0.0) -> Vector3:
	var a := heading(s)
	var c := centre(s)
	c.x += cos(a) * d
	c.z -= sin(a) * d
	c.y = height_at(s, d) + h
	if s < 0.0 or s > length:       # keep going in a straight line past the ends
		var k := s if s < 0.0 else s - length
		c.x -= sin(a) * k
		c.z -= cos(a) * k
	return c

## Orientation of the surface: x right, y up, z backwards.
func frame(s: float, d := 0.0) -> Basis:
	var a := heading(s)
	var f := Vector3(-sin(a), grade_at(s), -cos(a)).normalized()
	var r := Vector3(cos(a), -tan(bank_at(s)) - signf(d) * 0.018, -sin(a)).normalized()
	var u := r.cross(f).normalized()
	return Basis(f.cross(u), u, -f)

func nearest_s(p: Vector3, guess: float, span := 60.0) -> float:
	var best := 1e18
	var bs := guess
	var i0 := clampi(int((guess - span) / 2.0), 0, n - 1)
	var i1 := clampi(int((guess + span) / 2.0), 0, n - 1)
	for i in range(i0, i1 + 1):
		var dx := px[i * 3] - p.x
		var dz := px[i * 3 + 2] - p.z
		var q := dx * dx + dz * dz
		if q < best:
			best = q
			bs = i * 2.0
	return bs

func follow(cam: Vector3, s: float) -> void:
	if water:
		water.global_position = Vector3(cam.x, 0, cam.z)
	var c := int(s / (float(head.row) * float(head.chrows)))
	if c != cur_chunk:
		for k in near_shadow:
			var v: bool = k >= c - 1 and k <= c + 1
			for q: Node3D in near_shadow[k]:
				q.visible = v
		cur_chunk = c

## The three street lamps nearest a point light everything that moves.
func light_lamps(s: float) -> void:
	var got: Array[Vector4] = []
	var i := _lamp_from(s - 18.0)
	while i < nlamp and got.size() < 3:
		var ls := lamps[i * 4]
		if ls > s + 60.0:
			break
		var p := point(ls, lamps[i * 4 + 1], lamps[i * 4 + 2])
		got.append(Vector4(p.x, p.y, p.z, lamps[i * 4 + 3] * 1.4))
		i += 1
	while got.size() < 3:
		got.append(Vector4.ZERO)
	Mats.g(&"g_lamp0", got[0])
	Mats.g(&"g_lamp1", got[1])
	Mats.g(&"g_lamp2", got[2])

func _lamp_from(s: float) -> int:
	var a := 0
	var b := nlamp
	while a < b:
		var m := (a + b) >> 1
		if lamps[m * 4] < s:
			a = m + 1
		else:
			b = m
	return a

func solid_from(s: float) -> int:
	var a := 0
	var b := nsolid
	while a < b:
		var m := (a + b) >> 1
		if solids[m * 5] < s:
			a = m + 1
		else:
			b = m
	return a
