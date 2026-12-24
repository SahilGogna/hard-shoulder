class_name Rider
extends Node3D
## A rider's body.  Every frame the pose is solved from where the seat, grips and pegs of this bike are,
## then punches, swings, kicks and flinches are laid on top.  Knocked off, it becomes a tumbling point body.

enum { HIPS, SPINE, CHEST, NECK, HEAD, UAR, FAR, HAR, UAL, FAL, HAL, THR, SHR, FOR, THL, SHL, FOL }
const PAR := [-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14, 15]
const SEAT := Transform3D(Basis(), Vector3(0.0, -0.0215, 0.0127))      # helmets sit down on the collar, not up on the neck
const NAMES := ["hips", "spine", "chest", "neck", "head", "upperarm.R", "forearm.R", "hand.R", "upperarm.L", "forearm.L", "hand.L", "thigh.R", "shin.R", "foot.R", "thigh.L", "shin.L", "foot.L"]
const GRIP0 := Vector3(0.330, 1.046, -0.233)
const TOE0 := Vector3(0.204, 0.396, 0.096)
const GRIP_AXIS := Vector3(0.9183, -0.1601, 0.3621)
const ANKLE_OFF := Vector3(-0.014, 0.088, 0.047)

enum Act { NONE, PUNCH, SWING, KICK, CHEER }

static var weapons := {}
static var heads := {}

var sk: Skeleton3D
var body: MeshInstance3D
var patch: MeshInstance3D
var head: MeshInstance3D
var weapon_mi: MeshInstance3D
var weapon := ""
var mat: ShaderMaterial
var head_mat: ShaderMaterial
var twins: Array[MeshInstance3D] = []
var idx := PackedInt32Array()
var rest: Array[Transform3D] = []
var rinv: Array[Transform3D] = []
var g: Array[Transform3D] = []
var arm := [0.0, 0.0]
var leg := [0.0, 0.0]
var wide := 1.0

# where this bike wants the body
var seat := Vector3(0, 0.835, 0.285)
var grip_r := GRIP0
var grip_l := GRIP0 * Vector3(-1, 1, 1)
var peg_r := Vector3(0.2, 0.38, 0.215)
var peg_l := Vector3(-0.2, 0.38, 0.215)
var steer_basis := Basis()

# what the rider is doing
var tuck := 0.0            # 0 upright .. 1 flat on the tank
var hang := 0.0            # -1 left .. 1 right, sliding off the seat into a bend
var bob := 0.0
var look := Vector2.ZERO   # yaw, pitch
var act := Act.NONE
var act_side := 1.0
var act_t := 0.0
var flinch := 0.0
var flinch_side := 1.0
var foot_down := 0.0
var tempo := 1.0
var breathe := 0.0
var _look := Vector2.ZERO

func setup(body_file: String, patch_id: String, head_id: String, suit: Array, helmet: Array) -> void:
	var root: Node3D = load("res://models/body_%s.glb" % body_file).instantiate()
	add_child(root)
	sk = root.find_child("Skeleton3D", true, false)
	mat = Mats.make("mech", {paint_a = Mats.hexv(suit[0]), paint_b = Mats.hexv(suit[1]), paint_c = Mats.hexv(suit[2]), rim_k = 0.35})
	head_mat = Mats.make("mech", {paint_a = Mats.hexv(helmet[0]), paint_b = Mats.hexv(helmet[1]), paint_c = Mats.hexv(helmet[2]), rim_k = 0.35})
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.extra_cull_margin = 1.0
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, mat)
		if mi.name == "Body":
			body = mi
		elif mi.name == "Patch_" + patch_id:
			patch = mi
		else:
			mi.free()
	for i in NAMES.size():
		var k := sk.find_bone(NAMES[i])
		idx.append(k)
		var r := sk.get_bone_global_rest(k)
		rest.append(r)
		rinv.append(r.affine_inverse())
		g.append(r)
	arm = [rest[UAR].origin.distance_to(rest[FAR].origin), rest[FAR].origin.distance_to(rest[HAR].origin)]
	leg = [rest[THR].origin.distance_to(rest[SHR].origin), rest[SHR].origin.distance_to(rest[FOR].origin)]
	wide = absf(rest[UAR].origin.x) / 0.183
	head = MeshInstance3D.new()
	head.mesh = _lib(heads, "heads", "Head_" + head_id)
	_dress(head, head_mat)
	add_child(head)
	weapon_mi = MeshInstance3D.new()
	weapon_mi.visible = false
	add_child(weapon_mi)

