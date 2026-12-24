class_name CamRig
extends Camera3D
## The camera operator: chases, shakes, leans, and knows when to look at something going wrong.

enum Mode { CHASE, HELMET, CRASH, KO, INTRO, FINISH, FREE, SHOW }
var race: Node
var track: Track
var mode := Mode.CHASE
var shake := 0.0
var kick := Vector3.ZERO
var t := 0.0
var pos := Vector3.ZERO
var tgt := Vector3.ZERO
var rolla := 0.0
var fovn := 64.0
var ko: Racer = null
var ko_t := 0.0
var orbit := 0.0
var side := 1.0
var seen := false
var behind := false
var show_kind := 0          # 0 cuts between angles, 1 stays up in the air
var show_i := 0
var show_t := 0.0
var last := Vector3.ZERO
var vel := Vector3.ZERO

func _init() -> void:
	cull_mask = ~SunShadow.LAYER
	near = 0.12
	far = 9500.0
	fov = 64.0

func bump(a: float) -> void:
	if Game.opt.shake:
		shake = minf(shake + a, 1.6)

func watch_ko(r: Racer) -> void:
	ko = r
	ko_t = 0.0

func snap() -> void:
	seen = false

func tick(dt: float, real_dt: float) -> void:
	t += real_dt
	shake = maxf(0.0, shake - real_dt * 2.2)
	var p: Racer = race.player
	var f := 64.0
	var want := Vector3.ZERO
	var look := Vector3.ZERO
	var stiff := 14.0
	var rl := 0.0
	var m: int = mode
	if m == Mode.CHASE or m == Mode.HELMET:
		if p.st == Racer.St.DOWN:
			m = Mode.CRASH
	if (m == Mode.CHASE or m == Mode.HELMET) and Input.is_action_pressed("back") != behind:
		behind = not behind
		seen = false
	if behind and m == Mode.HELMET:
		m = Mode.CHASE
	p.rider.set_first(m == Mode.HELMET)
	match m:
		Mode.SHOW:
			_show(p, real_dt)
			return
		Mode.CHASE, Mode.KO:
			var fr := track.frame(p.s, p.d * 0.5)
			var k := clampf(p.v / 70.0, 0.0, 1.2)
			var back := lerpf(4.3, 3.75, k) + (0.55 if p.boost else 0.0)
			var up := lerpf(1.72, 1.42, k)
			var base := p.global_position
			want = base - (-fr.z) * back + Vector3.UP * up - fr.x * (p.vd + p.push) * 0.055
			var gy := track.height_at(clampf(p.s - back, 0.0, track.length), p.d) + 0.55
			want.y = maxf(want.y, gy)
			var ahead := track.point(p.s + 11.0 + p.v * 0.18, p.d * 0.72)
			look = base.lerp(ahead, 0.72) + Vector3.UP * lerpf(1.02, 1.12, k)
			f = 63.0 + 17.0 * pow(k, 1.6) + (11.0 if p.boost else 0.0)
			rl = p.lean * 0.17
			stiff = 17.0
			if behind:
				want = base + (-fr.z) * 3.5 + Vector3.UP * 1.55
				want.y = maxf(want.y, track.height_at(p.s + 3.5, p.d) + 0.6)
				look = base + fr.z * 9.0 + Vector3.UP * 0.7
				f = 66.0
				ko = null
			if ko != null:
				ko_t += real_dt
				var kk := sin(clampf(ko_t / 1.05, 0.0, 1.0) * PI)
				var c := ko.rider.rag_centre() if ko.st == Racer.St.DOWN else ko.global_position + Vector3.UP
				look = look.lerp(c, 0.55 * kk)
				f -= 13.0 * kk
				want += fr.x * signf(p.d - ko.d) * 0.9 * kk
				if ko_t > 1.05:
					ko = null
		Mode.HELMET:
			# hung off the handlebars, so that every bike gets the same good view, and nudged by the rider's own head
			var eye := p.rider.eye()
			var bars := (p.rider.grip_r + p.rider.grip_l) * 0.5
			var h := p.pivot.global_transform * Vector3(eye.x * 0.7, bars.y + 0.43 + (eye.y - bars.y - 0.5) * 0.12, bars.z + 0.50)
			# bars, clocks and gloves belong in the picture: sit back a little and look down over them
			var bb := p.pivot.global_basis.orthonormalized()
			var ahead := (track.point(p.s + 16.0 + p.v * 0.2, p.d * 0.8) + Vector3.UP * 0.9 - h).normalized()
			ahead = ahead.rotated(bb.x, -0.185)
			want = h
			look = h + ahead * 10.0
			f = 70.0 + 12.0 * pow(clampf(p.v / 75.0, 0.0, 1.2), 1.5) + (8.0 if p.boost else 0.0)
			rl = p.lean * 0.55
			stiff = 1000.0
		Mode.CRASH:
			var c := p.rider.rag_centre()
			var u := p.rider.rag_vel()
			var a := track.heading(p.s)
			orbit = lerpf(orbit, 0.9 * side, 1.0 - exp(-0.8 * real_dt))
			var dir := Vector3(sin(a + orbit), 0.0, cos(a + orbit))
			want = _keep(_clear(c + dir * 4.4 + Vector3.UP * 1.7, p), p)
			look = c + u * 0.02
			f = 58.0
			stiff = 6.0
		Mode.INTRO:
			_intro()
			return
		Mode.FINISH:
			orbit += real_dt * 0.35
			var fr := track.frame(p.s, p.d)
			var base := p.global_position
			want = base + (-fr.z).rotated(Vector3.UP, 0.5 + orbit) * 5.2 + Vector3.UP * 1.25
			want.y = maxf(want.y, track.height_at(p.s, p.d) + 0.4)
			look = base + Vector3.UP * 0.95
			f = 48.0
			stiff = 5.0
		Mode.FREE:
			return
	if m != Mode.CRASH and m != Mode.FINISH:
		orbit = 0.0
	if not seen:
		pos = want
		tgt = look
		rolla = rl
		fovn = f
		seen = true
	# the rig travels with the bike and only its drift is smoothed, so speed never drags it behind
	var carry := p.world_vel * dt if m != Mode.CRASH else p.rider.rag_vel() * dt * 0.9
	pos += carry
	tgt += carry
	pos = pos.lerp(want, 1.0 - exp(-stiff * real_dt))
	if m == Mode.CRASH:
		pos = _keep(pos, p)
	tgt = tgt.lerp(look, 1.0 - exp(-(stiff * 0.8) * real_dt))
	rolla = lerpf(rolla, rl, 1.0 - exp(-7.0 * real_dt))
	fovn = lerpf(fovn, f, 1.0 - exp(-4.5 * real_dt))
	_aim(p, dt)

