class_name Racer
extends Node3D
## One bike and its rider, living in road space: s along the road, d to the right of the centre line, y up.

const AXIS := Vector3(0, 0.913545, 0.406737)
enum St { GRID, RIDE, DOWN, OUT, FINISH }

var race: Node
var track: Track
var id := ""
var who: Dictionary
var spec: Dictionary
var is_player := false
var is_cop := false
var st := St.GRID
var rider: Rider
var pivot := Node3D.new()
var model: Node3D
var n_body: MeshInstance3D
var n_steer: MeshInstance3D
var n_wf: MeshInstance3D
var n_wr: MeshInstance3D
var n_swing: MeshInstance3D
var a_exh: Node3D
var a_grip_r: Node3D
var a_grip_l: Node3D
var steer_rest: Transform3D
var rear_z := 0.7
var mat: ShaderMaterial
var shadow: MeshInstance3D
var twins: Array[MeshInstance3D] = []

# motion
var s := 0.0
var d := 0.0
var y := 0.0
var v := 0.0
var vd := 0.0
var vy := 0.0
var air := false
var air_t := 0.0
var lean := 0.0
var steer := 0.0
var yaw := 0.0
var pitch := 0.0
var spin := 0.0
var bounce := 0.0
var bounce_v := 0.0
var push := 0.0
var rough := 0.0          # what the road is doing to the bike right now
var scrape := 0.0         # sparks along a wall
var slip := 0.0           # in somebody's wake
var skid := 0.0
# orders
var gas := 0.0
var brk := 0.0
var turn := 0.0
var boost := false
var gear := 1
var rpm := 0.12          # 0 idle .. 1 redline
var shift := 0.0         # throttle cut while changing gear
# condition
var hp := 100.0
var hp_max := 100.0
var bike_hp := 100.0
var rage := 0.0
var weapon := ""
var weapon_left := 0
var cool := 0.0
var stun := 0.0
var safe := 0.0           # cannot be hurt for this long
var down_t := 0.0
var hit_by: Racer = null
var hit_t := 0.0
var room_l := 9.0        # clear air beside the bike, set by Race
var room_r := 9.0
var slam_t := 0.0        # just survived a hard one into the barrier
var kos := 0
var place := 1
var finish_t := 0.0
var struck := false       # this blow has already landed
var victim: Racer = null
# the brain
var anger := 0.0
var skill := 1.0
var aggro := 0.5
var want_d := 2.0
var want_v := 40.0
var think_t := 0.0
var mood_t := 0.0
var target: Racer = null
var lane_pref := 2.0
var pull := 1.0            # rivals get a head start out of the gate
var slot := 0.0            # where in the field this rider likes to be, metres ahead of you
var rng := RandomNumberGenerator.new()
# lying on the road
var bp := Vector3.ZERO
var bv := Vector3.ZERO
var bb := Basis()
var bw := Vector3.ZERO
var rest_t := 0.0
var world_vel := Vector3.ZERO
var _lastpos := Vector3.ZERO

static var bikes := {}

func setup(p_race: Node, p_id: String, bike: String, mine := false) -> void:
	race = p_race
	id = p_id
	track = race.track
	is_player = mine
	who = Game.CAST[id]
	is_cop = id == "warden"
	spec = Game.spec_for(bike, mine)
	rng.seed = hash(id) + 77
	name = id
	var cols: Array = spec.cols if mine or not who.has("cols") else who.cols
	mat = Mats.make("mech", {paint_a = Mats.hexv(cols[0]), paint_b = Mats.hexv(cols[1]), paint_c = Mats.hexv(cols[2]), dirt = 0.22 if mine else 0.35, brake = 0.0})
	if not bikes.has(bike):
		bikes[bike] = load("res://models/%s.glb" % bike)
	model = bikes[bike].instantiate()
	add_child(pivot)
	pivot.add_child(model)
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, mat)
	n_body = model.find_child("Body")
	n_steer = model.find_child("Steer")
	n_wf = model.find_child("WheelF")
	n_wr = model.find_child("WheelR")
	n_swing = model.find_child("Swing")
	a_exh = model.find_child("A_exhaust")
	a_grip_r = model.find_child("A_gripr")
	a_grip_l = model.find_child("A_gripl")
	steer_rest = n_steer.transform
	rear_z = (model.find_child("A_rear") as Node3D).position.z
	rider = Rider.new()
	pivot.add_child(rider)
	rider.setup(who.body, id, who.head, who.suit, who.helm)
	rider.seat = (model.find_child("A_seat") as Node3D).position
	rider.peg_r = (model.find_child("A_pegr") as Node3D).position
	rider.peg_l = (model.find_child("A_pegl") as Node3D).position
	skill = who.get("skill", 1.0)
	aggro = who.get("aggro", 0.5)
	hp_max = {"race": 90.0, "race_f": 84.0, "biker": 105.0, "brute": 135.0, "cop": 110.0}[who.body]
	if mine:
		hp_max = 100.0
	hp_max *= sqrt(spec.armour)
	hp = hp_max
	arm(who.get("weapon", ""))
	shadow = MeshInstance3D.new()
	shadow.mesh = race.fx.blob_mesh()
	shadow.material_override = race.fx.blob_mat
	shadow.scale = Vector3(0.62, 1.0, 1.25)
	add_child(shadow)

