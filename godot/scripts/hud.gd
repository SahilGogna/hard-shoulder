class_name Hud
extends Control
## What you see over the race.  Drawn from outlines every frame.

const PAPER := Ink.PAPER
const YEL := Ink.YEL
const RED := Ink.RED
const TAR := Ink.TAR

var race: Race
var t := 0.0
var show_k := 0.0            # 0 hidden, 1 on screen
var feed: Array = []
var big := {}
var cnt := {}
var ghost_hp := 1.0
var ghost_bike := 1.0
var hurt := 0.0
var pop := 0.0
var pop_up := true
var last_place := 0
var tips := {}
var tip := {}
var tags := {}
var pad := false
var streaks := PackedFloat32Array()
var money_t := 0.0
var money_v := 0.0

func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i in 40:
		streaks.append(randf())

func watch(r: Race) -> void:
	race = r
	feed.clear()
	big = {}
	cnt = {}
	tip = {}
	tips = {} if Game.save.races < 2 else {"steer": 1, "fight": 1, "nerve": 1, "shoulder": 1}
	last_place = 0
	show_k = 0.0
	money_v = 0.0
	ghost_hp = 1.0
	ghost_bike = 1.0
	r.note.connect(_note)
	r.hurt.connect(func(a: float) -> void: hurt = minf(1.0, hurt + 0.35 + a * 0.02))

func _input(e: InputEvent) -> void:
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.5):
		pad = true
	elif e is InputEventKey:
		pad = false

func _note(a: String, b: String, kind: String) -> void:
	match kind:
		"count", "go":
			cnt = {a = a, t = 0.0, go = kind == "go"}
		"near", "info":
			feed.push_front({a = a, b = b, t = 0.0, k = kind})
			if feed.size() > 4:
				feed.resize(4)
		"warn":
			pass
		_:
			var rank: int = {"finish": 9, "down": 7, "ko": 6, "cop": 5, "good": 4, "bad": 4}.get(kind, 1)
			if big.is_empty() or rank >= big.rank or big.t > 0.7:
				big = {a = a, b = b, k = kind, t = 0.0, rank = rank, life = {"finish": 3.6, "down": 2.6, "ko": 1.7, "cop": 2.6}.get(kind, 1.5)}

func _process(dt: float) -> void:
	if race == null or not visible:
		return
	t += dt
	var on := race.phase == Race.Phase.RUN or race.phase == Race.Phase.COUNT
	show_k = move_toward(show_k, 1.0 if on else 0.0, dt * 3.0)
	hurt = maxf(0.0, hurt - dt * 1.6)
	pop = maxf(0.0, pop - dt * 2.2)
	for f in feed:
		f.t += dt
	while feed.size() > 0 and feed[-1].t > 2.3:
		feed.pop_back()
	if not big.is_empty():
		big.t += dt
		if big.k == "down" and race.player.st == Racer.St.RIDE:
			big.t = maxf(big.t, big.life - 0.2)      # back on the bike: old news
		if big.t > big.life:
			big = {}
	if not cnt.is_empty():
		cnt.t += dt
		if cnt.t > (1.0 if cnt.go else 0.95):
			cnt = {}
	var p := race.player
	ghost_hp = maxf(p.hp / p.hp_max, ghost_hp - dt * 0.35)
	ghost_bike = maxf(p.bike_hp * 0.01, ghost_bike - dt * 0.35)
	money_v = lerpf(money_v, race.cash, 1.0 - exp(-6.0 * dt))
	if race.phase == Race.Phase.RUN and p.place != last_place:
		if last_place > 0 and race.clock > 4.0:
			pop = 1.0
			pop_up = p.place < last_place
		last_place = p.place
	_tips(dt)
	queue_redraw()

