class_name Ui
extends Control
## Every menu in the game.  One painter, one list of rows per screen, keyboard, mouse or pad.

enum Scr { NONE, TITLE, MENU, BOARD, GARAGE, OPTIONS, HOW, PAUSE, RESULT, END }
const PAPER := Ink.PAPER
const YEL := Ink.YEL
const RED := Ink.RED
const TAR := Ink.TAR

var app: Node
var scr := Scr.NONE
var from := Scr.MENU           # where OPTIONS and HOW go back to
var sel := 0
var st := 0.0                  # time on this screen
var t := 0.0
var hits: Array = []           # [Rect2, row, action]
var hover := -1
var cover := 0.0               # the wipe between places
var cover_to := 0.0
var cover_job := Callable()
var cover_wait := 0
var cover_text := ""
var garage_from := Scr.MENU
var tier := 0
var pick := 0                  # which road on the board
var bike_i := 0
var res := {}
var said := ""
var said_t := 0.0
var pad := false
var routes := {}
var slide := 0.0
var spine := 0.0

func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	process_mode = Node.PROCESS_MODE_ALWAYS

func go(s: int, keep := false) -> void:
	scr = s as Scr
	if not keep:
		sel = 0
	st = 0.0
	slide = 1.0
	mouse_filter = Control.MOUSE_FILTER_STOP if s != Scr.NONE else Control.MOUSE_FILTER_IGNORE
	match s:
		Scr.BOARD:
			tier = clampi(Game.save.tier, 0, 2) if not keep else tier
			sel = pick
		Scr.GARAGE:
			bike_i = _shop().find(Game.save.bike)
			app.show_bike(_shop()[bike_i])
			sel = 0
		Scr.RESULT:
			sel = 0
	queue_redraw()

func say(s: String) -> void:
	said = s
	said_t = 2.4

## Cover the screen, do something slow behind it, uncover.
func wipe(job: Callable, words := "") -> void:
	if cover_to > 0.0:
		return
	cover_job = job
	cover_to = 1.0
	cover_wait = 0
	cover_text = words
	Snd.play("wipe", 0.6, 1.0)

func busy() -> bool:
	return cover > 0.02 or cover_to > 0.0

func _process(dt: float) -> void:
	dt = minf(dt, 0.05)
	t += dt
	st += dt
	spine += dt
	slide = maxf(0.0, slide - dt * 4.5)
	said_t = maxf(0.0, said_t - dt)
	if cover_to > 0.5:
		cover = minf(1.0, cover + dt * 4.2)
		if cover >= 1.0:
			cover_wait += 1
			if cover_wait == 3 and cover_job.is_valid():
				var j := cover_job
				cover_job = Callable()
				j.call()
			elif cover_wait > 12:
				cover_to = 0.0
	else:
		cover = maxf(0.0, cover - dt * 3.4)
	visible = scr != Scr.NONE or cover > 0.0
	if visible:
		queue_redraw()

# ------------------------------------------------------------------ what each screen offers
func _shop() -> Array:
	return ["stray", "vandal", "ironmonger", "kestrel", "wraith"]

func rows() -> Array:
	match scr:
		Scr.TITLE:
			return []
		Scr.MENU:
			return [{id = "board", a = "HIT THE ROAD"}, {id = "garage", a = "GARAGE"}, {id = "options", a = "OPTIONS"}, {id = "how", a = "HOW TO RIDE"}]
		Scr.PAUSE:
			return [{id = "resume", a = "KEEP RIDING"}, {id = "again", a = "START OVER"}, {id = "options", a = "OPTIONS"}, {id = "how", a = "HOW TO RIDE"}, {id = "quit", a = "GIVE UP"}]
		Scr.BOARD:
			var o := []
			for i in 4:
				var id: String = Game.TRACKS[i]
				o.append({id = "ride", a = Game.TRACK_INFO[id].title, track = id})
			return o
		Scr.GARAGE:
			var b: String = _shop()[bike_i]
			var o := []
			if b in Game.save.bikes:
				o.append({id = "use", a = "RIDING THIS ONE" if Game.save.bike == b else "RIDE THIS ONE", b = "", on = Game.save.bike != b})
				for k in Game.UPG:
					var l := Game.upg(k, b)
					o.append({id = "upg", k = k, a = Game.UPG[k].name, lvl = l, b = "DONE" if l >= 3 else Game.money(_cost(k, l, b)), note = Game.UPG[k].text, on = l < 3})
			else:
				o.append({id = "buy", a = "BUY IT", b = Game.money(Game.BIKES[b].price), on = true})
			return o
		Scr.OPTIONS:
			var q: int = Game.opt.quality
			return [{id = "quality", a = "PICTURE", v = ["AUTO", "LOW", "MEDIUM", "HIGH"][q + 1]}, {id = "cam", a = "CAMERA", v = ["BEHIND", "HELMET"][int(Game.opt.cam)]},
				{id = "music", a = "MUSIC", m = float(Game.opt.music)}, {id = "sfx", a = "ENGINES AND FISTS", m = float(Game.opt.sfx)},
				{id = "assist", a = "STEERING HELP", v = "ON" if Game.opt.assist else "OFF"}, {id = "shake", a = "SHAKE AND STREAKS", v = "ON" if Game.opt.shake else "OFF"},
				{id = "units", a = "SPEED IN", v = "MPH" if Game.opt.units == "mph" else "KM/H"}, {id = "full", a = "FULL SCREEN", v = "ON" if Game.is_full() else "OFF"}, {id = "wipe", a = "START A NEW LIFE", v = "SURE? PRESS AGAIN" if said == "wipe" and said_t > 0.0 else ""}, {id = "back", a = "BACK"}]
		Scr.HOW:
			return [{id = "back", a = "BACK"}]
		Scr.RESULT:
			var o := [{id = "next", a = "CONTINUE"}, {id = "again", a = "RIDE IT AGAIN"}]
			return o
		Scr.END:
			return [{id = "next", a = "KEEP RIDING"}]
	return []