func cast_shadows(dm: ShaderMaterial) -> void:
	for mi in [n_body, n_steer, n_wf, n_wr, n_swing]:
		var t := SunShadow.twin(mi, dm)
		t.lod_bias = 0.15
		twins.append(t)
	rider.add_shadow(dm)

func show_shadows(on: bool) -> void:
	for t in twins:
		t.visible = on
	for t in rider.twins:
		t.visible = on

func arm(w: String) -> void:
	weapon = w
	weapon_left = {"": 0, "bat": 9, "wrench": 10, "chain": 9, "baton": 12, "sign": 6}[w]
	rider.set_weapon(w)

func alive() -> bool:
	return st == St.RIDE

func put(p_s: float, p_d: float) -> void:
	s = p_s
	d = p_d
	y = track.height_at(s, d)
	vy = 0.0
	want_d = d
	lane_pref = d

func forward() -> Vector3:
	return -pivot.global_basis.z

# ------------------------------------------------------------------ riding
func ride(dt: float) -> void:
	var ad := absf(d)
	var top: float = spec.top
	var gd := track.grade_at(s)
	var curve := track.curve_at(s)
	var on_dirt := ad > Track.EDGE + 0.2 and not air
	if boost and rage > 0.0 and st == St.RIDE:
		top *= 1.17
	else:
		boost = false
	var a := 0.0
	var x := v / top
	if gas > 0.0:
		a = spec.acc * pull * gas * (1.0 - pow(minf(x, 1.3), 2.4)) * (1.35 if v < 18.0 else 1.0)
	else:
		a = -2.2 - v * 0.035
	if boost:
		a += 7.0 * (1.0 - pow(minf(x, 1.2), 4.0)) + 1.5
	a += slip * 2.4 * (1.0 if x < 1.08 else 0.0)
	a -= gd * 6.0
	if x > 1.0 and not boost:
		a -= (v - top) * 0.8
	if brk > 0.0:
		a -= 19.0 * brk * (0.8 if track.mood.wet > 0.5 else 1.0)
	if on_dirt:
		a -= 3.0 + maxf(v - 24.0, 0.0) * 0.42
	if stun > 0.0:
		a -= 6.0
	if air:
		a = -1.0
	v = maxf(0.0, v + a * dt)
	if brk > 0.0 and v < 0.4:
		v = 0.0
	# sideways
	var sharp := 7.5 if not is_player else 8.5
	steer = lerpf(steer, turn if stun <= 0.0 else turn * 0.25, 1.0 - exp(-sharp * dt))
	var wet: float = track.mood.wet
	var gripk: float = spec.grip * (1.0 - 0.10 * wet) * (0.62 if on_dirt else 1.0) * (0.25 if air else 1.0)
	var lat := gripk * lerpf(5.0, 12.8, clampf(v / 58.0, 0.0, 1.0)) * minf(1.0, v / 7.0)
	vd = lerpf(vd, steer * lat, 1.0 - exp(-(6.0 if not air else 0.6) * dt))
	var assist := 0.55 if (not is_player or Game.opt.assist) else 0.85
	push = curve * v * v * 0.215 * assist / maxf(gripk, 0.4) if not air else 0.0
	d += (vd + push) * dt
	s += v * dt / maxf(1.0 + curve * d, 0.3)
	# what lines the road
	scrape = 0.0
	var right := d > 0.0
	var lim := track.limit_at(s, right) - 0.38
	ad = absf(d)
	if ad > lim and ad < lim + 6.0:
		var into := (vd + push) * signf(d)
		d = lim * signf(d)
		var k := track.kind_at(s, right)
		if k > 0:
			scrape = clampf(v / 40.0, 0.0, 1.0)
			race.on_wall(self, into, right, k)
			v *= 1.0 - (0.30 if into < 3.0 else 0.75) * dt
			if into > 4.5:
				vd = -signf(d) * (2.5 + into * 0.35)
			else:
				vd = minf(vd * signf(d), 0.0) * signf(d) - signf(d) * 0.4
		else:
			v *= 1.0 - 1.4 * dt
			vd *= 0.5
	# up and down
	var gy := track.height_at(s, d)
	if air:
		air_t += dt
		vy -= 17.0 * dt
		y += vy * dt
		if y <= gy:
			var fall := track.grade_at(s) * v - vy
			y = gy
			air = false
			bounce_v -= clampf(fall * 0.22, 0.0, 2.6)
			race.on_land(self, fall, air_t)
			vy = track.grade_at(s) * v
	else:
		var climb := (gy - y) / maxf(dt, 0.001)
		if absf(climb) > 60.0:
			climb = gd * v
		# the road drops away faster than a bike can fall
		if vy - 17.0 * dt > climb + 1.1 and v > 24.0 and absf(d) < 9.0:
			air = true
			air_t = 0.0
			vy *= 1.12
			y += vy * dt
		else:
			vy = lerpf(vy, climb, 1.0 - exp(-18.0 * dt))
			y = gy
	rough = 0.0
	if not air:
		if on_dirt:
			rough = clampf(v / 30.0, 0.0, 1.0)
		elif absf(ad - 7.05) < 0.35:
			rough = clampf(v / 60.0, 0.0, 0.6)
	skid = clampf(brk * 1.4 - 0.5, 0.0, 1.0) * clampf(v / 14.0, 0.0, 1.0) if not air else 0.0
	cool = maxf(0.0, cool - dt)
	stun = maxf(0.0, stun - dt)
	safe = maxf(0.0, safe - dt)
	hit_t = maxf(0.0, hit_t - dt)
	slam_t = maxf(0.0, slam_t - dt)
	spin += v * dt
	_gearbox(dt)

