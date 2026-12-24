extends Node3D
## The ringmaster: loads places, starts races, owns the camera, the sun, the screen and the money.

enum Mode { BOOT, TITLE, BOARD, GARAGE, RACE, RESULT }
var mode := Mode.BOOT
var track: Track
var race: Race
var cam := CamRig.new()
var sun := SunShadow.new()
var env := Environment.new()
var hud := Hud.new()
var ui := Ui.new()
var veil := ColorRect.new()
var veil_to := 0.0
var veil_job := Callable()
var paused := false
var glow_on := true
# the garage
var room: Node3D
var stand := Node3D.new()
var shown: Node3D
var room_t := 0.0
# the title lettering
var logo: MeshInstance3D
var logo_k := 0.0
var logo_lift := 1.5
# picture quality
var level := 2
var dyn := 1.0
var auto_level := 2
var ft_sum := 0.0
var ft_n := 0
var good := 0
var bumps := 0
var want_track := ""
var want_t := 0.0
var frames := 0
var show_end := 0.0
var veil_back := false
var show_shot := 0
## The best stretch of each road to look at behind a menu, clear of tunnels.
const VIEW := {"saltback": [3000.0, 5200.0], "kiln": [2400.0, 4600.0], "mercy": [3050.0, 5400.0], "widow": [900.0, 3300.0]}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(sun)
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.glow_hdr_threshold = 1.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	add_child(cam)
	cam.current = true
	if Game.query.has("sim"):
		var shop: Node = load("res://scripts/shop.gd").new()
		add_child(shop)
		shop.simulate()
		return
	var under := CanvasLayer.new()
	under.layer = 1
	add_child(under)
	veil.color = Ink.TAR
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	under.add_child(veil)
	under.add_child(hud)
	hud.visible = false
	var over := CanvasLayer.new()
	over.layer = 2
	add_child(over)
	over.add_child(ui)
	ui.app = self
	for f in ["heavy", "heavyi"]:
		(Ink.font(f) as FontFile).render_range(0, Vector2i(48, 0), 32, 126)
	picture()
	_logo()
	get_viewport().size_changed.connect(picture)
	if Game.query.has("race"):
		start_race(Game.query.race, int(Game.query.get("tier", "0")))
		_shortcuts()
	elif Game.query.has("garage"):
		to_garage()
	elif Game.query.has("board"):
		to_board()
	elif Game.query.has("end"):
		to_end()
	else:
		to_title()
	veil.color.a = 0.0
	if Game.query.has("walk"):
		var shop: Node = load("res://scripts/shop.gd").new()
		add_child(shop)
		shop.walk()

## Test shortcuts from the address bar.
func _shortcuts() -> void:
	var q: Dictionary = Game.query
	race.auto = q.has("auto")
	race.finished.connect(func(r: Dictionary) -> void: print("RESULT ", r))
	race.note.connect(func(a: String, b: String, c: String) -> void: print("NOTE %6.1f %s | %s | %s" % [race.clock, a, b, c]))
	if q.has("skip"):
		race.phase = Race.Phase.COUNT
		race.count = 0.2
		cam.mode = CamRig.Mode.CHASE
		cam.snap()
	if q.has("s"):
		race.skip_to(float(q.s))

# ------------------------------------------------------------------ places
func _clear() -> void:
	if race:
		remove_child(race)
		race.free()
		race = null
	if room:
		remove_child(room)
		room.free()
		room = null
		shown = null
		stand = Node3D.new()
	hud.visible = false
	hud.race = null
	for k in [&"g_cop", &"g_flash", &"g_head_pos"]:
		Mats.g(k, Vector4.ZERO)

func load_track(id: String) -> void:
	if track and track.id == id:
		return
	_drop_track()
	track = Track.new()
	track.density = [0.35, 0.7, 1.0][level]
	track.mirror = level > 0
	add_child(track)
	track.open(id)
	track.build_land()
	track.build_sky()
	track.build_props()
	track.build_air([0.4, 0.75, 1.0][level])
	light(id)

func _drop_track() -> void:
	if track:
		remove_child(track)
		track.free()
		track = null

