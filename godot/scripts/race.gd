class_name Race
extends Node3D
## One race: ten riders, a lot of innocent traffic, and the law.

signal finished(result: Dictionary)
signal note(text: String, sub: String, kind: String)
signal hurt(amount: float)

enum Phase { LOAD, INTRO, COUNT, RUN, DONE }

var track: Track
var tier := 0
var fx: Fx
var traffic: Traffic
var cam: CamRig
var sun: SunShadow
var racers: Array[Racer] = []
var player: Racer
var rivals: Array[Racer] = []
var cops: Array[Racer] = []
var phase := Phase.LOAD
var clock := 0.0
var time := 0.0
var slow := 1.0
var slow_t := 0.0
var slow_to := 1.0
var count := 3.99
var last_count := 9
var shadows_on := true
var dm: ShaderMaterial
var loose: Array = []
var g_s := 0.0
var cop_t := 24.0
var bust := 0.0
var bust_hot := false
var cash := 0
var fade := 0.0
var fading := 0.0
var mash := 0
var why := ""          # what last threw the player off
var tally := {"kos": 0, "near": 0, "air": 0.0, "top": 0.0, "stolen": 0, "clean": true}
var flame: MeshInstance3D
var flame_m: ShaderMaterial
var dust_t := 0.0
var skid_d := {}
var auto := false            # the game plays itself: title screen, tests
var ace := 0.0               # tests: how much of the bike the self-playing rider uses
var result := {}
var done_t := 0.0
var last_place := 10
var place_t := 0.0
var ended := false
var draft := 0.0
var shoulder_t := 0.0
var frame := 0
var ped_t := 0.0
var gone := false

func setup(tr: Track, p_tier: int, p_cam: CamRig, p_sun: SunShadow, bike: String, n_rivals := 9) -> void:
	track = tr
	tier = p_tier
	cam = p_cam
	sun = p_sun
	cam.race = self
	cam.track = track
	dm = Mats.make("depth")
	shadows_on = shadows_on and track.mood.head < 0.5
	fx = Fx.new()
	add_child(fx)
	traffic = Traffic.new()
	add_child(traffic)
	traffic.setup(self, dm)
	var order := Game.RIVALS.duplicate()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(track.id) + tier
	for i in range(order.size() - 1, 0, -1):
		var j := rng.randi() % (i + 1)
		var q: String = order[i]
		order[i] = order[j]
		order[j] = q
	order = order.slice(0, n_rivals)
	var lanes := [1.9, 4.6, -1.4, 3.3]
	for i in order.size():
		var r := _racer(order[i], Game.CAST[order[i]].bike, false)
		r.put(track.start_s + 26.0 - (i / 3) * 5.6 - (i % 3) * 1.1, [1.3, 3.6, 5.9][i % 3])
		r.lane_pref = [0.8, 2.6, 4.4][i % 3] + rng.randf_range(-0.6, 0.6)
		r.think_t = i * 0.013
		r.slot = [205.0, 160.0, 122.0, 90.0, 62.0, 40.0, 22.0, 8.0, -8.0][i % 9]
		rivals.append(r)
	player = _racer("nobody", bike, true)
	player.put(track.start_s + 5.0, 3.3)
	if tier == 0 and Game.save.races == 0:
		player.arm("")
	flame_m = Mats.make("flame", {power = 0.0})
	flame = MeshInstance3D.new()
	flame.mesh = Fx.flame_mesh(0.12)
	flame.material_override = flame_m
	flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	player.pivot.add_child(flame)
	flame.position = player.a_exh.position
	_loose()
	traffic.fill(track.start_s)
	for r in racers:
		r.v = 0.0
		r.place_model(0.016, true)
	_standings(0.0)
	last_place = player.place
	phase = Phase.INTRO
	cam.intro(_shots())

## Move the whole field down the road.
func skip_to(s: float) -> void:
	for r in racers:
		r.put(r.s + s, r.d)
	traffic.clear()
	traffic.fill(player.s)
	traffic.parked = traffic.parked.filter(func(p: Array) -> bool: return p[1] > player.s + 40.0)

func _racer(id: String, bike: String, mine: bool) -> Racer:
	var r := Racer.new()
	r.setup(self, id, bike, mine)
	add_child(r)
	if shadows_on:
		r.cast_shadows(dm)
	racers.append(r)
	return r

func _shots() -> Array:
	var s0 := track.start_s
	var up := Vector3.UP
	var p: Callable = func(s: float, d: float, h: float) -> Vector3: return track.point(s, d) + up * h
	return [
		[2.6, p.call(s0 + 150.0, -13.0, 9.0), p.call(s0 + 96.0, -9.0, 5.5), p.call(s0 + 20.0, 3.0, 1.0), p.call(s0 + 18.0, 3.0, 1.0), 46.0],
		[2.4, p.call(s0 + 33.0, 7.8, 0.55), p.call(s0 + 10.0, 7.5, 0.75), p.call(s0 + 14.0, 3.0, 1.0), p.call(s0 + 1.0, 3.6, 1.0), 40.0],
		[2.0, p.call(s0 + 8.6, 4.9, 1.05), p.call(s0 + 7.4, 5.3, 1.25), p.call(s0 + 5.0, 3.3, 1.12), p.call(s0 + 5.0, 3.3, 1.12), 42.0]]

func _loose() -> void:
	var pm := Mats.make("mech", {dirt = 0.25})
	for q in track.head.loose:
		var mi := MeshInstance3D.new()
		mi.mesh = Track.prop_mesh("common/" + q[0])
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.material_override = pm
		mi.visibility_range_end = 260.0
		add_child(mi)
		mi.global_transform = Transform3D(track.frame(q[1], q[2]) * Basis(Vector3.UP, float(q[3])), track.point(q[1], q[2]))
		loose.append({n = mi, k = q[0], s = float(q[1]), d = float(q[2]), t = -1.0, v = Vector3.ZERO, w = Vector3.ZERO})

# ------------------------------------------------------------------ the clock
func tick(real: float) -> void:
	if gone:
		return
	real = minf(real, 0.06)
	frame += 1
	if slow_t > 0.0:
		slow_t -= real
		slow = lerpf(slow, slow_to, 1.0 - exp(-22.0 * real))
	else:
		slow = lerpf(slow, 1.0, 1.0 - exp(-7.0 * real))
	var dt := real * slow
	time += dt
	Mats.g(&"g_time", time)
	fx.tick(dt, time)
	match phase:
		Phase.INTRO:
			if cam.intro_done() or Input.is_action_just_pressed("ui_go") or Input.is_action_just_pressed("gas"):
				phase = Phase.COUNT
				cam.mode = CamRig.Mode.HELMET if Game.opt.cam == 1 else CamRig.Mode.CHASE
				cam.snap()
		Phase.COUNT:
			count -= real
			var c := int(ceil(count))
			if c != last_count and c <= 3:
				last_count = c
				if c > 0:
					note.emit(str(c), "", "count")
					Snd.play("beep", 0.8, 1.0)
				else:
					note.emit("GO", "", "go")
					Snd.play("go", 0.9, 1.0)
					if not auto or Game.query.has("auto"):
						Snd.music(track.id)
					phase = Phase.RUN
					for r in racers:
						r.st = Racer.St.RIDE
						r.safe = 1.5
		Phase.RUN, Phase.DONE:
			clock += dt
	var n := maxi(1, ceili(dt / 0.021))
	for i in n:
		_sim(dt / n)
	traffic.tick(dt, player.s, player.v)
	for q in loose:
		_loose_tick(q, dt)
	_show(dt, real)