const RATIO := [0.0, 0.24, 0.38, 0.53, 0.69, 0.86, 1.10]
func _gearbox(dt: float) -> void:
	var x := v / float(spec.top)
	shift = maxf(0.0, shift - dt)
	if gear < 6 and x > RATIO[gear] * 0.965 and shift <= 0.0:
		gear += 1
		shift = 0.13
	elif gear > 1 and x < RATIO[gear - 1] * 0.74:
		gear -= 1
		shift = 0.07
	var w := clampf(x / RATIO[gear], 0.0, 1.06)
	if v < 4.0 and gas > 0.1:
		w = maxf(w, 0.42 * gas)
	if air and gas > 0.1:
		w = minf(w + 0.14, 1.06)
	rpm = lerpf(rpm, maxf(w, 0.12), 1.0 - exp(-(16.0 if w < rpm else 11.0) * dt))

## Put the models where the numbers say.
func place_model(dt: float, detail: bool) -> void:
	if st == St.DOWN:
		return
	var fr := track.frame(s, d)
	var pos := track.point(s, d)
	pos.y = y
	global_transform = Transform3D(fr, pos)
	world_vel = -fr.z * v + fr.x * (vd + push) + Vector3(0, vy if air else 0.0, 0)
	_lastpos = pos
	var curve := track.curve_at(s)
	var ln := -atan(v * v * curve * 0.42 / 9.8) + steer * 0.66 * clampf(v / 22.0, 0.0, 1.0)
	ln = clampf(ln, -0.90, 0.90)
	if stun > 0.0:
		ln += sin(stun * 21.0) * 0.22 * minf(stun * 2.0, 1.0)
	# nobody leans their head through the side of a lorry: straighten up to squeeze past
	var most := asin(clampf((room_r - 0.24) / 1.5, -0.12, 0.99))
	var least := -asin(clampf((room_l - 0.24) / 1.5, -0.12, 0.99))
	var tight := ln > most or ln < least
	ln = clampf(ln, minf(least, most), maxf(least, most))
	lean = lerpf(lean, ln, 1.0 - exp(-(16.0 if tight else 8.0) * dt))
	yaw = lerpf(yaw, atan2(vd * 1.15, maxf(v, 8.0)), 1.0 - exp(-10.0 * dt))
	var pt := 0.0
	if boost:
		pt = 0.17 * clampf(1.6 - v / spec.top, 0.15, 1.0)
	elif gas > 0.5 and v < 16.0 and v > 1.5:
		pt = 0.13
	if brk > 0.2 and v > 5.0:
		pt = -0.045 * brk
	if air:
		pt = clampf(vy * 0.012, -0.22, 0.20)
	pitch = lerpf(pitch, pt, 1.0 - exp(-(5.0 if pt > pitch else 7.0) * dt))
	bounce_v += (-bounce * 260.0 - bounce_v * 16.0) * dt
	bounce_v += (randf() - 0.5) * (rough * 7.0 + v * 0.010) * minf(dt * 60.0, 2.0) * 0.16
	bounce = clampf(bounce + bounce_v * dt, -0.10, 0.07)
	var piv := Vector3(0, 0, rear_z if pitch > 0.0 else -0.70)
	pivot.transform = Transform3D(Basis(Vector3.UP, -yaw) * Basis(Vector3.BACK, -lean), Vector3.ZERO) * Transform3D(Basis(), piv) * Transform3D(Basis(Vector3.RIGHT, pitch), Vector3.ZERO) * Transform3D(Basis(), -piv)
	n_body.position.y = bounce * 0.55
	shadow.position = Vector3(0, 0.022 - (y - track.height_at(s, d)), 0)
	shadow.rotation.y = -yaw
	var a := -steer * 0.20 * clampf(1.4 - v / 40.0, 0.12, 1.0) - lean * 0.06
	n_steer.transform = Transform3D(Basis(AXIS, a) * steer_rest.basis, steer_rest.origin + Vector3(0, bounce * 0.55, 0))
	n_wf.transform.basis = Basis(Vector3.RIGHT, -spin / float(spec.wheel))
	n_wr.transform.basis = Basis(Vector3.RIGHT, -spin * (1.0 - 0.9 * skid) / float(spec.wheel))
	for i in twins.size():
		twins[i].transform = [n_body, n_steer, n_wf, n_wr, n_swing][i].transform
	if not detail:
		return
	rider.steer_basis = Basis(AXIS, a)
	rider.grip_r = n_steer.transform * a_grip_r.position
	rider.grip_l = n_steer.transform * a_grip_l.position
	# down on the tank when there is nothing else to do
	var fast := clampf((v - 22.0) / 34.0, 0.0, 1.0)
	var tk := fast * (0.92 if gas > 0.1 else 0.45) * (1.0 - brk * 0.6)
	if rider.busy():
		tk *= 0.25
	elif boost:
		tk += 0.62
	if inside():             # looking through the visor: never so low that the clocks fill the screen
		tk = minf(tk, 0.5)
	rider.tuck = lerpf(rider.tuck, tk, 1.0 - exp(-(7.0 if boost else 4.0) * dt))
	rider.hang = lean / 0.85
	rider.bob = -bounce * 0.5 + (0.05 if air else 0.0)
	rider.foot_down = move_toward(rider.foot_down, 1.0 if v < 1.2 and st != St.FINISH else 0.0, dt * 3.5)
	var lk := Vector2(clampf(steer * 0.35 - curve * 26.0, -0.5, 0.5), 0.0)
	if target and target.st != St.OUT and is_instance_valid(target):
		var ds := target.s - s
		if absf(ds) < 9.0 and absf(target.d - d) < 5.0:
			lk = Vector2(clampf(atan2(target.d - d, maxf(ds, 0.35)), -1.25, 1.25), 0.06)
	rider.look = lk
	rider.pose(dt)