func light(id: String) -> void:
	var d := track.sun_dir if track and id != "garage" else Vector3(-0.35, 0.86, 0.42).normalized()
	Mood.apply(id, d, track.sky_mat if track and id != "garage" else null, env, glow_on)
	sun.dir = d
	sun.span = 64.0 if id != "garage" else 15.0
	sun.depth = 220.0 if id != "garage" else 16.0
	sun.enable(Mood.DEF[id].head < 0.5)

func _new_race(id: String, tier: int, auto: bool, n := 9) -> void:
	_clear()
	load_track(id)
	light(id)
	race = Race.new()
	race.auto = auto
	add_child(race)
	race.setup(track, tier, cam, sun, Game.query.get("bike", Game.save.bike), n)
	race.fx.budget = [0.45, 0.8, 1.0][level]

## A race that rides itself, as something to look at behind the menus.
func _show(id: String, shot: int) -> void:
	_new_race(id, 1, true, 9)
	race.skip_to(VIEW[id][0] - 75.0)
	show_end = VIEW[id][1]
	race.phase = Race.Phase.RUN
	for r in race.racers:
		r.st = Racer.St.RIDE
		r.v = 44.0
	show_shot = shot
	cam.mode = CamRig.Mode.SHOW
	cam.show_kind = shot
	cam.snap()
	Snd.ride(race, 0.35)

func to_title() -> void:
	mode = Mode.TITLE
	paused = false
	_show("saltback", 0)
	ui.go(Ui.Scr.TITLE)
	Snd.music("title")

func to_menu() -> void:
	mode = Mode.TITLE
	paused = false
	_show("saltback", 0)
	ui.go(Ui.Scr.MENU)
	Snd.music("title")

func to_end() -> void:
	mode = Mode.TITLE
	paused = false
	_show("widow", 0)
	ui.go(Ui.Scr.END)
	Snd.music("title")

func to_board() -> void:
	mode = Mode.BOARD
	paused = false
	Game.write_save()
	var id: String = Game.TRACKS[ui.pick]
	want_track = ""
	_show(id, 1)
	ui.go(Ui.Scr.BOARD)
	Snd.music("title")

## The board moved to another road: fly over that one instead.
func preview(id: String) -> void:
	want_track = id
	want_t = 0.28

func start_race(id: String, tier: int) -> void:
	mode = Mode.RACE
	paused = false
	_new_race(id, tier, false)
	race.finished.connect(_over)
	hud.watch(race)
	hud.visible = true
	ui.go(Ui.Scr.NONE)
	Snd.ride(race, 1.0)
	Snd.hush(false)
	Snd.cue(id)
	Snd.music("")
	ft_n = 0
	ft_sum = 0.0

func again() -> void:
	start_race(race.track.id if race else Game.TRACKS[ui.pick], race.tier if race else ui.tier)

func pause() -> void:
	if mode != Mode.RACE or paused or race == null or race.phase == Race.Phase.DONE or ui.busy():
		return
	paused = true
	Snd.hush(true)
	Snd.play("tick", 0.6, 0.7)
	ui.go(Ui.Scr.PAUSE)

func resume() -> void:
	paused = false
	Snd.hush(false)
	ui.go(Ui.Scr.NONE)

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		if not Game.query.has("auto") and not Game.query.has("nofocus"):
			pause()