func _sim(dt: float) -> void:
	if phase == Phase.INTRO or phase == Phase.COUNT:
		player.gas = 0.0
		if phase == Phase.COUNT and Input.is_action_pressed("gas"):
			player.bounce_v += (randf() - 0.5) * 0.06
		return
	for r in racers:
		match r.st:
			Racer.St.RIDE, Racer.St.FINISH:
				if r == player and r.st == Racer.St.RIDE and not auto:
					_steer_player(r, dt)
				else:
					_brain(r, dt)
				r.ride(dt)
				if r == player and Game.opt.assist and not auto:
					_squeeze(r, dt)
				_solids(r)
				_cars(r, dt)
				_fight(r)
			Racer.St.DOWN:
				g_s = r.s
				fx.floor_y = track.height_at(r.s, clampf(r.d, -9.0, 9.0))
				r.tumble(dt)
	_rub()
	_standings(dt)
	if phase == Phase.RUN:
		_law(dt)
	_recover(dt)

## What a falling body meets: x ground height, y how far through the roadside it is (negative: not yet), z which side, w the road's heading.
func ground_at(p: Vector3) -> Vector4:
	var s := track.nearest_s(p, g_s, 14.0)
	g_s = s
	var c := track.centre(s)
	var a := track.heading(s)
	var d := (p.x - c.x) * cos(a) - (p.z - c.z) * sin(a)
	var sd := 1.0 if d > 0.0 else -1.0
	var ad := absf(d)
	var y := track.height_at(s, clampf(d, -25.0, 25.0))
	var lim := track.limit_at(s, d > 0.0)
	var k := track.kind_at(s, d > 0.0)
	var over := -99.0
	# over a guard rail is fair, through one is not
	if k == 1 or track.tunnel_at(s) > 0.2 or (k == 2 and ad < lim + 0.7 and p.y < track.height_at(s, sd * 9.0) + 0.9):
		over = ad - lim
		y = track.height_at(s, sd * minf(ad, 9.0 if lim < 9.4 else lim - 0.2))      # the ground this side of it
	elif track.water:
		y = maxf(y, -0.25)                 # nobody sinks
	if y - p.y > 1.1:                      # that is a bank, not a floor
		var w := minf(ad, 25.0)
		while w > 7.0 and y - p.y > 1.1:
			w -= 0.5
			y = track.height_at(s, sd * w)
		over = maxf(over, ad - w)
	return Vector4(y, over, sd, a)

# ------------------------------------------------------------------ you
func _steer_player(r: Racer, dt: float) -> void:
	r.gas = Input.get_action_strength("gas")
	r.brk = Input.get_action_strength("brake")
	r.turn = Input.get_axis("left", "right")
	r.boost = Input.is_action_pressed("boost") and r.rage > (0.0 if r.boost else 0.06)
	if Input.is_action_just_pressed("punch"):
		_order_blow(r, false)
	if Input.is_action_just_pressed("kick"):
		_order_blow(r, true)
	r.target = _nearest(r, 9.0, 5.0)

func _nearest(r: Racer, ls: float, ld: float) -> Racer:
	var best: Racer = null
	var bs := 1e9
	for o in racers:
		if o == r or o.st != Racer.St.RIDE:
			continue
		var a := absf(o.s - r.s)
		var b := absf(o.d - r.d)
		if a < ls and b < ld:
			var q := a * 1.0 + b * 0.7 + (0.0 if o.is_cop else 0.3)
			if q < bs:
				bs = q
				best = o
	return best

func _order_blow(r: Racer, kick: bool) -> void:
	if r.cool > 0.0 or r.rider.busy() or r.st != Racer.St.RIDE:
		return
	var o := _nearest(r, 3.6, 3.6)
	var side := signf(r.turn) if absf(r.turn) > 0.3 else r.rider.act_side
	if o:
		side = signf(o.d - r.d) if absf(o.d - r.d) > 0.1 else side
	if side == 0.0:
		side = 1.0
	r.victim = o
	r.struck = false
	var kind := Rider.Act.KICK if kick else (Rider.Act.SWING if r.weapon != "" else Rider.Act.PUNCH)
	r.rider.tempo = 1.25 if r == player else lerpf(0.66, 0.92, clampf(tier * 0.4 + r.skill - 0.9, 0.0, 1.0))
	r.rider.strike(kind, side)
	r.cool = 0.16 if r == player else lerpf(2.6, 1.0, r.aggro) * randf_range(0.7, 1.3) * [1.25, 1.0, 0.78][tier]
	Snd.at("whoosh", r, 0.5 if kind != Rider.Act.SWING else 0.8, randf_range(0.9, 1.15))

const HIT_AT := {Rider.Act.PUNCH: 0.37, Rider.Act.SWING: 0.37, Rider.Act.KICK: 0.36}
const HURT := {"": 9.0, "bat": 24.0, "wrench": 21.0, "chain": 19.0, "baton": 20.0, "sign": 28.0}

func _fight(r: Racer) -> void:
	var a := r.rider.act
	if a == Rider.Act.NONE or a == Rider.Act.CHEER:
		return
	# riding alongside the person you are hitting is half the job
	if r == player and r.victim and r.victim.st == Racer.St.RIDE and not r.struck:
		var o := r.victim
		var ds := o.s - r.s
		if absf(ds) < 3.6:
			r.v += clampf((o.v + ds * 1.6 - r.v), -9.0, 9.0) * 0.09
			var gap := absf(o.d - r.d) - 1.15
			if gap > 0.0:
				r.d += signf(o.d - r.d) * minf(gap, 1.4) * 0.07
	if r.struck or r.rider.act_t / Rider.LEN[a] < HIT_AT[a]:
		return
	r.struck = true
	var reach := 2.05
	if a == Rider.Act.SWING:
		reach = {"bat": 2.45, "wrench": 2.25, "chain": 2.75, "baton": 2.35, "sign": 2.6}.get(r.weapon, 2.3)
	elif a == Rider.Act.KICK:
		reach = 2.15
	if r == player:
		reach += 0.15 + 0.08 * Game.upg("knuckles")
	for o in racers:
		if o == r or o.st != Racer.St.RIDE or o.safe > 0.0:
			continue
		var ds := o.s - r.s
		var dd := (o.d - r.d) * r.rider.act_side
		if absf(ds) < 1.9 and dd > -0.15 and dd < reach and absf(o.y - r.y) < 1.4:
			_land(r, o, a)
			return