func _tips(dt: float) -> void:
	if not tip.is_empty():
		tip.t += dt
		if tip.t > tip.life or (tip.t > 0.8 and tip.done.call()):
			tips[tip.id] = 1
			tip = {}
		return
	if race.phase != Race.Phase.RUN or race.player.st != Racer.St.RIDE:
		return
	var p := race.player
	if not tips.has("steer") and race.clock > 0.6:
		tip = {id = "steer", t = 0.0, life = 6.0, keys = ["UP", "LEFT", "RIGHT"] if not pad else ["RT", "STICK"], text = "RIDE", done = func() -> bool: return p.v > 38.0}
	elif not tips.has("fight") and tips.has("steer") and p.target and absf(p.target.s - p.s) < 3.0:
		tip = {id = "fight", t = 0.0, life = 7.0, keys = ["J", "K"] if not pad else ["X", "A"], text = "PUNCH OR KICK WHOEVER IS BESIDE YOU", done = func() -> bool: return p.rider.busy()}
	elif not tips.has("nerve") and p.rage > 0.45:
		tip = {id = "nerve", t = 0.0, life = 7.0, keys = ["SPACE"] if not pad else ["B"], text = "SPEND YOUR NERVE", done = func() -> bool: return p.boost}
	elif not tips.has("shoulder") and tips.has("nerve") and race.clock > 40.0 and p.rage < 0.3:
		tip = {id = "shoulder", t = 0.0, life = 6.0, keys = [], text = "NEAR MISSES AND THE RED SHOULDER BUILD NERVE", done = func() -> bool: return false}

# ------------------------------------------------------------------ painting
func _draw() -> void:
	if race == null:
		return
	var W := size.x
	var H := size.y
	var p := race.player
	_streaks(W, H, p)
	if hurt > 0.0:
		_edges(W, H, Color(RED.r, 0.05, 0.02, hurt * 0.55))
	if race.fade > 0.0:
		draw_rect(Rect2(0, 0, W, H), Color(0.02, 0.02, 0.03, race.fade))
	var k := Ink.out(show_k)
	if k > 0.01:
		Ink.shade_v(self, Rect2(0, 0, W, 190), 0.50 * k, 0.0)
		Ink.shade_v(self, Rect2(0, H - 250, W, 250), 0.0, 0.58 * k)
		_tags(W, H, k)
		_place(Vector2(54, 40 - 160 * (1.0 - k)), p)
		_route(W, 46 - 160 * (1.0 - k), p)
		_speed(W, H + 260 * (1.0 - k), p)
		_you(H + 220 * (1.0 - k), p)
		_law(W, H, k)
	_feed(W, H)
	_tip(W, H)
	_big(W, H, p)
	_count(W, H)

func _streaks(W: float, H: float, p: Racer) -> void:
	var k := clampf((p.v - 46.0) / 40.0, 0.0, 1.0) * 0.55 + (0.75 if p.boost else 0.0)
	if p.st != Racer.St.RIDE or k <= 0.02 or not Game.opt.shake:
		return
	var c := Vector2(W * 0.5, H * 0.44)
	for i in 26:
		var tt := t * (1.9 + streaks[i]) + streaks[(i * 7) % 40] * 9.0
		var ph := fmod(tt, 1.0)
		var a := TAU * fmod(streaks[(i + 13) % 40] + floor(tt) * 0.618, 1.0)
		var d := Vector2(cos(a) * W * 0.62, sin(a) * H * 0.66)
		var r0 := 0.72 + ph * 0.7
		var r1 := r0 + 0.16 + ph * 0.18
		var n := Vector2(-d.y, d.x).normalized() * (1.2 + ph * 2.4)
		draw_colored_polygon(PackedVector2Array([c + d * r0, c + d * r1 + n, c + d * r1 - n]), Color(1, 0.98, 0.94, 0.17 * k * sin(ph * PI)))