func _aim(p: Racer, dt: float) -> void:
	var sp := clampf(p.v / 80.0, 0.0, 1.2) if p.st == Racer.St.RIDE else 0.0
	var q := (shake * shake * 0.16 + (sp * sp * 0.012 + p.rough * 0.05 * sp + (0.018 if p.boost else 0.0)) * (1.0 if Game.opt.shake else 0.0))
	var j := Vector3(sin(t * 47.0) + sin(t * 31.3 + 1.0), sin(t * 53.0 + 2.0) + sin(t * 27.1), 0.0) * 0.5 * q
	kick = kick.lerp(Vector3.ZERO, 1.0 - exp(-9.0 * dt))
	var b := Basis.looking_at((tgt - pos).normalized(), Vector3.UP)
	b = b * Basis(Vector3.BACK, -rolla + sin(t * 39.0) * q * 0.12)
	global_transform = Transform3D(b, pos + b * (j + kick))
	fov = clampf(fovn, 20.0, 110.0)
	vel = (pos - last) / maxf(dt, 0.001)
	last = pos

## The crash camera stays over the tarmac, above the ground and under the roof: lamp posts, signs and shop fronts begin
## where the shoulder ends.  When someone goes over the rail or down the bank it follows, always from the uphill, road side.
func _keep(w: Vector3, p: Racer) -> Vector3:
	var s := track.nearest_s(w, p.s, 20.0)
	var a := track.heading(s)
	var rx := Vector3(cos(a), 0.0, -sin(a))
	var cd := (w - track.centre(s)).dot(rx)
	var right := p.d > 0.0
	var shut: bool = track.kind_at(s, right) == 1 or track.kind_at(p.s, right) == 1 or track.tunnel_at(s) > 0.2
	var to := clampf(cd, -6.0, 6.0)
	var far := absf(p.d) - 2.6
	if far > 6.0 and not shut:
		to = signf(p.d) * minf(far, 21.0)
	w += rx * (to - cd)
	var gy := track.height_at(s, to)
	if track.water:
		gy = maxf(gy, 0.0)
	w.y = maxf(w.y, gy + lerpf(0.8, 2.7, smoothstep(6.0, 8.5, absf(to))))
	if track.tunnel_at(s) > 0.2:
		w.y = minf(w.y, gy + 3.4)
	return w

## Nobody wants a camera inside a truck.
func _clear(w: Vector3, p: Racer) -> Vector3:
	for c in race.traffic.cars:
		if absf(c.s - p.s) < 30.0 and c.node and c.node.visible:
			var q: Vector3 = c.node.global_transform.affine_inverse() * w
			var h: Vector3 = c.dim * 0.5 + Vector3(0.7, 0.0, 0.7)
			if absf(q.x) < h.x and absf(q.z) < h.z and q.y < c.dim.y + 0.7:
				w.y += c.dim.y + 0.7 - q.y
	return w