func _land(r: Racer, o: Racer, a: int) -> void:
	var side := r.rider.act_side
	var pw: float = r.spec.punch
	var p := o.pivot.global_transform * Vector3(-side * 0.22, 1.28, 0.02)
	var w := r.weapon if a == Rider.Act.SWING else ""
	# catch their swing and the thing is yours
	if a == Rider.Act.PUNCH and o.rider.act == Rider.Act.SWING and o.weapon != "" and o.rider.act_t / Rider.LEN[Rider.Act.SWING] < 0.42:
		var left := o.weapon_left
		r.arm(o.weapon)
		r.weapon_left = maxi(left, 4)
		o.arm("")
		o.rider.act = Rider.Act.NONE
		o.stun = 0.5
		o.cool = 2.0
		Snd.at("snatch", r, 1.0, 1.0)
		if r == player:
			tally.stolen += 1
			_rage(0.30)
			note.emit("SNATCHED", r.weapon.to_upper() + " IS YOURS", "good")
			_slow(0.35, 0.35)
		elif o == player:
			note.emit("SNATCHED", r.who.name + " HAS YOUR " + r.weapon.to_upper(), "bad")
		return
	var dmg: float = HURT[w] if a != Rider.Act.KICK else 7.0
	dmg *= pw / sqrt(o.spec.armour) * randf_range(0.9, 1.1)
	if r != player:
		dmg *= [0.62, 0.80, 0.98][tier]
	var shove := {Rider.Act.PUNCH: 2.6, Rider.Act.SWING: 4.2, Rider.Act.KICK: 8.6}[a] as float
	o.vd += side * shove * (1.0 / o.spec.mass) * sqrt(r.spec.mass)
	r.vd -= side * shove * 0.18
	o.stun = maxf(o.stun, {Rider.Act.PUNCH: 0.22, Rider.Act.SWING: 0.42, Rider.Act.KICK: 0.34}[a])
	o.rider.flinch = 1.0
	o.rider.flinch_side = -side
	o.rider.act = Rider.Act.NONE if a == Rider.Act.SWING and randf() < 0.6 else o.rider.act
	o.hit_by = r
	o.hit_t = 3.2
	o.anger = minf(o.anger + 0.35, 1.0)
	if o != player and r == player:
		o.target = r
	fx.floor_y = r.y
	fx.smack(p, Vector3(side, 0.2, 0) * 1.0 + r.world_vel * 0.92, clampf(dmg / 26.0, 0.25, 1.2), w in ["wrench", "chain", "baton", "sign"])
	Snd.at({"": "punch", "bat": "bat", "wrench": "metal", "chain": "chain", "baton": "bat", "sign": "gong"}[w] if a != Rider.Act.KICK else "kick", o, 1.0, randf_range(0.92, 1.08))
	if randf() < 0.5:
		Snd.at("grunt_f" if o.who.body == "race_f" else "grunt", o, 0.8, randf_range(0.9, 1.12))
	if w != "":
		r.weapon_left -= 1
		if r.weapon_left <= 0:
			fx.bits(p, r.world_vel, 6, 0.09, Color("#7B5B40"), 4.0)
			if r == player:
				note.emit("BROKEN", w.to_upper() + " HAS HAD ENOUGH", "info")
			r.arm("")
	if r == player:
		_rage(0.07 + dmg * 0.003)
		cam.bump(0.35 + dmg * 0.012)
		_slow(0.45, 0.06 + dmg * 0.002)
	if o == player:
		cam.bump(0.6 + dmg * 0.02)
		cam.kick += Vector3(side * 0.10, -0.03, 0)
		_rage(0.05)
		hurt.emit(dmg)
	o.hp -= dmg
	o.bounce_v -= 0.8
	if o.hp <= 0.0:
		knock(o, r, "KNOCKED OUT", Vector3(side * 4.2, 3.4, 0))

func _slow(to: float, secs: float) -> void:
	if auto:
		return
	slow_to = to
	slow_t = maxf(slow_t, secs)

func _rage(k: float) -> void:
	player.rage = clampf(player.rage + k, 0.0, 1.0)

## Off the bike, by whatever means.
func knock(o: Racer, by: Racer, how: String, push: Vector3, wreck := 1.0) -> void:
	if o.st != Racer.St.RIDE:
		return
	var fr := track.frame(o.s, o.d)
	var ex := fr.x * push.x + Vector3.UP * push.y - fr.z * push.z
	if by == null and o.hit_t > 0.0:
		by = o.hit_by
		how = "ROADKILL"
	fx.floor_y = o.y
	o.throw_off(ex, fr.z * -signf(push.x) * randf_range(2.0, 6.0) + fr.x * randf_range(-6.0, 1.0), wreck)
	Snd.at("yell_f" if o.who.body == "race_f" else "yell", o, 1.0, randf_range(0.92, 1.08))
	if by and by != o:
		by.kos += 1
		if by == player:
			var pay := (120 + 60 * tier) * (3 if o.is_cop else 1) + (80 if how == "ROADKILL" else 0)
			cash += pay
			tally.kos += 1
			_rage(0.38)
			note.emit(how, o.who.name + "   +" + Game.money(pay), "ko")
			Snd.play("ko", 1.0, 1.0)
			cam.watch_ko(o)
			_slow(0.24, 0.62)
			cam.bump(0.5)
		elif o == player:
			note.emit("RIDER DOWN", by.who.name + ":  \"" + by.who.line + "\"", "down")
	elif o == player:
		note.emit("RIDER DOWN", "MASH PUNCH TO GET UP", "down")
	if o == player:
		why = by.who.name if by else how
		tally.clean = false
		mash = 0
		bust = 0.0
		cam.side = -signf(o.d) if absf(o.d) > 2.0 else (1.0 if randf() < 0.5 else -1.0)
		cam.orbit = 0.0
		cam.bump(1.0)
		_slow(0.30, 0.55)
		o.rage = maxf(0.0, o.rage - 0.25)
		o.weapon_left -= 2
		if o.weapon_left <= 0:
			o.weapon = ""
		hurt.emit(40.0)
	elif o.is_cop:
		o.hp = 0.0

func _hurt_bike(r: Racer, k: float) -> void:
	if r == player:
		# the first card forgives about eight big crashes, the second seven, the last one six
		r.bike_hp = maxf(0.0, r.bike_hp - minf(k, 42.0) * (0.31 + 0.045 * tier) / r.spec.armour)

# ------------------------------------------------------------------ hitting things
func _solids(r: Racer) -> void:
	if absf(r.d) < 7.2 or r.safe > 0.0:
		return
	var i := track.solid_from(r.s - 7.0)
	while i < track.nsolid:
		var o := i * 5
		if track.solids[o] > r.s + 7.0:
			break
		var ds := r.s - track.solids[o]
		var dd := r.d - track.solids[o + 1]
		if absf(ds) < track.solids[o + 2] + 0.75 and absf(dd) < track.solids[o + 3] + 0.30 and r.y - track.height_at(r.s, r.d) < track.solids[o + 4]:
			fx.floor_y = r.y
			if r.v > 13.0:
				var p := r.global_position + Vector3.UP * 0.8
				fx.blast(p, r.world_vel * 0.4, clampf(r.v / 45.0, 0.4, 1.2), Color(1, 1, 1))
				Snd.at("crash", r, 1.0, randf_range(0.9, 1.1))
				_hurt_bike(r, 14.0 + r.v * 0.35)
				r.hp -= 12.0
				knock(r, null, "SCENERY", Vector3(signf(dd) * 2.0, 4.5 + r.v * 0.03, -r.v * 0.25), 2.0)
			else:
				r.v = 0.0
				r.s += signf(ds) * 0.25
				r.d += signf(dd) * 0.35
			return
		i += 1