func _cost(k: String, l: int, b: String) -> int:
	var f: float = {"stray": 0.6, "vandal": 1.0, "ironmonger": 1.15, "kestrel": 1.5, "wraith": 2.0}[b]
	return int(Game.UPG[k].cost[l] * f / 50.0) * 50

# ------------------------------------------------------------------ hands
func _input(e: InputEvent) -> void:
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.5):
		pad = true
	elif e is InputEventKey:
		pad = false
	if scr == Scr.NONE or busy():
		return
	if e is InputEventMouseMotion:
		var p: Vector2 = (e as InputEventMouseMotion).position
		hover = -1
		for h in hits:
			if h[0].has_point(p):
				hover = h[1]
				if h[2] == "row" and h[1] != sel:
					sel = h[1]
					Snd.play("tick", 0.35, 1.0)
		return
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		if scr == Scr.TITLE:
			_go()
			return
		for h in hits:
			if h[0].has_point(e.position):
				match h[2]:
					"row":
						sel = h[1]
						var r: Dictionary = rows()[sel]
						if r.has("m"):
							_mix(r.id, clampf((e.position.x - h[0].position.x - h[3]) / h[4], 0.0, 1.0))
						else:
							_go()
					"tier": _tier(h[1])
					"left": _side(-1)
					"right": _side(1)
					"back": _no()
					"garage": _open_garage()
				return
		return
	if e.is_echo() and not (e.is_action("m_up") or e.is_action("m_down") or e.is_action("m_left") or e.is_action("m_right")):
		return
	var n := rows().size()
	if e.is_action_pressed("m_up", true) and n > 0:
		sel = posmod(sel - 1, n)
		Snd.play("tick", 0.45, 1.0)
	elif e.is_action_pressed("m_down", true) and n > 0:
		sel = posmod(sel + 1, n)
		Snd.play("tick", 0.45, 1.0)
	elif e.is_action_pressed("m_left", true):
		_side(-1)
	elif e.is_action_pressed("m_right", true):
		_side(1)
	elif e.is_action_pressed("ui_go"):
		_go()
	elif e.is_action_pressed("ui_no") or (scr == Scr.PAUSE and e.is_action_pressed("pause")):
		_no()
	elif scr == Scr.BOARD and e is InputEventKey and e.pressed and e.physical_keycode == KEY_G:
		_open_garage()
	if scr == Scr.BOARD and sel < 4 and sel != pick:
		pick = sel
		app.preview(Game.TRACKS[pick])
	get_viewport().set_input_as_handled()

func _open_garage() -> void:
	Snd.play("go_", 0.7, 1.0)
	garage_from = scr
	wipe(app.to_garage)

func _tier(i: int) -> void:
	if i == tier:
		return
	if i > Game.save.tier:
		say("FINISH IN THE TOP FIVE ON ALL FOUR ROADS FIRST")
		Snd.play("no", 0.6, 1.0)
		return
	tier = i
	Snd.play("tick", 0.6, 1.2)

func _side(d: int) -> void:
	match scr:
		Scr.BOARD:
			_tier(clampi(tier + d, 0, 2))
		Scr.GARAGE:
			bike_i = posmod(bike_i + d, _shop().size())
			sel = 0
			slide = 1.0
			app.show_bike(_shop()[bike_i])
			Snd.play("tick", 0.6, 0.8)
		Scr.OPTIONS:
			var r: Dictionary = rows()[sel]
			if r.has("m"):
				_mix(r.id, clampf(r.m + d * 0.1, 0.0, 1.0))
			elif r.has("v") and r.id != "wipe":
				_flip(r.id, d)

func _mix(id: String, v: float) -> void:
	Game.opt[id] = snappedf(v, 0.05)
	Snd.mix()
	Snd.play("tick", 0.6, 1.0)
	Game.write_save()

func _flip(id: String, d: int) -> void:
	match id:
		"quality":
			Game.opt.quality = posmod(int(Game.opt.quality) + 1 + d, 4) - 1
			app.picture()
		"cam": Game.opt.cam = 1 - int(Game.opt.cam)
		"assist": Game.opt.assist = not Game.opt.assist
		"shake": Game.opt.shake = not Game.opt.shake
		"units": Game.opt.units = "kmh" if Game.opt.units == "mph" else "mph"
		"full": Game.full_screen()
	Snd.play("tick", 0.6, 1.1)
	Game.write_save()