## Angles for the race that runs behind the menus.
func _show(p: Racer, dt: float) -> void:
	show_t += dt
	var kind := 9 if show_kind == 1 else show_i
	if show_kind == 0 and show_t > [6.5, 6.0, 5.5, 7.0, 5.0][show_i]:
		show_t = 0.0
		show_i = (show_i + 1) % 5
		seen = false
		kind = show_i
	var fr := track.frame(p.s, 0.0)
	var b := p.global_position
	var w := Vector3.ZERO
	var l := b + Vector3.UP * 0.95
	var f := 50.0
	var stiff := 9.0
	if p.st == Racer.St.DOWN:
		b = p.rider.rag_centre()
		l = b
	match kind:
		0:
			w = b - fr.z * (6.0 - show_t * 0.35) + fr.x * (-2.6 + show_t * 0.25) + Vector3.UP * 0.85
			l = b + Vector3.UP * 0.90 + fr.x * -1.3
			f = 46.0
		1:
			w = b + fr.x * -4.6 + fr.z * (1.8 - show_t * 0.8) + Vector3.UP * 1.05
			l = b + fr.x * 0.4 - fr.z * 0.4 + Vector3.UP * 0.85 + fr.z * 1.0
			f = 52.0
		2:
			w = b + fr.z * 8.2 + Vector3.UP * 2.9 + fr.x * 1.2
			l = track.point(p.s + 14.0, 1.0) + Vector3.UP * 1.2 - fr.x * 1.5
			f = 58.0
		3:
			if not seen:
				side = 1.0 if randf() < 0.5 else -1.0
				orbit = p.s + 78.0 + p.v * 1.4
			w = track.point(orbit, 8.3 * side) + Vector3.UP * 0.9
			l = b + Vector3.UP * 0.9
			f = clampf(1500.0 / maxf(w.distance_to(b), 18.0), 16.0, 62.0)
			stiff = 60.0
			if p.s > orbit + 60.0:
				show_t = 99.0
		4:
			w = b + fr.z * 2.6 + fr.x * 1.5 + Vector3.UP * 0.62
			l = b - fr.z * 8.0 + Vector3.UP * 0.95 - fr.x * 1.4
			f = 70.0
		9:                                        # a helicopter that never leaves the road's own air
			var qs := p.s - 25.0 - 5.0 * sin(show_t * 0.21)
			w = track.point(qs, 7.5 * sin(show_t * 0.17 + 0.8)) + Vector3.UP * (10.5 + 3.5 * sin(show_t * 0.26))
			l = track.point(p.s + 10.0, 0.0) + Vector3.UP * 0.5 - fr.x * 4.5
			f = 54.0
			stiff = 3.5
	if kind != 9:
		w.y = maxf(w.y, track.height_at(track.nearest_s(w, p.s if kind != 3 else orbit, 14.0), clampf((w - track.centre(p.s if kind != 3 else orbit)).dot(fr.x), -24.0, 24.0)) + 0.45)
	if kind != 9 and kind != 3:
		var o := _clear(w, p)
		if kind < 2 and show_t > 0.8 and o.distance_to(w) > 0.35:
			show_t = 99.0              # somebody's roof is in the way: cut to the next one
		w = o
	if kind != 9:
		# the name of the game and the menu stand on the left, so the rider belongs right of them, whatever the shape of the window
		var vs := get_viewport().get_visible_rect().size
		var asp := vs.x / maxf(vs.y, 1.0)
		var at := clampf(1.44 / asp - 0.58, 0.24, 0.60)
		var to := l - w
		var him := Vector3(b.x - w.x, 0.0, b.z - w.z).normalized().rotated(Vector3.UP, atan(at * asp * tan(deg_to_rad(f * 0.5))))
		l = w + him * Vector2(to.x, to.z).length() + Vector3.UP * to.y
	if not seen:
		pos = w
		tgt = l
		fovn = f
		rolla = 0.0
		seen = true
	if kind != 3:
		pos += p.world_vel * dt
	tgt += p.world_vel * dt
	pos = pos.lerp(w, 1.0 - exp(-stiff * dt))
	tgt = tgt.lerp(l, 1.0 - exp(-maxf(stiff, 8.0) * dt))
	fovn = lerpf(fovn, f, 1.0 - exp(-5.0 * dt))
	rolla = 0.0
	_aim(p, dt)

var shots: Array = []
var shot := -1
var shot_t := 0.0

func intro(list: Array) -> void:
	shots = list
	shot = 0
	shot_t = 0.0
	mode = Mode.INTRO

## Each shot: [seconds, from, to, look from, look to, fov]
func _intro() -> void:
	if shot >= shots.size():
		return
	var q: Array = shots[shot]
	shot_t += get_process_delta_time()
	var k: float = clampf(shot_t / float(q[0]), 0.0, 1.0)
	var e: float = k * k * (3.0 - 2.0 * k) * 0.35 + k * 0.65
	var a: Vector3 = q[1].lerp(q[2], e)
	var b: Vector3 = q[3].lerp(q[4], e)
	pos = a
	tgt = b
	vel = Vector3.ZERO
	last = a
	global_transform = Transform3D(Basis.looking_at((b - a).normalized(), Vector3.UP), a)
	fov = q[5]
	fovn = fov
	if k >= 1.0:
		shot += 1
		shot_t = 0.0

func intro_done() -> bool:
	return shot >= shots.size()