func _edges(W: float, H: float, c: Color) -> void:
	var z := Color(c, 0.0)
	var m := H * 0.30
	Ink.quad(self, Rect2(0, 0, W, m), c, c, z, z)
	Ink.quad(self, Rect2(0, H - m, W, m), z, z, c, c)
	Ink.quad(self, Rect2(0, 0, m * 1.3, H), c, z, z, c)
	Ink.quad(self, Rect2(W - m * 1.3, 0, m * 1.3, H), z, c, c, z)

func _place(o: Vector2, p: Racer) -> void:
	var c := PAPER.lerp(YEL if pop_up else RED, minf(pop * 1.5, 1.0))
	var s := 1.0 + 0.28 * pop * pop
	var str_ := str(p.place)
	draw_set_transform(o + Vector2(0, 96), 0.0, Vector2(s, s))
	var w := Ink.text(self, Vector2.ZERO, str_, 128, c, "heavyi", 0.0, 0.55)
	Ink.text(self, Vector2(w + 4, -52), Ink.nth(p.place), 40, c, "heavyi", 0.0, 0.55)
	draw_set_transform(Vector2.ZERO)
	Ink.text(self, o + Vector2(w * s + 14, 94), "OF " + str(race.rivals.size() + 1), 24, Color(PAPER, 0.75), "bold", 0.0, 0.5)

func _route(W: float, y: float, p: Racer) -> void:
	var L := minf(620.0, W * 0.38)
	var x := W * 0.5 - L * 0.5
	var a := race.track.start_s
	var b := race.track.finish_s
	var me := clampf((p.s - a) / (b - a), 0.0, 1.0)
	# the road ahead is dashes, the road behind is double yellow
	var n := 24
	for i in n:
		Ink.bar(self, x + L * i / n, y - 2, L / n * 0.55, 4, Color(PAPER, 0.42), 0.0)
	draw_rect(Rect2(x, y - 5, L * me, 3.6), YEL)
	draw_rect(Rect2(x, y + 1.6, L * me, 3.6), YEL)
	Ink.checks(self, x + L + 6, y - 12, 16, 24, PAPER, TAR, 3)
	for r in race.rivals:
		var q := clampf((r.s - a) / (b - a), 0.0, 1.0)
		var c := Color(r.who.suit[0]).lerp(Color.WHITE, 0.12)
		if c.get_luminance() < 0.22:
			c = Color(r.who.suit[2])
		var h := 9.0 if r.st != Racer.St.DOWN else 5.0
		draw_colored_polygon(PackedVector2Array([Vector2(x + L * q, y - 7), Vector2(x + L * q - 5.5, y - 7 - h), Vector2(x + L * q + 5.5, y - 7 - h)]), TAR)
		draw_colored_polygon(PackedVector2Array([Vector2(x + L * q, y - 8.5), Vector2(x + L * q - 4.2, y - 7 - h + 0.8), Vector2(x + L * q + 4.2, y - 7 - h + 0.8)]), c)
	for c in race.cops:
		if c.st == Racer.St.RIDE:
			var q := clampf((c.s - a) / (b - a), 0.0, 1.0)
			draw_circle(Vector2(x + L * q, y - 14), 5.0, Ink.COP if fmod(t * 4.0, 1.0) < 0.5 else RED)
	var mx := x + L * me
	draw_colored_polygon(PackedVector2Array([Vector2(mx, y + 6), Vector2(mx - 10, y + 24), Vector2(mx + 10, y + 24)]), PAPER)
	var left := maxf(0.0, b - p.s)
	var ds := "%.1f MI TO GO" % (left / 1609.3) if Game.opt.units == "mph" else "%.1f KM TO GO" % (left / 1000.0)
	Ink.text(self, Vector2(W * 0.5, y + 44), ds, 17, Color(PAPER, 0.85), "bold", 0.5, 0.5, 1)