func _no() -> void:
	Snd.play("tick", 0.5, 0.7)
	match scr:
		Scr.MENU: go(Scr.TITLE)
		Scr.BOARD: wipe(app.to_menu)
		Scr.GARAGE: wipe(app.to_menu if garage_from == Scr.MENU else app.to_board)
		Scr.OPTIONS, Scr.HOW:
			var was := "options" if scr == Scr.OPTIONS else "how"
			go(from)
			for i in rows().size():
				if rows()[i].id == was:
					sel = i
		Scr.PAUSE: app.resume()
		Scr.END: wipe(app.to_board)

func _go() -> void:
	if scr == Scr.TITLE:
		Snd.play("go_", 0.8, 1.0)
		go(Scr.MENU)
		return
	var rs := rows()
	if sel >= rs.size():
		return
	var r: Dictionary = rs[sel]
	match r.id:
		"board":
			Snd.play("go_", 0.8, 1.0)
			wipe(app.to_board)
		"garage":
			_open_garage()
		"options", "how":
			Snd.play("go_", 0.6, 1.1)
			from = scr
			go(Scr.OPTIONS if r.id == "options" else Scr.HOW)
		"back": _no()
		"resume": app.resume()
		"again":
			Snd.play("go_", 0.8, 1.0)
			wipe(app.again, "ONE MORE TIME")
		"quit":
			Snd.play("no", 0.6, 1.0)
			wipe(app.to_board)
		"next":
			Snd.play("go_", 0.8, 1.0)
			var fin: bool = res.get("the_end", false)
			res.the_end = false
			wipe(app.to_end if fin else app.to_board)
		"ride":
			Snd.play("go_", 1.0, 0.9)
			var tr: String = r.track
			wipe(func() -> void: app.start_race(tr, tier), r.a)
		"wipe":
			if said == "wipe" and said_t > 0.0:
				Game.save = Game.fresh()
				Game.write_save()
				said_t = 0.0
				Snd.play("crash", 0.6, 0.8)
				say("CLEAN SLATE, EMPTY WALLET")
			else:
				said = "wipe"
				said_t = 2.4
				Snd.play("no", 0.5, 1.0)
		"quality", "cam", "assist", "shake", "units", "full": _flip(r.id, 1)
		"use":
			if r.on:
				Game.save.bike = _shop()[bike_i]
				Game.write_save()
				Snd.play("start", 0.9, 1.0)
		"buy": _buy()
		"upg":
			if not r.on:
				return
			var b: String = _shop()[bike_i]
			var c := _cost(r.k, r.lvl, b)
			if Game.save.cash < c:
				say("YOU ARE %s SHORT" % Game.money(c - Game.save.cash))
				Snd.play("no", 0.6, 1.0)
				return
			Game.save.cash -= c
			var u: Dictionary = Game.save.upg.get(b, {})
			u[r.k] = r.lvl + 1
			Game.save.upg[b] = u
			Game.write_save()
			Snd.play("fit", 0.9, 1.0)

func _buy() -> void:
	var b: String = _shop()[bike_i]
	var c: int = Game.BIKES[b].price
	if Game.save.cash < c:
		say("YOU ARE %s SHORT" % Game.money(c - Game.save.cash))
		Snd.play("no", 0.6, 1.0)
		return
	Game.save.cash -= c
	Game.save.bikes.append(b)
	Game.save.bike = b
	Game.write_save()
	Snd.play("start", 1.0, 1.0)
	say("DON'T ASK WHERE IT CAME FROM")

# ------------------------------------------------------------------ painting
func _draw() -> void:
	hits.clear()
	var W := size.x
	var H := size.y
	match scr:
		Scr.TITLE: _title(W, H)
		Scr.MENU: _menu(W, H)
		Scr.BOARD: _board(W, H)
		Scr.GARAGE: _garage(W, H)
		Scr.OPTIONS: _options(W, H)
		Scr.HOW: _how(W, H)
		Scr.PAUSE: _pause(W, H)
		Scr.RESULT: _result(W, H)
		Scr.END: _end(W, H)
	if said_t > 0.0 and said != "wipe":
		var a := clampf(said_t * 3.0, 0.0, 1.0)
		var w := Ink.width(said, 30, "boldi") + 70.0
		Ink.lick(self, W * 0.5 - w * 0.5, H - 176, w, 54, Color(RED, a), 5)
		Ink.text(self, Vector2(W * 0.5 + 6, H - 139), said, 30, Color(PAPER, a), "boldi", 0.5)
	_cover(W, H)

func _cover(W: float, H: float) -> void:
	if cover <= 0.0:
		return
	var e := cover * cover * (3.0 - 2.0 * cover)
	var lean := H * Ink.SK
	var a := -lean * 1.2
	var b := a + (W + lean * 2.4) * e
	if cover_to < 0.5:
		b = W + lean * 1.2
		a = b - (W + lean * 2.4) * e
	draw_colored_polygon(PackedVector2Array([Vector2(a + lean, 0), Vector2(b + lean, 0), Vector2(b, H), Vector2(a, H)]), TAR)
	var ex := b if cover_to > 0.5 else a
	for k in 2:
		var o := (18.0 + k * 22.0) * (1.0 if cover_to > 0.5 else -1.0)
		draw_colored_polygon(PackedVector2Array([Vector2(ex + lean + o, 0), Vector2(ex + lean + o + 11, 0), Vector2(ex + o + 11, H), Vector2(ex + o, H)]), YEL)
	if cover_text != "" and e > 0.6:
		Ink.text(self, Vector2(W * 0.5, H * 0.52), cover_text, 74, Color(PAPER, (e - 0.6) * 2.5), "heavyi", 0.5)