## Steering help.  When a line would only just clip a car, breathe in: a crash becomes a near miss.
## It never saves anyone who is really heading for the middle of a bumper.
func _squeeze(r: Racer, dt: float) -> void:
	if r.air or r.v < 12.0:
		return
	var give := 0.62 - 0.12 * tier
	for c in traffic.cars:
		var ds := c.s - r.s
		if ds < -c.dim.z * 0.5 - 1.0 or ds > 70.0:
			continue
		var closing := r.v - c.along()
		if closing < 6.0:
			continue
		var tt := maxf(absf(ds) - c.dim.z * 0.5 - 0.95, 0.0) / closing
		if tt > 0.75:
			continue
		var miss := r.d + (r.vd + r.push) * tt - c.d
		var over := c.dim.x * 0.5 + 0.38 - absf(miss)
		if over > 0.0 and over < give:
			r.d += signf(miss) * minf(over / maxf(tt, 0.10), 3.4) * dt

func _cars(r: Racer, dt: float) -> void:
	# how much air there is to lean into on either side: up to a wall, or the flank of whatever is being passed
	r.room_l = track.limit_at(r.s, false) + r.d if track.kind_at(r.s, false) == 1 else 9.0
	r.room_r = track.limit_at(r.s, true) - r.d if track.kind_at(r.s, true) == 1 else 9.0
	for c in traffic.cars:
		var hl := c.dim.z * 0.5 + 0.95
		var hw := c.dim.x * 0.5 + 0.30
		var ds := r.s - c.s
		var dd := r.d - c.d
		var rel := r.v - c.along()
		if ds > -hl - maxf(rel, 0.0) * 0.3 and ds < hl and c.dim.y > 1.0:
			if dd < 0.0:
				r.room_r = minf(r.room_r, -dd - c.dim.x * 0.5)
			else:
				r.room_l = minf(r.room_l, dd - c.dim.x * 0.5)
		if absf(ds) > hl + 6.0:
			continue
		# close enough to feel the door handles
		if r == player and not c.passed and absf(ds) < hl and absf(dd) < hw + 1.25 and absf(dd) > hw and absf(rel) > 13.0 and r.st == Racer.St.RIDE:
			c.passed = true
			tally.near += 1
			var hot := absf(dd) < hw + 0.62
			_rage(0.13 if hot else 0.08)
			var pay := (40 if hot else 20) * (2 if c.dir < 0.0 else 1)
			cash += pay
			note.emit("PAINT SWAPPED" if hot else "NEAR MISS", "+" + Game.money(pay), "near")
			Snd.play("whip", 0.9, randf_range(0.9, 1.1) * (0.8 if c.dim.z > 7.0 else 1.0))
			cam.bump(0.22)
		if absf(ds) > hl or absf(dd) > hw or r.y - track.height_at(r.s, r.d) > c.dim.y * 0.92 or r.safe > 0.0:
			continue
		var over_s := hl - absf(ds)
		var over_d := hw - absf(dd)
		var sd := signf(dd) if dd != 0.0 else 1.0
		fx.floor_y = r.y
		if over_d < 0.42 and over_s > absf(rel) * dt * 1.5 + 0.05:
			# a glancing scrape along the side
			r.d = c.d + sd * hw
			r.vd = sd * maxf(2.2, absf(r.vd) * 0.4)
			var p := r.global_position + Vector3.UP * 0.7 - track.frame(r.s, r.d).x * sd * 0.35
			fx.sparks(p, r.world_vel * 0.7, 5, 0.9, 3.0)
			if r.stun <= 0.05:
				Snd.at("scrape", r, 0.8, randf_range(0.9, 1.1))
				r.stun = 0.18
				_hurt_bike(r, 2.0)
				if r == player:
					cam.bump(0.35)
			r.v *= 1.0 - 0.5 * dt
			traffic.bash(c, 6.0, -sd)
		elif absf(rel) > 9.5:
			var tall := c.dim.y > 1.8
			var p := r.global_position + Vector3.UP * 0.8 - r.pivot.global_basis.z * 0.8
			var power := clampf(absf(rel) / 40.0, 0.5, 1.7)
			var col := (c.mat.get_shader_parameter("paint_a") as Vector3)
			fx.blast(p, r.world_vel * 0.35 + track.frame(r.s, r.d).z * -c.along() * 0.4, power, Color(pow(col.x, 0.45), pow(col.y, 0.45), pow(col.z, 0.45), 0.4))
			Snd.at("crash", r, 1.0, 0.8 if c.dim.z > 6.5 else randf_range(0.95, 1.1))
			Snd.at("glass", r, 0.7, randf_range(0.9, 1.1))
			traffic.bash(c, absf(rel), -sd)
			_hurt_bike(r, 16.0 + absf(rel) * 0.42)
			r.hp -= 8.0 + absf(rel) * 0.18
			var keep := c.along() - r.v if tall else -r.v * 0.35
			r.s = c.s + signf(ds) * (hl + 0.1)
			knock(r, null, "PARKED" if c.parked else ("ONCOMING" if c.dir < 0.0 else "TRAFFIC"), Vector3(sd * (1.5 + randf() * 2.0), (2.6 if tall else 5.6) + absf(rel) * 0.05, keep * (0.92 if tall else 0.5)), 2.0)
			return
		else:
			r.s = c.s + signf(ds) * (hl + 0.02)
			if ds < 0.0:
				r.v = maxf(0.0, minf(r.v, c.along() - 0.5))
			else:
				r.v = maxf(r.v, c.along() + 0.8)
			r.vd += sd * 2.0
			if r == player and absf(rel) > 3.0:
				cam.bump(0.3)
				Snd.at("thud", r, 0.7, 1.0)
	for q in loose:
		if q.t < 0.0 and absf(q.s - r.s) < 0.95 and absf(q.d - r.d) < 0.62 and r.v > 3.0 and not r.air:
			q.t = 0.0
			var fr := track.frame(r.s, r.d)
			var heavy: bool = q.k == "barrel"
			q.v = r.world_vel * (0.75 if not heavy else 0.55) + fr.x * randf_range(-4.0, 4.0) + Vector3.UP * randf_range(2.5, 6.0)
			q.w = Vector3(randf_range(-9, 9), randf_range(-6, 6), randf_range(-9, 9))
			fx.floor_y = r.y
			fx.bits(q.n.global_position + Vector3.UP * 0.4, r.world_vel * 0.6, 5, 0.06, Color("#E2701C"), 3.0)
			Snd.at("barrel" if heavy else "cone", r, 0.9, randf_range(0.9, 1.15))
			r.v *= 0.90 if heavy else 0.97
			r.stun = maxf(r.stun, 0.25 if heavy else 0.08)
			if r == player:
				cam.bump(0.5 if heavy else 0.2)
				if heavy:
					_hurt_bike(r, 4.0)

func _loose_tick(q: Dictionary, dt: float) -> void:
	if q.t < 0.0 or q.t > 6.0:
		return
	q.t += dt
	q.v.y -= 16.0 * dt
	var n: MeshInstance3D = q.n
	var p: Vector3 = n.global_position + q.v * dt
	g_s = q.s
	var gy := ground_at(p).x
	q.s = g_s
	if p.y < gy + 0.12:
		p.y = gy + 0.12
		q.v.y = -q.v.y * 0.4 if q.v.y < -2.0 else 0.0
		q.v.x *= exp(-1.6 * dt) * 0.98
		q.v.z *= exp(-1.6 * dt) * 0.98
		q.w *= 0.93
	var b := n.global_basis
	if q.w.length() > 0.05:
		b = Basis(q.w.normalized(), q.w.length() * dt) * b
	n.global_transform = Transform3D(b, p)