func _speed(W: float, B: float, p: Racer) -> void:
	var mph: bool = Game.opt.units == "mph"
	var v := int(round(p.v * (2.23694 if mph else 3.6)))
	var R := Game.right(W)
	# revs: a row of lane dashes standing up as the engine climbs
	var n := 22
	var x := R - n * 17.0
	for i in n:
		var q := (i + 1.0) / n
		var h := 10.0 + 30.0 * q * q
		var on := q <= p.rpm + 0.01
		var c := (RED if q > 0.88 else (YEL if q > 0.72 else PAPER)) if on else Color(PAPER, 0.20)
		if p.rpm > 0.97 and fmod(t * 12.0, 1.0) < 0.5 and on:
			c = RED
		Ink.bar(self, x + i * 17.0, B - 172 - h, 11.0, h, c)
	Ink.digits(self, Vector2(R - 78, B - 62), str(v), 136, PAPER, "heavyi", 0.5)
	Ink.text(self, Vector2(R - 66, B - 66), "MPH" if mph else "KM/H", 24, Color(PAPER, 0.85), "boldi", 0.0, 0.5)
	Ink.text(self, Vector2(R - 60, B - 100), "N" if p.v < 0.5 and p.st != Racer.St.RIDE else str(p.gear), 52, YEL, "heavyi", 0.0, 0.5)
	# nerve
	var w := n * 17.0 - 6.0
	var y := B - 46.0
	Ink.bar(self, x, y, w, 13, Color(0.02, 0.02, 0.03, 0.55))
	var c := RED.lerp(YEL, 0.5 + 0.5 * sin(t * 26.0)) if p.boost else RED
	Ink.bar(self, x, y, w * p.rage, 13, c)
	for i in range(1, 4):
		Ink.bar(self, x + w * i / 4.0, y, 2.0, 13, Color(0.02, 0.02, 0.03, 0.7))
	Ink.text(self, Vector2(x, B - 16), "NERVE", 16, Color(PAPER, 0.8), "bold", 0.0, 0.5, 2)
	if p.slip > 0.5 and race.draft > 0.6:
		Ink.text(self, Vector2(x + w, B - 16), "SLIPSTREAM", 16, YEL, "bold", 1.0, 0.5, 1)
	elif race.shoulder_t > 0.5:
		Ink.text(self, Vector2(x + w, B - 16), "ON THE SHOULDER", 16, YEL, "bold", 1.0, 0.5, 1)
	elif p.rage >= 0.999 and fmod(t * 2.0, 1.0) < 0.6:
		Ink.text(self, Vector2(x + w, B - 16), "FULL", 16, YEL, "bold", 1.0, 0.5, 1)

func _you(B: float, p: Racer) -> void:
	var x := 58.0
	var w := 330.0
	var hp := clampf(p.hp / p.hp_max, 0.0, 1.0)
	var bk := clampf(p.bike_hp * 0.01, 0.0, 1.0)
	Ink.text(self, Vector2(x + 14, B - 96), "NOBODY", 38, PAPER, "heavyi", 0.0, 0.5)
	Ink.text(self, Vector2(x + 14 + w, B - 98), Game.money(int(round(money_v))), 24, YEL, "boldi", 1.0, 0.5)
	var y := B - 80.0
	Ink.bar(self, x, y, w, 22, Color(0.02, 0.02, 0.03, 0.55))
	Ink.bar(self, x, y, w * ghost_hp, 22, Color(RED, 0.9))
	Ink.bar(self, x, y, w * hp, 22, PAPER if hp > 0.33 or fmod(t * 5.0, 1.0) < 0.5 else RED)
	y = B - 50.0
	Ink.bar(self, x, y, w, 10, Color(0.02, 0.02, 0.03, 0.55))
	Ink.bar(self, x, y, w * ghost_bike, 10, Color(RED, 0.9))
	Ink.bar(self, x, y, w * bk, 10, YEL if bk > 0.3 or fmod(t * 5.0, 1.0) < 0.5 else RED)
	Ink.text(self, Vector2(x + w + 16, B - 62), "YOU", 15, Color(PAPER, 0.8), "bold", 0.0, 0.5, 1)
	Ink.text(self, Vector2(x + w + 12, B - 40), "BIKE", 15, Color(PAPER, 0.8), "bold", 0.0, 0.5, 1)
	# in your hand
	if p.weapon != "" and p.st == Racer.St.RIDE:
		var o := Vector2(x + 12, B - 154)
		Ink.tool(self, o + Vector2(2, 3), p.weapon, 118, -0.12, Color(0.02, 0.02, 0.03, 0.6))
		Ink.tool(self, o, p.weapon, 118, -0.12, PAPER)
		for i in p.weapon_left:
			Ink.bar(self, x + 140 + i * 13.0, B - 166, 8, 16, YEL)