## The two yellow lines every menu hangs from.
func _spine(x: float, W: float, H: float, dark := 0.72, reach := 0.62) -> void:
	Ink.shade_h(self, Rect2(0, 0, W * reach, H), dark, 0.0)
	draw_rect(Rect2(x, 0, 7, H), YEL)
	draw_rect(Rect2(x + 14, 0, 7, H), YEL)

func _list(x: float, y: float, step: float, fs: int, w0: float) -> void:
	var rs := rows()
	for i in rs.size():
		var r: Dictionary = rs[i]
		var on := i == sel
		var k: float = Ink.out(st * 5.0 - i * 0.35)
		var yy := y + i * step
		var xx := x - 80.0 * (1.0 - k)
		var tw := Ink.width(r.a, fs, "heavyi")
		var wide := maxf(tw + 64.0, w0)
		if on:
			Ink.lick(self, x - 62, yy - fs, (wide + 46.0) * k, fs * 1.18, YEL, i + 2)
		var c := TAR if on else Color(PAPER, 0.92 * k)
		if r.get("on", true) == false:
			c = Color(c, 0.55)
		Ink.text(self, Vector2(xx, yy), r.a, fs, c, "heavyi", 0.0, 0.0 if on else 0.4)
		if r.has("m"):
			var bx := x + w0 - 250.0
			var bw := 190.0
			for j in 10:
				Ink.bar(self, bx + j * 19.0, yy - fs * 0.62, 12, fs * 0.6, (TAR if on else PAPER) if j < roundi(r.m * 10.0) else Color(TAR if on else PAPER, 0.25))
			hits.append([Rect2(x - 62, yy - fs * 0.9, wide + 60, step), i, "row", bx - x + 62, bw])
		else:
			if r.get("v", "") != "":
				Ink.text(self, Vector2(x + w0 - 56, yy), r.v, fs, c, "heavyi", 1.0, 0.0 if on else 0.4)
			if r.get("b", "") != "":
				Ink.text(self, Vector2(x + w0 - 26, yy), r.b, fs, c, "heavyi", 1.0, 0.0 if on else 0.4)
			hits.append([Rect2(x - 62, yy - fs * 0.9, wide + 60, step), i, "row"])

func _hint(W: float, H: float, list: Array) -> void:
	var x := Game.right(W)
	for i in range(list.size() - 1, -1, -1):
		var q: Array = list[i]
		x -= Ink.width(q[1], 19, "bold")
		Ink.text(self, Vector2(x, H - 38), q[1], 19, Color(PAPER, 0.85), "bold", 0.0, 0.5)
		x -= maxf(28.0, Ink.width(q[0], 15, "bold") + 17.4) + 10.0
		Ink.key(self, Vector2(x, H - 59), q[0], 28.0)
		x -= 26.0

func _wallet(W: float) -> void:
	var no := Color(0.02, 0.02, 0.03, 0.0)
	Ink.quad(self, Rect2(W * 0.52, 0, W * 0.48, 190), no, Color(no, 0.62), no, no)
	Ink.text(self, Vector2(W - 58, 86), Game.money(Game.save.cash), 58, YEL, "heavyi", 1.0, 0.5)

func _title(W: float, H: float) -> void:
	Ink.shade_v(self, Rect2(0, H - 260, W, 260), 0.0, 0.62)
	Ink.shade_h(self, Rect2(0, 0, W * 0.6, H), 0.40, 0.0)
	var a := 0.55 + 0.45 * sin(t * 4.0)
	Ink.text(self, Vector2(98, H - 84), "PRESS", 40, Color(PAPER, a), "heavyi", 0.0, 0.5)
	var w := Ink.width("PRESS ", 40, "heavyi")
	var kw := Ink.key(self, Vector2(98 + w + 4, H - 121), "ENTER" if not pad else "A", 46.0, fmod(t, 1.2) < 0.2)
	Ink.text(self, Vector2(98 + w + kw + 22, H - 84), "OR CLICK", 40, Color(PAPER, a), "heavyi", 0.0, 0.5)
	Ink.text(self, Vector2(Game.right(W), H - 64), "TEN RIDERS. NO RULES. ONCOMING TRAFFIC.", 22, Color(PAPER, 0.85), "boldi", 1.0, 0.5, 1)

func _menu(W: float, H: float) -> void:
	_spine(74, W, H, 0.66, 0.60)
	_list(152, H * 0.585, 84, 60, 470)
	_wallet(W)
	var done := Game.tier_done(Game.save.tier)
	Ink.text(self, Vector2(W - 58, 118), "%s  %d / 4" % [Game.TIERS[Game.save.tier], done], 22, Color(PAPER, 0.85), "boldi", 1.0, 0.5, 1)
	_hint(W, H, [["ENTER" if not pad else "A", "CHOOSE"], ["F", "FULL SCREEN"]] if not pad else [["A", "CHOOSE"]])