# ------------------------------------------------------------------ the money
func _over(r: Dictionary) -> void:
	var sv: Dictionary = Game.save
	var tier: int = r.tier
	var pl: int = r.place
	var bill := []
	var out: bool = r.has("busted") or r.has("wrecked")
	var prize: int = Game.PRIZE[tier][pl - 1] if pl <= 5 and not out else 0
	if prize > 0:
		bill.append(["PRIZE MONEY", prize, ""])
	if r.cash > 0:
		bill.append(["FISTS AND NEAR MISSES", r.cash, ""])
	var worth: int = [3, 7, 15][tier]
	var fix := int((100.0 - race.player.bike_hp) * worth / 5.0) * 5
	if r.has("wrecked"):
		bill.append(["NEW EVERYTHING", -[250, 700, 1600][tier], ""])
	elif fix > 0:
		bill.append(["REPAIRS", -fix, ""])
	if r.has("busted"):
		bill.append(["FINE", -[400, 1100, 2600][tier], ""])
	var sum := 0
	for q in bill:
		sum += q[1]
	if sv.cash + sum < 0:
		sum = -sv.cash
	bill.append(["TONIGHT", sum, "sum"])
	sv.cash += sum
	sv.races += 1
	sv.kos += int(r.tally.kos)
	var unlock := ""
	if not out and pl <= 5:
		var k := Game.done_key(tier, r.track)
		sv.done[k] = mini(int(sv.done.get(k, 99)), pl)
		if pl == 1:
			sv.wins += 1
		if tier == sv.tier and Game.tier_done(tier) == 4:
			if tier < 2:
				sv.tier = tier + 1
				unlock = Game.TIERS[tier + 1] + " IS OPEN"
			elif not sv.seen:
				sv.seen = true
				unlock = "NOBODY LEFT TO BEAT"
				r.the_end = true
	if r.has("busted"):
		sv.busts += 1
	r.verdict = _verdict(r, pl, out, tier)
	r.bill = bill
	r.unlock = unlock
	Game.write_save()
	ui.res = r
	ui.tier = tier
	mode = Mode.RESULT
	hud.visible = false
	ui.go(Ui.Scr.RESULT)
	Snd.music("title")

func _verdict(r: Dictionary, pl: int, out: bool, tier: int) -> String:
	if r.has("busted"):
		return "The county thanks you for your donation."
	if r.has("wrecked"):
		return "They are still finding bits of it."
	if pl == 1:
		return "Nobody in front. Several people behind, some of them upright." if r.tally.kos > 2 else "Clean air all the way home."
	if pl <= 3:
		return "Close enough to smell the prize money."
	if pl <= 5:
		return "You qualified. Nobody will write a song about it."
	return "Top five or it didn't happen."

# ------------------------------------------------------------------ the garage
func to_garage() -> void:
	mode = Mode.GARAGE
	paused = false
	_clear()
	_drop_track()
	room = Node3D.new()
	add_child(room)
	var set_: Node3D = load("res://models/p_garage.glb").instantiate()
	var m := Mats.make("mech", {dirt = 0.25, paint_a = Mats.hexv("#B3241A"), rim_k = 0.05, glow = 0.8, brake = 0.9})
	for mi: MeshInstance3D in set_.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, m)
	room.add_child(set_)
	# a plate with a hole in it, seen only by the lamp: that is what makes the pool of light
	var iris := MeshInstance3D.new()
	iris.mesh = _iris(1.62, 14.0)
	iris.material_override = Mats.make("depth")
	iris.layers = SunShadow.LAYER
	iris.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	iris.position = Vector3(0, 0.5, 0) + Vector3(-0.35, 0.86, 0.42).normalized() * 3.4
	room.add_child(iris)
	stand.position = Vector3(0, 0.062, 0)
	room.add_child(stand)
	light("garage")
	Mats.g(&"g_lamp0", Vector4(-1.9, 3.1, 0.6, 1.5))
	Mats.g(&"g_lamp1", Vector4(2.1, 3.1, 0.9, 1.5))
	Mats.g(&"g_lamp2", Vector4(0.0, 2.4, 3.4, 1.0))
	room_t = 0.0
	cam.mode = CamRig.Mode.FREE
	ui.go(Ui.Scr.GARAGE)
	Snd.ride(null, 0.0)
	Snd.music("title")

func _iris(r0: float, r1: float) -> ArrayMesh:
	var v := PackedVector3Array()
	var ix := PackedInt32Array()
	var z := Vector3(-0.35, 0.86, 0.42).normalized()
	var x := Vector3.UP.cross(z).normalized()
	var y := z.cross(x)
	for k in 64:
		var a := TAU * k / 64.0
		var q := x * cos(a) + y * sin(a)
		v.append(q * r0)
		v.append(q * r1)
		var b := (k * 2 + 2) % 128
		ix.append_array([k * 2, k * 2 + 1, b, b, k * 2 + 1, b + 1, k * 2, b, k * 2 + 1, b, b + 1, k * 2 + 1])
	var m := ArrayMesh.new()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = ix
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m