## Get out of the way of the camera: a quick clean cut, not a rider hanging about half dissolved.
func inside() -> bool:
	return is_player and race.cam.mode == CamRig.Mode.HELMET

var in_lens := false
func lens(cp: Vector3, dt: float) -> void:
	var q := pivot.global_transform.affine_inverse() * cp
	var e := Vector3(maxf(absf(q.x) - 0.22, 0.0), maxf(q.y - 1.45, 0.0), q.z - clampf(q.z, -0.95, 0.95)).length()
	in_lens = e < (0.95 if in_lens else 0.62)
	fade(move_toward(faded, 0.0 if in_lens else 1.0, dt * 9.0))

var faded := 1.0
func fade(k: float) -> void:
	if absf(k - faded) < 0.02 and not (k >= 1.0 and faded < 1.0):
		return
	faded = k
	for m in [mat, rider.mat, rider.head_mat]:
		m.set_shader_parameter("fade", k)
	shadow.visible = k > 0.3 and st != St.DOWN

func light(dt: float) -> void:
	var tn := track.tunnel_at(s)
	var su := track.sun_at(s)
	var ak := 1.0 - tn * 0.72
	for m in [mat, rider.mat, rider.head_mat]:
		m.set_shader_parameter("sun_k", su)
		m.set_shader_parameter("amb_k", ak)
	mat.set_shader_parameter("brake", 1.0 if brk > 0.1 else 0.0)