func _route(id: String) -> Dictionary:
	if not routes.has(id):
		var raw := FileAccess.get_file_as_bytes("res://tracks/%s.bin" % id)
		var hn := raw.decode_u32(0)
		var head: Dictionary = JSON.parse_string(raw.slice(4, 4 + hn).get_string_from_utf8())
		var a: Array = head.arr.pos
		var px := raw.slice(4 + hn + int(a[0]), 4 + hn + int(a[0]) + int(a[1]) * 4).to_float32_array()
		var pts := PackedVector2Array()
		var hs := PackedFloat32Array()
		var i := int(head.start / 2.0)
		while i < int(head.finish / 2.0):
			pts.append(Vector2(px[i * 3], px[i * 3 + 2]))
			hs.append(px[i * 3 + 1])
			i += 14
		# turn it so the long way runs up the page
		var d := (pts[-1] - pts[0]).angle()
		var r := Rect2(pts[0].rotated(-d - PI * 0.5), Vector2.ZERO)
		for k in pts.size():
			pts[k] = pts[k].rotated(-d - PI * 0.5)
			r = r.expand(pts[k])
		var sc := 1.0 / maxf(r.size.x * 1.7, r.size.y)
		for k in pts.size():
			pts[k] = (pts[k] - r.get_center()) * sc
		routes[id] = {pts = pts, hs = hs}
	return routes[id]

func _board(W: float, H: float) -> void:
	_spine(74, W, H, 0.80, 0.62)
	Ink.shade_h(self, Rect2(W * 0.62, 0, W * 0.38, H), 0.0, 0.70)
	Ink.text(self, Vector2(152, 128), "WHERE TONIGHT?", 78, PAPER, "heavyi", 0.0, 0.5)
	# how much trouble
	var x := 152.0
	for i in 3:
		var on := i == tier
		var lock: bool = i > Game.save.tier
		var w := Ink.width(Game.TIERS[i], 25, "boldi") + 44.0
		Ink.bar(self, x - 16, 164, w, 42, PAPER if on else Color(PAPER, 0.15))
		Ink.text(self, Vector2(x + 8, 194), Game.TIERS[i], 25, TAR if on else Color(PAPER, 0.38 if lock else 0.9), "boldi")
		hits.append([Rect2(x - 16, 164, w, 42), i, "tier"])
		x += w + 12.0
	var y := 300.0
	for i in 4:
		var id: String = Game.TRACKS[i]
		var inf: Dictionary = Game.TRACK_INFO[id]
		var on := i == sel
		var k: float = Ink.out(st * 5.0 - i * 0.3)
		var tw := Ink.width(inf.title, 56, "heavyi")
		if on:
			Ink.lick(self, 90, y - 57, (tw + 130.0) * k, 68, YEL, i + 11)
		Ink.text(self, Vector2(152 - 80 * (1.0 - k), y), inf.title, 56, TAR if on else Color(PAPER, 0.92 * k), "heavyi", 0.0, 0.0 if on else 0.4)
		var key := Game.done_key(tier, id)
		if Game.save.done.has(key):
			var pl := int(Game.save.done[key])
			Ink.text(self, Vector2(152 + tw + 100, y), str(pl) + Ink.nth(pl), 34, YEL if pl == 1 else PAPER, "heavyi", 0.0, 0.4)
		hits.append([Rect2(90, y - 52, tw + 130, 90 if on else 74), i, "row"])
		if on:
			Ink.text(self, Vector2(154, y + 50), inf.sub, 25, Color(PAPER, 0.95 * Ink.out(1.0 - slide)), "med", 0.0, 0.5)
			y += 42.0
		y += 88.0
	# the road itself, drawn from its own survey
	var cur: String = Game.TRACKS[pick]
	var q := _route(cur)
	var c := Vector2(W - 270.0, H * 0.375)
	var sz := H * 0.50
	var pts := PackedVector2Array()
	var grow := clampf(st * 1.1, 0.0, 1.0)
	for k in int(q.pts.size() * grow):
		pts.append(c + q.pts[k] * sz)
	if pts.size() > 2:
		draw_polyline(pts, TAR, 17.0, true)
		draw_polyline(pts, PAPER, 11.0, true)
		draw_polyline(pts, TAR, 7.0, true)
		draw_polyline(pts, YEL, 1.8, true)
		draw_circle(pts[0], 9.0, PAPER)
		draw_circle(pts[0], 5.0, TAR)
		if grow >= 1.0:
			Ink.checks(self, pts[-1].x - 14, pts[-1].y - 14, 28, 28, PAPER, TAR, 4)
	# facts
	var inf: Dictionary = Game.TRACK_INFO[cur]
	var fy := H * 0.70
	var rx := W - 58.0
	Ink.text(self, Vector2(rx, fy), inf.miles, 54, PAPER, "heavyi", 1.0, 0.5)
	var facts := [["TRAFFIC", inf.traffic / 1.4], ["PATROLS", (inf.cops + (1 if tier == 2 else 0)) / 3.0], ["RIVALS", 0.45 + 0.27 * tier]]
	for i in 3:
		var yy: float = fy + 40 + i * 31.0
		Ink.text(self, Vector2(rx - 196, yy), facts[i][0], 19, Color(PAPER, 0.85), "bold", 1.0, 0.5, 1)
		for j in 6:
			Ink.bar(self, rx - 180 + j * 29.0, yy - 14, 23, 14, (RED if i > 0 else YEL) if j < roundi(facts[i][1] * 6.0) else Color(PAPER, 0.18))
	Ink.text(self, Vector2(rx, fy + 168), "FIRST PAYS " + Game.money(Game.PRIZE[tier][0]), 30, YEL, "heavyi", 1.0, 0.5)
	_wallet_small()
	_hint(W, H, [["ENTER" if not pad else "A", "RIDE"], ["LEFT / RIGHT", "HOW HARD"], ["G", "GARAGE"], ["ESC" if not pad else "B", "BACK"]])
	hits.append([Rect2(Game.right(W) - 272, H - 70, 150, 44), 0, "garage"])
	hits.append([Rect2(Game.right(W) - 112, H - 70, 150, 44), 0, "back"])