func show_bike(id: String) -> void:
	if room == null:
		return
	if shown:
		shown.queue_free()
	var sp: Dictionary = Game.BIKES[id]
	shown = load("res://models/%s.glb" % id).instantiate()
	var m := Mats.make("mech", {paint_a = Mats.hexv(sp.cols[0]), paint_b = Mats.hexv(sp.cols[1]), paint_c = Mats.hexv(sp.cols[2]), dirt = 0.10, rim_k = 0.5})
	var dm := Mats.make("depth")
	stand.add_child(shown)
	for mi: MeshInstance3D in shown.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, m)
		SunShadow.twin(mi, dm)
	var st: Node3D = shown.find_child("Steer")
	if st:
		st.transform = Transform3D(Basis(Racer.AXIS, 0.24) * st.transform.basis, st.transform.origin)
	shown.rotation.z = -0.11
	shown.position.x = 0.02

func _room(dt: float) -> void:
	room_t += dt
	stand.rotation.y = room_t * 0.22 + 0.75 - 1.1 * pow(maxf(0.0, 1.0 - ui.st * 1.6), 3.0)
	var a := sin(room_t * 0.13) * 0.10
	var eye := Vector3(0.10 + a, 1.28, 4.35)
	var look := Vector3(-0.98, 0.86, 0.0)
	cam.global_transform = Transform3D(Basis.looking_at((look - eye).normalized(), Vector3.UP), eye)
	cam.fov = 44.0
	sun.aim(Vector3(0, 0.6, 0), 1.0)
	Mats.g(&"g_time", room_t)

# ------------------------------------------------------------------ the name of the game
func _logo() -> void:
	var root: Node3D = load("res://models/p_logo.glb").instantiate()
	var src: MeshInstance3D = root.find_children("*", "MeshInstance3D", true, false)[0]
	logo = MeshInstance3D.new()
	logo.mesh = src.mesh
	root.free()
	logo.material_override = Mats.make("logo")
	logo.material_override.render_priority = 20
	logo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	logo.extra_cull_margin = 100.0
	cam.add_child(logo)
	logo.visible = false

func _name(dt: float) -> void:
	var on := mode == Mode.TITLE and ui.scr in [Ui.Scr.TITLE, Ui.Scr.MENU]
	logo_k = move_toward(logo_k, 1.0 if on else 0.0, dt * 1.6)
	if not on:
		logo_k = 0.0
	logo.visible = on
	if not on:
		return
	var vs := get_viewport().get_visible_rect().size
	var tn := tan(deg_to_rad(cam.fov * 0.5))
	var asp := vs.x / vs.y
	var small := ui.scr == Ui.Scr.MENU
	logo_lift = lerpf(logo_lift, 1.95 if small else 1.5, 1.0 - exp(-7.0 * dt))
	logo.material_override.set_shader_parameter("lift", logo_lift)
	# laid out in screen halves so the lens can do what it likes
	var w := 1.22 if not small else 1.02
	var k := w / 9.476 * tn
	var e := Ink.back(logo_k * 1.15)
	var x := (-asp + 0.24) * tn
	var y := (0.20 if not small else 0.50) * tn
	var b := Basis(Vector3.UP, 0.26 - 0.5 * (1.0 - e)) * Basis(Vector3.RIGHT, -0.05) * Basis(Vector3.UP, sin(ui.t * 0.7) * 0.03)
	logo.transform = Transform3D(b.scaled(Vector3.ONE * k), Vector3(x - (1.0 - e) * 1.2 * tn, y, -1.0))

# ------------------------------------------------------------------ the picture
func picture() -> void:
	var q: int = Game.opt.quality
	level = auto_level if q < 0 else q
	if Game.query.has("q"):
		level = int(Game.query.q)
	if q >= 0:
		dyn = 1.0
	var vp := get_viewport()
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][level]
	var tall := float(DisplayServer.window_get_size().y)
	vp.scaling_3d_scale = clampf([660.0, 860.0, 1150.0][level] / maxf(tall, 200.0), 0.3, 1.0) * dyn
	sun.resize([1024, 1536, 2048][level])
	var g := level > 0
	if g != glow_on:
		glow_on = g
		if track:
			light(track.id)
		elif room:
			light("garage")