static func _lib(store: Dictionary, file: String, nm: String) -> Mesh:
	if store.is_empty():
		var root: Node = load("res://models/%s.glb" % file).instantiate()
		for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			store[String(mi.name)] = mi.mesh
		root.free()
	return store.get(nm)

func _dress(mi: MeshInstance3D, m: ShaderMaterial) -> void:
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for i in mi.mesh.get_surface_count():
		mi.set_surface_override_material(i, m)

## Seen through the visor, all there is of you is arms and legs.
var first := false
var whole: Mesh
var limbs: ArrayMesh
func set_first(on: bool) -> void:
	if on == first:
		return
	first = on
	if limbs == null:
		whole = body.mesh
		limbs = _limbs_only(whole, body.skin)
	body.mesh = limbs if on else whole
	_dress(body, mat)
	head.visible = not on
	if patch:
		patch.visible = not on

static func _limbs_only(m: Mesh, skin: Skin) -> ArrayMesh:
	var ok := PackedByteArray()
	for i in skin.get_bind_count():
		var n := String(skin.get_bind_name(i))
		ok.append(1 if n.contains("arm") or n.contains("hand") or n.contains("thigh") or n.contains("shin") or n.contains("foot") else 0)
	var out := ArrayMesh.new()
	for q in m.get_surface_count():
		var a := m.surface_get_arrays(q)
		var bones: PackedInt32Array = a[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var nv: int = (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		var per := bones.size() / nv
		var keep := PackedByteArray()
		keep.resize(nv)
		for v in nv:
			var w := 0.0
			for k in per:
				if ok[bones[v * per + k]] == 1:
					w += weights[v * per + k]
			keep[v] = 1 if w > 0.55 else 0
		var nx := PackedInt32Array()
		for t in range(0, ix.size(), 3):
			if keep[ix[t]] + keep[ix[t + 1]] + keep[ix[t + 2]] == 3:
				nx.append_array([ix[t], ix[t + 1], ix[t + 2]])
		a[Mesh.ARRAY_INDEX] = nx
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if per == 8 else 0)
	return out

func add_shadow(dm: ShaderMaterial) -> void:
	for mi in [body, head]:
		var t := SunShadow.twin(mi, dm)
		t.lod_bias = 0.2
		t.extra_cull_margin = 1.0
		twins.append(t)

func set_weapon(w: String) -> void:
	weapon = w
	weapon_mi.visible = w != ""
	if w != "":
		weapon_mi.mesh = _lib(weapons, "weapons", "W_" + w)
		_dress(weapon_mi, mat)

func strike(kind: int, side: float) -> void:
	act = kind
	act_side = side
	act_t = 0.0

func busy() -> bool:
	return act != Act.NONE

const LEN := {Act.PUNCH: 0.42, Act.SWING: 0.56, Act.KICK: 0.50, Act.CHEER: 2.2}

# ------------------------------------------------------------------ riding pose
static func _frame(a: Vector3, b: Vector3) -> Basis:
	var x := a.normalized()
	var z := x.cross(b)
	if z.length_squared() < 1e-8:
		z = x.cross(Vector3.UP if absf(x.y) < 0.9 else Vector3.RIGHT)
	z = z.normalized()
	return Basis(x, z.cross(x), z)

static func _ease(t: float) -> float:
	t = clampf(t, 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)

func _limb(a: int, b: int, c: int, root: Vector3, target: Vector3, pole: Vector3, l1: float, l2: float) -> Vector3:
	var d := target - root
	var dist := clampf(d.length(), 0.12, (l1 + l2) * 0.999)
	var dir := d.normalized()
	var x := (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
	var h := sqrt(maxf(l1 * l1 - x * x, 0.0))
	var pp := pole - dir * pole.dot(dir)
	pp = pp.normalized() if pp.length_squared() > 1e-6 else Vector3.UP
	var mid := root + dir * x + pp * h
	var end := root + dir * dist
	var r0 := rest[a].origin
	var r1 := rest[b].origin
	var r2 := rest[c].origin
	var f0 := _frame(r1 - r0, r2 - r1)
	var f1 := _frame(mid - root, end - mid + pp * -0.0001)
	g[a] = Transform3D(f1 * f0.transposed() * rest[a].basis, root)
	g[b] = Transform3D(_frame(end - mid, f1.z.cross(end - mid)) * _frame(r2 - r1, f0.z.cross(r2 - r1)).transposed() * rest[b].basis, mid)
	return end

func pose(dt: float) -> void:
	breathe += dt
	_look = _look.lerp(look, 1.0 - exp(-9.0 * dt))
	flinch = maxf(0.0, flinch - dt * 2.4)
	var k := 0.0           # how far into the blow
	var t := 0.0
	var sd := act_side
	if act != Act.NONE:
		act_t += dt * tempo
		t = act_t / LEN[act]
		if t >= 1.0:
			act = Act.NONE
			t = 0.0
		k = _ease(t / 0.3) * (1.0 - _ease((t - 0.62) / 0.38))
	var fl := sin(flinch * PI) * flinch
	# trunk
	var pitch := lerpf(-0.10, 0.62, tuck) + sin(breathe * 2.1) * 0.012 + fl * 0.25
	var roll := -hang * 0.16 - (sd * 0.26 * k if act == Act.PUNCH or act == Act.SWING else 0.0) + (sd * 0.30 * k if act == Act.KICK else 0.0) + flinch_side * fl * 0.55
	var yaw := -hang * 0.10
	if act == Act.PUNCH or act == Act.SWING:
		var wind := _ease(t / 0.28) * (1.0 - _ease((t - 0.28) / 0.16))
		yaw += sd * (0.45 * wind - 0.30 * k * (1.0 - wind))
	if act == Act.CHEER:
		pitch = lerpf(pitch, -0.30, k)
	var hp := seat + Vector3(hang * 0.105, 0.100 - absf(hang) * 0.012 + bob, 0.055 + tuck * 0.075)
	var hb := Basis(Vector3.UP, yaw * 0.3) * Basis(Vector3.BACK, roll * 0.4) * Basis(Vector3.RIGHT, -pitch * 0.42)
	var h_x := Transform3D(hb, hp) * Transform3D(Basis(), -rest[HIPS].origin)
	g[HIPS] = h_x * rest[HIPS]
	var sb := Basis(Vector3.UP, yaw * 0.65) * Basis(Vector3.BACK, roll * 0.75) * Basis(Vector3.RIGHT, -pitch * 0.80)
	var sp := h_x * rest[SPINE].origin
	g[SPINE] = Transform3D(sb * rest[SPINE].basis, sp)
	var cb := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, roll) * Basis(Vector3.RIGHT, -pitch)
	var cp := sp + sb * (rest[CHEST].origin - rest[SPINE].origin)
	if first:                  # shoulders just under the camera, so that the arms reach into the picture
		var bars := (grip_r + grip_l) * 0.5
		var mid := cp + cb * ((rest[UAR].origin + rest[UAL].origin) * 0.5 - rest[CHEST].origin)
		cp += Vector3(mid.x * 0.7, bars.y + 0.07, bars.z + 0.52) - mid
	g[CHEST] = Transform3D(cb * rest[CHEST].basis, cp)
	var c_x := Transform3D(cb, cp) * Transform3D(Basis(), -rest[CHEST].origin)
	# head stays level and looks where it is told
	var lk := Basis(Vector3.UP, -_look.x) * Basis(Vector3.RIGHT, _look.y - 0.10 * tuck) * Basis(Vector3.BACK, roll * 0.3 + flinch_side * fl * 0.5)
	var np := c_x * rest[NECK].origin
	var nb := cb.slerp(lk, 0.5)
	g[NECK] = Transform3D(nb * rest[NECK].basis, np)
	g[HEAD] = Transform3D(lk * rest[HEAD].basis, np + nb * (rest[HEAD].origin - rest[NECK].origin))
	# arms
	for i in 2:
		var q := 1.0 if i == 0 else -1.0
		var ua := UAR if i == 0 else UAL
		var sh := c_x * rest[ua].origin
		var grip := grip_r if i == 0 else grip_l
		var wr0 := rest[ua + 2].origin
		var hr := steer_basis
		var wrist := grip + hr * (wr0 - GRIP0 * Vector3(q, 1, 1))
		var pole := Vector3(q * 0.85, -0.55, 0.25 + 0.3 * tuck)
		var armed := weapon != "" and i == 1
		if act == Act.CHEER and i == 0:
			var up := sh + Vector3(q * 0.12, 0.50 + 0.05 * sin(act_t * 14.0), -0.05)
			wrist = wrist.lerp(up, k)
			hr = hr.slerp(Basis(Vector3.RIGHT, 1.6), k)
			pole = pole.lerp(Vector3(q, 0.1, 0.4), k)
		elif (act == Act.PUNCH or act == Act.SWING) and q == sd:
			var a := _ease(t / 0.28)
			var b := _ease((t - 0.28) / 0.15)
			var c := _ease((t - 0.62) / 0.38)
			if act == Act.PUNCH:
				var w := sh + Vector3(q * 0.16, -0.10, 0.16)
				var p := sh + Vector3(q * 0.545, 0.02, -0.05)
				wrist = wrist.lerp(w, a).lerp(p, b).lerp(grip + steer_basis * (wr0 - GRIP0 * Vector3(q, 1, 1)), c)
				hr = hr.slerp(Basis(Vector3.UP, -q * 1.45), maxf(a * 0.5, b) * (1.0 - c))
				pole = pole.lerp(Vector3(q * 0.2, -0.6, 0.9), a * (1.0 - c))
			else:
				var w := sh + Vector3(q * 0.20, 0.40, 0.16)
				var p := sh + Vector3(q * 0.50, 0.02, -0.14)
				var f := sh + Vector3(q * 0.30, -0.22, -0.36)
				wrist = wrist.lerp(w, a).lerp(p, b).lerp(f, _ease((t - 0.42) / 0.2)).lerp(grip + steer_basis * (wr0 - GRIP0 * Vector3(q, 1, 1)), c)
				hr = hr.slerp(Basis(Vector3.RIGHT, 1.0), a).slerp(Basis(Vector3.UP, -q * 1.35), b).slerp(steer_basis, c)
				pole = pole.lerp(Vector3(q * 0.9, 0.2, 0.7), a * (1.0 - c))
				armed = weapon != ""
		var e := _limb(ua, ua + 1, ua + 2, sh, wrist, pole, arm[0], arm[1])
		g[ua + 2] = Transform3D(hr * rest[ua + 2].basis, e)
		# whatever is in the hand
		var swinging: bool = act == Act.SWING
		if weapon != "" and ((swinging and q == sd) or (not swinging and i == 1)):
			var fist := e + hr * (GRIP0 * Vector3(q, 1, 1) - wr0)
			var d0 := Vector3(q * 0.55, 0.62, 0.62)
			var dw := d0
			if swinging:
				dw = d0.slerp(Vector3(q * 0.30, 0.85, 0.65).normalized(), _ease(t / 0.28)).slerp(Vector3(q, 0.10, -0.10).normalized(), _ease((t - 0.28) / 0.15)).slerp(Vector3(q * 0.35, -0.45, -0.85).normalized(), _ease((t - 0.43) / 0.2)).slerp(d0.normalized(), _ease((t - 0.62) / 0.38))
			var y := dw.normalized()
			var x := y.cross(Vector3(0.1, 0.2, 1)).normalized()
			weapon_mi.transform = Transform3D(Basis(x, y, x.cross(y)), fist)
	# legs
	for i in 2:
		var q := 1.0 if i == 0 else -1.0
		var th := THR if i == 0 else THL
		var hj := h_x * rest[th].origin
		var peg := peg_r if i == 0 else peg_l
		var ank := peg + ANKLE_OFF * Vector3(q, 1, 1)
		var fr := Basis()
		var inside := clampf(hang * q, 0.0, 1.0)
		var pole := Vector3(q * (0.30 + inside * 1.5), 0.75 - inside * 0.35, -0.75)
		if foot_down > 0.0 and i == 1:
			ank = ank.lerp(Vector3(-0.43, 0.105, 0.02), foot_down)
			pole = pole.lerp(Vector3(-0.35, 0.3, -1.0), foot_down)
			fr = Basis(Vector3.RIGHT, 0.38 * foot_down)
		if act == Act.KICK and q == sd:
			var a := _ease(t / 0.28)
			var b := _ease((t - 0.28) / 0.14)
			var c := _ease((t - 0.60) / 0.40)
			var w := peg + Vector3(q * 0.10, 0.34, -0.02)
			var p := hj + Vector3(q * 0.74, -0.10, -0.10)
			ank = ank.lerp(w, a).lerp(p, b).lerp(peg + ANKLE_OFF * Vector3(q, 1, 1), c)
			fr = Basis(Vector3.BACK, q * 1.25 * maxf(a * 0.4, b) * (1.0 - c))
			pole = pole.lerp(Vector3(q * 0.5, 1.0, -0.5), a * (1.0 - c))
		var e := _limb(th, th + 1, th + 2, hj, ank, pole, leg[0], leg[1])
		g[th + 2] = Transform3D(fr * rest[th + 2].basis, e)
	_apply()

func _apply() -> void:
	for i in 17:
		var p: int = PAR[i]
		sk.set_bone_pose(idx[i], g[i] if p < 0 else g[p].affine_inverse() * g[i])
	head.transform = g[HEAD] * rinv[HEAD] * SEAT
	if twins.size() > 1:
		twins[1].transform = head.transform

func eye() -> Vector3:
	return g[HEAD] * rinv[HEAD] * Vector3(0, 1.625, -0.115)

func fist_pos(side: float) -> Vector3:
	return g[HAR if side > 0.0 else HAL].origin

# ------------------------------------------------------------------ tumbling
const RP := [HIPS, NECK, HEAD, UAR, FAR, HAR, UAL, FAL, HAL, THR, SHR, FOR, THL, SHL, FOL]
const LINKS := [[0, 1], [1, 2], [3, 6], [9, 12], [3, 9], [6, 12], [3, 12], [6, 9], [0, 9], [0, 12], [1, 3], [1, 6], [0, 3], [0, 6], [2, 3], [2, 6],
	[3, 4], [4, 5], [6, 7], [7, 8], [9, 10], [10, 11], [12, 13], [13, 14]]
const RADS := [0.15, 0.13, 0.13, 0.10, 0.07, 0.07, 0.10, 0.07, 0.07, 0.12, 0.09, 0.08, 0.12, 0.09, 0.08]
var rag := false
var rp := PackedVector3Array()
var rq := PackedVector3Array()
var rl := PackedFloat32Array()
var rag_hit := 0.0          # how hard the last ground contact was, for sounds
var rag_rest := 0.0

## Let go.  Points are in world space.
func ragdoll(vel: Vector3, spin: Vector3) -> void:
	rag = true
	rag_rest = 0.0
	act = Act.NONE
	rp.resize(15)
	rq.resize(15)
	var gx := global_transform
	var c := gx * g[SPINE].origin
	for i in 15:
		var o: Vector3 = g[RP[i]].origin
		if i == 2:
			o = head.transform * Vector3(0, 1.69, 0.03)
		elif i == 11 or i == 14:
			o = g[RP[i]] * (rinv[RP[i]] * (TOE0 * Vector3(1.0 if i == 11 else -1.0, 1, 1)))
		var w := gx * o
		rp[i] = w
		rq[i] = w - (vel + spin.cross(w - c)) * (1.0 / 120.0)
	rl.resize(LINKS.size())
	for i in LINKS.size():
		rl[i] = rp[LINKS[i][0]].distance_to(rp[LINKS[i][1]])
	rl[16] = arm[0]; rl[17] = arm[1]; rl[18] = arm[0]; rl[19] = arm[1]
	rl[20] = leg[0]; rl[21] = leg[1] + 0.10; rl[22] = leg[0]; rl[23] = leg[1] + 0.10
	top_level = true
	global_transform = Transform3D()
	set_weapon("")
	_acc = 0.0

var _acc := 0.0

func rag_step(dt: float, ground: Callable) -> void:
	_acc = minf(_acc + dt, 0.05)
	rag_hit = 0.0
	while _acc >= 1.0 / 120.0:
		_acc -= 1.0 / 120.0
		_sub(1.0 / 120.0, ground)
	_rag_pose()

func rag_centre() -> Vector3:
	return (rp[0] + rp[1]) * 0.5

func rag_vel() -> Vector3:
	return (rp[0] - rq[0]) * 120.0

func _sub(h: float, ground: Callable) -> void:
	var cen := rag_centre()
	var base: Vector4 = ground.call(cen)              # see Race.ground_at
	var rx := Vector3(cos(base.w), 0.0, -sin(base.w)) * base.z      # towards whatever lines the road
	for i in 15:
		var v := (rp[i] - rq[i]) * 0.9985
		rq[i] = rp[i]
		rp[i] += v + Vector3(0, -13.0 * h * h, 0)
	for it in 3:
		for i in LINKS.size():
			var a: int = LINKS[i][0]
			var b: int = LINKS[i][1]
			var d := rp[b] - rp[a]
			var l := maxf(d.length(), 0.001)
			var e := d * (0.5 * (l - rl[i]) / l)
			rp[a] += e
			rp[b] -= e
		# elbows and knees never fold flat
		for q in [[3, 5, 0.22], [6, 8, 0.22], [9, 11, 0.38], [12, 14, 0.38], [2, 0, 0.62], [10, 13, 0.16], [5, 8, 0.12], [1, 10, 0.34], [1, 13, 0.34]]:
			var d: Vector3 = rp[q[1]] - rp[q[0]]
			var l := maxf(d.length(), 0.001)
			if l < q[2]:
				var e: Vector3 = d * (0.5 * (l - float(q[2])) / l)
				rp[q[0]] += e
				rp[q[1]] -= e
	var moving := 0.0
	for i in 15:
		var out: float = base.y + (rp[i] - cen).dot(rx) + RADS[i]
		if out > 0.0:
			var v := rp[i] - rq[i]
			var vl := v.dot(rx)
			rag_hit = maxf(rag_hit, vl * 60.0)
			rp[i] -= rx * minf(out, 0.05)
			rq[i] = rp[i] - (v - rx * maxf(vl, 0.0) * 1.2) * (0.994 if out < 1.0 else 0.93)
		var gy: float = base.x + RADS[i]
		if rp[i].y < gy:
			var v := rp[i] - rq[i]
			var hit := -v.y * 120.0
			rag_hit = maxf(rag_hit, hit)
			rp[i].y = gy
			var fr := 0.955 if hit < 2.0 else 0.90
			rq[i] = rp[i] - Vector3(v.x * fr, -v.y * 0.32 if hit > 1.2 else 0.0, v.z * fr)
		moving = maxf(moving, (rp[i] - rq[i]).length() * 120.0)
	rag_rest = rag_rest + h if moving < 0.6 else 0.0

func _rag_pose() -> void:
	var up := (rp[1] - rp[0]).normalized()
	var rt := (rp[3] - rp[6]).normalized()
	var hrt := (rp[9] - rp[12]).normalized()
	var r_up := (rest[NECK].origin - rest[HIPS].origin).normalized()
	var f0 := _tri(r_up, Vector3.RIGHT)
	var hb := _tri(up, hrt) * f0.transposed()
	var cb := _tri(up, rt) * f0.transposed()
	var hx := Transform3D(hb, rp[0]) * Transform3D(Basis(), -rest[HIPS].origin)
	g[HIPS] = hx * rest[HIPS]
	var mb := hb.slerp(cb, 0.5)
	g[SPINE] = Transform3D(mb * rest[SPINE].basis, hx * rest[SPINE].origin)
	var cp := g[SPINE].origin + mb * (rest[CHEST].origin - rest[SPINE].origin)
	g[CHEST] = Transform3D(cb * rest[CHEST].basis, cp)
	var cx := Transform3D(cb, cp) * Transform3D(Basis(), -rest[CHEST].origin)
	var np := cx * rest[NECK].origin
	g[NECK] = Transform3D(cb * rest[NECK].basis, np)
	var hd := (rp[2] - np).normalized()
	var hdb := _tri(hd, rt) * _tri((Vector3(0, 1.69, 0.03) - rest[NECK].origin).normalized(), Vector3.RIGHT).transposed()
	g[HEAD] = Transform3D(hdb * rest[HEAD].basis, np + cb * (rest[HEAD].origin - rest[NECK].origin))
	for i in 2:
		var ua := UAR if i == 0 else UAL
		var s := 3 + i * 3
		var a := cx * rest[ua].origin
		var e := _limb(ua, ua + 1, ua + 2, a, rp[s + 2], rp[s + 1] - (a + rp[s + 2]) * 0.5, arm[0], arm[1])
		g[ua + 2] = Transform3D(g[ua + 1].basis * rest[ua + 1].basis.inverse() * rest[ua + 2].basis, e)
		var th := THR if i == 0 else THL
		var l := 9 + i * 3
		var b := hx * rest[th].origin
		var f := _limb(th, th + 1, th + 2, b, rp[l + 2].lerp(rp[l + 1], 0.12), rp[l + 1] - (b + rp[l + 2]) * 0.5, leg[0], leg[1])
		g[th + 2] = Transform3D(g[th + 1].basis * rest[th + 1].basis.inverse() * rest[th + 2].basis, f)
	_apply()

static func _tri(up: Vector3, right: Vector3) -> Basis:
	var z := right.cross(up)
	z = z.normalized() if z.length_squared() > 1e-8 else Vector3.BACK
	return Basis(up.cross(z), up, z)

func remount() -> void:
	rag = false
	top_level = false
	transform = Transform3D()
	flinch = 0.0