func _wallet_small() -> void:
	Ink.text(self, Vector2(152, size.y - 40), Game.money(Game.save.cash), 44, YEL, "heavyi", 0.0, 0.5)
	Ink.text(self, Vector2(152 + Ink.width(Game.money(Game.save.cash), 44, "heavyi") + 22, size.y - 42), "ON THE " + Game.BIKES[Game.save.bike].name, 24, Color(PAPER, 0.85), "boldi", 0.0, 0.5)

func _garage(W: float, H: float) -> void:
	_spine(74, W, H, 0.82, 0.60)
	var id: String = _shop()[bike_i]
	var b: Dictionary = Game.BIKES[id]
	var own: bool = id in Game.save.bikes
	var o := -46.0 * slide * slide
	Ink.text(self, Vector2(154 + o, 68), b.maker, 24, YEL, "boldi", 0.0, 0.4, 2)
	Ink.text(self, Vector2(152 + o, 152), b.name, 92, PAPER, "heavyi", 0.0, 0.5)
	draw_multiline_string(Ink.font("med"), Vector2(154 + o, 200), b.text, HORIZONTAL_ALIGNMENT_LEFT, 520, 24, 4, Color(PAPER, 0.92))
	var sp := Game.spec_for(id, true)
	var stats := [["TOP SPEED", (b.top - 50.0) / 48.0, (sp.top - 50.0) / 48.0, "%d MPH" % int(sp.top * 2.23694)], ["PULL", (b.acc - 7.0) / 10.0, (sp.acc - 7.0) / 10.0, ""], ["GRIP", (b.grip - 0.7) / 0.75, (sp.grip - 0.7) / 0.75, ""], ["ARMOUR", (b.armour - 0.5) / 1.8, (sp.armour - 0.5) / 1.8, ""]]
	for i in 4:
		var y := 338.0 + i * 36.0
		var q: Array = stats[i]
		Ink.text(self, Vector2(154, y), q[0], 20, Color(PAPER, 0.88), "bold", 0.0, 0.4, 1)
		var k: float = Ink.out(1.0 - slide)
		Ink.bar(self, 300, y - 16, 330, 17, Color(PAPER, 0.16))
		Ink.bar(self, 300, y - 16, 330 * clampf(q[2], 0.02, 1.0) * k, 17, YEL)
		Ink.bar(self, 300, y - 16, 330 * clampf(q[1], 0.02, 1.0) * k, 17, PAPER)
		if q[3] != "":
			Ink.text(self, Vector2(652, y), q[3], 20, PAPER, "bold", 0.0, 0.4)
	var rs := rows()
	var y := 540.0
	for i in rs.size():
		var r: Dictionary = rs[i]
		var on := i == sel
		var fs := 46 if i == 0 else 36
		var step := 74.0 if i == 0 else 56.0
		var lit: bool = r.get("on", true)
		if on:
			Ink.lick(self, 90, y - fs, 590, fs * 1.18, YEL, i + 21)
		var c := TAR if on else Color(PAPER, 0.92 if lit else 0.5)
		Ink.text(self, Vector2(152, y), r.a, fs, c, "heavyi", 0.0, 0.0 if on else 0.4)
		if r.has("lvl"):
			for j in 3:
				Ink.bar(self, 402 + j * 30.0, y - 24, 23, 22, c if j < r.lvl else Color(c, 0.25))
		if r.b != "":
			Ink.text(self, Vector2(650, y), r.b, fs, c, "heavyi", 1.0, 0.0 if on else 0.4)
		hits.append([Rect2(90, y - fs * 0.9, 590, step), i, "row"])
		y += step
	if rs[sel].has("note"):
		Ink.text(self, Vector2(154, y + 4), rs[sel].note, 24, Color(PAPER, 0.92), "med", 0.0, 0.5)
	# the shelf
	var n := _shop().size()
	for i in n:
		var x := W * 0.70 + (i - (n - 1) * 0.5) * 46.0
		Ink.bar(self, x - 16, H - 118, 32, 9, YEL if i == bike_i else Color(PAPER, 0.75 if _shop()[i] in Game.save.bikes else 0.25))
	for q in [[-1, "left"], [1, "right"]]:
		var cx: float = W * 0.70 + q[0] * 168.0
		var cy := H - 114.0
		draw_colored_polygon(PackedVector2Array([Vector2(cx + q[0] * 15.0, cy), Vector2(cx - q[0] * 9.0, cy - 17), Vector2(cx - q[0] * 9.0, cy + 17)]), PAPER)
		hits.append([Rect2(cx - 32, cy - 32, 64, 64), 0, q[1]])
	if not own:
		Ink.text(self, Vector2(W * 0.70, H - 142), "NOT YOURS YET", 26, Color(PAPER, 0.9), "boldi", 0.5, 0.6)
	_wallet(W)
	_hint(W, H, [["LEFT / RIGHT", "NEXT BIKE"], ["ENTER" if not pad else "A", "CHOOSE"], ["ESC" if not pad else "B", "BACK"]])
	hits.append([Rect2(Game.right(W) - 112, H - 70, 150, 44), 0, "back"])