func _tune(dt: float) -> void:
	if Game.opt.quality >= 0 or Game.query.has("q") or Game.query.has("bench"):
		return
	ft_sum += minf(dt, 0.1)
	ft_n += 1
	if ft_n < 75:
		return
	var ms := ft_sum / ft_n * 1000.0
	ft_n = 0
	ft_sum = 0.0
	if ms > 19.6:
		good = 0
		if dyn > 0.72:
			dyn -= 0.10
		elif auto_level > 0:
			auto_level -= 1
			dyn = 0.92
		else:
			return
		bumps += 1
		picture()
	elif ms < 17.4:
		good += 1
		if good > 5 + bumps * 4 and dyn < 0.99:
			dyn = minf(1.0, dyn + 0.08)
			good = 0
			picture()

func _process(dt: float) -> void:
	frames += 1
	if mode == Mode.BOOT or ui.app == null:
		return
	if frames == 4:
		print("READY ", Time.get_ticks_msec())
		if OS.has_feature("web"):
			var hs: JavaScriptObject = JavaScriptBridge.get_interface("HS")
			if hs:
				hs.ready()
	# trade places behind the veil
	if want_track != "" and mode == Mode.BOARD:
		want_t -= dt
		if want_t <= 0.0:
			veil.color.a = minf(1.0, veil.color.a + dt * 6.0)
			if veil.color.a >= 1.0:
				var id := want_track
				want_track = ""
				if track == null or track.id != id:
					_show(id, 1)
	elif not veil_back:
		veil.color.a = maxf(0.0, veil.color.a - dt * 2.6)
	_name(dt)
	if mode == Mode.GARAGE and room:
		_room(dt)
		return
	if race == null or paused:
		return
	if mode == Mode.RACE:
		if Input.is_action_just_pressed("pause"):
			pause()
			return
		if Input.is_action_just_pressed("cam"):
			Game.opt.cam = 1 - int(Game.opt.cam)
			if cam.mode in [CamRig.Mode.CHASE, CamRig.Mode.HELMET]:
				cam.mode = CamRig.Mode.HELMET if Game.opt.cam == 1 else CamRig.Mode.CHASE
				cam.snap()
		_tune(dt)
	race.tick(dt)
	if logo.visible:
		_name(0.0)                # again, now that the lens has moved: a cut would show it at the wrong size for a frame
	Snd.tick(dt)
	if mode != Mode.RACE and mode != Mode.RESULT and race.player.s > show_end and not ui.busy():
		veil_back = true
	if veil_back:
		veil.color.a = minf(1.0, veil.color.a + dt * 5.0)
		if veil.color.a >= 1.0:
			veil_back = false
			_show(track.id, show_shot)
			return
	if Game.debug and OS.has_feature("web"):
		_console()
	if Game.query.has("tele") and OS.has_feature("web"):
		_tele()
	if Game.query.has("bench") and race.clock > float(Game.query.bench):
		Game.query.erase("bench")
		paused = true
		var shop: Node = load("res://scripts/shop.gd").new()
		add_child(shop)
		shop.bench()
	if Game.query.has("perf"):
		_perf(dt)

## ?tele: what a person could see from the saddle, for a robot that plays with real key presses.
func _tele() -> void:
	var p := race.player
	var cars := []
	for c in race.traffic.cars:
		if absf(c.s - p.s) < 190.0:
			cars.append([snappedf(c.s - p.s, 0.1), snappedf(c.d, 0.01), snappedf(c.along(), 0.1), snappedf(c.dim.x, 0.01), snappedf(c.dim.z, 0.1)])
	var rid := []
	for r in race.racers:
		if r != p and absf(r.s - p.s) < 40.0 and r.st == Racer.St.RIDE:
			rid.append([snappedf(r.s - p.s, 0.1), snappedf(r.d, 0.01), int(r.is_cop)])
	JavaScriptBridge.eval("window.HS.tele=" + JSON.stringify({"s": p.s, "d": p.d, "v": p.v, "st": p.st, "ph": race.phase, "pl": p.place, "k": track.curve_at(p.s + p.v * 0.8), "hp": p.hp / p.hp_max, "bike": p.bike_hp, "rage": p.rage, "t": race.clock, "cash": race.cash, "mode": mode, "why": race.why, "lim": [track.limit_at(p.s + 20.0, false), track.limit_at(p.s + 20.0, true)], "end": track.finish_s, "cars": cars, "rid": rid}), true)