## Handlebars and elbows.
func _rub() -> void:
	for i in racers.size():
		var a := racers[i]
		if a.st != Racer.St.RIDE and a.st != Racer.St.FINISH:
			continue
		for j in range(i + 1, racers.size()):
			var b := racers[j]
			if (b.st != Racer.St.RIDE and b.st != Racer.St.FINISH) or absf(a.s - b.s) > 1.75 or absf(a.d - b.d) > 0.86:
				continue
			var sd := signf(b.d - a.d)
			if sd == 0.0:
				sd = 1.0
			var ov := 0.86 - absf(a.d - b.d)
			var ma: float = a.spec.mass
			var mb: float = b.spec.mass
			var w := mb / (ma + mb)
			a.d -= sd * ov * w
			b.d += sd * ov * (1.0 - w)
			var im := (a.vd - b.vd) * sd
			if im > 0.0:
				a.vd -= sd * im * 1.25 * w
				b.vd += sd * im * 1.25 * (1.0 - w)
				if im > 2.2 and (a == player or b == player):
					Snd.at("thud", player, 0.6, randf_range(1.0, 1.3))
					cam.bump(0.22)
					fx.floor_y = a.y
					fx.sparks((a.global_position + b.global_position) * 0.5 + Vector3.UP * 0.6, a.world_vel * 0.8, 4, 0.7)
				if im > 6.0:
					b.hit_by = a
					b.hit_t = 2.2
					b.stun = maxf(b.stun, 0.25)

func on_wall(r: Racer, into: float, right: bool, kind: int) -> void:
	var sd := 1.0 if right else -1.0
	var near := absf(r.s - player.s) < 80.0
	if near:
		fx.floor_y = r.y
		var p := r.global_position + track.frame(r.s, r.d).x * sd * 0.36 + Vector3.UP * randf_range(0.35, 0.85)
		if frame % 2 == 0:
			fx.sparks(p, r.world_vel * 0.62 - track.frame(r.s, r.d).x * sd * 2.5, 2, 1.0, 2.0)
	if into > 5.0:
		if near:
			fx.sparks(r.global_position + Vector3.UP * 0.6 + track.frame(r.s, r.d).x * sd * 0.36, r.world_vel * 0.6, 12, 1.2, 4.0)
			Snd.at("metal" if kind == 2 else "thud", r, 0.9, randf_range(0.7, 0.9))
		r.stun = maxf(r.stun, 0.3)
		_hurt_bike(r, 3.0 + into * 0.5)
		if r == player:
			cam.bump(0.6)
			hurt.emit(8.0)
		# with steering help on, leaning on a barrier costs speed and paint.  The first real swerve into one is a scare you
		# can ride out, a second straight after it throws you off, and so does being put into it by somebody's boot.
		var help: bool = r == player and Game.opt.assist
		var shoved := r.hit_t > 1.8 and into > 6.5
		if into > (13.5 - tier if help else 10.5) and r.v > 34.0 or shoved:
			if help and not shoved and r.slam_t <= 0.0:
				r.slam_t = 2.5 + 2.0 * tier
				r.v *= 0.80
				r.stun = 0.4
				cam.bump(0.8)
			else:
				knock(r, null, "WALL", Vector3(-sd * 1.0 if kind == 1 else sd * 4.0, 5.0, -r.v * 0.15), 1.4)
	elif r == player:
		_hurt_bike(r, 0.05)

func on_land(r: Racer, fall: float, air: float) -> void:
	if r == player:
		if air > 0.45:
			tally.air = maxf(tally.air, air)
			_rage(minf(air * 0.16, 0.35))
			note.emit("BIG AIR" if air > 0.95 else "AIR", "%.1f S" % air, "near")
		if fall > 2.0:
			cam.bump(clampf(fall * 0.06, 0.1, 0.8))
			cam.kick += Vector3(0, -clampf(fall * 0.02, 0.0, 0.16), 0)
			Snd.at("land", r, clampf(fall * 0.12, 0.2, 1.0), 1.0)
	if fall > 3.0 and absf(r.s - player.s) < 80.0:
		fx.floor_y = r.y
		fx.sparks(r.global_position + Vector3.UP * 0.08, r.world_vel * 0.5, 8, 0.9, 2.0)

func on_bike_hit(r: Racer, k: float) -> void:
	if absf(r.s - player.s) < 120.0:
		fx.floor_y = r.bp.y - 0.34
		fx.sparks(r.bp - Vector3(0, 0.2, 0), r.bv * 0.5 + Vector3.UP * 2.0, int(8 + k), 1.3, 4.0)
		fx.bits(r.bp, r.bv * 0.6, 5, 0.07, Color(0.12, 0.12, 0.13, 0.6), 4.0)
		Snd.at("metal", r, clampf(k * 0.12, 0.2, 1.0), randf_range(0.6, 0.9))

func on_body_hit(r: Racer, k: float) -> void:
	if ped_t <= 0.0 and absf(r.s - player.s) < 60.0:
		ped_t = 0.16
		var at := r.rider.rag_centre()
		if track.water and at.y < 0.7 and absf(r.d) > 12.0:
			fx.floor_y = -1.0
			fx.dust(at, Vector3(0, 3.5, 0), 9, 0.9, Color(0.93, 0.96, 0.97, 0.85), 0.9, -3.0)
			fx.bits(at, Vector3(0, 4.5, 0), int(10 + k * 2.0), 0.07, Color(0.90, 0.95, 0.97, 0.3), 3.5, 1.2)
			Snd.at("land", r, 1.0, 0.7)
			return
		fx.floor_y = track.height_at(r.s, clampf(r.d, -9.0, 9.0))
		var c := track.mood.dust as Vector3
		fx.dust(r.rider.rag_centre() - Vector3.UP * 0.2, r.rider.rag_vel() * 0.25, 3, 0.35, Color(pow(c.x, 0.45), pow(c.y, 0.45), pow(c.z, 0.45), 0.5), 0.7)
		Snd.at("body", r, clampf(k * 0.10, 0.15, 1.0), randf_range(0.85, 1.15))

func on_honk(c: Traffic.Car) -> void:
	Snd.at("horn_big" if c.dim.z > 6.5 else "horn", c.node, 0.9, randf_range(0.92, 1.08))

# ------------------------------------------------------------------ them
const OPTS := [-7.9, -4.95, -3.3, -1.65, 0.0, 1.65, 3.3, 4.95, 6.3, 7.9]

func _brain(r: Racer, dt: float) -> void:
	r.think_t -= dt
	r.mood_t -= dt
	var gap := r.s - player.s
	if r.st == Racer.St.FINISH or (r == player and phase == Phase.DONE):
		r.boost = false
		r.want_v = 24.0
		r.want_d = clampf(r.lane_pref, 1.5, 5.0)
	elif r.think_t <= 0.0:
		r.think_t = 0.11 + randf() * 0.05
		_think(r, gap)
	# hands and feet
	var lat := maxf(float(r.spec.grip) * lerpf(5.0, 12.8, clampf(r.v / 58.0, 0.0, 1.0)) * minf(1.0, r.v / 7.0), 1.0)
	var e := r.want_d - r.d
	r.turn = clampf((e * 1.9 - r.push) / lat, -1.0, 1.0)
	if r.v < r.want_v - 0.5:
		r.gas = clampf((r.want_v - r.v) * 0.35, 0.25, 1.0)
		r.brk = 0.0
	elif r.v > r.want_v + 4.0:
		r.gas = 0.0
		r.brk = clampf((r.v - r.want_v) * 0.06, 0.0, 1.0)
	else:
		r.gas = 0.12
		r.brk = 0.0