func _tags(W: float, H: float, k: float) -> void:
	var cam := race.cam
	var p := race.player
	var used: Array[Rect2] = []
	var back_: Array[Vector2] = []      # where each arrow is, and half the width of what stands on it
	var list := race.racers.duplicate()
	list.sort_custom(func(x: Racer, y: Racer) -> bool: return absf(x.s - p.s) < absf(y.s - p.s))
	for r: Racer in list:
		if r == p or r.st != Racer.St.RIDE:
			continue
		var ds := r.s - p.s
		var id := r.get_instance_id()
		var want := 1.0 if ds > -3.0 and ds < 62.0 and race.phase == Race.Phase.RUN else 0.0
		var a: float = move_toward(tags.get(id, 0.0), want, 0.07)
		tags[id] = a
		var c := Color(r.who.suit[0]).lerp(Color.WHITE, 0.15)
		if c.get_luminance() < 0.25:
			c = Color(r.who.suit[2])
		if a > 0.02 and used.size() < 4:
			var w := r.pivot.global_transform * Vector3(0, 2.02, 0.1)
			if cam.is_position_behind(w):
				continue
			var q := cam.unproject_position(w)
			var near := clampf(1.0 - absf(ds) / 62.0, 0.0, 1.0)
			var tgt := r == p.target
			var bw := lerpf(52.0, 104.0, near)
			var al := a * k * lerpf(0.55, 1.0, near)
			var fs := int(lerpf(14.0, 22.0, near))
			q.y -= 12.0
			q.x = clampf(q.x, bw, W - bw)
			var tw := maxf(Ink.width(r.who.name, fs, "boldi"), bw)
			var box := Rect2(q.x - tw * 0.5 - 5.0, q.y - 10.0 - fs, tw + 10.0, fs + 14.0)
			var lift := 0.0
			for z in used:
				if z.intersects(box):
					lift = maxf(lift, box.end.y - z.position.y + 2.0)
			if lift > 0.0:
				if lift > 46.0 or not tgt and near < 0.35:
					continue
				q.y -= lift
				box.position.y -= lift
				if used.any(func(z: Rect2) -> bool: return z.intersects(box)):
					continue
			# never on top of the place counter or the route
			if q.y < 40.0 or box.intersects(Rect2(0, 0, 330, 172)) or box.intersects(Rect2(W * 0.5 - 330.0, 0, 660, 118)):
				continue
			used.append(box)
			Ink.text(self, q + Vector2(2, -10), r.who.name, fs, Color(PAPER, al), "boldi", 0.5, 0.75)
			var hh := 7.0 if tgt else 5.0
			Ink.bar(self, q.x - bw * 0.5, q.y - 5, bw, hh, Color(0.02, 0.02, 0.03, 0.62 * al))
			Ink.bar(self, q.x - bw * 0.5, q.y - 5, bw * clampf(r.hp / r.hp_max, 0.0, 1.0), hh, Color(RED if r.is_cop and fmod(t * 4.0, 1.0) < 0.5 else (Ink.COP if r.is_cop else c), al))
			# he is winding up
			if r.rider.busy() and not r.struck and r.victim == p and r.rider.act != Rider.Act.CHEER:
				var z := q + Vector2(0, -44 - 4.0 * sin(t * 30.0))
				draw_colored_polygon(PackedVector2Array([z + Vector2(0, -20), z + Vector2(19, 14), z + Vector2(-19, 14)]), RED)
				Ink.text(self, z + Vector2(0, 11), "!", 27, PAPER, "heavy", 0.5)
		# whoever is about to arrive from behind
		if ds < -2.5 and ds > -26.0 and race.phase == Race.Phase.RUN and p.st == Racer.St.RIDE:
			var near := 1.0 - (-ds - 2.5) / 23.5
			if back_.size() >= 3:
				continue
			var qx := clampf(W * 0.5 + (r.d - p.d) * 74.0, W * 0.31, W * 0.69)
			var half := Ink.width(r.who.name, 14, "bold") * 0.5
			var named := near > 0.35 and not back_.any(func(o: Vector2) -> bool: return absf(o.x - qx) < o.y + half + 14.0)
			back_.append(Vector2(qx, half if named else 0.0))
			var z := Vector2(qx, H - 18.0)
			var g := 9.0 + 11.0 * near
			draw_colored_polygon(PackedVector2Array([z + Vector2(0, -g), z + Vector2(g * 1.1, 0), z + Vector2(g * 0.5, 0), z + Vector2(0, -g * 0.45), z + Vector2(-g * 0.5, 0), z + Vector2(-g * 1.1, 0)]), Color(Ink.COP if r.is_cop else c, k * (0.35 + 0.65 * near)))
			if named:
				Ink.text(self, z + Vector2(0, -g - 7), r.who.name, 14, Color(PAPER, k * near), "bold", 0.5, 0.7)

