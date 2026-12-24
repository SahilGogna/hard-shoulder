class_name Traffic
extends Node3D
## Everyone else who happens to be using the road.

const DIM := {"sedan": Vector3(1.83, 1.44, 4.75), "hatch": Vector3(1.75, 1.5, 3.85), "muscle": Vector3(1.9, 1.3, 4.8), "pickup": Vector3(1.97, 1.9, 5.5), "van": Vector3(1.92, 2.16, 5.1),
	"boxtruck": Vector3(2.36, 3.3, 7.4), "bus": Vector3(2.5, 3.3, 11.5), "semi": Vector3(2.5, 3.95, 17.6), "camper": Vector3(2.24, 3.4, 6.9), "patrolcar": Vector3(1.86, 1.5, 4.9)}
const PAINT := ["#3C6E8F", "#D9A21B", "#1E4D3A", "#A5472B", "#E9E4D6", "#23262B", "#8E9499", "#7A1E22", "#C9632B", "#2F6F73", "#5B6B4A", "#C7B79A"]
const HAUL := ["#C23B22", "#2F6F73", "#A81F1F", "#24507A", "#D9A21B", "#E9E4D6"]
const SPEED := {"semi": 23.0, "bus": 22.0, "boxtruck": 24.0, "camper": 22.0, "van": 26.0, "pickup": 27.0, "sedan": 28.0, "hatch": 27.0, "muscle": 31.0, "patrolcar": 30.0}

class Car:
	var kind := ""
	var s := 0.0
	var d := 0.0
	var v := 0.0             # along its own nose
	var dir := 1.0           # 1 with us, -1 towards us
	var cruise := 25.0
	var lane := 0.0
	var dim := Vector3.ONE
	var node: MeshInstance3D
	var twin: MeshInstance3D
	var mat: ShaderMaterial
	var beam: MeshInstance3D
	var roll := 0.0
	var yaw := 0.0
	var yaw_v := 0.0
	var tilt := 0.0
	var on := false
	var parked := false
	var wrecked := 0.0
	var passed := false
	var honk := 0.0
	var brk := false
	var prev_rel := 999.0
	func along() -> float:
		return v * dir

var race: Node
var track: Track
var cars: Array[Car] = []
var pool := {}
var meshes := {}
var glass: ShaderMaterial
var dm: ShaderMaterial
var beam_mat: ShaderMaterial
var density := 1.0
var kinds: Array = []
var parked: Array = []
var rng := RandomNumberGenerator.new()
var next_same := 0.0
var next_onc := 0.0
var quiet := false
var bomb_m: Mesh

func setup(p_race: Node, depth: ShaderMaterial) -> void:
	race = p_race
	track = race.track
	dm = depth
	kinds = Game.TRACK_INFO[track.id].cars
	density = Game.TRACK_INFO[track.id].traffic * [0.76, 0.92, 1.06][clampi(race.tier, 0, 2)]
	glass = Mats.make("clear")
	if track.mood.head > 0.5:
		beam_mat = Mats.make("beam", {power = 0.32})
		beam_mat.render_priority = -8
		bomb_m = Fx.beam_mesh(26.0, 4.2)
	parked = track.head.parked.duplicate()
	rng.seed = 4242 + int(race.tier) * 7 + Time.get_ticks_msec() % 1000
	for k in kinds:
		_mesh(k)

func _mesh(kind: String) -> Array:
	if not meshes.has(kind):
		var root: Node3D = load("res://models/v_%s.glb" % kind).instantiate()
		var mi: MeshInstance3D = root.find_children("*", "MeshInstance3D", true, false)[0]
		var ax := PackedVector4Array()
		ax.resize(7)
		for i in range(1, 7):
			var n := root.find_child("Axle%d" % i, true, false) as Node3D
			if n:
				ax[i] = Vector4(n.position.x, n.position.y, n.position.z, n.position.y)
		meshes[kind] = [mi.mesh, ax]
		root.free()
	return meshes[kind]