func _lane_cost(r: Racer, o: float) -> float:
	var cost := absf(o - r.d) * 0.30
	if absf(o) > track.limit_at(r.s + 12.0, o > 0.0) - 0.5:
		return 99.0
	if o < -0.6:
		cost += 1.5
	if absf(o) > 7.0:
		cost += 1.8
	for c in traffic.cars:
		var hl := c.dim.z * 0.5
		var rel := c.s - r.s
		if rel < -hl - 3.0 or rel > 190.0:
			continue
		var w := c.dim.x * 0.5 + 0.75
		var closing := r.v - c.along()
		var hit := absf(o - c.d) < w
		if rel > hl:
			if hit and closing > 0.5:
				var tt := (rel - hl) / closing
				if tt < 3.2:
					cost += (3.2 - tt) * 8.0
		elif hit:
			cost += 40.0
		if absf(rel) < hl + 3.5 and (c.d - r.d) * (c.d - o) < 0.0:
			cost += 30.0
	return cost

func _think(r: Racer, gap: float) -> void:
	var base: float = [50.0, 59.0, 69.0][tier]
	var par := base * r.skill
	if not r.is_cop:
		var q := clampf((player.s - track.start_s) / (track.finish_s - track.start_s), 0.0, 1.0)
		var slot := r.slot * (1.0 - 0.78 * q) - 22.0 * q + sin(clock * 0.09 + r.slot) * 14.0
		var off := slot - gap
		# they are gone at the start, and come back to you as the miles go by
		var run := lerpf(0.34, 0.12 + 0.02 * tier, smoothstep(0.12, 0.72, q))
		par *= 1.0 + clampf(off / 300.0, -0.15, run if gap > -60.0 else 0.27)
		r.pull = 1.45 if clock < 14.0 and off > 10.0 else 1.0
	else:
		par = maxf(player.v + clampf(-gap * 0.12, -6.0, 16.0), 22.0)
	if r == player:
		par = base * 1.06 if ace <= 0.0 else float(r.spec.top) * ace
	# who to be angry with
	if r.mood_t <= 0.0:
		r.mood_t = randf_range(1.2, 3.0)
		r.anger = maxf(0.0, r.anger - 0.10)
		var best: Racer = null
		var bs := 0.62 - r.aggro * 0.30 - 0.06 * tier
		var crowd := 0
		for q in racers:
			if q != player and q.target == player and q.st == Racer.St.RIDE:
				crowd += 1
		for o in racers:
			if o == r or o.st != Racer.St.RIDE:
				continue
			var ds := absf(o.s - r.s)
			if ds > 34.0:
				continue
			var k := randf() * 0.7 + (0.30 if o == player else 0.0) + (r.anger if o == r.hit_by else 0.0) - ds * 0.012
			if r.is_cop:
				k += 1.0 if o == player else 0.2
			elif o.is_cop:
				k -= 0.25
			if o == player and crowd >= 1 + tier and r.target != player and not r.is_cop:
				k -= 1.0
			if clock < (6.0 if o == player and r.slot < 50.0 else 12.0) and not r.is_cop:
				k -= 1.0
			if k > bs:
				bs = k
				best = o
		r.target = best
	var td := r.lane_pref
	var curve := track.curve_at(r.s + r.v * 0.9)
	td = clampf(r.lane_pref - curve * 520.0, -2.0, 6.4)
	var tv := par
	var t := r.target
	if t and (t.st != Racer.St.RIDE or absf(t.s - r.s) > 50.0):
		r.target = null
		t = null
	if t:
		var ds := t.s - r.s
		var sd := signf(r.d - t.d)
		if sd == 0.0:
			sd = 1.0
		if absf(t.d + sd * 1.3) > 7.6:
			sd = -sd
		var side_d := t.d + sd * (1.32 if r.cool < 0.5 else 1.75)
		td = side_d
		tv = clampf(t.v + ds * 0.9 + 0.6, 12.0, minf(float(r.spec.top) * 1.05, par * 1.28))
		if t != player and r != player and not r.is_cop:
			tv = maxf(tv, par * 0.97)
		if absf(ds) < 1.5 and absf(t.d - r.d) < 2.15 and r.cool <= 0.0 and r.stun <= 0.0 and t.safe <= 0.0:
			var kick := r.weapon == "" and randf() < 0.45 or randf() < 0.18
			var o := r.victim
			r.victim = t
			var old := r.turn
			r.turn = 0.0
			_order_blow(r, kick)
			r.turn = old
			if t == player and r.rider.act == Rider.Act.SWING:
				note.emit("!", "", "warn")
	# the best gap
	var best_o := td
	var bc := _lane_cost(r, td) - 1.0 if t == null else _lane_cost(r, td) - 5.0
	for o in OPTS:
		var c := _lane_cost(r, o) + absf(o - td) * (0.42 if t == null else 0.6)
		if c < bc:
			bc = c
			best_o = o
	r.want_d = best_o
	# nobody gets through that
	for c in traffic.cars:
		var hl := c.dim.z * 0.5
		var rel := c.s - r.s - hl
		if rel > 0.0 and rel < 70.0 and absf(c.d - r.d) < c.dim.x * 0.5 + 0.55:
			var closing := r.v - c.along()
			if closing > 0.0 and rel / closing < 1.1 and absf(r.want_d - r.d) > 1.0:
				tv = minf(tv, maxf(c.along() + rel * 0.6, 8.0))
	# some of them are not looking
	if r != player and randf() < 0.0012 * (1.6 - r.skill) and not r.is_cop:
		r.want_d = r.d
	var bend := absf(track.curve_at(r.s + r.v * 1.2))
	tv *= 1.0 - clampf(bend * r.v * 0.35 - 0.05, 0.0, 0.16) / float(r.spec.grip)
	if r.is_cop and phase == Phase.RUN and (player.v < 9.0 or player.st == Racer.St.DOWN):
		tv = clampf(sqrt(18.0 * maxf(-gap - 3.0, 0.0)), 0.0, tv) if gap < 1.0 else 0.0
		if gap > -30.0:
			r.want_d = clampf(player.d + (1.5 if player.d < 3.0 else -1.5), -6.5, 6.5)
	r.want_v = minf(tv, maxf(float(r.spec.top) * (1.05 if gap > -30.0 else 1.22), par if r.pull > 1.0 or gap < 200.0 and clock < 60.0 else 0.0))
	r.boost = r == player and ace >= 0.9 and r.rage > (0.05 if r.boost else 0.6)
	if r.boost:
		r.want_v = 200.0