func _law(W: float, H: float, k: float) -> void:
	if race.bust > 0.02 and not race.ended:
		var w := 360.0
		var x := W * 0.5 - w * 0.5
		var y := H * 0.70
		var f := fmod(t * 5.0, 1.0) < 0.5
		Ink.text(self, Vector2(W * 0.5, y - 12), "GET MOVING OR GET CUFFED", 22, PAPER, "boldi", 0.5, 0.7)
		Ink.bar(self, x, y, w, 16, Color(0.02, 0.02, 0.03, 0.6))
		Ink.bar(self, x, y, w * race.bust, 16, RED if f else Ink.COP)

func _feed(W: float, H: float) -> void:
	for i in feed.size():
		var f: Dictionary = feed[i]
		var a := clampf(f.t * 8.0, 0.0, 1.0) * clampf((2.3 - f.t) * 2.5, 0.0, 1.0)
		var x := W - 58 + 60.0 * (1.0 - Ink.out(f.t * 5.0))
		var y := H - 268.0 - i * 44.0
		var w := Ink.width(f.b, 24, "heavyi")
		Ink.text(self, Vector2(x, y), f.b, 24, Color(YEL if f.k == "near" else PAPER, a), "heavyi", 1.0, 0.6)
		Ink.text(self, Vector2(x - w - 14, y), f.a, 24, Color(PAPER, a), "boldi", 1.0, 0.6)

func _tip(W: float, H: float) -> void:
	if tip.is_empty() or race.player.st != Racer.St.RIDE or not big.is_empty() and big.k == "ko":
		return
	var a := clampf(tip.t * 5.0, 0.0, 1.0) * clampf((tip.life - tip.t) * 3.0, 0.0, 1.0)
	var tw := Ink.width(tip.text, 24, "boldi")
	var kw := 0.0
	for q in tip.keys:
		kw += maxf(40.0, Ink.width(q, 22, "bold") + 25.0) + 8.0
	var w := tw + kw + 8.0
	var x := W * 0.5 - w * 0.5
	var y := H * 0.845
	Ink.bar(self, x - 34, y - 14, w + 60, 68, Color(0.03, 0.03, 0.04, 0.74 * a))
	if a > 0.5:
		for q in tip.keys:
			x += Ink.key(self, Vector2(x, y), q, 40.0, fmod(t * 1.4, 1.0) < 0.3) + 8.0
	Ink.text(self, Vector2(x + 8, y + 29), tip.text, 24, Color(PAPER, a), "boldi")