func _panel(W: float, H: float, k := 0.78) -> void:
	draw_rect(Rect2(0, 0, W, H), Color(0.03, 0.03, 0.04, k * 0.55))
	_spine(74, W, H, k, 0.85)

func _options(W: float, H: float) -> void:
	_panel(W, H, 0.86)
	Ink.text(self, Vector2(152, 128), "OPTIONS", 78, PAPER, "heavyi", 0.0, 0.5)
	_list(152, 226, 60, 42, 900)
	_hint(W, H, [["LEFT / RIGHT", "CHANGE"], ["ESC" if not pad else "B", "BACK"]])
	hits.append([Rect2(Game.right(W) - 112, H - 70, 150, 44), 0, "back"])

func _how(W: float, H: float) -> void:
	_panel(W, H, 0.90)
	Ink.text(self, Vector2(152, 128), "HOW TO RIDE", 78, PAPER, "heavyi", 0.0, 0.5)
	var L := [[["UP", "W"], "GAS", "RT"], [["DOWN", "S"], "BRAKE", "LT"], [["LEFT", "RIGHT"], "STEER", "STICK"], [["J", "Z"], "PUNCH, OR SWING WHAT YOU'RE HOLDING", "X"], [["K", "X"], "KICK. LESS HURT, MORE SHOVE", "A"], [["SPACE"], "SPEND NERVE TO GO MUCH FASTER", "B"], [["L"], "LOOK BEHIND", "LB"], [["C"], "CHANGE CAMERA", "Y"], [["ESC", "P"], "STOP FOR A MOMENT", "START"], [["F"], "FULL SCREEN", ""]]
	for i in L.size():
		var y := 200.0 + i * 47.0
		var x := 154.0
		var ks: Array = L[i][0] if not pad else [L[i][2]]
		if ks[0] == "":
			continue
		for k: String in ks:
			x += Ink.key(self, Vector2(x, y - 30), k, 38.0) + 9.0
		Ink.text(self, Vector2(400, y), L[i][1], 27, PAPER, "boldi", 0.0, 0.4)
	var T := ["Near misses, slipstreams and the red shoulder fill your nerve.", "Punch someone while they swing and you take the weapon.", "A kick at the right moment puts a rival under a truck. You still get paid.", "If the patrol reaches you while you are down, the night is over."]
	for i in T.size():
		Ink.text(self, Vector2(154, 706 + i * 34.0), T[i], 24, Color(PAPER, 0.88), "med", 0.0, 0.4)
	_hint(W, H, [["ESC" if not pad else "B", "BACK"]])
	hits.append([Rect2(Game.right(W) - 112, H - 70, 150, 44), 0, "back"])

func _pause(W: float, H: float) -> void:
	_panel(W, H, 0.80)
	Ink.text(self, Vector2(152, 200), "STOPPED", 110, PAPER, "heavyi", 0.0, 0.5)
	Ink.text(self, Vector2(156, 246), "Nobody else has.", 27, Color(PAPER, 0.9), "med", 0.0, 0.5)
	_list(152, 370, 84, 60, 470)

## Every road on every card, ridden.
func _end(W: float, H: float) -> void:
	_spine(74, W, H, 0.92, 0.80)
	var sv: Dictionary = Game.save
	Ink.text(self, Vector2(148, 176), "NOBODY LEFT", 128, PAPER, "heavyi", 0.0, 0.5)
	Ink.text(self, Vector2(134, 290), "TO BEAT", 128, YEL, "heavyi", 0.0, 0.5)
	var L := ["Four roads, three cards, nine people who used to be faster than you.", "They still meet on Thursdays. They talk about you as if you were weather."]
	for i in 2:
		Ink.text(self, Vector2(154, 352 + i * 36.0), L[i], 27, Color(PAPER, 0.94 * Ink.out(st * 2.0 - 0.6 - i * 0.5)), "med", 0.0, 0.5)
	var Q := [["NIGHTS OUT", str(int(sv.races))], ["FIRST PLACES", str(int(sv.wins))], ["RIDERS PUT DOWN", str(int(sv.kos))], ["TIMES CAUGHT", str(int(sv.busts))], ["MONEY IN THE TIN", Game.money(int(sv.cash))]]
	for i in Q.size():
		var k: float = Ink.out((st - 1.4 - i * 0.16) * 4.0)
		if k <= 0.0:
			break
		var y := 474.0 + i * 46.0
		Ink.text(self, Vector2(154, y), Q[i][0], 28, Color(PAPER, k), "boldi", 0.0, 0.4)
		Ink.text(self, Vector2(690, y), Q[i][1], 34, Color(YEL, k), "heavyi", 1.0, 0.4)
	_list(152, H - 104, 76, 52, 440)