func _standings(dt: float) -> void:
	var list: Array[Racer] = []
	for r in racers:
		if not r.is_cop:
			list.append(r)
	list.sort_custom(func(a: Racer, b: Racer) -> bool:
		if a.finish_t > 0.0 or b.finish_t > 0.0:
			if a.finish_t > 0.0 and b.finish_t > 0.0:
				return a.finish_t < b.finish_t
			return a.finish_t > 0.0
		return a.s > b.s)
	for i in list.size():
		list[i].place = i + 1
	for r in list:
		if r.finish_t <= 0.0 and r.s >= track.finish_s and r.st == Racer.St.RIDE:
			r.finish_t = clock
			r.st = Racer.St.FINISH
			if r == player:
				_cross()
	place_t -= dt
	if player.place != last_place and phase == Phase.RUN and clock > 5.0 and place_t <= 0.0:
		if player.place < last_place:
			Snd.play("up", 0.35, 1.0 + 0.04 * (10 - player.place))
		last_place = player.place
		place_t = 0.8

func _cross() -> void:
	phase = Phase.DONE
	done_t = 0.0
	cam.mode = CamRig.Mode.FINISH
	cam.orbit = 0.0
	player.boost = false
	if player.place <= 3:
		player.rider.strike(Rider.Act.CHEER, 1.0)
	_slow(0.35, 1.0)
	note.emit(["FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH", "SEVENTH", "EIGHTH", "NINTH", "LAST"][clampi(player.place - 1, 0, 9)], "", "finish")
	Snd.play("win" if player.place <= 3 else "lose", 0.9, 1.0)
	Snd.music("")

# ------------------------------------------------------------------ the law
func _law(dt: float) -> void:
	var maxc: int = Game.TRACK_INFO[track.id].cops + (1 if tier == 2 else 0)
	var live := 0
	for c in cops:
		if c.st == Racer.St.RIDE:
			live += 1
	cop_t -= dt
	if cop_t <= 0.0 and live < maxc and player.st == Racer.St.RIDE and player.s < track.finish_s - 900.0 and not auto:
		cop_t = randf_range(26.0, 40.0)
		var c: Racer = null
		for q in cops:
			if q.st == Racer.St.OUT:
				c = q
		if c == null and cops.size() < 2:
			c = _racer("warden", "warden", false)
			c.hp_max *= 0.85 + 0.2 * tier
			cops.append(c)
		if c:
			if c.st == Racer.St.OUT:
				c.rider.remount()
				c.pivot.transform = Transform3D()
			c.visible = true
			c.st = Racer.St.RIDE
			c.shadow.visible = true
			c.hp = c.hp_max
			c.arm("baton")
			c.put(maxf(player.s - 130.0, 5.0), 3.3)
			c.v = player.v + 12.0
			c.anger = 0.5
			c.target = player
			note.emit("PATROL", "HE HAS SEEN YOUR FACE", "cop")
			Snd.play("siren_up", 0.7, 1.0)
	bust_hot = false
	for c in cops:
		if c.st == Racer.St.RIDE:
			var ds := c.s - player.s
			if ds < -420.0 or ds > 260.0:
				c.st = Racer.St.OUT
				c.visible = false
				cop_t = maxf(cop_t, 14.0)
			elif player.st == Racer.St.DOWN and absf(ds) < 45.0:
				bust_hot = true
			elif player.v < 9.0 and absf(ds) < 26.0 and clock > 8.0:
				bust_hot = true
	bust = clampf(bust + (dt / 2.6 if bust_hot else -dt * 0.7), 0.0, 1.0)
	if bust >= 1.0:
		_end({"busted": true})

func _recover(dt: float) -> void:
	ped_t -= dt
	for r in racers:
		if r.st != Racer.St.DOWN:
			continue
		if r == player:
			if not auto and Input.is_action_just_pressed("punch") and r.down_t > 0.5:
				mash += 1
			if r.bike_hp <= 0.0 and r.down_t > 2.2:
				_end({"wrecked": true})
				return
			var ready := r.bike_hp > 0.0 and (r.down_t > 4.6 or (r.rider.rag_rest > 0.25 and r.down_t > 2.6) or (mash >= 5 and r.down_t > 1.25))
			if ready and fading <= 0.0:
				fading = 0.001
			if fading > 0.0:
				fading += dt / maxf(slow, 0.2)
				fade = clampf(fading / 0.22, 0.0, 1.0)
				if fading > 0.26:
					fading = 0.0
					_up(r)
		elif r.is_cop:
			if r.down_t > 5.0:
				r.st = Racer.St.OUT
				r.visible = false
				r.rider.remount()
				cop_t = maxf(cop_t, 20.0)
		else:
			var far := absf(r.s - player.s) > 70.0
			if (r.down_t > 3.4 and far) or r.down_t > 9.0:
				if r.hp <= 0.0:
					r.hp = r.hp_max * 0.6
				r.remount(clampf(r.s, 5.0, track.length - 20.0), _clear_d(r.s, 3.3), 12.0)
				r.anger = 1.0
				r.mood_t = 1.0
	if fading <= 0.0 and fade > 0.0:
		fade = maxf(0.0, fade - dt * 3.5)

func _clear_d(s: float, pref: float) -> float:
	for o in [pref, 4.95, 7.9, 1.65, -1.65]:
		var ok := absf(o) < track.limit_at(s, o > 0.0) - 0.6
		for c in traffic.cars:
			if absf(c.d - o) < 2.0 and c.s - s < 45.0 and c.s - s > -30.0 - (20.0 if c.dir > 0.0 else 0.0):
				ok = false
		if ok:
			return o
	return 7.9

func _up(r: Racer) -> void:
	if r.hp <= 0.0:
		r.hp = r.hp_max * 0.55
	r.hp = maxf(r.hp, r.hp_max * 0.35)
	var ns := clampf(r.s, track.start_s, track.finish_s - 6.0)
	for c in traffic.cars.duplicate():
		if absf(c.s - ns) < 34.0 and not c.parked:
			traffic.drop(c)
	r.remount(ns, _clear_d(ns, 3.3), 15.0)
	fade = 1.0
	cam.mode = CamRig.Mode.HELMET if Game.opt.cam == 1 else CamRig.Mode.CHASE
	cam.snap()
	Snd.play("start", 0.8, 1.0)

func _end(res: Dictionary) -> void:
	if ended:
		return
	ended = true
	phase = Phase.DONE
	done_t = 0.0
	result = res
	Snd.play("lose", 0.9, 1.0)
	note.emit("BUSTED" if res.has("busted") else "WRECKED", "THAT'S YOUR NIGHT OVER" if res.has("busted") else "THERE IS NOT ENOUGH BIKE LEFT TO RIDE", "finish")

func summary() -> Dictionary:
	var o := {"place": player.place, "time": clock if player.finish_t <= 0.0 else player.finish_t, "cash": cash, "tally": tally, "track": track.id, "tier": tier, "order": []}
	o.merge(result)
	var list: Array[Racer] = []
	for r in racers:
		if not r.is_cop:
			list.append(r)
	list.sort_custom(func(a: Racer, b: Racer) -> bool: return a.place < b.place)
	var lead := 0.0
	for r in list:
		var t := r.finish_t
		if t <= 0.0:
			t = clock + (track.finish_s - r.s) / 48.0
		if lead <= 0.0:
			lead = t
		o.order.append([r.who.name, t, r == player, r.kos])
	return o