func _take(kind: String) -> Car:
	var free: Array = pool.get_or_add(kind, [])
	var c: Car
	if free.size() > 0:
		c = free.pop_back()
	else:
		c = Car.new()
		c.kind = kind
		c.dim = DIM[kind]
		var m := _mesh(kind)
		c.mat = Mats.make("mech", {axle = m[1], dirt = 0.35, flake = 0.4})
		c.node = MeshInstance3D.new()
		c.node.mesh = m[0]
		c.node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i in c.node.mesh.get_surface_count():
			var sm := c.node.mesh.surface_get_material(i)
			c.node.set_surface_override_material(i, glass if sm and sm.resource_name == "clear" else c.mat)
		add_child(c.node)
		c.twin = SunShadow.twin(c.node, dm)
		c.twin.lod_bias = 0.15
		var b := MeshInstance3D.new()
		b.mesh = race.fx.blob_mesh()
		b.material_override = race.fx.blob_mat
		b.scale = Vector3(c.dim.x * 0.66, 1, c.dim.z * 0.58)
		b.position.y = 0.03
		c.node.add_child(b)
		if beam_mat:
			c.beam = MeshInstance3D.new()
			c.beam.mesh = bomb_m
			c.beam.material_override = beam_mat
			c.beam.position = Vector3(0, 0.05, -c.dim.z * 0.5 + 0.3)
			c.node.add_child(c.beam)
	var pal: Array = HAUL if kind in ["semi", "bus", "boxtruck"] else PAINT
	c.mat.set_shader_parameter("paint_a", Mats.hexv(pal[rng.randi() % pal.size()]))
	if kind == "van":
		c.mat.set_shader_parameter("paint_a", Mats.hexv("#E9E4D6"))
		c.mat.set_shader_parameter("paint_c", Mats.hexv("#1C5FA8"))
	elif kind == "patrolcar":
		c.mat.set_shader_parameter("paint_a", Mats.hexv("#ECEAE2"))
	c.on = true
	c.parked = false
	c.wrecked = 0.0
	c.passed = false
	c.yaw = 0.0
	c.yaw_v = 0.0
	c.tilt = 0.0
	c.brk = false
	c.honk = 0.0
	c.prev_rel = 999.0
	c.node.visible = true
	c.twin.visible = false
	cars.append(c)
	return c

func drop(c: Car) -> void:
	c.on = false
	c.node.visible = false
	c.twin.visible = false
	cars.erase(c)
	pool[c.kind].append(c)

func clear() -> void:
	for c in cars.duplicate():
		drop(c)

func spawn(s: float, dir: float, lane := 0.0) -> Car:
	if s < track.start_s + 60.0 or s > track.finish_s + 260.0:
		return null
	var k: String = kinds[rng.randi() % kinds.size()]
	if lane == 0.0:
		var big: bool = k in ["semi", "bus", "boxtruck", "camper"]
		lane = 4.95 if rng.randf() < (0.8 if big else 0.42) else 1.65
	var d := lane * dir
	for c in cars:
		if absf(c.d - d) < 2.4 and absf(c.s - s) < (c.dim.z + DIM[k].z) * 0.5 + 14.0:
			return null
	var c := _take(k)
	c.s = s
	c.d = d
	c.lane = d
	c.dir = dir
	c.cruise = SPEED[k] * rng.randf_range(0.88, 1.12)
	c.v = c.cruise
	c.roll = rng.randf() * 10.0
	return c

func fill(player_s: float) -> void:
	var s := player_s + 170.0
	while s < player_s + 620.0:
		spawn(s, -1.0 if rng.randf() < 0.5 else 1.0)
		s += rng.randf_range(24.0, 60.0) / density

func tick(dt: float, ps: float, pv: float) -> void:
	# new arrivals beyond the far bend
	if not quiet:
		var same_close := maxf(pv - 26.0, 4.0)
		next_same -= dt * same_close
		if next_same <= 0.0:
			spawn(ps + rng.randf_range(430.0, 560.0), 1.0)
			next_same = rng.randf_range(55.0, 125.0) / density
		next_onc -= dt * (pv + 26.0)
		if next_onc <= 0.0:
			spawn(ps + rng.randf_range(520.0, 640.0), -1.0)
			next_onc = rng.randf_range(85.0, 210.0) / density
	for p in parked.duplicate():
		if p[1] < ps + 520.0:
			parked.erase(p)
			if p[1] > ps + 40.0 and DIM.has(p[0]):
				var c := _take(p[0])
				c.s = p[1]
				c.d = p[2]
				c.lane = c.d
				c.dir = p[3]
				c.v = 0.0
				c.cruise = 0.0
				c.parked = true
	for i in range(cars.size() - 1, -1, -1):
		var c := cars[i]
		var rel := c.s - ps
		if rel < -90.0 or rel > 720.0 or c.s < 4.0 or c.s > track.length - 8.0:
			drop(c)
			continue
		_drive(c, dt)
		_place(c, dt, rel)