func _result(W: float, H: float) -> void:
	draw_rect(Rect2(0, 0, W, H), Color(0.03, 0.03, 0.04, 0.34))
	_spine(74, W, H, 0.88, 0.70)
	Ink.shade_h(self, Rect2(W * 0.5, 0, W * 0.5, H), 0.0, 0.82)
	var r := res
	var pl: int = r.place
	var head: String = "BUSTED" if r.has("busted") else ("WRECKED" if r.has("wrecked") else ["FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH", "SEVENTH", "EIGHTH", "NINTH", "LAST"][clampi(pl - 1, 0, 9)])
	var bad: bool = r.has("busted") or r.has("wrecked")
	Ink.text(self, Vector2(154, 66), Game.TRACK_INFO[r.track].title + "   " + Game.TIERS[r.tier], 24, YEL, "boldi", 0.0, 0.4, 1)
	Ink.text(self, Vector2(148, 194), head, 132, RED if bad else (YEL if pl <= 3 else PAPER), "heavyi", 0.0, 0.5)
	Ink.text(self, Vector2(154, 246), r.verdict, 27, PAPER, "med", 0.0, 0.5)
	# the money, line by line
	var y := 326.0
	for i in r.bill.size():
		var q: Array = r.bill[i]
		var k: float = Ink.out((st - 0.35 - i * 0.22) * 5.0)
		if k <= 0.0:
			break
		if q[2] == "sum":
			Ink.bar(self, 152, y - 28, 560 * k, 3, Color(PAPER, 0.7), 0.0)
			y += 14.0
		Ink.text(self, Vector2(154, y), q[0], 32 if q[2] == "sum" else 27, Color(PAPER, k), "heavyi" if q[2] == "sum" else "boldi", 0.0, 0.4)
		Ink.text(self, Vector2(712, y), ("+" if q[1] > 0 and q[2] != "sum" else "") + Game.money(q[1]), 40 if q[2] == "sum" else 27, Color(RED if q[1] < 0 else (YEL if q[2] == "sum" else PAPER), k), "heavyi" if q[2] == "sum" else "boldi", 1.0, 0.4)
		y += 42.0
	if r.unlock != "":
		var k: float = Ink.back((st - 1.7) * 3.0) if st > 1.7 else 0.0
		if k > 0.0:
			var w := (Ink.width(r.unlock, 38, "heavyi") + 90.0) * k
			Ink.lick(self, 100, y - 7, w, 58, RED, 8)
			if st > 1.85:
				Ink.text(self, Vector2(154, y + 38), r.unlock, 38, PAPER, "heavyi")
	# who came where
	var x0 := W - 640.0
	Ink.text(self, Vector2(x0, 92), "THE ORDER", 34, PAPER, "heavyi", 0.0, 0.4)
	var f0: float = r.order[0][1]
	for i in r.order.size():
		var q: Array = r.order[i]
		var k: float = Ink.out((st - 0.2 - i * 0.07) * 5.0)
		var yy: float = 146.0 + i * 47.0
		var xx: float = x0 + 60.0 * (1.0 - k)
		if q[2]:
			Ink.lick(self, xx - 22, yy - 34.5, 600 * k, 43, YEL, 4)
		var c := TAR if q[2] else Color(PAPER, k)
		Ink.text(self, Vector2(xx + 40, yy), str(i + 1), 31, c, "heavyi", 1.0)
		Ink.text(self, Vector2(xx + 62, yy), q[0], 31, c, "heavyi")
		if q[3] > 0:
			Ink.text(self, Vector2(xx + 446, yy), "%d DOWN" % q[3], 21, c if q[2] else Color(RED.lerp(PAPER, 0.25), k), "boldi", 1.0)
		var tm := Ink.clock(q[1]) if i == 0 else "+%.1f" % (q[1] - f0)
		if q[2] and bad:
			tm = "--"
		Ink.text(self, Vector2(xx + 556, yy), tm, 28, c, "boldi", 1.0)
	# little boasts
	var ta: Dictionary = r.tally
	var kmh: bool = Game.opt.units == "kmh"
	var boasts := [["TOP SPEED KM/H" if kmh else "TOP SPEED MPH", str(int(ta.top * (3.6 if kmh else 2.23694)))], ["NEAR MISSES", str(ta.near)], ["LONGEST FLIGHT", "%.1f S" % ta.air], ["WEAPONS TAKEN", str(ta.stolen)]]
	for i in 4:
		var xx := x0 + i * 150.0
		Ink.text(self, Vector2(xx, 672), boasts[i][1], 36, PAPER, "heavyi", 0.0, 0.4)
		Ink.text(self, Vector2(xx, 698), boasts[i][0], 14, Color(PAPER, 0.8), "bold", 0.0, 0.4, 1)
	_list(152, H - 146, 76, 52, 440)