# ------------------------------------------------------------------ making it look right
func _show(dt: float, real: float) -> void:
	var p := player
	tally.top = maxf(tally.top, p.v)
	# what fills the meter
	if p.st == Racer.St.RIDE and phase == Phase.RUN:
		p.slip = 0.0
		for o in racers:
			var ds := o.s - p.s
			if o != p and o.st == Racer.St.RIDE and ds > 2.5 and ds < 24.0 and absf(o.d - p.d) < 1.0 and p.v > 25.0:
				p.slip = 1.0
		for c in traffic.cars:
			var ds := c.s - p.s - c.dim.z * 0.5
			if c.dir > 0.0 and ds > 1.0 and ds < 26.0 and absf(c.d - p.d) < 1.1 and p.v > 25.0 and not c.parked:
				p.slip = 1.0
		draft = move_toward(draft, p.slip, dt * 2.0)
		if draft > 0.9:
			_rage(0.05 * dt)
		var on_sh := absf(p.d) > 6.95 and absf(p.d) < 9.1 and p.v > 28.0 and not p.air
		shoulder_t = shoulder_t + dt if on_sh else 0.0
		if on_sh:
			_rage((0.085 if shoulder_t > 0.5 else 0.03) * dt * p.v / 45.0)
		if p.boost:
			p.rage = maxf(0.0, p.rage - dt * 0.27)
			if p.rage <= 0.0:
				p.boost = false
		if p.hit_t <= 0.0 and p.hp < p.hp_max:
			p.hp = minf(p.hp_max, p.hp + dt * 2.0)
	var cp := cam.global_position
	for r in racers:
		if r.st == Racer.St.OUT:
			continue
		var dist := absf(r.s - p.s)
		r.visible = dist < 900.0
		if r.visible:
			var det := dist < 26.0 or r == p or (dist < 70.0 and (frame + r.get_index()) % 2 == 0) or (frame + r.get_index()) % 5 == 0
			r.place_model(dt * (1.0 if dist < 26.0 else (2.0 if dist < 70.0 else 5.0)) if false else dt, det)
			r.light(dt)
			r.show_shadows(shadows_on and dist < 40.0)
			if dist < 40.0 and r.st != Racer.St.DOWN:
				if r == p and cam.mode != CamRig.Mode.SHOW:
					r.fade(1.0)
				else:
					r.lens(cp, real)
			_trail(r, dt, dist)
	cam.tick(dt, real)
	track.follow(cam.global_position, clampf(p.s, 0.0, track.length))
	track.light_lamps(p.s)
	track.move_air(cam.global_position, cam.vel, -cam.global_basis.z, dt, track.tunnel_at(p.s))
	if shadows_on:
		sun.aim(track.point(p.s + 21.0, p.d * 0.5), track.mood.amb * (1.0 - 0.0 * track.tunnel_at(p.s)))
	# fire
	var fl: float = flame_m.get_shader_parameter("power")
	fl = lerpf(fl, 1.0 if p.boost else 0.0, 1.0 - exp(-12.0 * dt))
	flame_m.set_shader_parameter("power", fl)
	flame.visible = fl > 0.03 and p.st == Racer.St.RIDE
	flame.scale = Vector3(1.0, 1.0, 0.75 + 0.45 * fl + randf() * 0.14) * (0.6 + 0.6 * fl)
	track.wake(cam.global_position, cam.vel, -cam.global_basis.z, fl * clampf(p.v / 40.0, 0.0, 1.0) if p.st == Racer.St.RIDE and cam.mode in [CamRig.Mode.CHASE, CamRig.Mode.HELMET] else 0.0)
	if p.boost and frame % 3 == 0:
		fx.light(p.pivot.global_transform * (flame.position + Vector3(0, 0, 0.5)), Vector3(1.0, 0.5, 0.2), 1.3, 10.0)
	# our own headlamp
	var hk := maxf(track.mood.head * 1.5, track.tunnel_at(p.s) * 0.9)
	if p.st != Racer.St.DOWN and hk > 0.02:
		var h := p.pivot.global_transform * Vector3(0, 0.92, -0.86)
		var f := (-p.pivot.global_basis.z - Vector3.UP * 0.045).normalized()
		Mats.g(&"g_head_pos", Vector4(h.x, h.y, h.z, hk))
		Mats.g(&"g_head_dir", Vector4(f.x, f.y, f.z, 0.86))
	else:
		Mats.g(&"g_head_pos", Vector4.ZERO)
	var ck := Vector4.ZERO
	var cd := 90.0
	for c in cops:
		if c.st == Racer.St.RIDE or c.st == Racer.St.DOWN:
			var q := c.pivot.global_transform * Vector3(0, 1.5, 0.75)
			var e := q.distance_to(cp)
			if e < cd:
				cd = e
				ck = Vector4(q.x, q.y, q.z, 2.4)
	Mats.g(&"g_cop", ck)
	if phase == Phase.DONE:
		done_t += real
		if done_t > (4.2 if not ended else 3.2) and not gone:
			gone = true
			finished.emit(summary())

func _trail(r: Racer, dt: float, dist: float) -> void:
	if dist > 60.0 or r.st == Racer.St.DOWN or r.v < 6.0 or r.air:
		return
	var rear := r.pivot.global_transform * Vector3(0, 0.05, r.rear_z)
	fx.floor_y = r.y
	var mk := r.skid
	if r.gas > 0.8 and r.v < 14.0:
		mk = maxf(mk, 0.55)
	if mk > 0.12:
		var k: float = skid_d.get(r.id, 0.0) + r.v * dt
		if k > 0.5:
			var fr := track.frame(r.s, r.d)
			fx.mark(track.point(r.s, r.d) + fr.z * r.rear_z, fr * Basis(Vector3.UP, -r.yaw), minf(k, 2.5) * 1.05, 0.15, mk)
			k = 0.0
			if randf() < 0.6:
				fx.dust(rear, r.world_vel * 0.15, 1, 0.32, Color(0.80, 0.79, 0.78, 0.42), 0.9)
		skid_d[r.id] = k
	r.set_meta("dt", float(r.get_meta("dt", 0.0)) + dt)
	if r.get_meta("dt") < (0.035 if r == player else 0.07):
		return
	r.set_meta("dt", 0.0)
	var dirt := absf(r.d) > 8.7 and track.tunnel_at(r.s) < 0.5
	var u := r.world_vel
	if dirt:
		var c := track.mood.dust as Vector3
		fx.dust(rear, u * 0.42, 1, 0.55 + r.v * 0.006, Color(pow(c.x, 0.45), pow(c.y, 0.45), pow(c.z, 0.45), 0.60), 1.0)
		if randf() < 0.35:
			fx.bits(rear, u * 0.6 + Vector3.UP * 2.0, 1, 0.035, Color(pow(c.x, 0.45) * 0.8, pow(c.y, 0.45) * 0.8, pow(c.z, 0.45) * 0.8, 0.0), 2.0, 0.8)
	elif track.mood.wet > 0.5 and track.tunnel_at(r.s) < 0.5 and r.v > 22.0:
		fx.dust(rear, u * 0.62 + Vector3.UP * 0.7, 1, 0.42, Color(0.62, 0.68, 0.78, 0.26), 0.55, 0.6)
	elif track.id == "widow" and r.v > 22.0 and randf() < 0.5:
		fx.dust(rear, u * 0.5, 1, 0.40, Color(0.93, 0.95, 0.98, 0.30), 0.8, 0.2)