## ?dbg: window.hsCmd = "goto 3000" and so on, for looking at things without riding to them.
func _console() -> void:
	var c: String = str(JavaScriptBridge.eval("(()=>{const c=window.hsCmd||'';window.hsCmd='';return c})()", true))
	if c == "":
		return
	var a := c.split(" ")
	var p := race.player
	match a[0]:
		"goto":
			race.skip_to(float(a[1]) - p.s)
			if a.size() > 2:
				p.put(p.s, float(a[2]))
		"show":
			cam.mode = CamRig.Mode.SHOW
			cam.show_kind = int(a[1])
			cam.show_i = int(a[2]) if a.size() > 2 else 0
			cam.show_t = 0.0
			cam.snap()
		"cam":
			cam.mode = int(a[1]) as CamRig.Mode
			cam.snap()
		"hud": hud.visible = a[1] == "1"
		"stop": paused = a[1] == "1"
		"crash": race.knock(p, null, "", Vector3(2.0, 5.0, -4.0) if a.size() < 4 else Vector3(float(a[1]), float(a[2]), float(a[3])), 2.0)
		"ko":
			var o := race._nearest(p, 400.0, 30.0)
			if o:
				race.knock(o, p, "KNOCKED OUT", Vector3(4.2, 3.4, 0))
		"cop":
			race.cop_t = 0.0
			race.auto = false
			race._law(0.01)
			race.auto = Game.query.has("auto")
		"near":                                   # bring the nearest one alongside
			var o := race._nearest(p, 900.0, 40.0)
			if a.size() > 2 and race.cops.size() > 0:
				o = race.cops[0]
			if o:
				o.s = p.s + float(a[1])
				o.d = clampf(p.d + (1.4 if p.d < 4.0 else -1.4), -6.0, 6.0)
				o.v = p.v
		"hide":                                   # hide props | T | S | F | H | U | R
			for n: Node in track.find_children("*", "GeometryInstance3D", true, false):
				if (n is MultiMeshInstance3D) if a[1] == "props" else (n is MeshInstance3D and String(n.name).begins_with(a[1] + "_")):
					(n as Node3D).visible = false
		"arm": p.arm(a[1])
		"rage": p.rage = 1.0
		"air":
			p.air = true
			p.vy = float(a[1])
			p.air_t = 0.0
		"view":                                   # s d h  s d h  fov
			cam.mode = CamRig.Mode.FREE
			var e := track.point(float(a[1]), float(a[2])) + Vector3.UP * float(a[3])
			var l := track.point(float(a[4]), float(a[5])) + Vector3.UP * float(a[6])
			cam.global_transform = Transform3D(Basis.looking_at((l - e).normalized(), Vector3.UP), e)
			cam.fov = float(a[7])
	print("DID ", c, "  s=%.0f v=%.0f st=%d" % [p.s, p.v, p.st])

var _ft: Array[float] = []
func _perf(dt: float) -> void:
	_ft.append(dt * 1000.0)
	if _ft.size() < 240:
		return
	_ft.sort()
	var sum := 0.0
	for v in _ft:
		sum += v
	print("PERF avg %.1f ms  p50 %.1f  p95 %.1f  max %.1f  draws %d prims %dk  scale %.2f lvl %d  s=%.0f v=%.0f pl=%d" % [sum / 240.0, _ft[120], _ft[228], _ft[239], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, get_viewport().scaling_3d_scale, level, race.player.s, race.player.v, race.player.place])
	_ft.clear()