# ------------------------------------------------------------------ coming off
func world_velocity() -> Vector3:
	return world_vel

func throw_off(extra: Vector3, spin_v: Vector3, wreck := 1.0) -> void:
	if st == St.DOWN:
		return
	st = St.DOWN
	down_t = 0.0
	rest_t = 0.0
	boost = false
	gas = 0.0
	brk = 0.0
	turn = 0.0
	var wv := world_vel
	rider.ragdoll(wv * 0.92 + extra, spin_v)
	bp = pivot.global_transform * Vector3(0, 0.55, 0)
	bb = pivot.global_basis.orthonormalized()
	bv = wv * (0.90 if wreck < 1.5 else 0.45) + Vector3(extra.x * 0.15, 1.6 * wreck, extra.z * 0.15)
	bw = bb.z * (signf(randf() - 0.5) * 3.2) + Vector3.UP * randf_range(-4.0, 4.0) + bb.x * randf_range(-2.0, 1.0) * wreck
	shadow.visible = false
	v = 0.0

func tumble(dt: float) -> void:
	down_t += dt
	rider.rag_step(dt, race.ground_at)
	# the bike slides on its side, shedding sparks
	bv.y -= 17.0 * dt
	bp += bv * dt
	var g: Vector4 = race.ground_at(bp)
	var out := g.y + 0.45
	if out > 0.0:                    # the bike meets the barrier and grinds along it
		var bx := Vector3(cos(g.w), 0.0, -sin(g.w)) * g.z
		var vl := bv.dot(bx)
		bp -= bx * minf(out, 0.2)
		if vl > 0.0:
			bv -= bx * vl * 1.3
			if vl > 3.0:
				race.on_bike_hit(self, vl)
				race.fx.sparks(bp + bx * 0.3, bv * 0.5 + Vector3(0, 2.0, 0), 8, 0.8)
	var sp := Vector2(bv.x, bv.z).length()
	var touching := false
	if bp.y < g.x + 0.34:
		bp.y = g.x + 0.34
		touching = true
		if bv.y < -2.5:
			race.on_bike_hit(self, -bv.y)
			bv.y *= -0.32
			bw = bw * 0.6 + bb.x * randf_range(-2.5, 2.5)
		else:
			bv.y = 0.0
		var f := exp(-(0.55 if sp > 6.0 else 2.2) * dt)
		bv.x *= f
		bv.z *= f
		bw *= exp(-1.6 * dt)
		# settle flat on one side
		var side := bb.x if bb.x.y > 0.0 else -bb.x
		var ax := side.cross(Vector3.UP)
		bw += ax * 9.0 * dt * (1.0 if side.y < 0.985 else 0.0)
		if sp > 5.0:
			race.fx.sparks(bp - Vector3(0, 0.26, 0), bv * 0.55 + Vector3(0, 2.0, 0), 2, 0.35)
	if bw.length() > 0.01:
		bb = Basis(bw.normalized(), bw.length() * dt) * bb
		bb = bb.orthonormalized()
	global_transform = Transform3D()
	pivot.global_transform = Transform3D(bb, bp - bb.y * 0.55)
	spin += sp * dt
	n_wf.transform.basis = Basis(Vector3.RIGHT, -spin * 0.6)
	var c := rider.rag_centre()
	s = track.nearest_s(c, clampf(s, 0.0, track.length), 50.0)
	var ct := track.centre(s)
	var a := track.heading(s)
	d = (c.x - ct.x) * cos(a) - (c.z - ct.z) * sin(a)
	world_vel = rider.rag_vel()
	if rider.rag_hit > 3.0:
		race.on_body_hit(self, rider.rag_hit)
	safe = maxf(safe, 0.2)

func remount(at_s: float, at_d: float, speed: float) -> void:
	rider.remount()
	pivot.transform = Transform3D()
	rider.set_weapon(weapon)
	put(at_s, at_d)
	v = speed
	vd = 0.0
	lean = 0.0
	pitch = 0.0
	air = false
	st = St.RIDE
	safe = 2.6
	stun = 0.0
	slam_t = 0.0
	shadow.visible = true