func _drive(c: Car, dt: float) -> void:
	c.honk = maxf(0.0, c.honk - dt)
	if c.parked:
		return
	var want := c.cruise
	c.brk = false
	if c.wrecked > 0.0:
		c.wrecked += dt
		want = 0.0
		c.yaw += c.yaw_v * dt
		c.yaw_v *= exp(-2.0 * dt)
		c.d += c.v * sin(c.yaw) * dt * 0.5 * c.dir
		c.d = clampf(c.d, -8.0, 8.0)
		c.brk = true
	else:
		for o in cars:
			if o == c or absf(o.d - c.d) > 2.0:
				continue
			var gap := (o.s - c.s) * c.dir
			if gap > 0.0 and gap < 34.0 + (o.dim.z + c.dim.z) * 0.5:
				var g := gap - (o.dim.z + c.dim.z) * 0.5
				want = minf(want, maxf(0.0, o.v * o.dir * c.dir + (g - 9.0) * 0.8))
		for r: Racer in race.racers:
			var gap := (r.s - c.s) * c.dir
			if gap > 0.0 and gap < 75.0 and absf(r.d - c.d) < 1.7:
				var closing := c.v - r.v * c.dir
				if closing > 8.0 or r.st == Racer.St.DOWN:
					if c.honk <= 0.0 and gap / maxf(closing, 1.0) < 2.4:
						c.honk = 2.8
						race.on_honk(c)
					if gap < 40.0:
						want *= 0.35 if r.st == Racer.St.DOWN else 0.75
						c.lane = move_toward(c.lane, signf(c.lane) * 5.6, dt * 1.4)
		c.d = lerpf(c.d, c.lane, 1.0 - exp(-1.4 * dt))
	if want < c.v - 1.5:
		c.brk = true
		c.v = maxf(want, c.v - (11.0 if c.wrecked > 0.0 else 8.0) * dt)
	else:
		c.v = move_toward(c.v, want, 3.0 * dt)
	c.s += c.v * c.dir * dt / maxf(1.0 + track.curve_at(c.s) * c.d, 0.4)
	c.roll += c.v * dt

func _place(c: Car, dt: float, rel: float) -> void:
	# long vehicles ride on two points of the road, so they sit right on crests and bends
	var h := c.dim.z * 0.34
	var a := track.point(c.s + h * c.dir, c.d)
	var b := track.point(c.s - h * c.dir, c.d)
	var f := (a - b).normalized()
	var up := track.frame(c.s, c.d).y
	var r := f.cross(up).normalized()
	c.tilt = lerpf(c.tilt, 0.0, 1.0 - exp(-4.0 * dt))
	var bs := Basis(r, r.cross(f), -f) * Basis(Vector3.UP, c.yaw) * Basis(Vector3.BACK, c.tilt)
	c.node.global_transform = Transform3D(bs, (a + b) * 0.5)
	var near := absf(rel) < 62.0
	c.twin.visible = near and race.shadows_on
	if near:
		c.twin.global_transform = c.node.global_transform
	c.mat.set_shader_parameter("spin", fmod(c.roll, 1000.0))
	c.mat.set_shader_parameter("brake", 1.4 if c.brk or c.parked else 0.0)
	c.mat.set_shader_parameter("sun_k", track.sun_at(c.s))
	c.mat.set_shader_parameter("amb_k", 1.0 - 0.72 * track.tunnel_at(c.s))

## Somebody hit it.
func bash(c: Car, power: float, side: float) -> void:
	if power > 14.0 and not c.parked:
		c.wrecked = 0.01
		c.yaw_v = side * randf_range(0.2, 0.9) * clampf(power / 40.0, 0.3, 1.0) * (0.35 if c.dim.z > 7.0 else 1.0)
	c.tilt = side * clampf(power / 240.0, 0.01, 0.12)