func _big(W: float, H: float, p: Racer) -> void:
	if p.st == Racer.St.DOWN and not race.ended and race.phase == Race.Phase.RUN and p.bike_hp > 0.0 and p.down_t > 0.45:
		var y := H * 0.80
		var kh := 52.0
		var kw := Ink.key(self, Vector2(W * 0.5 - 168, y), "J" if not pad else "X", kh, fmod(t * 7.0, 1.0) < 0.5)
		Ink.text(self, Vector2(W * 0.5 - 168 + kw + 18, y + 24), "GET UP", 34, PAPER, "heavyi", 0.0, 0.7)
		for i in 5:
			Ink.bar(self, W * 0.5 - 168 + kw + 18 + i * 44.0, y + 36, 36, 14, YEL if i < race.mash else Color(PAPER, 0.28))
	if big.is_empty():
		return
	var q := big
	var i := Ink.back(q.t * 7.0)
	var o := clampf((q.life - q.t) * 5.0, 0.0, 1.0)
	var fs := 92 if q.k == "ko" else (150 if q.k == "finish" else 80)
	var tw := Ink.width(q.a, fs, "heavyi")
	if tw > W * 0.8:
		fs = int(fs * W * 0.8 / tw)
		tw = W * 0.8
	var c := {"ko": RED, "bad": RED, "down": RED, "cop": Ink.COP, "good": YEL, "finish": YEL}.get(q.k, PAPER) as Color
	if q.k == "finish" and (race.ended or p.place > 3):
		c = RED if race.ended else PAPER
	if q.k == "cop":
		c = RED if fmod(t * 4.0, 1.0) < 0.5 else Ink.COP
	var ink := TAR if c == YEL or c == PAPER else PAPER
	var y := H * (0.27 if q.k != "finish" else 0.20)
	var h := fs * 1.02
	var w := (tw + 90.0) * i
	draw_set_transform(Vector2(W * 0.5 + (1.0 - o) * 260.0, y), 0.0, Vector2(1.0, 0.25 + 0.75 * o))
	Ink.lick(self, -w * 0.5 - h * 0.1 + 7, -h * 0.5 + 9, w, h, Color(0.02, 0.02, 0.03, 0.45 * o), 3)
	Ink.lick(self, -w * 0.5 - h * 0.1, -h * 0.5, w, h, Color(c, o), 3)
	if q.t > 0.05:
		var s := 1.0 + 0.5 * maxf(0.0, 1.0 - q.t * 9.0)
		draw_set_transform(Vector2(W * 0.5 + (1.0 - o) * 260.0, y), 0.0, Vector2(s, s * (0.25 + 0.75 * o)))
		Ink.text(self, Vector2(-fs * 0.05, fs * 0.36), q.a, fs, Color(ink, o), "heavyi", 0.5)
	draw_set_transform(Vector2.ZERO)
	if q.b != "":
		Ink.text(self, Vector2(W * 0.5, y + h * 0.5 + 42), q.b, 28, Color(PAPER, o * clampf(q.t * 6.0 - 0.6, 0.0, 1.0)), "boldi", 0.5, 0.75)

func _count(W: float, H: float) -> void:
	if cnt.is_empty():
		return
	var q := cnt
	var o := clampf((0.95 - q.t) * 4.0, 0.0, 1.0)
	var s: float = 1.0 + 0.9 * pow(maxf(0.0, 1.0 - q.t * 6.0), 2.0) + (q.t * 0.5 if q.go else 0.0)
	draw_set_transform(Vector2(W * 0.5, H * 0.40), 0.0, Vector2(s, s))
	Ink.text(self, Vector2(-10, 95), q.a, 280, Color(YEL if q.go else PAPER, o), "heavyi", 0.5, 0.5)
	draw_set_transform(Vector2.ZERO)
